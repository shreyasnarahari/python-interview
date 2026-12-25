# Gate: replace the rules while they are in use

A classifier looks at 20,000 texts per second from many threads. Each rule has a regular expression and a label. Every 30 seconds a new list of rules arrives. A text must be classified with the complete old list or the complete new one, never with a mixture. Compiling an expression is slow.

Write the `Classifier` in your copy of the starter. What must hold:

1. `classify(text)` returns the label of the first rule whose expression is found anywhere in the text, or `None`. A new classifier has no rules and is at version 0.
2. `classify_many(texts)` classifies all texts with *one* version of the rules, even if the rules are replaced while it runs. It returns that version and the labels. `texts` is any iterable and may be slow.
3. `replace_rules(rules)` returns the number of the new version: 1, 2, 3 and so on. `rules` is any iterable and may be slow.
4. If an expression is invalid, `replace_rules` raises `InvalidRuleError` with the index of the rule in its `index` attribute. The old rules and their version stay in use.
5. Expressions are compiled in `replace_rules` only, never while classifying.
6. Classifying never waits for a replacement, however long that takes.
7. Several threads may replace the rules at the same time. Each call gets its own version number, and the rules in use always belong to the version that is reported.

Afterwards, answer for yourself: a rule such as `(a+)+$` can take minutes on a short text. Python's `re` has no timeout. Where would you deal with that? And which of the promises above would a benchmark on your laptop *not* prove?
