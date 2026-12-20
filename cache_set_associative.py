"""
cache_set_associative.py - Cache set-associative dengan LRU.

index_mode = "mod": index = b mod S                     (usulan awal, mode SA)
index_mode = "xor": index = (b mod S) XOR ((b // S) mod S)   (revisi, mode XOR)
Tag tetap b // S, sehingga pasangan (set, tag) tetap mengidentifikasi blok secara unik.
LRU memakai pencacah waktu (last_used) per line.
"""
from cache_common import BaseCache, Line


class SetAssociativeCache(BaseCache):
    def _reset_storage(self):
        c = self.config
        self.sets = [[Line() for _ in range(c.ways)] for _ in range(c.sets)]

    def _lookup_fill(self, d):
        ways = self.sets[d.index]
        for line in ways:
            if line.valid and line.tag == d.tag:
                line.last_used = self._tick
                return True, None, line.data
        victim = next((l for l in ways if not l.valid), None)   # line kosong didahulukan
        if victim is None:
            victim = min(ways, key=lambda l: l.last_used)       # LRU
        evicted = victim.block if victim.valid else None
        victim.fill(d.tag, d.block, self._block_bytes(d.block), self._tick)
        return False, evicted, victim.data

    def snapshot(self):
        return [[{"valid": l.valid, "tag": l.tag, "block": l.block, "last_used": l.last_used}
                 for l in ways] for ways in self.sets]
