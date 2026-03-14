import uuid


def validate_amount(amount):
    """Validate that amount is a positive integer (not bool, not float)."""
    if isinstance(amount, bool):
        return False
    if not isinstance(amount, int):
        return False
    return amount >= 1


def validate_currency(currency):
    """Validate that currency is exactly 3 characters."""
    if not isinstance(currency, str):
        return False
    return len(currency) == 3


def validate_email(email):
    """Validate that email contains '@' and '.'."""
    if not isinstance(email, str):
        return False
    return '@' in email and '.' in email


def generate_id(prefix):
    """Generate a unique ID with the given prefix."""
    unique_part = str(uuid.uuid4()).replace('-', '')[:6]
    return f"{prefix}_{unique_part}"