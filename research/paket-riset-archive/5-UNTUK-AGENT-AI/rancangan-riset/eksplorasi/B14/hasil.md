# B14. Hasil waktu pemulihan indikator setelah shock

Dikerjakan pada 25 Desember 2026 oleh `@ds` mengikuti aturan terkunci pada `rencana.md` sebelum perhitungan dijalankan.
Berkas ini hanya melaporkan hasil pembangunan. Evaluasi audit terpisah (`audit.md`) dan pembaruan berkas status (`klaim.csv`, `riset-lanjutan.csv`, `temuan-audit.csv`) tidak disentuh pada sesi ini.

## 1. Jejak reproduksibilitas dan bukti eksekusi
- **Kunci `rencana.md` sebelum eksekusi:** `2026-12-25T16:59:57Z`, SHA-256 `e9acf6551d44bd41ed5230a6b01e11329005099fccfc8abbff7c22ddad7ce2c1`.
- **Skrip:** `hitung_b14.py` (SHA-256 `c79c6b5acb2442621f932db2b5aa7f4dc3cd0f1e3c0f26301b699bde2afdb6ab`, hanya pustaka standar Python 3.12).
- **Lingkungan eksekusi:** dua kali jalan terpisah di Google Colab CPU (`colab-cli`, skrip `run_on_colab.sh`):
  - Jalan 1: `20261225T170312Z`, `exit_code = 0`, `active_assignments_after = 0`.
  - Jalan 2: `20261225T170336Z`, `exit_code = 0`, `active_assignments_after = 0`.
- **Bukti identik 2x:** `pemulihan-b14.csv` (`150` baris data + `1` baris tajuk) dari Jalan 1 dan Jalan 2 memiliki SHA-256 identik `fc5c62e000a3dbdb2ef7a01019aca2edcee819f720e04b676a186f3144505acf`.
- **Checksums masukan:**
  - `data-inti-1991-2025.csv`: `ba4951c8e952935a43c5465bba1c493ce038089afd57fc8e4e3bdc68ea93270b`
  - `indeks-1.0.csv`: `16414119647d60f8dac296bbc06df3902053dc9f88b8d1908bc4eff4e968be53`
  - `parameter-indeks.json`: `aa563e1024598315f28619c69786825240a4b94968f1f0f0d5fce2915ec1ddf5`
- **Uji anti-bocor baseline:** lolos (mengubah nilai dari awal shock ke depan menjadi `9999999.0` tidak mengubah nilai baseline sedikit pun).
- **Pemeriksaan jumlah kuartal kolam plasebo (ditegaskan dengan `assert`):**
  - `literal` (`>= 1994Q1` di luar `EPS`): `N = 94`.
  - Pengurangan pra-shock `[t0-4, t0-1]`: `16` triwulan (`1996Q3-1997Q2`, `2007Q3-2008Q2`, `2012Q3-2013Q2`, `2019Q1-2019Q4`).
  - Pengurangan akhir sampel tanpa 6 triwulan lanjutan: `6` triwulan (`2024Q3-2025Q4`).
  - `bersih`: `N = 72`.
  - `ketat` (menyingkirkan baseline yang tumpang-tindih dengan `EPS`): `N = 56` (baseline 4Q), `N = 40` (baseline 8Q), `N = 28` (baseline 12Q).

## 2. Catatan metodologis wajib
- **Bukan hubungan sebab-akibat:** tabel ini hanya menggambarkan berapa triwulan yang tercatat sampai dua triwulan berturut-turut berada pada atau lebih baik dari rata-rata sebelumnya.
- **Label indeks:** `index` adalah indeks kondisi makro 1.0, bukan ukuran stres keuangan (`K06`, `A03`).
- **Jebakan level nilai tukar (`kurs` dan `reer`):** `kurs` dan `reer` adalah perubahan log triwulanan (`diff(1)`). Keduanya dapat berstatus `pulih` ketika laju pelemahan mereda, walaupun level rupiah tidak pernah kembali ke sebelum shock. Baris tambahan `kurs_kumulatif` (jumlah kumulatif `kurs` sejak `1991Q1`) disediakan untuk memperlihatkan perilaku proksi level tersebut.
- **Ketidaksebandingan antar kelompok transformasi:** durasi pemulihan tidak dapat dibandingkan lintas `diff(1)` (`kurs`, `reer`), `diff(4)` (`infl`, `pdb`, `kredit` yang membawa efek basis 4 triwulan), `level` (`bunga`), `kumulatif_diff1` (`kurs_kumulatif`), dan `gabungan` (`index`). Jangan memeringkat indikator berdasarkan kecepatan pulih lintas kelompok ini.
- **Plasebo bersifat murni deskriptif:** jendela pengamatan antar kuartal awal saling tumpang-tindih, sehingga `N = 40` jauh lebih sedikit daripada `40` kasus yang saling bebas. Tidak ada nilai-p maupun klaim signifikansi statistik di dokumen ini.
- **Arah yang belum terkunci:** `kredit` diperdebatkan (`K07`, `A04`) dan `reer` tidak memiliki tanda terkunci pada parameter indeks 1.0, sehingga kedua arah disajikan berdampingan.

## 3. Tabel pemulihan 1997Q3 (seluruh baseline 4Q, 8Q, 12Q)

Format durasi: `awal / memburuk` dalam triwulan. Nilai bertanda `>=` menandakan episode masih `tersensor` pada `2025Q4` dengan durasi minimum tersebut.

| Seri (arah) | Kelompok | Baseline | Nilai base | Status | Mulai buruk | Pulih | Durasi (awal/buruk) | Lewat shock berikut | Rapuh | Putusan 8Q (K/B/L -> Akhir) | Catatan |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `infl` (naik) | `diff(4)` | 4Q | 5.522336 | pulih | 1997Q3 | 1999Q4 | 9 / 9 | tidak | tidak | - | efek basis 4Q |
| `infl` (naik) | `diff(4)` | 8Q | 7.147893 | pulih | 1997Q4 | 1999Q3 | 8 / 7 | tidak | tidak | tidak_biasa / biasa / biasa -> **belum_dapat_diputuskan** | efek basis 4Q |
| `infl` (naik) | `diff(4)` | 12Q | 7.803372 | pulih | 1997Q4 | 1999Q3 | 8 / 7 | tidak | tidak | - | efek basis 4Q |
| `pdb` (turun) | `diff(4)` | 4Q | 7.802149 | tersensor | 1997Q3 | - | >=114 / >=114 | ya | tidak | - | efek basis 4Q |
| `pdb` (turun) | `diff(4)` | 8Q | 7.612621 | tersensor | 1997Q3 | - | >=114 / >=114 | ya | tidak | tidak_biasa / tidak_biasa / belum_dapat_diputuskan -> **belum_dapat_diputuskan** | efek basis 4Q |
| `pdb` (turun) | `diff(4)` | 12Q | 7.265030 | tersensor | 1997Q3 | - | >=114 / >=114 | ya | tidak | - | efek basis 4Q |
| `kurs` (naik) | `diff(1)` | 4Q | 1.012409 | pulih | 1997Q3 | 1999Q2 | 7 / 7 | tidak | tidak | - | jebakan perubahan triwulanan vs level |
| `kurs` (naik) | `diff(1)` | 8Q | 1.061343 | pulih | 1997Q3 | 1999Q2 | 7 / 7 | tidak | tidak | biasa / biasa / biasa -> **biasa** | jebakan perubahan triwulanan vs level |
| `kurs` (naik) | `diff(1)` | 12Q | 0.961815 | pulih | 1997Q3 | 1999Q2 | 7 / 7 | tidak | tidak | - | jebakan perubahan triwulanan vs level |
| `kurs_kumulatif` (naik) | `kumulatif_diff1` | 4Q | 23.559053 | tersensor | 1997Q3 | - | >=114 / >=114 | ya | tidak | - | BARIS TAMBAHAN proksi level |
| `kurs_kumulatif` (naik) | `kumulatif_diff1` | 8Q | 21.858882 | tersensor | 1997Q3 | - | >=114 / >=114 | ya | tidak | belum_dapat_diputuskan / belum_dapat_diputuskan / belum_dapat_diputuskan -> **belum_dapat_diputuskan** | BARIS TAMBAHAN proksi level |
| `kurs_kumulatif` (naik) | `kumulatif_diff1` | 12Q | 19.911760 | tersensor | 1997Q3 | - | >=114 / >=114 | ya | tidak | - | BARIS TAMBAHAN proksi level |
| `reer` (turun) | `diff(1)` | 4Q | 1.265172 | pulih | 1997Q3 | 1998Q2 | 3 / 3 | tidak | tidak | - | jebakan perubahan triwulanan; rentang tepat 4Q |
| `reer` (turun) | `diff(1)` | 8Q | 1.881794 | pulih | 1997Q3 | 1999Q2 | 7 / 7 | tidak | tidak | biasa / biasa / biasa -> **biasa** | jebakan perubahan triwulanan; rentang tepat 4Q |
| `reer` (turun) | `diff(1)` | 12Q | 0.691448 | pulih | 1997Q3 | 1998Q2 | 3 / 3 | tidak | tidak | - | jebakan perubahan triwulanan; rentang tepat 4Q |
| `reer` (naik) | `diff(1)` | 4Q | 1.265172 | pulih | 1998Q2 | 1999Q4 | 9 / 6 | tidak | tidak | - | jebakan perubahan triwulanan |
| `reer` (naik) | `diff(1)` | 8Q | 1.881794 | pulih | 1998Q2 | 1999Q4 | 9 / 6 | tidak | tidak | biasa / biasa / tidak_biasa -> **belum_dapat_diputuskan** | jebakan perubahan triwulanan |
| `reer` (naik) | `diff(1)` | 12Q | 0.691448 | pulih | 1998Q2 | 2000Q2 | 11 / 8 | tidak | tidak | - | jebakan perubahan triwulanan |
| `kredit` (turun) | `diff(4)` | 4Q | 18.240814 | pulih | 1998Q3 | 2008Q2 | 43 / 39 | tidak | **ya** (selisih_durasi>4) | - | tanda terkunci (diperdebatkan K07/A04) |
| `kredit` (turun) | `diff(4)` | 8Q | 15.830218 | pulih | 1998Q3 | 2004Q4 | 29 / 25 | tidak | **ya** (selisih_durasi>4) | tidak_biasa / tidak_biasa / belum_dapat_diputuskan -> **belum_dapat_diputuskan** | tanda terkunci (diperdebatkan K07/A04) |
| `kredit` (turun) | `diff(4)` | 12Q | 14.422605 | pulih | 1998Q3 | 2004Q2 | 27 / 23 | tidak | **ya** (selisih_durasi>4) | - | tanda terkunci (diperdebatkan K07/A04) |
| `kredit` (naik) | `diff(4)` | 4Q | 18.240814 | pulih | 1997Q3 | 1998Q3 | 4 / 4 | tidak | tidak | - | sensitivitas (diperdebatkan K07/A04) |
| `kredit` (naik) | `diff(4)` | 8Q | 15.830218 | pulih | 1997Q3 | 1998Q3 | 4 / 4 | tidak | tidak | belum_dapat_diputuskan / belum_dapat_diputuskan / belum_dapat_diputuskan -> **belum_dapat_diputuskan** | sensitivitas (diperdebatkan K07/A04) |
| `kredit` (naik) | `diff(4)` | 12Q | 14.422605 | pulih | 1997Q3 | 1998Q3 | 4 / 4 | tidak | tidak | - | sensitivitas (diperdebatkan K07/A04) |
| `bunga` (naik) | `level` | 4Q | 12.391667 | pulih | 1997Q3 | 2000Q1 | 10 / 10 | tidak | tidak | - | tingkat persen |
| `bunga` (naik) | `level` | 8Q | 13.218334 | pulih | 1997Q3 | 1999Q4 | 9 / 9 | tidak | tidak | biasa / biasa / biasa -> **biasa** | tingkat persen |
| `bunga` (naik) | `level` | 12Q | 13.100556 | pulih | 1997Q3 | 1999Q4 | 9 / 9 | tidak | tidak | - | tingkat persen |
| `index` (naik) | `gabungan` | 4Q | -0.309825 | pulih | 1997Q3 | 2004Q4 | 29 / 29 | tidak | tidak | - | indeks kondisi makro 1.0 |
| `index` (naik) | `gabungan` | 8Q | -0.215950 | pulih | 1997Q3 | 2004Q4 | 29 / 29 | tidak | tidak | tidak_biasa / tidak_biasa / biasa -> **belum_dapat_diputuskan** | indeks kondisi makro 1.0 |
| `index` (naik) | `gabungan` | 12Q | -0.172367 | pulih | 1997Q3 | 2004Q3 | 28 / 28 | tidak | tidak | - | indeks kondisi makro 1.0 |

*Catatan batas `reer` (turun) pada 1997Q3:* durasi 4Q/8Q/12Q adalah `3 / 7 / 3`, sehingga selisih maksimum-minimum tepat `4` triwulan. Menurut aturan terkunci (`> 4`), baris ini tidak ditandai rapuh.

## 4. Tabel pemulihan 2020Q1 (seluruh baseline 4Q, 8Q, 12Q)

Tidak ada shock terdaftar berikutnya sebelum `2025Q4`, sehingga `lewat_shock_berikutnya` bernilai `tidak_berlaku` untuk seluruh baris `2020Q1`.

| Seri (arah) | Kelompok | Baseline | Nilai base | Status | Mulai buruk | Pulih | Durasi (awal/buruk) | Rapuh | Putusan 8Q (K/B/L -> Akhir) | Catatan |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `infl` (naik) | `diff(4)` | 4Q | 2.984248 | tidak_memburuk | - | - | - | tidak | - | efek basis 4Q |
| `infl` (naik) | `diff(4)` | 8Q | 3.066451 | tidak_memburuk | - | - | - | tidak | biasa / biasa / biasa -> **biasa** | efek basis 4Q |
| `infl` (naik) | `diff(4)` | 12Q | 3.290685 | tidak_memburuk | - | - | - | tidak | - | efek basis 4Q |
| `pdb` (turun) | `diff(4)` | 4Q | 5.023359 | pulih | 2020Q1 | 2022Q3 | 10 / 10 | tidak | - | efek basis 4Q |
| `pdb` (turun) | `diff(4)` | 8Q | 5.098377 | pulih | 2020Q1 | 2022Q3 | 10 / 10 | tidak | biasa / biasa / belum_dapat_diputuskan -> **belum_dapat_diputuskan** | efek basis 4Q |
| `pdb` (turun) | `diff(4)` | 12Q | 5.088813 | pulih | 2020Q1 | 2022Q3 | 10 / 10 | tidak | - | efek basis 4Q |
| `kurs` (naik) | `diff(1)` | 4Q | -1.251257 | pulih | 2020Q1 | 2020Q3 | 2 / 2 | tidak | - | jebakan perubahan triwulanan vs level |
| `kurs` (naik) | `diff(1)` | 8Q | 0.480693 | pulih | 2020Q1 | 2020Q3 | 2 / 2 | tidak | biasa / biasa / biasa -> **biasa** | jebakan perubahan triwulanan vs level |
| `kurs` (naik) | `diff(1)` | 12Q | 0.499427 | pulih | 2020Q1 | 2020Q3 | 2 / 2 | tidak | - | jebakan perubahan triwulanan vs level |
| `kurs_kumulatif` (naik) | `kumulatif_diff1` | 4Q | 202.235690 | tersensor | 2020Q1 | - | >=24 / >=24 | tidak | - | BARIS TAMBAHAN proksi level |
| `kurs_kumulatif` (naik) | `kumulatif_diff1` | 8Q | 202.497466 | tersensor | 2020Q1 | - | >=24 / >=24 | tidak | belum_dapat_diputuskan / belum_dapat_diputuskan / belum_dapat_diputuskan -> **belum_dapat_diputuskan** | BARIS TAMBAHAN proksi level |
| `kurs_kumulatif` (naik) | `kumulatif_diff1` | 12Q | 200.547769 | tersensor | 2020Q1 | - | >=24 / >=24 | tidak | - | BARIS TAMBAHAN proksi level |
| `reer` (turun) | `diff(1)` | 4Q | 1.517979 | tersensor | 2020Q1 | - | >=24 / >=24 | **ya** (beda_status) | - | jebakan perubahan triwulanan |
| `reer` (turun) | `diff(1)` | 8Q | 0.228403 | pulih | 2020Q1 | 2021Q3 | 6 / 6 | **ya** (beda_status) | biasa / biasa / biasa -> **biasa** | jebakan perubahan triwulanan |
| `reer` (turun) | `diff(1)` | 12Q | -0.138550 | pulih | 2020Q1 | 2020Q4 | 3 / 3 | **ya** (beda_status) | - | jebakan perubahan triwulanan |
| `reer` (naik) | `diff(1)` | 4Q | 1.517979 | tidak_memburuk | - | - | - | **ya** (beda_status) | - | jebakan perubahan triwulanan |
| `reer` (naik) | `diff(1)` | 8Q | 0.228403 | tidak_memburuk | - | - | - | **ya** (beda_status) | biasa / biasa / biasa -> **biasa** | jebakan perubahan triwulanan |
| `reer` (naik) | `diff(1)` | 12Q | -0.138550 | pulih | 2020Q4 | 2022Q4 | 11 / 8 | **ya** (beda_status) | - | jebakan perubahan triwulanan |
| `kredit` (turun) | `diff(4)` | 4Q | 5.212400 | pulih | 2020Q2 | 2024Q1 | 16 / 15 | **ya** (beda_status) | - | tanda terkunci (diperdebatkan K07/A04) |
| `kredit` (turun) | `diff(4)` | 8Q | 8.749909 | tersensor | 2020Q1 | - | >=24 / >=24 | **ya** (beda_status) | tidak_biasa / tidak_biasa / belum_dapat_diputuskan -> **belum_dapat_diputuskan** | tanda terkunci (diperdebatkan K07/A04) |
| `kredit` (turun) | `diff(4)` | 12Q | 7.210820 | tersensor | 2020Q2 | - | >=24 / >=23 | **ya** (beda_status) | - | tanda terkunci (diperdebatkan K07/A04) |
| `kredit` (naik) | `diff(4)` | 4Q | 5.212400 | pulih | 2020Q1 | 2020Q2 | 1 / 1 | **ya** (beda_status) | - | sensitivitas (diperdebatkan K07/A04) |
| `kredit` (naik) | `diff(4)` | 8Q | 8.749909 | tidak_memburuk | - | - | - | **ya** (beda_status) | biasa / biasa / biasa -> **biasa** | sensitivitas (diperdebatkan K07/A04) |
| `kredit` (naik) | `diff(4)` | 12Q | 7.210820 | pulih | 2020Q1 | 2020Q2 | 1 / 1 | **ya** (beda_status) | - | sensitivitas (diperdebatkan K07/A04) |
| `bunga` (naik) | `level` | 4Q | 5.625000 | tidak_memburuk | - | - | - | tidak | - | tingkat persen |
| `bunga` (naik) | `level` | 8Q | 5.364583 | tidak_memburuk | - | - | - | tidak | biasa / biasa / biasa -> **biasa** | tingkat persen |
| `bunga` (naik) | `level` | 12Q | 5.097222 | tidak_memburuk | - | - | - | tidak | - | tingkat persen |
| `index` (naik) | `gabungan` | 4Q | -0.290700 | pulih | 2020Q1 | 2024Q3 | 18 / 18 | **ya** (beda_status) | - | indeks kondisi makro 1.0 |
| `index` (naik) | `gabungan` | 8Q | -0.300525 | tersensor | 2020Q1 | - | >=24 / >=24 | **ya** (beda_status) | tidak_biasa / tidak_biasa / belum_dapat_diputuskan -> **belum_dapat_diputuskan** | indeks kondisi makro 1.0 |
| `index` (naik) | `gabungan` | 12Q | -0.283967 | pulih | 2020Q1 | 2024Q3 | 18 / 18 | **ya** (beda_status) | - | indeks kondisi makro 1.0 |

## 5. Shock 2008Q3, 2013Q3, dan 2026 (rincian penuh pada `pemulihan-b14.csv`)
- **2008Q3** (riset lanjutan, baseline 8Q): seluruh 10 seri-arah `pulih`. Baris rapuh: `bunga` (naik) karena beda status (`pulih` 3Q pada 4Q, `pulih` 2Q pada 8Q, `tidak_memburuk` pada 12Q). Tidak ada pemulihan yang melewati `2013Q3`. Putusan keseluruhan 8Q: `biasa` pada `infl`, `kurs`, `reer` (turun dan naik), `bunga`, dan `index`; `belum_dapat_diputuskan` pada `pdb`, `kurs_kumulatif`, `kredit` (turun), dan `kredit` (naik).
- **2013Q3** (riset lanjutan, baseline 8Q): `pdb` (`>=50Q`), `kurs_kumulatif` (`>=50Q`), `kredit` turun (`>=50Q`), dan `index` (`>=50Q`) berstatus `tersensor` dan melewati `2020Q1`. `kredit` (naik) `tidak_memburuk` pada ketiga baseline. Baris rapuh: `kurs` (naik) karena selisih durasi `> 4` (`2Q` pada 4Q/8Q lawan `9Q` pada 12Q). Satu-satunya putusan `tidak_biasa` yang disepakati ketiga kolam pada seluruh tabel adalah `index` (naik) `2013Q3` (`>=50Q` melampaui p90 `23 / 7 / 30`).
- **2026:** seluruh `30` baris dilaporkan sebagai `tidak_dapat_dihitung` karena data inti berhenti di `2025Q4` dan arsip 2026 tetap tertutup.

## 6. Acuan plasebo deskriptif (baseline 8Q, durasi dari awal shock)

Nilai kuantil adalah Kaplan-Meier waktu-diskrit (satuan: triwulan). `Tak-bersyarat` menempatkan `tidak_memburuk` di `k = 0` (di bawah 1 triwulan). `Bersyarat` hanya menghitung kuartal awal yang memburuk. Diingatkan kembali: jendela saling tumpang-tindih, sehingga ini murni deskriptif tanpa nilai-p atau uji signifikansi.

| Seri (arah) | Kelompok | Ketat (N=40): prop memburuk | Ketat p50/p90 tak-bersyarat | Ketat p50/p90 bersyarat | Bersih (N=72) p50/p90 tak-bersyarat | Literal (N=94) p50/p90 tak-bersyarat |
| --- | --- | --- | --- | --- | --- | --- |
| `infl` (naik) | `diff(4)` | 0.5000 (20/40) | tidak_memburuk / 7 | 5 / 8 | tidak_memburuk / 8 | 1 / 10 |
| `pdb` (turun) | `diff(4)` | 0.7000 (28/40) | 2 / 15 | 3 / 16 | tidak_memburuk / 15 | 2 / tersensor |
| `kurs` (naik) | `diff(1)` | 0.8250 (33/40) | 4 / 14 | 5 / 16 | 4 / 23 | 5 / 21 |
| `kurs_kumulatif` (naik) | `kumulatif_diff1` | 0.6750 (27/40) | 27 / tersensor | tersensor / tersensor | tersensor / tersensor | tersensor / tersensor |
| `reer` (turun) | `diff(1)` | 0.8500 (34/40) | 4 / 11 | 5 / 12 | 6 / 20 | 6 / 20 |
| `reer` (naik) | `diff(1)` | 0.7500 (30/40) | 5 / 9 | 6 / 9 | 3 / 9 | 3 / 8 |
| `kredit` (turun) | `diff(4)` | 0.4500 (18/40) | tidak_memburuk / 10 | 6 / tersensor | tidak_memburuk / 8 | tidak_memburuk / tersensor |
| `kredit` (naik) | `diff(4)` | 0.9000 (36/40) | 10 / tersensor | 11 / tersensor | 13 / tersensor | 11 / tersensor |
| `bunga` (naik) | `level` | 0.6750 (27/40) | 4 / 32 | 9 / 33 | 2 / 32 | 2 / 17 |
| `index` (naik) | `gabungan` | 0.6500 (26/40) | 2 / 23 | 5 / 25 | tidak_memburuk / 7 | 1 / 30 |

## 7. Ringkasan pola rapuh, tersensor, tidak memburuk, lewat shock berikutnya, dan putusan plasebo
- **Rapuh antar baseline (`8` dari `40` kombinasi shock x seri-arah yang dihitung):**
  - `1997Q3`: `kredit` turun (`43 / 29 / 27`, selisih durasi `> 4`).
  - `2008Q3`: `bunga` naik (beda status: pulih 4Q/8Q, tidak memburuk 12Q).
  - `2013Q3`: `kurs` naik (`2 / 2 / 9`, selisih durasi `> 4`).
  - `2020Q1`: `reer` turun (beda status), `reer` naik (beda status), `kredit` turun (beda status), `kredit` naik (beda status), `index` naik (beda status).
- **Tersensor pada `2025Q4` (minimal di satu baseline):**
  - `1997Q3`: `pdb` turun (`>=114Q` di 4Q/8Q/12Q), `kurs_kumulatif` naik (`>=114Q` di 4Q/8Q/12Q).
  - `2013Q3`: `pdb` turun (`>=50Q` di 4Q/8Q/12Q), `kurs_kumulatif` naik (`>=50Q` di 4Q/8Q/12Q), `kredit` turun (`>=50Q` di 4Q/8Q/12Q), `index` naik (`>=50Q` di 4Q/8Q/12Q).
  - `2020Q1`: `kurs_kumulatif` naik (`>=24Q` di 4Q/8Q/12Q), `reer` turun (`>=24Q` di 4Q saja), `kredit` turun (`>=24Q` di 8Q dan 12Q), `index` naik (`>=24Q` di 8Q saja).
- **Tidak memburuk (minimal di satu baseline):**
  - `2008Q3`: `bunga` naik (12Q saja).
  - `2013Q3`: `kredit` naik (4Q/8Q/12Q).
  - `2020Q1`: `infl` naik (4Q/8Q/12Q), `reer` naik (4Q/8Q), `kredit` naik (8Q saja), `bunga` naik (4Q/8Q/12Q).
- **Melewati awal shock terdaftar berikutnya:** seluruh baris `pulih` selesai sebelum shock berikutnya; hanya baris `tersensor` pada `1997Q3` (`pdb`, `kurs_kumulatif`) dan `2013Q3` (`pdb`, `kurs_kumulatif`, `kredit` turun, `index`) yang melampaui awal shock berikutnya.
- **Tampak seperti kuartal biasa (`biasa` di ketiga kolam pada baseline 8Q):**
  - `1997Q3`: `kurs` naik (`diff(1)`, jebakan level), `reer` turun (`diff(1)`, jebakan level), `bunga` naik (`level`).
  - `2008Q3`: `infl`, `kurs`, `reer` turun, `reer` naik, `bunga`, `index`.
  - `2013Q3`: `kurs` (rapuh antar baseline), `reer` turun, `reer` naik, `kredit` naik (`tidak_memburuk`), `bunga`.
  - `2020Q1`: `infl` (`tidak_memburuk`), `kurs` (`diff(1)`, jebakan level), `reer` turun (rapuh), `reer` naik (rapuh), `kredit` naik (rapuh, `tidak_memburuk` di 8Q), `bunga` (`tidak_memburuk`).
- **Tampak tidak biasa di ketiga kolam (`tidak_biasa` keseluruhan):** hanya `2013Q3` `index` naik (`>=50Q` lawan p90 `23 / 7 / 30`).
- **Belum dapat diputuskan (`belum_dapat_diputuskan` keseluruhan karena beda kolam atau p90/durasi tersensor):**
  - `1997Q3`: `infl`, `pdb`, `kurs_kumulatif`, `reer` naik, `kredit` turun, `kredit` naik, `index`.
  - `2008Q3`: `pdb`, `kurs_kumulatif`, `kredit` turun, `kredit` naik.
  - `2013Q3`: `infl`, `pdb`, `kurs_kumulatif`, `kredit` turun.
  - `2020Q1`: `pdb`, `kurs_kumulatif`, `kredit` turun, `index`.

## 8. Hal yang gagal, berubah, atau tidak diperiksa
- **Perubahan aturan setelah `rencana.md` terkunci:** tidak ada.
- **Yang sengaja tidak disentuh:** `audit.md`, `klaim.csv`, `riset-lanjutan.csv`, `temuan-audit.csv`, `kunci.json`, arsip `2026`, serta `B05` dan `B07`.
- **Perhatian untuk tahap audit dan penulisan skripsi:** hasil `pdb`, `kurs_kumulatif`, `kredit`, dan `index` pada `1997Q3`, `2013Q3`, dan `2020Q1` sangat sensitif terhadap pilihan kolam plasebo dan jendela baseline. Tanda `kredit` (`K07`, `A04`) membalik status dari tersensor/`tidak_biasa` (pada kolam ketat/bersih) menjadi cepat pulih atau tidak memburuk. Klaim pemulihan `kurs` dan `reer` tidak boleh ditafsirkan sebagai kembalinya level nilai tukar rupiah.
