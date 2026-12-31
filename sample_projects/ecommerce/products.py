"""E-commerce product catalog and stock rules."""


class ProductItem:
    """Tracks SKU pricing and inventory reservations."""

    def __init__(self, sku: str = "SKU-100", unit_price: float = 50.0, stock: int = 20):
        if unit_price < 0:
            raise ValueError("Unit price cannot be negative")
        if stock < 0:
            raise ValueError("Initial stock cannot be negative")
        self.sku = sku
        self.unit_price = unit_price
        self.stock = stock

    def reserve_units(self, quantity: int) -> int:
        """Reserve inventory units and return remaining stock."""
        if quantity <= 0:
            raise ValueError("Reservation quantity must be positive")
        if quantity > self.stock:
            raise ValueError("Insufficient stock available")
        self.stock -= quantity
        return self.stock

    def restock(self, quantity: int) -> int:
        """Add inventory units cleanly."""
        if quantity <= 0:
            raise ValueError("Restock quantity must be positive")
        self.stock += quantity
        return self.stock


def stock_health_label(stock_count: int, reorder_threshold: int = 10) -> str:
    """Classify inventory level into operational replenishment states."""
    if stock_count < 0:
        raise ValueError("Stock count cannot be negative")
    if stock_count == 0:
        return "Out of Stock"
    elif stock_count <= reorder_threshold:
        return "Low Stock"
    return "Healthy"
