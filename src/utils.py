import re

def clean_text(value):
    if value is None:
        return None
    # Normalize whitespaces and trim edges
    text = re.sub(r"\s+", " ", str(value)).strip()
    return text if text else None

def as_list(value):
    if not value:
        return []
    return value if isinstance(value, list) else [value]
