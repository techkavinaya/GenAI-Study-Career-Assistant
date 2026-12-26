from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from google import genai
from google.genai.types import HttpOptions
import os
import time

from rag.rag import extract_text_from_pdf, retrieve_relevant_text
from tools.tools import calculate

load_dotenv()

app = Flask(__name__)

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=HttpOptions(api_version="v1")
)

chat_history = []
document_text = ""

GEMINI_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.6-flash",
    "gemini-3.7-flash",
    "gemini-3.8-flash"
]


def generate_gemini_response(prompt):

    last_error = None

    for model_name in GEMINI_MODELS:

        for attempt in range(2):

            try:

                print(
                    f"Trying model: {model_name}, "
                    f"attempt: {attempt + 1}"
                )

                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt
                )

                if response and response.text:
                    print("Gemini response successful.")
                    return response.text

            except Exception as e:

                last_error = e

                print(
                    f"Model error: {model_name} -> {e}"
                )

                time.sleep(2)

    raise Exception(
        f"All Gemini models failed. Last error: {last_error}"
    )


def generate_response(user_message):

    global chat_history, document_text

    # Calculator
    if user_message.lower().startswith("calculate"):

        expression = user_message[9:].strip()

        try:

            result = calculate(expression)

            answer = f"The calculated result is: {result}"

            chat_history.append({
                "user": user_message,
                "assistant": answer
            })

            return answer

        except Exception:

            return "I couldn't calculate that expression."

    # RAG
    context = ""

    if document_text.strip():

        print("Document text is available.")
        print("Document characters:", len(document_text))

        context = retrieve_relevant_text(
            user_message,
            document_text
        )

        print("Retrieved context characters:", len(context))

    else:

        print("NO DOCUMENT TEXT AVAILABLE.")

    # History
    history_text = ""

    for item in chat_history[-5:]:

        history_text += (
            f"User: {item['user']}\n"
            f"Assistant: {item['assistant']}\n\n"
        )

    # Prompt
    prompt = f"""
You are a helpful AI Study and Career Assistant.

Instructions:

1. Give clear and simple answers.
2. Help students with study questions.
3. Help students with career guidance.
4. Use the uploaded document context when it is available.
5. If document context is provided, answer the question using it.
6. Do not invent information that is not supported by the document.
7. If there is no relevant information in the document, clearly say so.
8. Keep answers concise and well structured.

Previous Conversation:
{history_text}

Uploaded Document Context:
{context}

Current User Question:
{user_message}
"""

    answer = generate_gemini_response(prompt)

    chat_history.append({
        "user": user_message,
        "assistant": answer
    })

    return answer


@app.route("/")
def home():

    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():

    data = request.get_json()

    user_message = data.get(
        "message",
        ""
    ).strip()

    if not user_message:

        return jsonify({
            "response": "Please enter a question."
        })

    try:

        answer = generate_response(
            user_message
        )

        return jsonify({
            "response": answer
        })

    except Exception as e:

        print("CHAT ERROR:", e)

        return jsonify({
            "response":
            "Gemini is temporarily unavailable. Please try again."
        })


@app.route("/upload", methods=["POST"])
def upload():

    global document_text

    if "file" not in request.files:

        return jsonify({
            "message": "No file selected."
        })

    file = request.files["file"]

    if file.filename == "":

        return jsonify({
            "message": "Please select a file."
        })

    if not file.filename.lower().endswith(".pdf"):

        return jsonify({
            "message": "Only PDF files are supported."
        })

    os.makedirs(
        "uploads",
        exist_ok=True
    )

    file_path = os.path.join(
        "uploads",
        file.filename
    )

    file.save(file_path)

    try:

        extracted_text = extract_text_from_pdf(
            file_path
        )

        if not extracted_text.strip():

            document_text = ""

            return jsonify({
                "message":
                "PDF uploaded, but no readable text was found."
            })

        document_text = extracted_text

        print(
            "PDF uploaded successfully."
        )

        print(
            "Extracted characters:",
            len(document_text)
        )

        return jsonify({
            "message":
            f"PDF uploaded successfully. "
            f"Extracted {len(document_text)} characters. "
            f"You can now ask questions about it."
        })

    except Exception as e:

        print("PDF ERROR:", e)

        return jsonify({
            "message":
            "Could not read the PDF."
        })


@app.route("/clear", methods=["POST"])
def clear():

    global chat_history, document_text

    chat_history = []

    document_text = ""

    print("Chat and document cleared.")

    return jsonify({
        "message":
        "Chat and uploaded document context cleared."
    })


if __name__ == "__main__":

    app.run(
        debug=True
    )