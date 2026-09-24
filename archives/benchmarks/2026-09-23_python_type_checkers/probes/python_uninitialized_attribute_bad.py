class Counter:
    count: int
    def __init__(self) -> None:
        pass  # EXPECT
    def current(self) -> int:
        return self.count
