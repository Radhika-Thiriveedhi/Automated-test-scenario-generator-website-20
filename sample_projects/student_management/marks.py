"""Marks evaluation and letter grade classification."""


def assign_grade(score: float) -> str:
    """Assign letter grade from a 0-100 exam score."""
    if score < 0 or score > 100:
        raise ValueError("Score must be between 0 and 100")
    if score >= 90:
        return "A"
    elif score >= 80:
        return "B"
    elif score >= 70:
        return "C"
    elif score >= 60:
        return "D"
    else:
        return "F"


def compute_weighted_total(theory: float, practical: float, bonus: float = 0.0) -> float:
    """Calculate capped weighted total out of 100."""
    if theory < 0 or practical < 0 or bonus < 0:
        raise ValueError("Component marks cannot be negative")
    combined = (theory * 0.7) + (practical * 0.3) + bonus
    if combined > 100.0:
        return 100.0
    return round(combined, 2)
