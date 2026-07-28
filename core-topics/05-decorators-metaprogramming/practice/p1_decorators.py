"""
Practice 05: Decorators & Metaprogramming
=======================================
"""

import functools

def retry(max_attempts=3):
    """
    Decorator that retries a function up to `max_attempts` times if an Exception occurs.
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_err = None
            for _ in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_err = e
            raise last_err
        return wrapper
    return decorator
