# B02. Hasil

Dikerjakan 25 Desember 2026 oleh Claude Opus 5.6. Rencana ada di rencana.md dan ditulis sebelum pencarian.

## Alur seleksi

| Tahap | Jumlah |
|---|---|
| Pencarian di OpenAlex, Crossref, DOAJ, dan telusur sitasi | 50 baris pada alur-pencarian.csv |
| Catatan unik | 1.054 |
| Lolos kata saringan dan memuat Indonesia | 469 |
| Masuk untuk N2, rezim, indeks, siklus, atau titik patah | 70 |
| Masuk untuk N1, sejarah kebijakan ekonomi | 12 |
| Dibuang, alasan per judul ada di seleksi.csv | 387 |

Garuda menolak akses otomatis. Scopus dan Web of Science tidak dapat diakses.

## N1. Dataset kebijakan lintas domain sejak 1945

Putusan menurut aturan pada rencana: tidak gugur, tetapi melemah.

Dua dataset lintas domain memuat Indonesia. Tahap awal proyek melewatkan keduanya.

| Dataset | Domain | Periode | Bentuk | Tahun |
|---|---|---|---|---|
| Structural Reform Database IMF, Alesina dkk. | Keuangan domestik, keuangan eksternal, perdagangan, pasar produk, tenaga kerja | 1973 sampai 2014 | Skor tahunan. Naskah juga menyebut tanggal implementasi reformasi besar | 42 |
| Giuliano, Mishra, Spilimbergo | Enam sektor, termasuk keuangan, neraca modal, perdagangan, pertanian | 1960 sampai 2005, berbeda per sektor | Skor tahunan | paling lama 46 |

Aturan pembatal meminta minimal 50 tahun. Keduanya hanya kurang 4 sampai 8 tahun. Karena itu klaim diturunkan:
- Dilarang menulis "dataset kebijakan lintas domain pertama untuk Indonesia".
- Yang tersisa: belum ditemukan kronologi kebijakan Indonesia sejak 1945 yang memisahkan tanggal pengumuman, penetapan, dan berlaku menurut naskah hukum, serta memuat sikap fiskal dan moneter.
- Kronologi proyek mengisi 1945 sampai 1972 dan 2015 sampai 2026. Untuk 1973 sampai 2014, SRD menjadi pembanding.

Sumber satu domain yang juga ditemukan: kronologi nilai tukar Ilzetzki, Reinhart, dan Rogoff memuat 21 baris Indonesia sampai September 2016. Klasifikasi kerangka moneter Cobham memuat Indonesia 1974 sampai 2023.

## N2. Uji buang krisis 1997 sampai 1999

Putusan menurut aturan pada rencana: tidak gugur.

Teks yang dibuka dan memuat krisis di sampel, tanpa estimasi ulang tanpa krisis:
- Heriqbaldi dkk. 2014, tekanan pasar valas, 1990 sampai 2008
- Juhro dan Iyke 2019, indeks kondisi keuangan, 1994 sampai 2018
- Kohsaka dan Shinkai 2014, indeks kondisi keuangan, 1994 sampai 2011
- Sugiyanto dkk. 2018, deteksi krisis, 1990 sampai 2016
- Cerra dan Saxena 2005, pertumbuhan, 1994 sampai 2001

Teks yang dibuka dan tidak memuat krisis di sampel:
- Safuan dkk. 2022, mulai 2003
- Harun dkk. 2021, mulai 2002

Bukti yang melemahkan N2: membelah atau memotong sampel di sekitar krisis sudah lazim. Rong dkk. 2024 membuang 1997 sampai Juni 1999 untuk studi kebijakan moneter. Amelia 2026 membelah sampel PDB pada krisis 1997. Yang baru adalah pengujian ulang rezim dan indeks, bukan gagasan membuang krisis.

Dari 70 studi pada seleksi, 51 abstrak tidak menyebut estimasi ulang dan 3 tidak punya abstrak. Studi ini berstatus tidak terlihat, bukan tidak ada.

## Kriteria

- Kriteria terima: alur seleksi lengkap dari minimal 3 basis data. Terpenuhi.
- Kriteria berhenti: dua pencarian berturut-turut tanpa studi relevan baru. Terpenuhi untuk N1 dan N2 pada L15 sampai L18. Yang muncul hanya laporan CSIS 2017, yang bersifat naratif, dan Cerra dan Saxena 2005, yang tidak mengubah putusan.

## Data baru untuk B01

SRD dapat diunduh tanpa akun. File Indonesia berisi 44 indikator. Pakai skor `_OVL_` per domain dahulu.

    curl -H 'Accept: application/vnd.sdmx.data+csv;version=2.0.0' 'https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.RES/SRD/+/*?c%5BCOUNTRY%5D=IDN'

SHA-256 unduhan 25 Desember 2026: 55ff519ba17c725e3c3eb4ceb4bad118c19029d900e124bdb62898753b8e47d9

Tiga hal yang harus diketahui pelaksana B01:
1. Label pada API bergeser untuk domain EXTFIN dan PRDM. Contoh: kode EXTFIN_INBANK_NUM berlabel "Inflow restrictions bond". Percayai kode, lalu cocokkan dengan lampiran metodologi.
2. SRD mengukur liberalisasi, bukan sikap makro ketat atau longgar. SRD cocok untuk memeriksa domain dan menggantikan kolom arah aturan yang dihapus. Hanya 14 dari 34 episode berada pada 1973 sampai 2014.
3. Saat memeriksa file, saya melihat skor kontrol kredit Indonesia naik dari 0 ke 2 pada 1983. Nilai lain tidak saya buka. Tabel padanan B01 tetap harus ditulis sebelum membuka nilai, dan episode deregulasi 1983 harus dianggap sudah bocor.
