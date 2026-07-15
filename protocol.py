import time

from cache import _MISSING


def handle_command(cache, buffers, start_time, aof, line: str) -> str:
    parts = line.split(maxsplit=2)
    if not parts:
        return "ERROR empty command"

    cmd = parts[0].upper()

    match cmd:
        case "SET":
            if len(parts) != 3:
                return "ERROR usage: SET key value"
            key, value = parts[1], parts[2]
            cache.set(key, value)
            aof.log_set(key, value)
            return "OK"

        case "GET":
            if len(parts) != 2:
                return "ERROR usage: GET key"
            key = parts[1]
            value = cache.get(key)
            if value is _MISSING:
                return "NOT FOUND"
            return f"VALUE {value}"

        case "DEL":
            if len(parts) != 2:
                return "ERROR usage: DEL key"
            key = parts[1]
            if cache.delete(key):
                aof.log_del(key)
                return "OK"
            return "NOT FOUND"

        case "EXPIRE":
            if len(parts) != 3:
                return "ERROR usage: EXPIRE key seconds"
            key, seconds_str = parts[1], parts[2]
            try:
                seconds = float(seconds_str)
            except ValueError:
                return "ERROR: seconds must be a number"
            timestamp = time.time() + seconds
            if cache.expire_at(key, timestamp):
                aof.log_expireat(key, timestamp)
                return "OK"
            return "NOT FOUND"

        case "TTL":
            if len(parts) != 2:
                return "ERROR usage: TTL key"
            key = parts[1]
            remaining = cache.ttl(key)
            if remaining is _MISSING:
                return "NOT FOUND"
            if remaining is None:
                return "NO_EXPIRY"
            return f"{remaining:.1f}"

        case "INFO":
            if len(parts) != 1:
                return "ERROR usage: INFO"
            uptime = time.time() - start_time
            s = cache.stats()
            return (
                f"uptime={uptime:.1f} keys={s['keys']} hits={s['hits']} "
                f"misses={s['misses']} evictions={s['evictions']} "
                f"expired={s['expired']} clients={len(buffers)}"
            )

        case _:
            return f"ERROR unknown command {cmd}"