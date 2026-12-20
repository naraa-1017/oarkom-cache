# Simulator Cache - Project Akhir Organisasi dan Arsitektur Komputer

Simulator Python (hanya pustaka standar; matplotlib dan openpyxl opsional) yang membandingkan
tiga organisasi cache pada empat pola akses memori:

| Mode | Organisasi | Hit time (model) |
|---|---|---|
| `DM` | Direct-mapped (baseline), 16 line | 1 siklus |
| `SA` | 2-way set-associative, LRU, 8 set (usulan awal) | 2 siklus |
| `XOR` | 2-way LRU dengan index `(b mod S) XOR ((b div S) mod S)` (revisi) | 3 siklus |

Desain tambahan `SA32` (2-way LRU, blok 32 B) adalah revisi ukuran blok; hasilnya tampil sebagai
tabel terpisah dan tidak mengubah tabel utama.

Parameter baku: kapasitas 256 B, blok 16 B, alamat 12 bit, miss penalty 50 siklus, 1.024 akses
per workload, seed 42, cache kosong di awal. Memori utama abstrak: `f(A) = (37*A + 11) mod 256`;
simulator memeriksa byte yang dibaca pada **setiap** akses.

## Struktur berkas
```
cache_common.py            konfigurasi, decoder alamat, memori abstrak, klasifikasi miss
cache_direct_mapped.py     cache direct-mapped
cache_set_associative.py   cache set-associative LRU (mode SA dan XOR)
cache_factory.py           pembuat cache dari nama desain
workload.py                sequential, random, strided, conflict
metrics.py                 HR, MR, AMAT, estimasi biaya relatif
visualization.py           grafik (matplotlib)
main.py                    CLI: run | sequence | experiments
run_tests.py               12 uji fungsional T01-T12
CHANGELOG.md               riwayat versi (SA -> XOR -> blok 32 B)
results/                   keluaran eksperimen (CSV, JSON, PNG)
```

## Menjalankan (PowerShell, CMD, atau terminal VS Code)
Buka folder proyek, lalu di terminal (di VS Code: menu **Terminal > New Terminal**):

```powershell
python --version                       # Python 3.9 atau lebih baru
pip install matplotlib openpyxl        # opsional: grafik dan testing_results.xlsx
python run_tests.py                    # 12 skenario, harus 12/12 PASS
python main.py experiments             # tabel laporan + results/*.csv, *.json, *.png
```
Jika `python` tidak dikenali, gunakan `py` (contoh: `py main.py experiments`).

Perintah lain:
```powershell
python main.py run --design XOR --workload strided --n 1024 --show 16 --csv results\trace_xor_strided.csv
python main.py run --design DM --workload random --seed 7
python main.py run --design SA32 --workload sequential              # revisi blok 32 B
python main.py sequence --design SA 0 128 0 256 128                 # pola H/M kustom (T06)
python main.py sequence --design DM 4096                            # contoh ValueError
```
Pilihan: `--design DM|SA|XOR|SA32`, `--workload sequential|random|strided|conflict`, `--n`, `--seed`,
`--stride`, `--count` (jumlah blok strided), `--capacity`, `--block`, `--addr-bits`, `--show`, `--csv`.

## Berkas keluaran
| Berkas | Dibuat oleh | Isi |
|---|---|---|
| `test_results.json`, `testing_results.xlsx` | `run_tests.py` | hasil 12 skenario (xlsx perlu openpyxl; tanpa itu dibuat `.csv`) |
| `results/experiment_results.csv`, `.json` | `main.py experiments` | 12 baris: 4 workload x 3 desain |
| `results/experiment_block32.csv` | `main.py experiments` | revisi blok 16 B -> 32 B |
| `results/fig_hit_rate_amat.png`, `fig_miss_breakdown.png` | `main.py experiments` | grafik (perlu matplotlib) |
| berkas `--csv` | `main.py run` | jejak penuh tiap akses |

## Keluaran yang diharapkan (seed 42)
`python main.py experiments` menghasilkan, antara lain: Strided DM/SA 0,00% HR, XOR 99,22% HR
(AMAT 3,39); Conflict DM 0,00%, SA/XOR 99,80%; Sequential 75,00% untuk ketiganya;
Random 6,64% / 7,32% / 7,03%. Hasil deterministik: dijalankan ulang akan identik.

## Batas model
Satu tingkat cache, baca satu byte, tanpa write policy, prefetch, pipeline, coherence, atau waktu
fisik. Hit time dan miss penalty adalah **asumsi model**, bukan pengukuran. Metadata dan komparator
adalah estimasi minimal, bukan hasil sintesis. Workload sintetis; random memakai satu seed.

## Versi dan Git
```powershell
git init
git add .
git commit -m "versi awal: simulator DM/SA/XOR, 12 tes, eksperimen"
```
Commit setiap perubahan dengan pesan yang jujur; riwayat perubahan model ada di `CHANGELOG.md`.

## Penggunaan AI generatif
AI generatif membantu menyusun kode, skenario uji, dan dokumentasi. Seluruh kode dijalankan,
hasil mentah tersedia (CSV/JSON), dan anggota kelompok wajib membaca serta memverifikasi sebelum
mengumpulkan. Kode ditulis khusus untuk proyek ini; Python dan Matplotlib mengikuti lisensi masing-masing.
