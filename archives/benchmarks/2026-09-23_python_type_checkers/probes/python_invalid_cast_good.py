from typing import cast

def number(value: object) -> int:
    return cast(int, value)  # EXPECT
