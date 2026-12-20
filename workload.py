"""workload.py - Generator pola akses (alamat byte). Semua deterministik (seed tetap)."""
import random


def sequential(n, addr_space=4096):
    """A = (4i) mod ruang_alamat: satu blok 16 B berisi empat alamat yang dipakai."""
    return [(4 * i) % addr_space for i in range(n)]


def random_access(n, seed=42, addr_space=4096):
    """n alamat kelipatan 4, seragam pada 0..addr_space-4."""
    rng = random.Random(seed)
    return [rng.randrange(addr_space // 4) * 4 for _ in range(n)]


def strided(n, stride=128, count=8, addr_space=4096):
    """A = (i mod count) * stride: 'count' blok berulang."""
    return [((i % count) * stride) % addr_space for i in range(n)]


def conflict(n, distance=256, addr_space=4096):
    """A = (i mod 2) * distance: dua blok yang memetakan index DM sama."""
    return [((i % 2) * distance) % addr_space for i in range(n)]


WORKLOADS = ["sequential", "random", "strided", "conflict"]


def generate(name, n, seed=42, stride=128, count=8, distance=256, addr_space=4096):
    if n <= 0:
        raise ValueError("jumlah akses harus > 0")
    if name == "sequential":
        return sequential(n, addr_space)
    if name == "random":
        return random_access(n, seed, addr_space)
    if name == "strided":
        return strided(n, stride, count, addr_space)
    if name == "conflict":
        return conflict(n, distance, addr_space)
    raise ValueError(f"workload tidak dikenal: {name} (pilih {', '.join(WORKLOADS)})")
