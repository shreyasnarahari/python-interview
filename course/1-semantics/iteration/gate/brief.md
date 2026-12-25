# Gate: sessions from an endless stream

A website produces a stream of events, sorted by time. Turn it into *sessions*: the events of one user belong together as long as no pause between two of them is longer than `gap`.

Write `sessions(events, gap)`. It is a generator, because the stream never ends and somebody wants to see each session as soon as possible.

What must hold:

1. An `Event` has a `time` (a number) and a `user`. A `Session` has the user, the time of its first event (`start`), the time of its last one (`end`), and the number of its events (`events`).
2. A pause of exactly `gap` still belongs to the session. A longer one begins a new session.
3. **As soon as possible.** A session is over when an event of *any* user shows that more than `gap` has passed since its last event. Yield it then, before you read the next event. At the end of the stream, yield all sessions that are left.
4. **Order.** If several sessions are ready at the same time, yield them in the order of their `end`. If that is equal too, the one whose last event came first in the stream goes first.
5. If an event is earlier than the one before it, raise `ValueError`. Sessions that were ready before that event have been yielded by then.
6. A negative `gap` raises `ValueError`, at the call.
7. **Memory.** Keep only what is needed for the sessions that are still open, not the events.
8. **Speed.** The time for one event must not grow with the number of open sessions. The contract uses 200,000 events and up to 100,000 users at the same time.
9. If the caller closes the generator, the source is closed as well, if it has a `close()` method, even if nothing has been read yet.

Afterwards, answer for yourself: what would change if the events could arrive up to one minute late?
