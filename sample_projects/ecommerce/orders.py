"""E-commerce order pricing, shipping, and coupon validation."""


def calculate_shipping_fee(order_total: float, express: bool = False) -> float:
    """Compute shipping charge with free shipping above 500."""
    if order_total < 0:
        raise ValueError("Order total cannot be negative")
    if order_total == 0:
        return 0.0
    if express:
        return 120.0 if order_total < 1000 else 60.0
    if order_total >= 500:
        return 0.0
    return 49.0


def apply_promo_code(subtotal: float, promo_code: str = "") -> float:
    """Apply supported promo tiers to order subtotal."""
    if subtotal < 0:
        raise ValueError("Subtotal cannot be negative")
    code = (promo_code or "").strip().upper()
    if not code:
        return round(subtotal, 2)
    if code == "SAVE10":
        return round(subtotal * 0.90, 2)
    elif code == "SAVE25" and subtotal >= 200:
        return round(subtotal * 0.75, 2)
    elif code == "FLAT50" and subtotal >= 150:
        return round(subtotal - 50.0, 2)
    raise ValueError("Promo code is invalid or minimum spend not met")
