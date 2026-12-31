"""Attendance percentage and exam eligibility rules."""


def calculate_attendance_rate(attended_classes: int, total_classes: int) -> float:
    """Calculate attendance percentage between 0 and 100."""
    if total_classes <= 0:
        raise ValueError("Total classes must be positive")
    if attended_classes < 0 or attended_classes > total_classes:
        raise ValueError("Attended classes must be between 0 and total_classes")
    return round((attended_classes / total_classes) * 100.0, 2)


def exam_eligibility_status(attendance_pct: float, medical_waiver: bool = False) -> str:
    """Determine exam hall ticket status from attendance percentage."""
    if attendance_pct < 0 or attendance_pct > 100:
        raise ValueError("Attendance percentage must be within 0 to 100")
    if attendance_pct >= 75:
        return "Eligible"
    elif attendance_pct >= 65 and medical_waiver:
        return "Conditionally Eligible"
    else:
        return "Barred"
