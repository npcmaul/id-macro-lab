# B02. Apakah celah penelitian benar-benar ada?

Ditulis 25 Desember 2026 sebelum pencarian dijalankan. Agent: Claude Opus 5.6.

## Dugaan yang diuji
- N1. Belum ada dataset kebijakan ekonomi Indonesia lintas domain sejak 1945-an dengan tanggal pengumuman, penetapan, dan berlaku yang terpisah.
- N2. Belum ada studi rezim atau indeks kondisi Indonesia yang menguji hasilnya dengan membuang krisis 1997-1999.

## Hasil yang membatalkan dugaan
- N1 gugur jika satu studi memuat dataset kebijakan Indonesia, minimal tiga domain, minimal 50 tahun, dan dapat diakses atau dijelaskan kodenya.
- N2 gugur jika satu studi Indonesia melaporkan estimasi ulang rezim atau indeks tanpa 1997-1999.

## Basis data
OpenAlex, Crossref, DOAJ, dan Garuda. Scopus dan Web of Science tidak dapat diakses.

## String
- Q1 Indonesia economic policy dataset narrative history
- Q2 Indonesia Markov switching regime
- Q3 Indonesia financial conditions index
- Q4 Indonesia financial stress index
- Q5 Indonesia business cycle structural break 1997 crisis
- Q6 Indonesia monetary policy regime change
- Q7 indeks stabilitas sistem keuangan Indonesia
- Q8 kebijakan ekonomi Indonesia sejak kemerdekaan
- Q9 Indonesia hidden Markov model economy
- Q10 Indonesia policy reform database

## Seleksi
Tahap 1, judul dan abstrak. Masuk jika memuat Indonesia dan salah satu dari: rezim, indeks kondisi atau stres, siklus, titik patah, atau dataset kebijakan makro dan keuangan.
Tahap 2, kelayakan. Buang studi tingkat perusahaan, satu bank, satu saham, dan bidang di luar ekonomi.
Ambil maksimal 50 hasil teratas per string per basis data.

## Sitasi
Telusuri sitasi maju dan mundur dari Safuan dkk. 2022, Juhro dan Iyke 2019, dan Omori 2022 di OpenAlex. Saring dengan kata Indonesia.

## Batas
Abstrak sering tidak menyebut uji ketahanan. Studi yang tidak menyebutnya dicatat sebagai "tidak terlihat", bukan "tidak ada".

## Perubahan rencana, dicatat setelah pencarian pertama dan sebelum seleksi
- Garuda meminta verifikasi browser dan menolak akses otomatis. Garuda tidak dipakai.
- Q1, Q5, dan Q9 memberi 0 sampai 3 hasil di OpenAlex dan DOAJ, karena semua kata wajib cocok. Tambahan string pendek: Q5b, Q9b, Q11, Q12, Q13, Q14.
- Q2 di OpenAlex diambil semua, bukan 50 teratas, karena paling dekat dengan N2.
