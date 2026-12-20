"""cache_factory.py - Membuat objek cache dari nama desain (DM / SA / XOR)."""
from cache_common import make_config
from cache_direct_mapped import DirectMappedCache
from cache_set_associative import SetAssociativeCache


def build_cache(design, **overrides):
    cfg = make_config(design, **overrides)
    if cfg.ways == 1:
        return DirectMappedCache(cfg)
    return SetAssociativeCache(cfg)
