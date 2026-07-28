"""
Practice 10: Custom Context Manager Implementation
=================================================
"""

from contextlib import contextmanager

@contextmanager
def temporary_attribute(obj, attr_name, temporary_value):
    """
    Temporarily set `obj.attr_name` to `temporary_value`,
    restoring original value upon exit regardless of exceptions.
    """
    has_orig = hasattr(obj, attr_name)
    orig_val = getattr(obj, attr_name, None)
    setattr(obj, attr_name, temporary_value)
    try:
        yield
    finally:
        if has_orig:
            setattr(obj, attr_name, orig_val)
        else:
            delattr(obj, attr_name)
