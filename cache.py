import time
import  logging 

_MISSING = object()

logger = logging.getLogger("miniredis")


class _Entry:
    __slots__ = ("value", "expires_at")

    def __init__(self, value, expires_at=None):
        self.value = value
        self.expires_at = expires_at


class Cache:
    def __init__(self, max_size: int, policy):
        self.max_size = max_size
        self.policy = policy
        self.data = {}

        self.hits = 0
        self.misses = 0
        self.evictions = 0
        self.expired_count = 0

    def _is_expired(self, entry: _Entry) -> bool:
        return entry.expires_at is not None and entry.expires_at <= time.time()

    def get(self, key, default=_MISSING):
        entry = self.data.get(key)
        if entry is None:
            self.misses += 1
            return default
        if self._is_expired(entry):
            del self.data[key]
            self.policy.remove(key)
            self.expired_count += 1
            self.misses += 1
            return default
        self.policy.touch(key)
        self.hits += 1
        return entry.value

    def set(self, key, value):
        if key in self.data:
            entry = self.data[key]
            entry.value = value
            entry.expires_at = None  # fresh SET clears any prior TTL
            self.policy.touch(key)
            return None

        evicted_key = None
        if len(self.data) >= self.max_size:
            evicted_key = self.policy.evict()
            if evicted_key is not None:
                del self.data[evicted_key]
                self.evictions += 1
                logger.info(f"Evicted key: {evicted_key!r} (policy={type(self.policy).__name__})")

        self.data[key] = _Entry(value)
        self.policy.touch(key)
        return evicted_key

    def delete(self, key) -> bool:
        if key not in self.data:
            return False
        del self.data[key]
        self.policy.remove(key)
        return True

    def expire_at(self, key, timestamp: float) -> bool:
        entry = self.data.get(key)
        if entry is None:
            return False
        if self._is_expired(entry):
            del self.data[key]
            self.policy.remove(key)
            self.expired_count += 1
            return False
        entry.expires_at = timestamp
        return True
    
    def expire(self, key, seconds) -> bool:
        return self.expire_at(key, time.time() + seconds)
    

    def ttl(self, key):
        entry = self.data.get(key)
        if entry is None:
            return _MISSING
        if self._is_expired(entry):
            del self.data[key]
            self.policy.remove(key)
            self.expired_count += 1
            return _MISSING
        if entry.expires_at is None:
            return None
        return entry.expires_at - time.time()

    def sweep_expired(self) -> list:
        expired_keys = [k for k, e in self.data.items() if self._is_expired(e)]
        for key in expired_keys:
            del self.data[key]
            self.policy.remove(key)
            self.expired_count += 1
        return expired_keys

    def stats(self) -> dict:
        return {
            "keys": len(self.data),
            "hits": self.hits,
            "misses": self.misses,
            "evictions": self.evictions,
            "expired": self.expired_count,
        }