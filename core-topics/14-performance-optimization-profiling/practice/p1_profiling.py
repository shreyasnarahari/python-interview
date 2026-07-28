"""
Practice 14: Micro-Optimizations & Profiling
==========================================
"""

import time

def slow_sum(n):
    """Unoptimized summation loop."""
    total = 0
    for i in range(n):
        total += i
    return total

def fast_sum(n):
    """Optimized built-in summation."""
    return sum(range(n))

def measure_execution_time(func, *args):
    """Measure function execution wall-clock time in seconds."""
    start = time.perf_counter()
    result = func(*args)
    end = time.perf_counter()
    return result, end - start
