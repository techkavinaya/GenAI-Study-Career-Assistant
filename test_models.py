from dotenv import load_dotenv
import os
from google import genai

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

print("Testing Gemini API...")

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="Reply with only: SUCCESS"
)

print("API WORKING!")
print(response.text)