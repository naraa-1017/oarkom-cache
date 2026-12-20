"""
main.py - Antarmuka CLI simulator cache (Project OAK).

Contoh (PowerShell / terminal VS Code):
  python main.py experiments                      # tabel lengkap + CSV/JSON + grafik
  python main.py run --design XOR --workload strided --n 1024 --show 16
  python main.py sequence --design SA 0 128 0 256 128   # jejak H/M kustom
  python main.py web                               # dashboard di http://127.0.0.1:8000
"""
import argparse
import csv
import json
import os
import sys

from cache_common import ALL_DESIGNS, DESIGNS
from cache_factory import build_cache
from metrics import relative_cost, summarize
from workload import WORKLOADS, generate

OUT_DIR = "results"


def add_cache_args(p):
    p.add_argument("--design", choices=list(ALL_DESIGNS), default="DM")
    p.add_argument("--capacity", type=int, default=None, help="kapasitas data (byte), baku 256")
    p.add_argument("--block", type=int, default=None, help="ukuran blok (byte), baku 16 (SA32: 32)")
    p.add_argument("--addr-bits", type=int, default=None, help="lebar alamat (bit), baku 12")


def cache_overrides(a):
    ov = dict(capacity=a.capacity, block=a.block, addr_bits=a.addr_bits)
    return {k: v for k, v in ov.items() if v is not None}


def run_one(design, workload, n, seed, stride, count, **ov):
    cache = build_cache(design, **ov)
    addrs = generate(workload, n, seed=seed, stride=stride, count=count,
                     distance=ov.get("capacity", 256), addr_space=2 ** ov.get("addr_bits", 12))
    cache.run(addrs)
    return cache


def write_trace_csv(cache, path):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["n", "addr", "block", "index", "tag", "offset", "hit", "miss_type", "evicted_block", "byte"])
        for r in cache.records:
            w.writerow([r.n, r.addr, r.block, r.index, r.tag, r.offset, "H" if r.hit else "M",
                        r.miss_type, "" if r.evicted_block is None else r.evicted_block, r.value])


def print_summary(s):
    print(f"Desain {s['design']}: N={s['N']}  hit={s['hits']}  miss={s['misses']}  "
          f"HR={s['hit_rate']:.2f}%  MR={s['miss_rate']:.2f}%  AMAT={s['amat']:.2f} siklus")
    print(f"  miss: compulsory={s['compulsory']}  conflict={s['conflict']}  capacity={s['capacity']}")


def cmd_run(a):
    cache = run_one(a.design, a.workload, a.n, a.seed, a.stride, a.count, **cache_overrides(a))
    c = cache.config
    print(f"Konfigurasi: {c.capacity} B, blok {c.block} B, alamat {c.addr_bits} bit, "
          f"{c.lines} line, {c.sets} set x {c.ways} way, index={c.index_mode}, "
          f"hit={c.hit_time}, penalty={c.miss_penalty}")
    print(f"Workload: {a.workload} (n={a.n}, seed={a.seed})")
    print_summary(summarize(cache))
    if a.show:
        print(f"\nJejak {min(a.show, len(cache.records))} akses pertama:")
        print(f"{'#':>4} {'addr':>5} {'blok':>4} {'idx':>3} {'tag':>3} {'hasil':>5}  jenis      ganti")
        for r in cache.records[:a.show]:
            print(f"{r.n:>4} {r.addr:>5} {r.block:>4} {r.index:>3} {r.tag:>3} {'HIT' if r.hit else 'MISS':>5}  "
                  f"{r.miss_type or '-':<10} {'' if r.evicted_block is None else 'blok ' + str(r.evicted_block)}")
    if a.csv:
        write_trace_csv(cache, a.csv)
        print(f"\nJejak penuh disimpan: {a.csv}")


def cmd_sequence(a):
    cache = build_cache(a.design, **cache_overrides(a))
    try:
        cache.run(a.addresses)
    except ValueError as e:
        print(f"ValueError: {e}")
        return 1
    print(f"Desain {a.design}  alamat: {a.addresses}")
    print(f"Pola: {cache.pattern()}   (H = hit, M = miss)")
    for r in cache.records:
        if r.evicted_block is not None:
            print(f"  akses {r.n}: blok {r.evicted_block} diganti")
    return 0


def cmd_experiments(a):
    from visualization import plot_hit_amat, plot_miss_breakdown
    designs = list(DESIGNS)
    rows = []
    for wl in WORKLOADS:
        for d in designs:
            cache = run_one(d, wl, a.n, a.seed, a.stride, a.count)
            s = summarize(cache)
            s["workload"] = wl
            rows.append(s)
    print(f"Eksperimen: N={a.n} akses per workload, seed={a.seed}, kondisi awal cache kosong\n")
    print(f"{'Workload':<11}{'Desain':<7}{'N':>6}{'Hit':>6}{'Miss':>6}{'HR %':>8}{'MR %':>8}{'AMAT':>8}"
          f"{'comp':>6}{'conf':>6}{'cap':>6}")
    for r in rows:
        print(f"{r['workload']:<11}{r['design']:<7}{r['N']:>6}{r['hits']:>6}{r['misses']:>6}"
              f"{r['hit_rate']:>8.2f}{r['miss_rate']:>8.2f}{r['amat']:>8.2f}"
              f"{r['compulsory']:>6}{r['conflict']:>6}{r['capacity']:>6}")
    get = {(r["workload"], r["design"]): r for r in rows}
    print("\nRevisi XOR terhadap SA (sebelum -> sesudah):")
    print(f"{'Workload':<11}{'SA HR/AMAT':>18}{'XOR HR/AMAT':>18}{'Delta HR (pp)':>16}")
    for wl in WORKLOADS:
        s, x = get[(wl, "SA")], get[(wl, "XOR")]
        print(f"{wl:<11}{s['hit_rate']:>10.2f}% /{s['amat']:>5.2f}{x['hit_rate']:>10.2f}% /{x['amat']:>5.2f}"
              f"{x['hit_rate'] - s['hit_rate']:>+16.2f}")
    print("\nBiaya relatif (estimasi minimal, bukan hasil sintesis):")
    costs = [relative_cost(build_cache(d).config) for d in designs]
    print(f"{'Desain':<7}{'Komparator':>11}{'Index':>11}{'Tag bit':>9}{'Metadata bit':>14}")
    for c in costs:
        idx = f"{c['index_bits']} bit" + (" XOR" if c["index_mode"] == "xor" else "")
        print(f"{c['design']:<7}{c['tag_comparators']:>11}{idx:>11}{c['tag_bits']:>9}{c['metadata_bits']:>14}")

    print("\nEksperimen tambahan - revisi ukuran blok 2-way LRU: 16 B (SA) -> 32 B (SA32):")
    print(f"{'Workload':<11}{'SA 16B HR/AMAT':>20}{'SA32 32B HR/AMAT':>20}{'Delta HR (pp)':>16}")
    extra = []
    for wl in WORKLOADS:
        x = summarize(run_one("SA32", wl, a.n, a.seed, a.stride, a.count))
        x["workload"] = wl
        extra.append(x)
        s = get[(wl, "SA")]
        print(f"{wl:<11}{s['hit_rate']:>12.2f}% /{s['amat']:>5.2f}{x['hit_rate']:>12.2f}% /{x['amat']:>5.2f}"
              f"{x['hit_rate'] - s['hit_rate']:>+16.2f}")

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "experiment_block32.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["workload", "design", "N", "hits", "misses", "hit_rate", "amat"])
        for r in extra:
            w.writerow([r["workload"], r["design"], r["N"], r["hits"], r["misses"],
                        f"{r['hit_rate']:.2f}", f"{r['amat']:.2f}"])
    with open(os.path.join(OUT_DIR, "experiment_results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["workload", "design", "N", "hits", "misses", "hit_rate", "miss_rate", "amat",
                    "compulsory", "conflict", "capacity"])
        for r in rows:
            w.writerow([r["workload"], r["design"], r["N"], r["hits"], r["misses"],
                        f"{r['hit_rate']:.2f}", f"{r['miss_rate']:.2f}", f"{r['amat']:.2f}",
                        r["compulsory"], r["conflict"], r["capacity"]])
    with open(os.path.join(OUT_DIR, "experiment_results.json"), "w", encoding="utf-8") as f:
        json.dump({"n": a.n, "seed": a.seed, "results": rows, "cost": costs}, f, indent=2)
    ok = plot_hit_amat(rows, WORKLOADS, designs, os.path.join(OUT_DIR, "fig_hit_rate_amat.png"))
    if ok:
        plot_miss_breakdown(rows, WORKLOADS, designs, os.path.join(OUT_DIR, "fig_miss_breakdown.png"))
    print(f"\nHasil tersimpan di folder '{OUT_DIR}' (CSV, JSON" + (", grafik PNG)." if ok else ")."))
    return 0


def cmd_web(a):
    import web_dashboard
    web_dashboard.serve(a.host, a.port)


def build_parser():
    p = argparse.ArgumentParser(description="Simulator cache Project OAK (DM, SA 2-way LRU, XOR 2-way LRU)")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="jalankan satu desain pada satu workload")
    add_cache_args(r)
    r.add_argument("--workload", choices=WORKLOADS, default="sequential")
    r.add_argument("--n", type=int, default=1024)
    r.add_argument("--seed", type=int, default=42)
    r.add_argument("--stride", type=int, default=128)
    r.add_argument("--count", type=int, default=8, help="jumlah blok pada workload strided")
    r.add_argument("--show", type=int, default=0, help="tampilkan jejak N akses pertama")
    r.add_argument("--csv", help="simpan jejak penuh ke file CSV")
    r.set_defaults(func=cmd_run)

    s = sub.add_parser("sequence", help="jalankan daftar alamat kustom, tampilkan pola H/M")
    add_cache_args(s)
    s.add_argument("addresses", type=int, nargs="+")
    s.set_defaults(func=cmd_sequence)

    e = sub.add_parser("experiments", help="semua desain x semua workload (tabel laporan)")
    e.add_argument("--n", type=int, default=1024)
    e.add_argument("--seed", type=int, default=42)
    e.add_argument("--stride", type=int, default=128)
    e.add_argument("--count", type=int, default=8)
    e.set_defaults(func=cmd_experiments)

    w = sub.add_parser("web", help="dashboard web lokal")
    w.add_argument("--host", default="127.0.0.1")
    w.add_argument("--port", type=int, default=8000)
    w.set_defaults(func=cmd_web)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.func(args) or 0
    except ValueError as e:
        print(f"Kesalahan input: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
