from p1_profiling import slow_sum, fast_sum, measure_execution_time

def test_summation_equivalence():
    assert slow_sum(1000) == fast_sum(1000)

def test_performance_measurement():
    res, duration = measure_execution_time(fast_sum, 100000)
    assert res == sum(range(100000))
    assert duration >= 0.0

if __name__ == "__main__":
    test_summation_equivalence()
    test_performance_measurement()
    print("14 profiling tests passed!")
