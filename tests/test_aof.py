
from cache import Cache
from eviction import LRUPolicy
import aof as aof_module


def test_aof_replay_reconstructs_state(tmp_path):
    path = str(tmp_path / "test.aof")

    cache1 = Cache(max_size=10, policy=LRUPolicy())
    writer = aof_module.AOF(path)
    cache1.set("a", "1")
    writer.log_set("a", "1")
    cache1.set("b", "2")
    writer.log_set("b", "2")
    writer.close()

    # simulate a fresh process: new cache, replay the log into it
    cache2 = Cache(max_size=10, policy=LRUPolicy())
    count = aof_module.replay(path, cache2)

    assert count == 2
    assert cache2.get("a") == "1"
    assert cache2.get("b") == "2"


def test_replay_missing_file_returns_zero(tmp_path):
    path = str(tmp_path / "does_not_exist.aof")
    cache = Cache(max_size=10, policy=LRUPolicy())
    count = aof_module.replay(path, cache)
    assert count == 0