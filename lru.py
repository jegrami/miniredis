import time


_MISSING = object()

class Node:
    __slots__ = ("key", "value", "prev","next", "expires_at")

    def __init__(self, key=None, value=None):
        self.key = key
        self.value = value
        self.prev = None
        self.next = None
        self.expires_at = None


 

class LRUCache:
    def __init__(self, max_size: int):
        self.max_size = max_size 
        self.map = {}

        self.head = Node()
        self.tail = Node()
        self.head.next = self.tail
        self.tail.prev = self.head 

        self.hits = 0
        self.misses = 0
        self.evictions = 0
        self.expired_count = 0
        

    def _remove(self, node: Node):
            node.prev.next = node.next 
            node.next.prev = node.prev 

        
    def _insert_at_front(self, node: Node):
        node.prev = self.head
        node.next = self.head.next
        self.head.next.prev = node
        self.head.next = node
    
    def _is_expired(self, node: Node) -> bool: 
        return node.expires_at is not None and node.expires_at <= time.time()
    
    def get(self, key, default=_MISSING):
         if key not in self.map:
            self.misses += 1
            return default
         node = self.map[key]
         if self._is_expired(node): # lazy checking for expiration
            self._remove(node)
            del self.map[key]
            self.expired_count += 1
            self.misses += 1
            return default
         self._remove(node)
         self._insert_at_front(node)
         self.hits += 1
         return node.value
    
    def set(self, key, value):
        if key in self.map:
            node = self.map[key]
            node.value = value
            node.expires_at = None # A fresh SET should reset any prior TTL
            self._remove(node)
            self._insert_at_front(node)
            return None
        
        evicted_key = self._evict() if len(self.map) >= self.max_size else None 
        
        node = Node(key, value)
        self.map[key] = node
        self._insert_at_front(node)
        return evicted_key
    

    def _evict(self):
        lru_node = self.tail.prev
        self._remove(lru_node)
        del self.map[lru_node.key]
        self.evictions += 1
        return lru_node.key
    

    def delete(self, key):
        if key not in self.map:
            return False 
        node = self.map[key]
        self._remove(node)
        del self.map[key]
        return True
    
    def expire(self, key, seconds) -> bool:
        if key not in self.map:
            return False 
        node  = self.map[key]
        if self._is_expired(node):
            self._remove(node)
            del self.map[key]
            return False 
        node.expires_at = time.time() + seconds
        return True 
    

    def ttl(self, key):
        """Returns remaining seconds (float), or None if no expiry, or _MISSING if key absent/expired."""
        if key not in self.map:
            return _MISSING
        node = self.map[key]
        if self._is_expired(node):
            self._remove(node)
            del self.map[key]
            return _MISSING
        if node.expires_at is None:
            return None 
        return node.expires_at - time.time()
    

    def sweep_expired(self) -> list:
        expired_keys = [key for key, node in self.map.items() if self._is_expired(node)]
        for key in expired_keys:
            node = self.map[key]
            self._remove(node)
            del self.map[key]
            self.expired_count += 1
        return expired_keys
    
    
    def stats(self) -> dict:
        return {
            "keys": len(self.map),
            "hits": self.hits, 
            "misses": self.misses,
            "evictions": self.evictions,
            "expired": self.expired_count,
        }

        


        
         
         