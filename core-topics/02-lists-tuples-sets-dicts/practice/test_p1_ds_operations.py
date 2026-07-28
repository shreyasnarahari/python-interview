from p1_ds_operations import flatten_list, deduplicate_preserve_order

def test_flatten_list():
    nested = [1, [2, [3, 4], 5], 6]
    assert flatten_list(nested) == [1, 2, 3, 4, 5, 6]

def test_deduplicate_preserve_order():
    items = [4, 5, 4, 1, 5, 2, 1]
    assert deduplicate_preserve_order(items) == [4, 5, 1, 2]

if __name__ == "__main__":
    test_flatten_list()
    test_deduplicate_preserve_order()
    print("02 ds operations tests passed!")
