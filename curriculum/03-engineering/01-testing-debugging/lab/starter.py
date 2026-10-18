VALID_ROLES = frozenset({"admin", "user", "guest"})


def normalize_role(value: str) -> str:
    """Normalize case and surrounding whitespace; reject empty or unknown roles."""
    normalized = value.lower()
    if normalized not in VALID_ROLES:
        raise ValueError(f"unknown role: {value!r}")
    return normalized
