# Gate: change a document without changing it

A document is made of dicts and lists, nested as deep as you like, with texts, numbers, `True`, `False` and `None` inside. Other parts of the program keep references to a document and compare it with later versions. So a document must never change. But the code that works with it wants to write things like `d["users"][0]["name"] = "ada"`.

Write `produce(document, change)`. It calls `change(draft)` with a draft that looks like the document and can be changed freely. Then it returns the new version of the document.

What must hold:

1. The old document does not change, whatever `change` does, also if it raises. An error reaches the caller.
2. **Unchanged parts are shared.** If a dict or list in the new version has the same content as the one at the same place in the old version, it *is* the same object. If nothing has changed at all, the result is the old document itself.
3. A part that was changed and changed back counts as unchanged.
4. **Same content means the same type and value.** `1`, `1.0` and `True` are equal in Python, but replacing one by another is a change. The order of the keys in a dict is not content. A `nan` that was not touched is unchanged.
5. A document is a tree, also if one list object happens to be in two places. A change at one place must not appear at the other one.
6. Somebody may keep the draft, or a part of it, and change it after `produce()` has returned. That must not have any effect on the result.
7. What `change` returns is ignored.

Afterwards, answer for yourself: why is it so useful for the rest of the program that unchanged parts are the *same* objects? And what does your solution cost for a large document with a small change?
