"""Domain constants and thresholds for TestForge."""

SCENARIO_CATEGORIES = (
    "positive",
    "negative",
    "boundary",
    "exception",
    "branch",
    "edge",
    "custom",
)

SCENARIO_STATUSES = ("draft", "approved", "rejected", "edited")

PRIORITY_LEVELS = ("high", "medium", "low")

EXCLUDED_DIRS = {
    "__pycache__",
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "env",
    "node_modules",
    ".pytest_cache",
    ".mypy_cache",
    "dist",
    "build",
}

NUMERIC_PARAM_HINTS = {
    "age",
    "count",
    "qty",
    "quantity",
    "price",
    "amount",
    "total",
    "subtotal",
    "discount",
    "rate",
    "percentage",
    "percent",
    "score",
    "marks",
    "grade",
    "gpa",
    "limit",
    "max",
    "min",
    "threshold",
    "index",
    "offset",
    "days",
    "hours",
    "minutes",
    "seconds",
    "year",
    "month",
    "balance",
    "tax",
    "fee",
    "weight",
    "length",
    "width",
    "height",
    "radius",
    "n",
    "num",
    "x",
    "y",
    "a",
    "b",
    "divisor",
    "denominator",
}

STRING_PARAM_HINTS = {
    "name",
    "username",
    "email",
    "password",
    "code",
    "coupon",
    "status",
    "role",
    "title",
    "text",
    "message",
    "description",
    "category",
    "sku",
    "currency",
    "phone",
    "address",
    "query",
    "token",
    "label",
    "s",
}

COLLECTION_PARAM_HINTS = {
    "items",
    "records",
    "scores",
    "marks",
    "values",
    "numbers",
    "nums",
    "products",
    "orders",
    "students",
    "entries",
    "rows",
    "list_data",
    "data",
    "tags",
    "keys",
}

BOOL_PARAM_HINTS = {
    "is_active",
    "active",
    "enabled",
    "verified",
    "is_vip",
    "vip",
    "express",
    "include_tax",
    "strict",
    "allow_negative",
    "flag",
}

DEFAULT_VALID_VALUES = {
    "int": 10,
    "float": 25.5,
    "str": "sample_value",
    "bool": True,
    "list": [10, 20, 30],
    "dict": {"key": "value"},
    "set": {1, 2},
    "tuple": (1, 2),
    "any": "valid_input",
}

DEFAULT_INVALID_VALUES = {
    "int": "abc",
    "float": "not_a_number",
    "str": 12345,
    "bool": "invalid_bool",
    "list": None,
    "dict": "not_a_dict",
    "any": None,
}

COMPLEXITY_THRESHOLDS = {
    "Low": (1, 5),
    "Moderate": (6, 10),
    "High": (11, 20),
    "Critical": (21, 999),
}

MAX_ZIP_RATIO = 50
