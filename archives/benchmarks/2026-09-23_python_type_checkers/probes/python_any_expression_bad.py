import json

def use_payload(text: str) -> None:
    _ = json.loads(text).nonexistent_method()  # EXPECT
