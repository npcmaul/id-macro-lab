# B14. Audit

Tanggal: 26 Desember 2026.
Auditor: @orchestrator, Claude Opus 5.6. Pembuat hitungan: @ds, sesi terpisah.
Batas kemandirian: auditor tidak menulis skrip atau hasil B14, tetapi ikut menyetujui dan menambah aturan sebelum `rencana.md` dikunci (kolam `ketat`, aturan putusan, larangan memeringkat). Audit oleh orang atau penyedia model lain belum ada.
Ambang: kecuali A14, uji di bawah ini dibuat setelah hasil B14 terlihat dan tidak punya ambang yang ditulis lebih dulu. Hasilnya dipakai untuk membatasi klaim, bukan untuk meluluskannya.

## Putusan
Hitungannya benar menurut aturan yang dikunci. Tafsirnya harus dibatasi:

1. **Lama pulih indeks hampir seluruhnya berasal dari kredit.** Dengan tanda kredit yang terkunci, indeks pulih 29 triwulan setelah 1997-T3. Jika tanda kredit dibalik, 7 triwulan. Tanpa kredit, 9 triwulan. Untuk 2020-T1: belum pulih, menjadi 5 dan 5.
2. **Hasil indeks untuk 2020-T1 tidak stabil.** Jangan ditulis "belum pulih" tanpa penjelasan.
3. **Pertumbuhan PDB yang tidak kembali bukan berarti tingkat PDB tidak kembali.**
4. **Tidak ada dasar untuk menyebut pemulihan 1997 atau 2020 luar biasa lambat.** Ketiga kolam pembanding tidak sepakat.

## Serangan
| ID | Peran | Serangan | Hasil | Tingkat |
|---|---|---|---|---|
| A14 | Auditor data | Hitung ulang dengan kode terpisah yang ditulis dari aturan, lalu cocokkan 120 baris yang dapat dihitung | 0 baris berbeda pada status, durasi, baseline, kuantil, dan putusan. 30 baris 2026 benar kosong | Tidak terbukti |
| A15 | Ahli statistik | Ganti panjang baseline 4 sampai 16 triwulan pada indeks 2020-T1 | 18 triwulan pada 11 dari 13 panjang. Belum pulih hanya pada 8 dan 9. Penentunya 2024-T4, yang 0,0044 di atas baseline 8 triwulan. Simpangan baku indeks 0,64 | Sedang |
| A16 | Ekonom | Periksa tingkat PDB, bukan pertumbuhannya | Tingkat PDB kembali ke triwulan yang sama pada tahun sebelum shock pada 2002-T2 (19 triwulan) dan 2021-T1 (4 triwulan) | Sedang |
| A17 | Peneliti risiko keuangan | Balik tanda kredit atau buang satu indikator dari indeks | Lihat tabel berikut. Hasil indeks bergantung pada kredit | Berat |
| A18 | Sejarawan kebijakan | Geser awal shock 1 dan 2 triwulan | 1997: inflasi, bunga, dan kurs hampir tidak berubah. Indeks 2003-T2 sampai 2004-T4. 2020: PDB belum pulih jika awal digeser mundur ke 2019, dan indeks pulih pada 2024-T3 atau 2021-T2 jika digeser maju | Sedang |
| A19 | Reviewer skeptis | Apakah pemulihan ini berbeda dari triwulan biasa? | Satu-satunya putusan "tidak biasa" yang disepakati ketiga kolam adalah indeks 2013-T3, bukan studi kasus skripsi. Baseline 2013 adalah yang terendah dari empat shock (-0,391), jadi titik awal yang sangat baik juga dapat menjelaskannya | Sedang |

### A17: lama pulih indeks menurut isi indeks
Satuan triwulan sejak awal shock, untuk baseline 4 / 8 / 12 triwulan.

| Isi indeks | 1997-T3 | 2020-T1 |
|---|---|---|
| Versi terkunci | 29 / 29 / 28 | 18 / >=24 / 18 |
| Tanda kredit dibalik | 7 / 7 / 7 | 5 / 5 / 5 |
| Tanpa kredit | 38 / 9 / 9 | 5 / 5 / 5 |
| Tanpa inflasi | 29 / 29 / 29 | >=24 / >=24 / >=24 |
| Tanpa PDB | 28 / 23 / 23 | 2 / 2 / 2 |
| Tanpa kurs | 29 / 29 / 27 | 7 / >=24 / 19 |
| Tanpa suku bunga | >=114 / 55 / 29 | 18 / 18 / 18 |

Ini bukan alasan untuk mengubah indeks 1.0 yang terkunci. Ini alasan mengapa B05 harus selesai sebelum angka pemulihan indeks ditulis di naskah.

## Sumber pembanding (A16)
Tidak ada sumber yang membantah angka pertumbuhan. Dua sumber membantah pembacaan bahwa ekonomi tidak pernah pulih dari 1997. Keduanya memakai PDB per kapita tahunan, jadi tidak setara dengan hitungan di atas.

- Reinhart dan Rogoff (2014), lampiran daring "Recovery from Financial Crises: Evidence from 100 Episodes", baris 80: Indonesia 1997, PDB per kapita turun 15,1 persen, 2 tahun dari puncak ke dasar, 8 tahun dari puncak ke pemulihan. https://assets.aeaweb.org/asset-server/articles-attachments/aer/app/10405/P2014_1107_app.pdf
- Booth, "The Asian Crisis: Causes and Consequences", makalah lokakarya LSE: PDB per kapita Indonesia baru melewati tingkat 1997 pada 2004. https://lse.ac.uk/Economic-History/Assets/Documents/Workshops/Financial-Crises-Cassis/Papers/Booth.pdf

Yang dibuka hanya baris dan kalimat terkait, bukan seluruh naskah. String pencarian ada di `../../agen/log-pencarian-literatur.csv`, L19 dan L20.

## Kalimat yang aman untuk skripsi
- "Pertumbuhan PDB tidak pernah bertahan dua triwulan berturut-turut pada laju sebelum 1997, walaupun tingkat PDB sudah kembali pada 2002."
- "Laju pelemahan rupiah mereda dalam 7 triwulan setelah 1997-T3 dan 2 triwulan setelah 2020-T1. Tingkat rupiah tidak kembali."
- "Lama pulih indeks bergantung pada tanda kredit: 29 atau 7 triwulan setelah 1997-T3."

## Kalimat yang tidak boleh dipakai
- "Ekonomi Indonesia tidak pernah pulih dari krisis 1997."
- "Pemulihan 2020 lebih cepat karena kebijakan yang lebih baik."
- "Indikator X pulih lebih cepat daripada indikator Y" jika transformasinya berbeda.

## Belum diperiksa
- Shock kelima, 2026. Data belum lengkap (B09).
- Versi data lain (B08).
- Interval ketidakpastian untuk lama pulih. Tidak diminta di B14.

## Cara menjalankan ulang
`python3 -I skrip-audit/compare.py <folder rancangan-riset>`, lalu `attack.py` dan `margin.py` dengan argumen yang sama.
