VALID_ROLES = frozenset({"admin", "user", "guest"})


def normalize_role(value: str) -> str:
    normalized = value.strip().lower()
    if not normalized:
        raise ValueError("role must not be empty")
    if normalized not in VALID_ROLES:
        raise ValueError(f"unknown role: {value!r}")
    return normalized
