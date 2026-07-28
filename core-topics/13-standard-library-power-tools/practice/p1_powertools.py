"""
Practice 13: Standard Library Power Tools
=========================================
"""

from collections import Counter, defaultdict

def group_anagrams(words: list[str]) -> list[list[str]]:
    """Group words that are anagrams of each other."""
    groups = defaultdict(list)
    for word in words:
        sorted_key = "".join(sorted(word))
        groups[sorted_key].append(word)
    return list(groups.values())
