def jsonable_dict(data: dict) -> dict:
    """Flatten enum members and UUIDs to JSON-safe values for audit log old/new_value columns."""
    result = {}
    for key, value in data.items():
        if hasattr(value, "value"):
            result[key] = value.value
        elif hasattr(value, "hex") and not isinstance(value, (str, bytes)):
            result[key] = str(value)
        else:
            result[key] = value
    return result
