"""
Practice 03: Closures & Higher-Order Functions
==============================================
"""

def create_multiplier_functions(n):
    """
    Return a list of n multiplier functions [f0, f1, ..., fn-1]
    where fi(x) returns x * i.
    Fix the loop-variable capture trap!
    """
    return [lambda x, i=i: x * i for i in range(n)]

def make_rate_limiter(max_calls, period_seconds):
    """
    Return a stateful closure function `allow_request()` that returns True
    if fewer than `max_calls` have occurred within `period_seconds`.
    """
    import time
    timestamps = []
    
    def allow_request():
        nonlocal timestamps
        now = time.time()
        # Filter out expired timestamps
        timestamps = [t for t in timestamps if now - t < period_seconds]
        if len(timestamps) < max_calls:
            timestamps.append(now)
            return True
        return False
        
    return allow_request
