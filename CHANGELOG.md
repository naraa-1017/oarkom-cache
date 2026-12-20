# CHANGELOG

## v1.2 - Revisi ukuran blok (mode `SA32`, dari peer review)
- Perubahan: ukuran blok 2-way LRU dari 16 B menjadi 32 B (4 set x 2 way, 8 line); hit time tetap 2 siklus.
- Hasil (seed 42): sequential 75,00% -> 87,50% HR (AMAT 14,50 -> 8,25); random 7,32% -> 7,71%;
  conflict 99,80% (tetap); strided 0,00% (tetap, delapan blok tetap bentrok pada satu set).
- Kesimpulan: blok lebih besar memperbaiki lokalitas spasial tetapi tidak menyelesaikan thrashing
  strided; masalah itu diselesaikan revisi XOR (v1.1).
- Dijalankan dengan `python main.py experiments` (tabel tambahan) atau `--design SA32`.

## v1.1 - Revisi pemetaan XOR (mode `XOR`)
- Alasan: pada workload strided, delapan blok (0, 8, ..., 56) memiliki tiga bit index rendah nol,
  sehingga semua masuk satu set 2-way dan terjadi thrashing (SA: 0,00% hit, 1.016 conflict miss).
- Perubahan: index = (b mod S) XOR ((b div S) mod S); tag tetap b div S; 8 set, 2 way, LRU tidak berubah.
- Biaya model: hit time 3 siklus (SA: 2); komparator dan metadata sama dengan SA.
- Hasil (seed 42): strided HR 0,00% -> 99,22%, AMAT 52,00 -> 3,39. Random -0,29 pp.
  Sequential dan conflict tidak berubah HR-nya (AMAT naik karena hit time lebih besar).
- Uji baru: T09 (XOR memecah konflik stride), T10 (tiga blok bentrok pada XOR set 0).

## v1.0 - Versi awal (mode `DM` dan `SA`)
- Cache direct-mapped (baseline) dan 2-way set-associative LRU (usulan awal).
- Memori utama abstrak f(A) = (37A + 11) mod 256 dengan verifikasi byte pada setiap akses.
- Klasifikasi miss (compulsory / conflict / capacity) memakai pembanding fully-associative LRU.
- Workload: sequential, random (seed 42), strided, conflict. Uji T01-T08, T11, T12.
- CLI, dashboard web lokal, ekspor CSV/JSON, run_tests.py.
