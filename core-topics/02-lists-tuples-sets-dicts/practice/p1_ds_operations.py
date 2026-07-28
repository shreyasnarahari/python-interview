"""
Practice 02: Data Structures & Collections Operations
===================================================
"""

def flatten_list(nested_list):
    """Recursively flatten a nested list of arbitrary depth."""
    flattened = []
    for item in nested_list:
        if isinstance(item, list):
            flattened.extend(flatten_list(item))
        else:
            flattened.append(item)
    return flattened

def deduplicate_preserve_order(items):
    """Remove duplicates from a list while preserving original order in O(N)."""
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result
