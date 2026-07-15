from abc import ABC, abstractmethod


class EvictionPolicy(ABC):
    @abstractmethod
    def touch(self, key):
        """Record that `key` was just read or written."""

    @abstractmethod
    def remove(self, key):
        """Stop tracking `key` (deleted or expired)."""

    @abstractmethod
    def evict(self):
        """Choose a key to remove, stop tracking it, and return it. Return None if nothing to evict."""


class _LRUNode:
    __slots__ = ("key", "prev", "next")

    def __init__(self, key=None):
        self.key = key
        self.prev = None
        self.next = None


class LRUPolicy(EvictionPolicy):
    """Evicts the key that hasn't been touched in the longest time."""

    def __init__(self):
        self.nodes = {}  # key -> _LRUNode
        self.head = _LRUNode()
        self.tail = _LRUNode()
        self.head.next = self.tail
        self.tail.prev = self.head

    def _unlink(self, node):
        node.prev.next = node.next
        node.next.prev = node.prev

    def _insert_front(self, node):
        node.prev = self.head
        node.next = self.head.next
        self.head.next.prev = node
        self.head.next = node

    def touch(self, key):
        if key in self.nodes:
            node = self.nodes[key]
            self._unlink(node)
        else:
            node = _LRUNode(key)
            self.nodes[key] = node
        self._insert_front(node)

    def remove(self, key):
        node = self.nodes.pop(key, None)
        if node is not None:
            self._unlink(node)

    def evict(self):
        if self.tail.prev is self.head:
            return None
        lru_node = self.tail.prev
        self._unlink(lru_node)
        del self.nodes[lru_node.key]
        return lru_node.key


class LFUPolicy(EvictionPolicy):
    """Evicts the key with the lowest access count."""

    def __init__(self):
        self.freq = {}  # key -> access count

    def touch(self, key):
        self.freq[key] = self.freq.get(key, 0) + 1

    def remove(self, key):
        self.freq.pop(key, None)

    def evict(self):
        if not self.freq:
            return None
        least_key = min(self.freq, key=self.freq.get)
        del self.freq[least_key]
        return least_key