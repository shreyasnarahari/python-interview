# Gate: a span of numbers

`Span(start, stop)` stands for the whole numbers from `start` up to, but not including, `stop`. It is a *set* of numbers that happens to be described by two of them. Everything it does follows from that sentence.

What must hold:

1. **It is a value.** A span cannot be changed. `span.start` and `span.stop` return what was given to `Span`.
2. **Equality.** Two spans are equal if they contain the same numbers. `Span(5, 5)`, `Span(9, 2)` and every other span without numbers are therefore equal. Equal spans have equal hashes.
3. **Membership.** `7 in span` is true if the span contains that number. Anything that is not a whole number, such as `"7"`, is not in it, and asking is not an error. `7.0 in span` is true if 7 is, as in a `set`.
4. **Size.** `len(span)` counts the numbers, and an empty span is false. Iterating gives the numbers in order.
5. **Positions.** `span[0]` and `span[-1]` return numbers, or raise `IndexError`. `span[2:5]` returns a `Span` with the numbers that a list would have there, for all positive, negative and missing limits. A slice with a step other than 1 raises `ValueError`, because its result would not be a span.
6. **Order means "is contained in"**, as for sets: `a <= b` if every number of `a` is in `b`, and `a < b` if they also differ. `>=` and `>` are the same the other way round.
7. **`a & b`** is the span of the numbers that are in both.
8. **Other types.** Comparisons and `&` with anything else are left to the other side.
9. **Patterns and copies.** `case Span(start, stop)` works, and `span.__replace__(stop=9)` returns a changed copy.
10. **Speed.** `Span(0, 10**15)` answers all questions above at once. Only iterating may take as long as there are numbers.

The contract compares your spans with real sets, using thousands of random examples.

Before you write code: `functools.total_ordering` gives you three order methods for one. Is that right here? Find two spans for which it is wrong.
