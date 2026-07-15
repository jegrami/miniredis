import logging
import os

logger = logging.getLogger("miniredis")


class AOF:
    """Append-only log of every mutating command (SET, DEL, EXPIRE) for crash recovery."""

    def __init__(self, path: str):
        self.path = path
        self._file = open(path, "a", encoding="utf-8")

    def log_set(self, key: str, value: str):
        self._write(f"SET {key} {value}")

    def log_del(self, key: str):
        self._write(f"DEL {key}")

    def log_expireat(self, key: str, timestamp: float):
        self._write(f"EXPIREAT {key} {timestamp}")

    def _write(self, line: str):
        self._file.write(line + "\n")
        self._file.flush()  

    def close(self):
        self._file.close()


def replay(path: str, cache) -> int:
    """Rebuild cache state by replaying every logged command in order."""
    
    if not os.path.exists(path):
        return 0

    count = 0
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split(maxsplit=2)
            cmd = parts[0]
            if cmd == "SET" and len(parts) == 3:
                cache.set(parts[1], parts[2])
            elif cmd == "DEL" and len(parts) == 2:
                cache.delete(parts[1])
            elif cmd == "EXPIREAT" and len(parts) == 3:
                cache.expire_at(parts[1], float(parts[2]))
            else:
                logger.warning(f"Skipping malformed AOF line: {line!r}")
                continue
            count += 1
    logger.info(f"Replayed {count} commands from {path}")
    return count