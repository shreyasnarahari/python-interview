from p1_type_hints import find_min

def test_find_min():
    assert find_min([5, 2, 8, 1, 9]) == 1
    assert find_min(["banana", "apple", "cherry"]) == "apple"

if __name__ == "__main__":
    test_find_min()
    print("11 type hints tests passed!")
