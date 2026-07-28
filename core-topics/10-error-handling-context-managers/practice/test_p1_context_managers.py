from p1_context_managers import temporary_attribute

class Config:
    debug = False

def test_temporary_attribute():
    cfg = Config()
    assert cfg.debug is False

    with temporary_attribute(cfg, "debug", True):
        assert cfg.debug is True

    assert cfg.debug is False

def test_temporary_attribute_with_exception():
    cfg = Config()
    failed = False
    try:
        with temporary_attribute(cfg, "debug", True):
            assert cfg.debug is True
            raise RuntimeError("Failure")
    except RuntimeError:
        failed = True

    assert failed is True
    assert cfg.debug is False

if __name__ == "__main__":
    test_temporary_attribute()
    test_temporary_attribute_with_exception()
    print("10 context managers tests passed!")
