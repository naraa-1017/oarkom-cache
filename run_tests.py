"""
run_tests.py - 12 uji fungsional (T01-T12) termasuk kasus batas.

Jalankan:  python run_tests.py
Keluaran : test_results.json (selalu) dan testing_results.xlsx (jika openpyxl terpasang;
           jika tidak, testing_results.csv). Kode keluar 0 bila semua PASS, 1 bila ada FAIL.
H = hit, M = miss. 'evict' = (nomor akses 1-based, nomor blok yang diganti).
"""
import csv
import json
import sys

from cache_factory import build_cache

TESTS = [
    # id, desain, tujuan, alamat, pola harapan, eviksi harapan
    ("T01", "DM", "Cold miss", [0], "M", None),
    ("T02", "DM", "Alamat berulang", [0, 0], "MH", None),
    ("T03", "DM", "Spatial locality satu blok", [0, 4, 8], "MHH", None),
    ("T04", "DM", "Conflict direct-mapped", [0, 256, 0, 256], "MMMM", None),
    ("T05", "SA", "Dua way menampung dua blok", [0, 256, 0, 256], "MMHH", None),
    ("T06", "SA", "LRU menggeser blok paling lama", [0, 128, 0, 256, 128], "MMHMM", (4, 8)),
    ("T07", "DM", "Batas kapasitas 16 line", [16 * i for i in range(16)] + [0, 256, 0],
     "MMMMMMMMMMMMMMMMHMM", (18, 0)),
    ("T08", "SA", "Alamat maksimum 4095", [4095, 4095], "MH", None),
    ("T09", "XOR", "XOR memecah konflik stride", [(i % 8) * 128 for i in range(16)],
     "MMMMMMMMHHHHHHHH", None),
    ("T10", "XOR", "Tiga blok bentrok pada XOR set 0", [0, 144, 288, 0], "MMMM", (3, 0)),
    ("T11", "DM", "Validasi alamat batas (di atas maksimum)", [4096], "ValueError", None),
    ("T12", "DM", "Validasi alamat batas (negatif)", [-1], "ValueError", None),
]


def run_case(design, addrs):
    cache = build_cache(design)
    try:
        cache.run(addrs)
    except ValueError:
        return "ValueError", []
    ev = [(r.n, r.evicted_block) for r in cache.records if r.evicted_block is not None]
    return cache.pattern(), ev


def main():
    results = []
    print(f"{'ID':<5}{'Desain':<7}{'Tujuan':<42}{'Aktual':<22}Status")
    for tid, design, goal, addrs, expect, expect_ev in TESTS:
        actual, ev = run_case(design, addrs)
        ok = actual == expect
        if ok and expect_ev is not None:
            ok = expect_ev in ev
        note = actual if expect_ev is None else f"{actual}; eviksi blok {expect_ev[1]} di akses {expect_ev[0]}"
        results.append({"id": tid, "design": design, "goal": goal, "addresses": addrs,
                        "expected": expect + ("" if expect_ev is None else f"; eviksi blok {expect_ev[1]} di akses {expect_ev[0]}"),
                        "actual": note, "status": "PASS" if ok else "FAIL"})
        print(f"{tid:<5}{design:<7}{goal:<42}{actual:<22}{'PASS' if ok else 'FAIL'}")
    passed = sum(r["status"] == "PASS" for r in results)
    print(f"\nHasil: {passed}/{len(results)} skenario PASS")

    with open("test_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    cols = ["id", "design", "goal", "addresses", "expected", "actual", "status"]
    try:
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "testing"
        ws.append(cols)
        for r in results:
            ws.append([str(r[c]) if c == "addresses" else r[c] for c in cols])
        wb.save("testing_results.xlsx")
        print("Disimpan: test_results.json, testing_results.xlsx")
    except ImportError:
        with open("testing_results.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(cols)
            for r in results:
                w.writerow([r[c] for c in cols])
        print("Disimpan: test_results.json, testing_results.csv (pip install openpyxl untuk .xlsx)")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
