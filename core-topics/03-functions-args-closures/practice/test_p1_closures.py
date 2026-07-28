from p1_closures import create_multiplier_functions, make_rate_limiter

def test_create_multiplier_functions():
    funcs = create_multiplier_functions(3)
    assert funcs[0](10) == 0
    assert funcs[1](10) == 10
    assert funcs[2](10) == 20

def test_rate_limiter():
    limiter = make_rate_limiter(max_calls=2, period_seconds=1)
    assert limiter() is True
    assert limiter() is True
    assert limiter() is False

if __name__ == "__main__":
    test_create_multiplier_functions()
    test_rate_limiter()
    print("03 closures tests passed!")
