Urutan: unduh.sh, audit.py, c1.py (HMM dan buang episode), `c2b.py 2` dan `c2b.py 3` (luar sampel), c3.py (PELT, indeks, akhir sampel), c4.py (dua segmen).
Perlu paket pada ../kode/requirements.txt dan scipy. Setel OMP_NUM_THREADS=1. File mentah tidak dibagikan, hanya checksum. Data 2026 dipotong dari estimasi.

## Tambahan 25 Desember 2026
- c5.py menguji indeks kontinu. Hasilnya ada di hasil-indeks-kontinu.txt. Bobot sama bertahan, komponen utama gagal. Uji ini eksploratif.
- gmd.py dan raw.py memeriksa Global Macro Database versi 2026_09. File data tidak disertakan karena tidak boleh dibagikan ulang.
  Unduh sendiri dari globalmacrodata.com. SHA256 GMD_2026_09.csv: 3b11e6d1ef0e74961d97eaf414a54e190805246ad6ee7750ebc91d8bca627dbf
- Kutip Mueller, Xu, Lehbib, Chen (2025), NBER Working Paper 33714.

## Kunci indeks 1.0
- c6.py mengunci parameter dan menguji indeks dengan harga saham dan cadangan devisa. Uji itu gagal.
- c7.py menyerang pilihan indikator, tanda, dan standardisasi.
- data-inti-1991-2025.csv dan indeks-1.0.csv cukup untuk mengulang angka utama tanpa unduhan baru.
- arsip/ memuat file mentah 25 Desember 2026, termasuk data 2026. Jangan pakai data 2026 untuk memilih model. Periksa lisensi tiap seri sebelum menerbitkan ulang.
- Panduan lengkap ada di ../agen/MULAI-DI-SINI.md.
