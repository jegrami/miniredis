
# Miniredis design rationale

1. Single-threaded event loop, not thread-per-client.

One thread, driven by Python's `selectors` module, watches every socket at
once and reacts only to the ones with data ready. Nothing runs
concurrently against the shared cache, so nothing needs a lock. The alternative, a thread per connection, would need locking around every read and write to the cache dict, and locks are their own category of
bug.

1. Eviction policy (LRU, LFU) is pluggable and provided as a CLI argument.

The cache itself doesn't know which eviction algorithm is in use; it
just calls `policy.evict()` and trusts the answer. This means adding a
third policy later never requires touching the cache's storage logic,
only writing a new, self-contained policy class.

3. LFU eviction is a plain O(n) scan, not O(1) frequency buckets.

A fully optimized O(1) LFU needs frequency-bucket linked lists. I just need this project to demonstrate the concept of pluggable eviction, not to be a maximally optimized LFU reference. A
straightforward `min()` scan over an access-count dict is simpler, fair tradeoff for the complexity that implementing an optimized LFU eviction would introduce to this project. Got better things to do with my time.

1. AOF logs absolute expiry timestamps, not relative seconds.

`EXPIRE key 60` is written to disk as `EXPIREAT key <timestamp>`, the
absolute point in time the key should expire, not the raw command as
typed. If it logged `60` verbatim, replaying that command after a
restart would hand the key a fresh 60 seconds it never should have had,
regardless of how much of the original TTL had already elapsed.

5. The AOF doesn't log `GET`.

Only commands that change state need to be replayed to reconstruct
that state. `GET` doesn't change anything, so logging it would only
grow the file for no benefit. Real Redis does the same, for the same
reason. One consequence, worth being upfront about: LRU recency after
a crash recovery is rebuilt purely from write order, not the exact
access pattern a client saw before the crash.

6. Every AOF write is flushed to disk immediately.

Python may hold recently-written bytes in its own buffer rather than
handing them to the OS right away. If the process crashed between a
write and a flush, that command would be lost. This is exactly the failure
AOF exists to prevent. Flushing after every write trades a little
speed for the guarantee that an acknowledged command is actually
durable.