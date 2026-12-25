import sys

STOPWORDS = open("stopwords.txt").read().split()


def top_words(text, limit=10):
    counts = {}
    for word in text.lower().split():
        word = word.strip(".,;:!?\"'()")
        if word and word not in STOPWORDS:
            counts[word] = counts.get(word, 0) + 1
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:limit]


for path in sys.argv[1:]:
    for word, count in top_words(open(path).read()):
        print(word, count)
