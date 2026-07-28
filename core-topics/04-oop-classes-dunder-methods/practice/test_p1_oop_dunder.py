from p1_oop_dunder import SmartBuffer

def test_smart_buffer_operations():
    buf = SmartBuffer([10, 20, 30])
    assert len(buf) == 3
    assert buf[1] == 20
    buf[1] = 99
    assert buf[1] == 99

def test_smart_buffer_equality():
    buf1 = SmartBuffer([1, 2])
    buf2 = SmartBuffer([1, 2])
    assert buf1 == buf2
    assert repr(buf1) == "SmartBuffer([1, 2])"

if __name__ == "__main__":
    test_smart_buffer_operations()
    test_smart_buffer_equality()
    print("04 oop dunder tests passed!")
