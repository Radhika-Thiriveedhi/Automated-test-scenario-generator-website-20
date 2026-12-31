"""Mathematical helper operations for calculator project."""


def safe_factorial(n: int) -> int:
    """Compute factorial for non-negative integers up to 20."""
    if n < 0:
        raise ValueError("Factorial is undefined for negative integers")
    if n > 20:
        raise OverflowError("Input exceeds safe factorial cap of 20")
    result = 1
    for step in range(2, n + 1):
        result *= step
    return result


def average_values(values: list[float]) -> float:
    """Compute arithmetic mean for a non-empty sequence of numbers."""
    if not values:
        raise ValueError("Cannot compute average of an empty list")
    total = 0.0
    for item in values:
        total += item
    return round(total / len(values), 2)


def clamp_value(value: float, minimum: float = 0.0, maximum: float = 100.0) -> float:
    """Clamp numeric value inside [minimum, maximum]."""
    if minimum > maximum:
        raise ValueError("Minimum cannot exceed maximum")
    if value < minimum:
        return minimum
    if value > maximum:
        return maximum
    return value
