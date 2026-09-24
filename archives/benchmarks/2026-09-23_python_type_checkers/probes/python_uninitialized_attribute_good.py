class Counter:
    count: int
    def __init__(self) -> None:
        self.count = 0  # EXPECT
    def current(self) -> int:
        return self.count
