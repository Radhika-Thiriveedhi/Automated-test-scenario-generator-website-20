"""Sample calculator module with boundary, branch, and exception cases."""


class Calculator:
    """Stateful calculator supporting precision rounding and history tracking."""

    def __init__(self, precision: int = 2):
        if precision < 0:
            raise ValueError("Precision cannot be negative")
        self.precision = precision
        self.history: list[float] = []

    def add(self, a: float, b: float) -> float:
        """Add two numeric operands."""
        result = round(a + b, self.precision)
        self.history.append(result)
        return result

    def divide(self, dividend: float, divisor: float) -> float:
        """Divide dividend by divisor with explicit zero-divisor protection."""
        if divisor == 0:
            raise ZeroDivisionError("Cannot divide by zero")
        result = round(dividend / divisor, self.precision)
        self.history.append(result)
        return result

    def apply_tax(self, amount: float, tax_rate: float = 0.18) -> float:
        """Calculate tax-inclusive total for non-negative amounts."""
        if amount < 0:
            raise ValueError("Amount must be non-negative")
        if tax_rate < 0 or tax_rate > 1:
            raise ValueError("Tax rate must be between 0 and 1")
        return round(amount * (1 + tax_rate), self.precision)


def check_age(age: int) -> str:
    """Determine voting/service eligibility from an integer age."""
    if age < 0:
        return "Invalid age"
    elif age >= 18:
        return "Eligible"
    else:
        return "Not eligible"


def classify_discount_tier(purchase_amount: float, is_member: bool = False) -> int:
    """Return discount percentage based on spend threshold and membership."""
    if purchase_amount < 0:
        raise ValueError("Purchase amount cannot be negative")
    if purchase_amount >= 5000:
        return 20 if is_member else 15
    elif purchase_amount >= 1000:
        return 10 if is_member else 5
    return 2 if is_member else 0
