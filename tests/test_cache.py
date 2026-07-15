import time

from cache import Cache
from eviction import LFUPolicy, LRUPolicy


def test_set_and_get():
    cache = Cache(max_size=3, policy=LRUPolicy())
    cache.set("a", "1")
    assert cache.get("a") == "1"


def test_get_missing_key_returns_default():
    cache = Cache(max_size=3, policy=LRUPolicy())
    from cache import _MISSING
    assert cache.get("missing") is _MISSING 


def test_lru_eviction_order():
    cache = Cache(max_size=2, policy=LRUPolicy())
    cache.set("a", "1")
    cache.set("b", "2")
    cache.get("a")
    cache.set("c", "3")
    from cache import _MISSING
    assert cache.get("a") != _MISSING
    assert cache.get("c") != _MISSING 
    assert cache.get("b") is _MISSING 


def test_lfu_eviction_order():
    cache = Cache(max_size=2, policy=LFUPolicy())
    cache.set("a", "1")
    cache.set("b", "2")
    cache.get("a")
    cache.get("a")   
    cache.set("c", "3") 
    from cache import _MISSING
    assert cache.get("b") is _MISSING
    assert cache.get("a") != _MISSING


def test_ttl_expiry():
    cache = Cache(max_size=10, policy=LRUPolicy())
    cache.set("temp", "hello")
    cache.expire("temp", 0.1)  
    assert cache.get("temp") == "hello"  
    time.sleep(0.2)
    from cache import _MISSING
    assert cache.get("temp") is _MISSING  


def test_fresh_set_clears_old_ttl():
    cache = Cache(max_size=10, policy=LRUPolicy())
    cache.set("k", "v1")
    cache.expire("k", 0.1)
    cache.set("k", "v2")  # should clear the TTL
    time.sleep(0.2)
    assert cache.get("k") == "v2"  # still there — TTL was reset by the fresh SET


def test_hit_miss_counters():
    cache = Cache(max_size=10, policy=LRUPolicy())
    cache.set("a", "1")
    cache.get("a")        # hit
    cache.get("missing")  # miss
    stats = cache.stats()
    assert stats["hits"] == 1
    assert stats["misses"] == 1




