"""
Practice 15: Utility Functions for Pytest Validation
===================================================
"""

def parse_user_role(role_str: str) -> str:
    """Parse role string into normalized lowercase form."""
    if not role_str or not isinstance(role_str, str):
        raise ValueError("Invalid role string")
    normalized = role_str.strip().lower()
    valid_roles = {"admin", "user", "guest"}
    if normalized not in valid_roles:
        raise ValueError(f"Unknown role: {role_str}")
    return normalized
