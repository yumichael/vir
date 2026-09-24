import json

def get_number(text: str) -> int:
    return json.loads(text)  # EXPECT
