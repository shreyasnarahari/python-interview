# Gate: three questions to the source

Answer three questions about CPython **3.15.3** with its source, and support each answer with a probe that runs. Use the files at the tag `v3.15.3`, not those of `main`.

1. **`attribute`**: The dictionary of an instance has an entry `x`, and so does its class. For some objects in the class, the class wins; for others, the instance does. Where is this decided for an ordinary object?
2. **`unpacking`**: `first, second = values` runs one instruction at first, and another one after a few calls, but only for some types of `values`. Which function chooses the replacement, and when does it give up?
3. **`sorting`**: While `values.sort(key=function)` runs, `function` can look at `values`. What it finds there is surprising. Where does that come from?

## The answers

Fill in `ANSWERS`, one `Answer` for each question:

- `link`: a link to GitHub, at the tag, to the file and a line inside the function: `https://github.com/python/cpython/blob/v3.15.3/<path>#L<line>`.
- `function`: the name of the C function that makes the decision. Not one that only calls it, and not the instruction that led you there.
- `quote`: a piece of code, copied from this function, that shows the decision. One line is enough.
- `because`: the answer in your own words, in at least 60 characters.

## The probes

A probe observes what the interpreter does. It must not repeat the rule that you have read, because then it would agree with you even if you were wrong.

- `beats_the_instance(attribute)` returns `True` if `attribute`, stored in a class under some name, wins over an entry of the same name in the dictionary of an instance.
- `unpacking_instruction(values, calls)` returns the name of the instruction that unpacks `values` into two variables, after the statement has run `calls` times with `values`, and never with anything else.
- `seen_by_key(values, sort)` calls `sort(values, key)` with a key function of your own. It returns the set of all lengths that `values` had while the key function ran. `sort` may be `list.sort`, `sorted`, or anything else that takes these two arguments.

The probes must work on every version of the course, even though your links are about one of them.

Afterwards, open the function for the first question next to your `lookup()` from the unit `attribute-lookup`. Find each of your steps in it. Which case does the C code handle that your function was allowed to ignore?
