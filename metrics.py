"""metrics.py - Metrik kinerja dan estimasi biaya relatif."""
import math


def summarize(cache):
    recs, c = cache.records, cache.config
    n = len(recs)
    hits = sum(1 for r in recs if r.hit)
    misses = n - hits
    kinds = {"compulsory": 0, "conflict": 0, "capacity": 0}
    for r in recs:
        if r.miss_type:
            kinds[r.miss_type] += 1
    mr = misses / n if n else 0.0
    return {
        "design": c.name, "N": n, "hits": hits, "misses": misses,
        "hit_rate": 100.0 * hits / n if n else 0.0,
        "miss_rate": 100.0 * mr,
        "amat": c.hit_time + mr * c.miss_penalty,
        "compulsory": kinds["compulsory"], "conflict": kinds["conflict"],
        "capacity": kinds["capacity"],
    }


def relative_cost(config):
    """Estimasi minimal (bukan hasil sintesis): komparator tag + bit metadata."""
    lines, sets, ways = config.lines, config.sets, config.ways
    if ways == 1:
        lru_bits = 0
    elif ways == 2:
        lru_bits = sets                      # 1 bit per set
    else:
        lru_bits = sets * ways * math.ceil(math.log2(ways))
    meta = lines * (1 + config.tag_bits) + lru_bits
    return {
        "design": config.name, "tag_comparators": ways,
        "index_bits": config.index_bits, "index_mode": config.index_mode,
        "tag_bits": config.tag_bits, "metadata_bits": meta,
        "data_bits": config.capacity * 8,
    }
