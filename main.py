import argparse
import logging


import aof as aof_module
from server import run_server
from cache import Cache
from eviction import LRUPolicy, LFUPolicy


def parse_args():
    parser = argparse.ArgumentParser(description="Miniredis — a TCP key-value cache server")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=6380, help="Port to listen on (default: 6380)")
    parser.add_argument("--max-size", type=int, default=10_000, help="Max cached keys before eviction (default: 10000)")
    parser.add_argument("--eviction", choices=["lru", "lfu"], default="lru", help="Eviction policy (default: lru)")
    parser.add_argument("--aof-path", default="miniredis.aof")

    return parser.parse_args()


def main():
    args = parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )

    policy = LRUPolicy() if args.eviction == "lru" else LFUPolicy()
    cache = Cache(max_size=args.max_size, policy=policy)

    aof_module.replay(args.aof_path, cache) # rebuild cache state before accepting any connections
    aof = aof_module.AOF(args.aof_path)      # now open for appending new commands


    run_server(args.host, args.port, cache, aof)


if __name__ == "__main__":
    main()