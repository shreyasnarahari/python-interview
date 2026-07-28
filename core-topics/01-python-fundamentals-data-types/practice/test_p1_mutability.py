from p1_mutability import modify_list, reassign_list, safe_default_append

def test_modify_list():
    original = [1, 2, 3]
    result = modify_list(original)
    assert result == [1, 2, 3, 999]
    assert original == [1, 2, 3, 999]

def test_reassign_list():
    original = [1, 2, 3]
    result = reassign_list(original)
    assert result == [999]
    assert original == [1, 2, 3]

def test_safe_default_append():
    res1 = safe_default_append(1)
    res2 = safe_default_append(2)
    assert res1 == [1]
    assert res2 == [2]

if __name__ == "__main__":
    test_modify_list()
    test_reassign_list()
    test_safe_default_append()
    print("01 mutability tests passed!")
