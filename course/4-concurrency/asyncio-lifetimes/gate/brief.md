# Gate: a hedged request

Some requests are slow for no good reason: a busy server, a lost packet. A *hedged* request deals with that. If the first attempt has not answered after a short delay, start a second one and take whichever succeeds first.

Write `hedged()` in your copy of the starter. The two attempts are functions that return an awaitable, so that you decide when each one starts.

What must hold:

1. If the primary succeeds within `delay` seconds, the backup never starts.
2. If the primary is still running after `delay` seconds, the backup starts and both run.
3. If the primary fails within `delay` seconds, the backup starts at once, without waiting for the rest of the delay.
4. The first *success* wins. One failure is not the end while the other attempt can still succeed. If both have succeeded by the time you look, take the primary's result.
5. If both fail, raise an `ExceptionGroup` that contains the primary's error first, then the backup's.
6. Before `hedged()` returns or raises, the attempts it started have ended, including their cleanup. An error that the loser raises during its cleanup must not replace the winner's result.
7. If `hedged()` is cancelled, both attempts are cancelled, their cleanup finishes, and the cancellation reaches the caller. This holds at any moment, also during the delay.

Afterwards, answer for yourself: what does this do to the load on the servers when they are slow because they are overloaded, and how would you limit that?
