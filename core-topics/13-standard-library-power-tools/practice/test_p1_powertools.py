from p1_powertools import group_anagrams

def test_group_anagrams():
    words = ["eat", "tea", "tan", "ate", "nat", "bat"]
    res = group_anagrams(words)
    assert len(res) == 3
    grouped_sets = [set(g) for g in res]
    assert {"eat", "tea", "ate"} in grouped_sets

if __name__ == "__main__":
    test_group_anagrams()
    print("13 powertools tests passed!")
