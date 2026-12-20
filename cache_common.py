"""
cache_common.py - Komponen bersama simulator cache (Project OAK).

Isi:
  * CacheConfig      : parameter cache (kapasitas, blok, way, mode index, waktu).
  * main_memory_byte : memori utama abstrak deterministik f(A) = (37*A + 11) mod 256.
  * FullyAssociativeLRU : pembanding fully-associative (untuk klasifikasi miss).
  * BaseCache        : alur akses umum (validasi, decode, verifikasi byte, klasifikasi miss).

Batas model: satu tingkat cache, baca 1 byte, tanpa write policy / prefetch /
pipeline. AMAT adalah model siklus (asumsi), bukan waktu fisik.
"""
from collections import OrderedDict, namedtuple
from dataclasses import dataclass, replace


def is_pow2(x):
    return isinstance(x, int) and x > 0 and (x & (x - 1)) == 0


def log2i(x):
    return x.bit_length() - 1


def main_memory_byte(addr):
    """Isi memori utama abstrak pada alamat addr."""
    return (37 * addr + 11) % 256


@dataclass(frozen=True)
class CacheConfig:
    name: str = "DM"
    capacity: int = 256        # byte data
    block: int = 16            # byte per blok
    addr_bits: int = 12        # lebar alamat
    ways: int = 1              # 1 = direct-mapped
    index_mode: str = "mod"    # "mod" atau "xor"
    hit_time: int = 1          # siklus model
    miss_penalty: int = 50     # siklus model

    def __post_init__(self):
        for label, v in (("capacity", self.capacity), ("block", self.block), ("ways", self.ways)):
            if not is_pow2(v):
                raise ValueError(f"{label} harus pangkat dua, diberikan {v}")
        if self.index_mode not in ("mod", "xor"):
            raise ValueError("index_mode harus 'mod' atau 'xor'")
        if self.capacity % (self.block * self.ways) != 0:
            raise ValueError("capacity harus kelipatan block*ways")
        if not (1 <= self.addr_bits <= 32):
            raise ValueError("addr_bits harus 1..32")
        if self.capacity > 2 ** self.addr_bits:
            raise ValueError("kapasitas melebihi ruang alamat")
        if self.tag_bits < 0:
            raise ValueError("addr_bits terlalu kecil untuk konfigurasi ini")

    @property
    def lines(self):
        return self.capacity // self.block

    @property
    def sets(self):
        return self.lines // self.ways

    @property
    def offset_bits(self):
        return log2i(self.block)

    @property
    def index_bits(self):
        return log2i(self.sets)

    @property
    def tag_bits(self):
        return self.addr_bits - self.offset_bits - self.index_bits

    @property
    def addr_space(self):
        return 2 ** self.addr_bits


# Konfigurasi baku sesuai laporan (hit time: DM 1, SA 2, XOR 3; penalty 50).
DESIGNS = {
    "DM": CacheConfig(name="DM", ways=1, index_mode="mod", hit_time=1),
    "SA": CacheConfig(name="SA", ways=2, index_mode="mod", hit_time=2),
    "XOR": CacheConfig(name="XOR", ways=2, index_mode="xor", hit_time=3),
}


# Desain tambahan (tidak masuk tabel utama): revisi ukuran blok 32 B pada 2-way LRU.
EXTRA_DESIGNS = {
    "SA32": CacheConfig(name="SA32", block=32, ways=2, index_mode="mod", hit_time=2),
}
ALL_DESIGNS = {**DESIGNS, **EXTRA_DESIGNS}


def make_config(design, **overrides):
    if design not in ALL_DESIGNS:
        raise ValueError(f"desain tidak dikenal: {design} (pilih {', '.join(ALL_DESIGNS)})")
    return replace(ALL_DESIGNS[design], **overrides)


Decoded = namedtuple("Decoded", "addr block offset index tag")


@dataclass
class AccessRecord:
    n: int
    addr: int
    block: int
    index: int
    tag: int
    offset: int
    hit: bool
    miss_type: str      # "", "compulsory", "conflict", "capacity"
    evicted_block: object  # None atau nomor blok yang diganti
    value: int


class Line:
    __slots__ = ("valid", "tag", "block", "data", "last_used")

    def __init__(self):
        self.valid = False
        self.tag = None
        self.block = None
        self.data = None
        self.last_used = 0

    def fill(self, tag, block, data, tick):
        self.valid, self.tag, self.block, self.data, self.last_used = True, tag, block, data, tick


class FullyAssociativeLRU:
    """Pembanding fully-associative LRU berkapasitas sama (diperbarui tiap akses)."""

    def __init__(self, lines):
        self.lines = lines
        self._od = OrderedDict()

    def contains(self, block):
        return block in self._od

    def touch(self, block):
        if block in self._od:
            self._od.move_to_end(block)
        else:
            self._od[block] = True
            if len(self._od) > self.lines:
                self._od.popitem(last=False)


class BaseCache:
    def __init__(self, config):
        self.config = config
        self.reset()

    # ----- siklus hidup
    def reset(self):
        self.records = []
        self._tick = 0
        self._seen = set()
        self._fa = FullyAssociativeLRU(self.config.lines)
        self._reset_storage()

    def _reset_storage(self):
        raise NotImplementedError

    def _lookup_fill(self, d):
        """Kembalikan (hit, evicted_block, data_blok)."""
        raise NotImplementedError

    def snapshot(self):
        raise NotImplementedError

    # ----- decoder alamat
    def decode(self, addr):
        c = self.config
        block = addr // c.block
        offset = addr % c.block
        s = c.sets
        if c.index_mode == "xor":
            index = (block % s) ^ ((block // s) % s)
        else:
            index = block % s
        return Decoded(addr, block, offset, index, block // s)

    def _block_bytes(self, block):
        base = block * self.config.block
        return [main_memory_byte(base + i) for i in range(self.config.block)]

    # ----- akses
    def access(self, addr):
        c = self.config
        if isinstance(addr, bool) or not isinstance(addr, int):
            raise ValueError(f"alamat harus bilangan bulat, diberikan {addr!r}")
        if addr < 0 or addr >= c.addr_space:
            raise ValueError(f"alamat {addr} di luar rentang 0..{c.addr_space - 1}")
        d = self.decode(addr)
        self._tick += 1
        hit, evicted, data = self._lookup_fill(d)
        value = data[d.offset]
        if value != main_memory_byte(addr):
            raise RuntimeError(f"Byte tidak sesuai memori utama pada alamat {addr}")
        miss_type = ""
        if not hit:
            if d.block not in self._seen:
                miss_type = "compulsory"
            elif self._fa.contains(d.block):
                miss_type = "conflict"
            else:
                miss_type = "capacity"
        self._fa.touch(d.block)
        self._seen.add(d.block)
        rec = AccessRecord(len(self.records) + 1, addr, d.block, d.index, d.tag, d.offset,
                           hit, miss_type, evicted, value)
        self.records.append(rec)
        return rec

    def run(self, addresses):
        for a in addresses:
            self.access(a)
        return self.records

    def pattern(self):
        """Urutan 'H'/'M' seperti pada tabel pengujian laporan."""
        return "".join("H" if r.hit else "M" for r in self.records)
