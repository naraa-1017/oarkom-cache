# Changelog

Catatan perubahan simulator cache, dari yang paling lama ke yang terbaru.

## v1.0 - Versi awal
- Membuat cache direct-mapped (DM) dan 2-way LRU (SA).
- Menambah 4 pola akses: sequential, random, strided, conflict.
- Menambah tes T01-T08 serta T11 dan T12 untuk validasi alamat.
- Hasil eksperimen disimpan ke CSV dan JSON.

## v1.1 - Pemetaan XOR
- Pada pola strided, SA tidak pernah hit (0%) karena delapan blok masuk ke satu set yang sama.
- Index diubah menjadi (b mod S) XOR ((b div S) mod S) dan hasilnya disebut mode XOR.
- Hit rate strided naik dari 0% menjadi 99,22%.
- Menambah tes T09 dan T10.

## v1.2 - Ukuran blok 32 byte
- Mencoba ukuran blok 2-way LRU 32 byte (mode SA32).
- Sequential naik dari 75% menjadi 87,5%, strided tetap 0%.
- Hasilnya ada di tabel tambahan pada `python main.py experiments`.
