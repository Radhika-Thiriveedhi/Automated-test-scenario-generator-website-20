"""Student profile and eligibility rules."""


class Student:
    """Represents an enrolled student with academic standing helpers."""

    def __init__(self, name: str = "Sample Student", age: int = 20, credits: int = 12):
        self.name = name
        self.age = age
        self.credits = credits

    def is_full_time(self) -> bool:
        """Full-time status requires at least 12 credits."""
        return self.credits >= 12

    def update_credits(self, delta: int) -> int:
        """Adjust credit count without allowing negative totals."""
        updated = self.credits + delta
        if updated < 0:
            raise ValueError("Total credits cannot drop below zero")
        self.credits = updated
        return self.credits


def validate_student_email(email: str) -> bool:
    """Validate institutional email structure."""
    if not email or "@" not in email:
        return False
    local, _, domain = email.partition("@")
    if not local or "." not in domain:
        return False
    return True
