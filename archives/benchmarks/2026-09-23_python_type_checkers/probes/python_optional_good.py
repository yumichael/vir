def size(value: str | None) -> int:
    return len(value) if value is not None else 0  # EXPECT
