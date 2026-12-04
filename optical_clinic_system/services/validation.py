from datetime import datetime
import math

def required(value, label):
    value = str(value).strip()
    if not value:
        raise ValueError(f"{label} is required.")
    return value

def integer(value, label, minimum=None, maximum=None):
    try:
        result = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a whole number.")
    if minimum is not None and result < minimum:
        raise ValueError(f"{label} must be at least {minimum}.")
    if maximum is not None and result > maximum:
        raise ValueError(f"{label} must be at most {maximum}.")
    return result

def decimal(value, label, minimum=None):
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a number.")
    if not math.isfinite(result):
        raise ValueError(f"{label} must be a finite number.")
    if minimum is not None and result < minimum:
        raise ValueError(f"{label} cannot be less than {minimum}.")
    return round(result, 2)

def valid_date(value, label="Date", optional=False):
    value = str(value).strip()
    if optional and not value:
        return ""
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise ValueError(f"{label} must use YYYY-MM-DD format.")
    return value
