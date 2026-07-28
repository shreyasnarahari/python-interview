from p1_decorators import retry

def test_retry_decorator_success():
    attempts = 0
    @retry(max_attempts=3)
    def flappy():
        nonlocal attempts
        attempts += 1
        if attempts < 2:
            raise ValueError("Temporary failure")
        return "success"

    assert flappy() == "success"
    assert attempts == 2

def test_retry_decorator_exhausted():
    @retry(max_attempts=2)
    def always_fail():
        raise RuntimeError("Persistent error")

    failed = False
    try:
        always_fail()
    except RuntimeError:
        failed = True
    assert failed is True

if __name__ == "__main__":
    test_retry_decorator_success()
    test_retry_decorator_exhausted()
    print("05 decorators tests passed!")
