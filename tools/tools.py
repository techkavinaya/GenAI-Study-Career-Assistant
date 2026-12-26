def calculate(expression):
    allowed_characters = "0123456789+-*/(). "

    if not all(char in allowed_characters for char in expression):
        raise ValueError("Invalid expression")

    return eval(expression, {"__builtins__": {}}, {})