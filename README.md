# Miniredis 

Miniredis is a small in-memory key-value cache server, spoken to over a raw TCP socket with a plain text protocol. It's a tiny slice of what Redis does: `SET`/`GET`/`DEL`, an eviction policy when it fills up, TTL-based expiry, and a persistence log that survives a restart.

This is a learning project. Building it helped me understand event loops, LRU/LFU eviction, write-ahead logging.

Read my design decisions/rationale in [design-decisions.md](design-decisions.md).

## Running it

Requires Python 3.10+ and [uv](https://docs.astral.sh/uv/).

```bash 
uv sync
uv run main.py
```

Optional flags, all with sane defaults:

```bash
uv run main.py --host 127.0.0.1 --port 6380 --max-size 10000 --eviction lru --aof-path mini_redis.aof
```

I wrote a small TCP client for testing. You can connect with the included client by running `uv run client.py` on a separate terminal within the project root.

Anything that can open a raw TCP socket and send newline-terminated text works too. `ncat`, a five-line script in another language, whatever. `telnet` technically connects, but garbles input, because it runs its own connection-negotiation protocol that this server never responds to. Use `client.py` or `ncat` instead.

## Protocol

One command per line, one response per line.

```bash
SET key value    -> OK
GET key          -> VALUE <value> | NOT FOUND
DEL key          -> OK | NOT FOUND
EXPIRE key secs  -> OK | NOT FOUND
TTL key          -> <seconds remaining> | NO_EXPIRY | NOT FOUND
INFO             -> uptime=... keys=... hits=... misses=... evictions=... expired=... clients=...
```

## Limitations

1. Eviction is count-based, not memory-based. `--max-size` limits number of keys, not bytes. So a million tiny keys and a thousand huge ones are treated identically. 

2. LFU eviction is an O(n) scan for the minimum, not the O(1) frequency-bucket structure a fully optimized version would use. 
   
3. AOF doesn't log `GET`, so LRU recency after a crash recovery is rebuilt from write order alone, not the exact access pattern that existed before the crash. Real Redis has this same limitation, for the same reason.

4. There's no authentication or encryption. This is a local learning tool. Don't expose it on a network you don't trust.

## Testing

`uv run pytest`

Covers LRU/LFU eviction ordering, TTL expiry, hit/miss counters, and that AOF replay actually reconstructs cache state after a restart.

