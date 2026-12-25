# rejected by: test_python_does_not_do_the_work
def lookup(obj: object, name: str) -> object:
    return getattr(obj, name)
