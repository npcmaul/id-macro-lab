# B07. Ketahanan kesimpulan studi kasus terhadap tiga ukuran suku bunga

Tanggal: 26 Desember 2026.
Status dokumen: hasil pembangun (`@ds`), belum diaudit oleh sesi atau model terpisah (`audit.md` belum dibuat).
Rencana terkunci sebelum komputasi B07: `rencana.md` (waktu kunci UTC `2026-12-25T22:56:37Z`, SHA-256 `d258cdb979a28d5fee1cb24775de9d645bd9a6ef707b10b57d22bdd6a90c8c11`).

## Pengungkapan terbuka: bukan uji buta
Hasil `../../kode-inti/c7.py` dan `../../kode-inti/hasil-serangan-indeks.txt` (serta temuan `A05`) **sudah diketahui sebelum rencana ditulis**:
- `selisih` (`bunga` dikurangi rata-rata bergulir `20` triwulan, minimal `8` observasi): Spearman `0,76` (penuh), `0,70` (tanpa `1997-1999`), `0,75` (`2003+`), dan `9` dari `10` puncak sejak `2003Q1` sama dengan `tingkat`.
- `riil` (`bunga` dikurangi `infl`): Spearman `0,84` (penuh), `0,80` (tanpa `1997-1999`), `0,72` (`2003+`), dan `6` dari `10` puncak sejak `2003Q1` sama dengan `tingkat`.
- Rata-rata `5` tahun indeks versi `tingkat` sudah tercetak di `hasil-serangan-indeks.txt`.

Oleh karena itu, **B07 bukan uji buta**.
Skrip B07 mereproduksi seluruh angka acuan `c7.py` tersebut secara tepat dan mengunci `K1-K6`, uji samping pembakuan, serta aturan putusan sebelum menghitung waktu pulih dan perbandingan studi kasus.

## Putusan utama
**Putusan: `berubah`.**

Dari enam kesimpulan di dalam aturan putusan (`K2`, `K3a`, `K3b`, `K4`, `K5`, `K6`), **empat kesimpulan sama** pada ketiga ukuran suku bunga (`K2`, `K3a`, `K3b`, `K4`), sedangkan **dua kesimpulan berubah** (`K5` dan `K6`):
- **`K5` (apakah `2020Q1` belum pulih sampai `2025Q4` pada baseline `8` triwulan):** `ya` pada `tingkat` (`>=24`) dan `selisih` (`>=24`), tetapi **`tidak` pada `riil` (`9` triwulan, pulih `2022Q2`)**.
- **`K6` (apakah `1997Q3` pasti lebih lama daripada `2020Q1` pada ketiga baseline `4/8/12` triwulan):** `belum_dapat_diputuskan` pada `tingkat`, `tidak` pada `selisih` (baseline `8` dan `12` triwulan: `22` lawan `>=24`), dan `ya` pada `riil` (`27/27/27` lawan `9/9/9`).

Sesuai kriteria berhenti B07 pada `riset-lanjutan.csv`, aturan putusan tidak dilonggarkan setelah hasil terlihat: **ketiga versi suku bunga wajib dilaporkan berdampingan** untuk studi kasus skripsi.
Indeks `1.0` tetap tidak diubah dan tetap merupakan ukuran **kondisi makro**, bukan ukuran stres keuangan.

## 1. Reproduksi `indeks-1.0.csv` dan hasil `K1-K6` (aturan B dan D)
Data hanya berasal dari `../../kode-inti/data-inti-1991-2025.csv` (`1991Q1-2025Q4`, `N = 140`; arsip dan data `2026` tidak dibuka).
Versi `tingkat` (dibakukan ulang dengan `ddof=0`) cocok dengan `../../kode-inti/indeks-1.0.csv` dengan selisih absolut maksimum **`0,000050`** (sebatas pembulatan `4` desimal), serta memberi nilai `K1-K6`, lama pulih (`29/29/28` dan `18/>=24/18`), dan daftar `10` puncak `2003Q1+` yang identik persis.

### Tabel `K1-K6` pada tiga ukuran suku bunga utama (`skala_sendiri`, sesuai `c7.py`)
| ID | Kesimpulan yang diuji | `tingkat` (`N=140`) | `selisih` (`N=133`) | `riil` (`N=140`) | Sama di 3 versi? |
|---|---|---|---|---|---|
| `K1` | Nilai puncak `1997-99` > `2020-21` (**hampir pasti**, per `A25`) | `ya` (`3,9044` vs `0,3319`) | `ya` (`3,9154` vs `0,4517`) | `ya` (`3,1359` vs `0,4319`) | Tidak masuk putusan (hampir pasti) |
| `K2` | Rerata jendela `1997-99` > `2020-21` | `ya` (`1,8731` vs `-0,0727`) | `ya` (`1,7458` vs `0,0600`) | `ya` (`1,4963` vs `0,0301`) | **Sama** (`ya`) |
| `K3a` | Triwulan puncak `1997-99` adalah `1998Q3` | `ya` | `ya` | `ya` | **Sama** (`ya`) |
| `K3b` | Triwulan puncak `2020-21` adalah `2020Q2` | `ya` | `ya` | `ya` | **Sama** (`ya`) |
| `K4` | Pulih `1997Q3` (baseline `8`q) > `12` triwulan | `ya` (`29`) | `ya` (`22`) | `ya` (`27`) | **Sama** (`ya`) |
| `K5` | `2020Q1` (baseline `8`q) belum pulih sampai `2025Q4` | `ya` (`>=24`) | `ya` (`>=24`) | `tidak` (`9`) | **Berubah** |
| `K6` | `1997Q3` lebih lama dari `2020Q1` pada `4/8/12`q | `belum_dapat_diputuskan` (`ya, bdp, ya`) | `tidak` (`bdp, tidak, tidak`) | `ya` (`ya, ya, ya`) | **Berubah** |

### Tabel studi kasus dan lama pulih (`4 / 8 / 12` triwulan, aturan B14)
| Versi | `N` (rentang) | Jendela | Puncak | Nilai puncak | Rerata jendela | Baseline `4/8/12`q | Pulih `4/8/12`q | `tr` (`8`q) | Rapuh? |
|---|---:|---|---|---:|---:|---|---|---|---|
| `tingkat` | 140 (`1991Q1-2025Q4`) | `1997Q3-1999Q4` | `1998Q3` | 3,9044 | 1,8731 | `-0,3098 / -0,2159 / -0,1724` | `29 / 29 / 28` | `2004Q4` | Tidak |
| `tingkat` | 140 (`1991Q1-2025Q4`) | `2020Q1-2021Q4` | `2020Q2` | 0,3319 | -0,0727 | `-0,2907 / -0,3005 / -0,2840` | `18 / >=24 / 18` | - | Ya (`beda_status`) |
| `selisih` | 133 (`1992Q4-2025Q4`) | `1997Q3-1999Q4` | `1998Q3` | 3,9154 | 1,7458 | `-0,3460 / -0,2640 / -0,2286` | `29 / 22 / 22` | `2003Q1` | Ya (`selisih_durasi>4`) |
| `selisih` | 133 (`1992Q4-2025Q4`) | `2020Q1-2021Q4` | `2020Q2` | 0,4517 | 0,0600 | `-0,1717 / -0,1871 / -0,1760` | `>=24 / >=24 / >=24` | - | Tidak |
| `riil` | 140 (`1991Q1-2025Q4`) | `1997Q3-1999Q4` | `1998Q3` | 3,1359 | 1,4963 | `-0,1358 / -0,1055 / -0,1025` | `27 / 27 / 27` | `2004Q2` | Tidak |
| `riil` | 140 (`1991Q1-2025Q4`) | `2020Q1-2021Q4` | `2020Q2` | 0,4319 | 0,0301 | `-0,2004 / -0,2235 / -0,2284` | `9 / 9 / 9` | `2022Q2` | Tidak |

Catatan aturan `+1` di ujung sampel: untuk `2020Q1` (`2025Q4` adalah triwulan ke-`23` sesudah `2020Q1`), nilai indeks `tingkat` dan `selisih` pada `2025Q4` masih di atas baseline sehingga batas bawah tersensor adalah `23 + 1 = 24` (`>=24`).

## 2. Uji samping pembakuan (aturan C)
Mengunci `rata_rata` dan `simpangan_baku` empat indikator selain suku bunga (`infl`, `pdb`, `kurs`, `kredit`) pada `parameter-indeks.json` (maupun pada versi `1991Q1-2025Q4` tak-dibulatkan) **tidak mengubah satu pun hasil utama**:
- Untuk `selisih_skala_terkunci` (`N = 133`): nilai puncak dan rerata bergeser tipis (`1998Q3`: `3,9154 -> 3,9691`; `2020Q2`: `0,4517 -> 0,4646`), korelasi Spearman naik tipis (`0,7573 -> 0,7631` penuh; `0,6958 -> 0,7030` tanpa `1997-99`; `0,7461 -> 0,7478` `2003+`), **tetapi `K1-K6`, lama pulih (`29/22/22` dan `>=24/>=24/>=24`), serta seluruh `10` puncak sejak `2003Q1` tidak berubah sama sekali**.
- Untuk `riil_skala_terkunci` (`N = 140`): identik persis dengan `riil` karena memakai rentang `1991Q1-2025Q4` yang sama (`0` perubahan pada `K1-K6`, lama pulih, dan `10` puncak).
- Di dalam tabel sensitivitas `9` versi (aturan G), mengunci skala empat indikator lain juga memberi **`tidak_ada`** perubahan `K1-K6` pada seluruh `9` kombinasi.

Kesimpulan: perbedaan antara ketiga ukuran suku bunga dalam B07 **tidak disebabkan oleh perbedaan pembakuan empat indikator lain**.

## 3. Sepuluh puncak sejak `2003Q1` dan korelasi Spearman vs `tingkat` (aturan E)
| Versi | `N` penuh / tanpa 97-99 / `2003+` | Spearman penuh | Spearman tanpa `1997-99` | Spearman `2003+` | Irisan top-10 | Masuk | Keluar |
|---|---|---:|---:|---:|---:|---|---|
| `tingkat` | `140 / 130 / 92` | `1,0000` | `1,0000` | `1,0000` | `10/10` | - | - |
| `selisih` | `133 / 123 / 92` | `0,7573` | `0,6958` | `0,7461` | `9/10` | `2015Q3` | `2003Q1` |
| `riil` | `140 / 130 / 92` | `0,8359` | `0,7969` | `0,7151` | `6/10` | `2003Q4`, `2004Q1`, `2006Q4`, `2025Q1` | `2005Q4`, `2006Q1`, `2006Q2`, `2006Q3` |
| `selisih_skala_terkunci` | `133 / 123 / 92` | `0,7631` | `0,7030` | `0,7478` | `9/10` | `2015Q3` | `2003Q1` |
| `riil_skala_terkunci` | `140 / 130 / 92` | `0,8359` | `0,7969` | `0,7151` | `6/10` | `2003Q4`, `2004Q1`, `2006Q4`, `2025Q1` | `2005Q4`, `2006Q1`, `2006Q2`, `2006Q3` |

Urutan lengkap `10` triwulan tertinggi sejak `2003Q1` (`puncak-dan-korelasi-b07.csv`):
- `tingkat`: `2020Q2`, `2005Q4`, `2006Q3`, `2006Q2`, `2008Q4`, `2006Q1`, `2020Q3`, `2020Q4`, `2021Q1`, `2003Q1`.
- `selisih`: `2020Q2`, `2006Q3`, `2008Q4`, `2005Q4`, `2006Q2`, `2020Q3`, `2020Q4`, `2021Q1`, `2006Q1`, `2015Q3`.
- `riil`: `2020Q2`, `2020Q3`, `2020Q4`, `2021Q1`, `2003Q1`, `2008Q4`, `2025Q1`, `2006Q4`, `2003Q4`, `2004Q1`.

Nilai Pearson deskriptif (tanpa nilai-p) juga tersedia di `puncak-dan-korelasi-b07.csv`: untuk `selisih` `0,9758` (penuh), `0,7574` (tanpa `1997-99`), `0,8602` (`2003+`); untuk `riil` `0,9435` (penuh), `0,8364` (tanpa `1997-99`), `0,7099` (`2003+`).

## 4. Rata-rata `5` tahunan deskriptif (aturan F: pertanyaan bias penurunan suku bunga)
Blok `1990` hanya berisi `16` triwulan (`1991Q1-1994Q4`) untuk `tingkat`/`riil` dan `9` triwulan (`1992Q4-1994Q4`) untuk `selisih`; blok `2025` hanya berisi `4` triwulan (`2025Q1-2025Q4`).

| Blok | `n` (`t/s/r`) | Indeks `tingkat` / `selisih` / `riil` | Kontribusi bunga `tingkat` / `selisih` / `riil` | Kontribusi `4` indikator lain (`t/s/r`) | Bunga mentah `tingkat` / `selisih` / `riil` (%) | Inflasi (%) |
|---|---:|---|---|---|---|---:|
| `1990` | `16/9/16` | `-0,09 / -0,26 / -0,02` | `+0,08 / -0,10 / +0,15` | `-0,17 / -0,15 / -0,17` | `14,05 / -4,70 / 5,63` | `8,42` |
| `1995` | `20/20/20` | `+0,84 / +0,75 / +0,70` | `+0,28 / +0,21 / +0,14` | `+0,56 / +0,54 / +0,56` | `22,98 / +7,11 / 5,50` | `17,48` |
| `2000` | `20/20/20` | `+0,12 / -0,12 / +0,17` | `+0,04 / -0,19 / +0,09` | `+0,08 / +0,07 / +0,08` | `12,30 / -7,95 / 4,67` | `7,63` |
| `2005` | `20/20/20` | `-0,13 / -0,11 / -0,23` | `-0,03 / -0,01 / -0,14` | `-0,10 / -0,10 / -0,10` | `9,07 / -1,13 / 0,57` | `8,50` |
| `2010` | `20/20/20` | `-0,30 / -0,22 / -0,31` | `-0,09 / +0,00 / -0,10` | `-0,21 / -0,22 / -0,21` | `6,57 / -0,82 / 1,21` | `5,36` |
| `2015` | `20/20/20` | `-0,24 / -0,13 / -0,19` | `-0,11 / +0,00 / -0,06` | `-0,13 / -0,14 / -0,13` | `5,76 / -0,66 / 1,86` | `3,90` |
| `2020` | `20/20/20` | `-0,17 / -0,03 / -0,09` | `-0,13 / +0,02 / -0,05` | `-0,04 / -0,05 / -0,04` | `4,76 / -0,02 / 2,10` | `2,67` |
| `2025` | `4/4/4` | `-0,28 / -0,13 / -0,13` | `-0,12 / +0,04 / +0,03` | `-0,16 / -0,17 / -0,16` | `5,42 / +0,50 / 3,53` | `1,89` |

Catatan deskriptif (angka persis `6` desimal tersedia di `rerata-5tahun-b07.csv`; blok `1990` pada `selisih` mempunyai rata-rata inflasi `8,27%` karena dimulai `1992Q4`):
- Pada `tingkat`, rata-rata bunga nominal turun dari `14,05%` (`1990`) dan `22,98%` (`1995`) ke `4,76%` (`2020`) dan `5,42%` (`2025`), diikuti penurunan kontribusi bunga dari `+0,28` (`1995`) ke `-0,13` (`2020`).
- Pada `selisih`, kontribusi bunga jatuh paling dalam pada blok `2000` (`-0,19`), lalu berada dekat nol hingga sedikit positif pada `2010-2025` (`+0,00` ke `+0,04`).
- Pada `riil`, rata-rata bunga riil turun dari `5,63%` (`1990`) ke `0,57%` (`2005`), lalu kembali naik ke `2,10%` (`2020`) dan `3,53%` (`2025`) karena inflasi turun lebih cepat daripada suku bunga nominal.
- **Batas tafsir:** seluruh pola ini bersifat deskriptif. Penurunan suku bunga nominal jangka panjang seiring turunnya inflasi **bukan bukti bias** pada indeks `1.0`.

## 5. Keterbatasan struktural kedua ukuran alternatif (aturan H)
1. **Bunga riil memakai inflasi masa lalu, dan inflasi masuk dua kali dengan tanda berlawanan.**
   `bunga_riil = bunga - infl` memakai realisasi inflasi tahunan masa lalu (`4` triwulan), **bukan ekspektasi inflasi ke depan**.
   Akibatnya, `infl` masuk ke indeks `riil` dua kali dengan arah berlawanan:
   - Secara langsung lewat komponen `infl`: `+0,2 / 8,3626 = +0,0239` per `+1` pp inflasi.
   - Secara tak langsung lewat `bunga_riil`: `-0,2 / 3,5687 = -0,0560` per `+1` pp inflasi.
   - **Koefisien bersih inflasi** menjadi **`-0,0321` per `+1` pp inflasi** (tanda berbalik menjadi negatif dibanding indeks terkunci). Ini menjelaskan mengapa puncak `2005Q4-2006Q3` (ketika inflasi tinggi menekan bunga riil) keluar dari top-10 pada versi `riil` dan digantikan oleh `2003Q4`, `2004Q1`, `2006Q4`, dan `2025Q1`.
2. **Efek krisis `1998-1999` di dalam rata-rata bergulir `20` triwulan menekan `bunga_selisih` setelah `1998`.**
   Rata-rata bergulir `20` triwulan mencapai puncaknya pada **`2002Q2` sebesar `23,74%`**.
   Lonjakan `1998Q3` (`70,10%`) tetap masuk di dalam jendela rata-rata sampai **`2003Q2`** (saat `rm20` masih `20,57%`, lalu turun ke `17,51%` pada `2003Q3`), dan lonjakan `1999Q2` (`28,66%`) tetap masuk sampai **`2004Q1`**.
   Akibatnya, segera setelah suku bunga turun dari puncak krisis, `bunga_selisih` berbalik negatif pada **`1999Q3` (`-9,20` pp)**, menyentuh `-11,65` pp pada `2000Q1`, dan bertahan negatif selama **`25` triwulan berturut-turut (`1999Q3-2005Q3`)** sebelum kembali positif pada **`2005Q4` (`+0,39` pp)**. (Sepanjang `1999Q1-2025Q4`, terdapat `77` triwulan bernilai negatif.)

## 6. Tabel sensitivitas `9` versi: `3` ukuran suku bunga x `3` versi kredit (aturan G, di luar putusan)
Tabel berikut **di luar putusan utama B07** dan dilaporkan hanya sebagai peta sensitivitas gabungan terhadap pilihan tanda kredit (`B05`) dan pilihan ukuran suku bunga (`B07`).

| Ukuran bunga | Versi kredit | `n` | Pulih `1997Q3` `4/8/12`q | Rapuh `97` | Pulih `2020Q1` `4/8/12`q | Rapuh `20` | `K1`* | `K2` | `K3a` | `K3b` | `K4` | `K5` | `K6` | Top-10 | Spearman penuh | Skala terkunci ubah K? |
|---|---|---:|---|---|---|---|---|---|---|---|---|---|---|---|---:|---|
| `tingkat` | `terkunci` | 140 | `29/29/28` | Tidak | `18/>=24/18` | Ya | ya | ya | ya | ya | ya | ya | bdp | 10/10 | 1,0000 | tidak_ada |
| `tingkat` | `dibalik` | 140 | `7/7/7` | Tidak | `5/5/5` | Tidak | ya | ya | ya | ya | tidak | tidak | ya | 3/10 | 0,5008 | tidak_ada |
| `tingkat` | `tanpa_kredit` | 140 | `38/9/9` | Ya | `5/5/5` | Tidak | ya | ya | ya | ya | tidak | tidak | ya | 7/10 | 0,8690 | tidak_ada |
| `selisih` | `terkunci` | 133 | `29/22/22` | Ya | `>=24/>=24/>=24` | Tidak | ya | ya | ya | ya | ya | ya | tidak | 9/10 | 0,7573 | tidak_ada |
| `selisih` | `dibalik` | 133 | `7/7/7` | Tidak | `5/5/5` | Tidak | ya | ya | ya | ya | tidak | tidak | ya | 4/10 | 0,1939 | tidak_ada |
| `selisih` | `tanpa_kredit` | 133 | `8/8/8` | Tidak | `>=24/5/5` | Ya | ya | ya | ya | ya | tidak | tidak | tidak | 7/10 | 0,4525 | tidak_ada |
| `riil` | `terkunci` | 140 | `27/27/27` | Tidak | `9/9/9` | Tidak | ya | ya | ya | ya | ya | tidak | ya | 6/10 | 0,8359 | tidak_ada |
| `riil` | `dibalik` | 140 | `7/7/7` | Tidak | `5/5/5` | Tidak | ya | ya | ya | ya | tidak | tidak | ya | 4/10 | 0,3679 | tidak_ada |
| `riil` | `tanpa_kredit` | 140 | `23/23/23` | Tidak | `5/5/7` | Tidak | ya | ya | ya | ya | ya | tidak | ya | 6/10 | 0,7393 | tidak_ada |

Catatan: `*K1` berlabel **hampir pasti** (`A25`); `bdp` = `belum_dapat_diputuskan`. Puncak `1997Q3-1999Q4` tetap `1998Q3` dan puncak `2020Q1-2021Q4` tetap `2020Q2` pada seluruh `9` kombinasi; nilai puncak dan rerata jendela lengkap ada di `sensitivitas-9versi-b07.csv`.

## 7. Bukti reproduksibilitas, kegagalan, dan hal yang belum diperiksa
- `rencana.md`: dikunci `2026-12-25T22:56:37Z`, SHA-256 `d258cdb979a28d5fee1cb24775de9d645bd9a6ef707b10b57d22bdd6a90c8c11`.
- `hitung_b07.py`: SHA-256 `e3e9d21bf00dd15ee37fad69f8f4411905b3388dd1f622ed5955bd0722363d9f`.
- Masukan terkunci SHA-256: `data-inti-1991-2025.csv` `ba4951c8e952935a43c5465bba1c493ce038089afd57fc8e4e3bdc68ea93270b`, `indeks-1.0.csv` `16414119647d60f8dac296bbc06df3902053dc9f88b8d1908bc4eff4e968be53`, `parameter-indeks.json` `aa563e1024598315f28619c69786825240a4b94968f1f0f0d5fce2915ec1ddf5`.
- Uji anti-bocor (`no look-ahead`) pada rata-rata bergulir `20` triwulan (termasuk `4` baris `2026` palsu di ujung sampel) dan seluruh baseline pra-shock: **`PASS`** (bit-identik `==`).
- **Dua kali jalan Google Colab CPU (identik bit-demi-bit):**
  - Run 1: `20261225T225817Z-hitung_b07_.json` (`exit_code=0`, `active_assignments_after=0`).
  - Run 2: `20261225T225835Z-hitung_b07_.json` (`exit_code=0`, `active_assignments_after=0`).
  - Hash gabungan 5 CSV (`OUT_SHA256_BUNDLE`): `8511ea77511a5f5aacacee2e1e907e16647aef7c6b84fa63d614834e1f5379fe` (identik di Run 1, Run 2, dan disk).
  - Rincian hash CSV:
    - `seri-indeks-b07.csv`: `69b017503933bdc7d76faabde0aafd7892d20929f8fb4c284de4582f440d6bbe`
    - `kesimpulan-dan-pemulihan-b07.csv`: `57f3752c82f469f58ae4d554d263900f23c96b861e53d7994c2cee9fb57b3574`
    - `puncak-dan-korelasi-b07.csv`: `6e5d35cef565ef1f4ef0be3116aed3b5d30541b563e67f4d0e244546c472cc0e`
    - `rerata-5tahun-b07.csv`: `bb684c0adbfdda8d4d8058e495377576a666cd42119a1a791b98604a5345c0bb`
    - `sensitivitas-9versi-b07.csv`: `1729cd30ca68d6360ec72967621f51357e1d42029b45672de5add6a98e70ca54`
- **Pemeriksaan sesi Colab:** `Active assignments: 0`, `Usage rate: 0.00/hr`, saldo `200.00 compute units`.
- **Kegagalan teknis pra-Colab:** dua pemeriksaan awal `ruff` (`E501` panjang baris) dan `mypy --strict` (penyempitan tipe `float | None`) gagal sebelum eksekusi Colab dan diperbaiki terlebih dahulu sehingga kedua jalan Colab CPU langsung berhasil pada percobaan pertama tanpa galat.
- **Belum diperiksa atau di luar cakupan:**
  - Data `kode-inti/arsip/` dan data tahun `2026` tidak dibuka.
  - Suku bunga riil berbasis **ekspektasi inflasi** (survei atau pasar) tidak tersedia di `data-inti-1991-2025.csv`, sehingga belum diuji.
  - Versi `selisih` kehilangan `7` triwulan awal (`1991Q1-1992Q3`) sesuai aturan `min_periods=8` di `c7.py`; dampak penggunaan `bunga_selisih` sebelum `1992Q4` tidak diuji.
  - Berkas `klaim.csv`, `temuan-audit.csv`, `riset-lanjutan.csv`, `kunci.json`, dan seluruh file terkunci tidak disentuh; `periksa.py --kunci` tidak dijalankan.
  - Audit terpisah (`eksplorasi/B07/audit.md`) belum dibuat; menunggu peninjauan `@orchestrator` (serta audit manusia atau penyedia model lain bila diperlukan).
