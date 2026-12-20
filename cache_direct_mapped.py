"""cache_direct_mapped.py - Cache direct-mapped (baseline): satu lokasi per blok."""
from cache_common import BaseCache, Line


class DirectMappedCache(BaseCache):
    def _reset_storage(self):
        self.lines = [Line() for _ in range(self.config.lines)]

    def _lookup_fill(self, d):
        line = self.lines[d.index]
        if line.valid and line.tag == d.tag:
            line.last_used = self._tick
            return True, None, line.data
        evicted = line.block if line.valid else None
        line.fill(d.tag, d.block, self._block_bytes(d.block), self._tick)
        return False, evicted, line.data

    def snapshot(self):
        return [[_line_view(l)] for l in self.lines]


def _line_view(l):
    return {"valid": l.valid, "tag": l.tag, "block": l.block, "last_used": l.last_used}
