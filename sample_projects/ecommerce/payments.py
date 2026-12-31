"""Payment validation, fee computation, and refund window rules."""


def is_refund_eligible(days_since_delivery: int, item_opened: bool = False) -> str:
    """Evaluate return & refund eligibility from delivery age."""
    if days_since_delivery < 0:
        raise ValueError("Days since delivery cannot be negative")
    if days_since_delivery <= 7:
        return "Full Refund"
    elif days_since_delivery <= 30 and not item_opened:
        return "Store Credit"
    else:
        return "Ineligible"


def compute_gateway_fee(amount: float, method: str = "card") -> float:
    """Compute processing surcharge based on payment rail."""
    if amount <= 0:
        raise ValueError("Payment amount must be positive")
    normalized = method.strip().lower()
    if normalized == "card":
        return round(amount * 0.025, 2)
    elif normalized == "upi":
        return 0.0
    elif normalized == "netbanking":
        return 15.0 if amount < 1000 else round(amount * 0.01, 2)
    raise ValueError("Unsupported payment method")
