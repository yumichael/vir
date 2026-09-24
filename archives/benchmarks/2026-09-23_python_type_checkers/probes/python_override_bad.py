class Parent:
    def size(self, value: int) -> int:
        return value

class Child(Parent):
    def size(self, value: str) -> int:  # EXPECT
        return 1
