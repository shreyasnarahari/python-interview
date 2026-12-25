# Gate: what has changed?

Your mapper works. Now the code that saves objects wants to know *which fields* have changed, so that it can write only those.

Copy your classes `Condition`, `Field` and `Model` from the build exercise into your copy of the starter and extend them. Everything that the build exercise promises for them must stay true. The new part is this:

1. `user.changes()` returns a dict from field names to `(old, new)`, in the order of `fields()`. It compares with the state right after `User(...)` or the last `commit()`, whichever came later.
2. A field that was not set has the value `UNSET` in such a pair. That covers fields set for the first time, and deleted fields.
3. A field that has got its old value back is not a change. A rejected assignment is not a change either.
4. A change *inside* a value counts. After `user.tags.append("new")`, the field `tags` has changed, and its old value is the list as it was before.
5. `user.commit()` makes the current state the new starting point.
6. `user.rollback()` restores the last starting point, including fields that were deleted, set for the first time, or changed inside.
7. Whatever the caller does with the objects in `changes()` afterwards must not disturb the tracking.
8. `copy.copy(user)` gives an object with its own tracking. Changes, commits and rollbacks of one do not show up in the other, except for a mutable value that both share.

Before you write code, decide where the tracking belongs: in `Field.__set__`, or in `Model`? Try both ideas on points 3 and 4.

Afterwards, answer for yourself: what does your solution cost for an object with a very large list, and how could a caller avoid that cost?
