from datetime import date, datetime
from decimal import Decimal


def jsonable_dict(data: dict) -> dict:
    """Flatten enum members, UUIDs, dates/datetimes, and Decimals to JSON-safe values
    for audit log old/new_value columns (JSONB — no date/Decimal support)."""
    result = {}
    for key, value in data.items():
        if hasattr(value, "value"):
            result[key] = value.value
        elif isinstance(value, (datetime, date)):
            result[key] = value.isoformat()
        elif isinstance(value, Decimal):
            result[key] = float(value)
        elif hasattr(value, "hex") and not isinstance(value, (str, bytes)):
            result[key] = str(value)
        else:
            result[key] = value
    return result
