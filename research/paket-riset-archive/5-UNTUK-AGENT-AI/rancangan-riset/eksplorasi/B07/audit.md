# B07. Audit

Tanggal: 26 Desember 2026.
Auditor: @orchestrator, Gemini Neon. Pembuat hitungan: @ds, sesi terpisah.
Batas kemandirian: auditor tidak menulis skrip atau hasil B07, tetapi menulis aturan tugasnya. B07 juga bukan uji buta karena angka `kode-inti/c7.py` sudah diketahui sebelum `rencana.md` dikunci. Audit oleh orang atau penyedia model lain belum ada.
Ambang: kecuali A27 (`0` baris berbeda) dan aturan putusan `sama`/`berubah` di `rencana.md`, serangan di bawah ini dibuat setelah hasil B07 terlihat dan dipakai untuk membatasi klaim, bukan untuk meluluskannya.

## Putusan
Hitungannya benar. Semua `264` baris pada lima berkas CSV cocok dengan hitung ulang terpisah sampai pembulatan, dan hash berkas cocok dengan dua kali jalan Google Colab CPU (`active_assignments_after = 0`).

Putusan `berubah` diterima: **ketiga versi suku bunga wajib dilaporkan berdampingan** untuk studi kasus skripsi. Namun, tafsir atas perubahan `K5` dan `K6` harus dibatasi secara tegas:

1. **Kesimpulan yang benar-benar bertahan lintas tiga ukuran suku bunga (dan lintas 9 versi bunga x kredit) hanyalah `K2` (rerata 1997-1999 lebih tinggi dari 2020-2021), `K3a` (puncak `1998Q3`), dan `K3b` (puncak `2020Q2`).** `K1` hampir pasti benar (`29-31` dari `32` pola tanda) sehingga bukan bukti kuat.
2. **Pembalikan `K5` pada versi `riil` (`9` triwulan, bukan `>=24`) adalah akibat langsung dari inflasi yang masuk dua kali dengan tanda berlawanan.** Bobot bersih inflasi berbalik menjadi negatif (`-0,0321` per `+1` poin persentase inflasi). Akibatnya, lonjakan inflasi `2022Q2-2022Q3` (`3,72%` ke `5,06%`) justru menarik indeks `riil` turun di bawah baseline dan membuatnya tampak "pulih" pada `2022Q2`. Mekanisme yang sama membuang seluruh syok inflasi BBM `2005Q4-2006Q3` dari `10` puncak sejak `2003` dan memasukkan `2025Q1` (ketika inflasi turun ke `0,56%`).
3. **Pembalikan `K6` menjadi `tidak` pada versi `selisih` didorong oleh gema krisis 1998 di dalam rata-rata bergulir `20` triwulan.** Pada `2003Q1`, `1998Q3` (`70,10%`) masih berada di dalam jendela `20` triwulan (`rm20 = 22,76%`), menekan `bunga_selisih` ke `-10,65` poin dan menarik `1997Q3` pulih `7` triwulan lebih cepat (`22` triwulan vs `29` pada `tingkat`). Mengubah jendela menjadi `16` triwulan mengembalikan lama pulih `1997Q3` ke `29/28/28` dan mengembalikan `K6` menjadi `belum_dapat_diputuskan`.
4. **Status `K5` pada versi `tingkat` (`>=24` pada baseline `8` triwulan) rapuh terhadap sambungan suku bunga pasca-2023.** Menurunkan `bunga` pada `2024Q1-2025Q4` sebesar `0,50` poin (lebih kecil dari koreksi sambungan `0,79` poin di `MULAI-DI-SINI.md`) sudah mengubah `2020Q1` baseline `8`q dari `>=24` (`K5 = ya`) menjadi `18` triwulan (`K5 = tidak`).

## Serangan
| ID | Peran | Serangan | Hasil | Tingkat |
|---|---|---|---|---|
| A27 | Auditor data | Hitung ulang seluruh `264` baris di `5` CSV B07 dengan kode terpisah (`hitung-ulang.py`) dan cek dua tanda terima Colab CPU | `0` baris berbeda. Selisih absolut maksimum `0,0000005` (sebatas pembulatan `6` desimal). Hash kelima CSV di disk cocok bit-demi-bit dengan Run 1 dan Run 2 Colab CPU (`active_assignments_after = 0`) | Tidak terbukti |
| A28 | Auditor data | Uji kepekaan sambungan suku bunga pasca-2023 (`2024Q1-2025Q4` digeser `-1,00` sampai `+1,00` poin persentase) | Pada `tingkat`, geseran `-0,50` poin mengubah `2020Q1` baseline `8`q dari `>=24` (`K5 = ya`) menjadi `18` triwulan (`K5 = tidak`); geseran `+0,79` poin membuat seluruh baseline `4/8/12`q `>=24`. `selisih` tetap `>=24` dan `riil` tetap `9` | Sedang |
| A29 | Ekonom dan Peneliti risiko keuangan | Telusuri mekanisme berbaliknya `K5` pada `riil`, uji 4 indikator tanpa inflasi terpisah, dan uji proksi eks-ante (`bunga_t - infl_{t+4}`, `N = 136`) | Lonjakan inflasi `2022Q2-2022Q3` (`3,72%` ke `5,06%`) mendorong `idx_riil` turun di bawah baseline (`-0,2628` dan `-0,3315` vs `-0,2235`) lewat bobot bersih inflasi `-0,0321`/pp. Proksi eks-ante mengembalikan seluruh `2005Q4-2006Q3` ke top-10 (`9/10` sama dengan `tingkat`), tetapi `2020Q1` tetap pulih `7` triwulan. 4 indikator tanpa `infl` tetap memberi `2020Q1 = 9/9/9` | Berat |
| A30 | Ahli statistik | Ubah panjang jendela `selisih` (`12, 16, 20, 24, 28` triwulan), panjang baseline (`4-16` triwulan), dan samakan sampel `N = 133` (`1992Q4-2025Q4`) | Jendela `16` triwulan mengembalikan `1997Q3` ke `29/28/28` dan `K6` ke `belum_dapat_diputuskan`; jendela `12` dan `24` membuat `1997Q3` baseline `4`q tersensor (`>=114`). Pada baseline `4-16`q: `selisih` `1997Q3 = 22` pada `12/13` panjang (`29` hanya di `4`q), `2020Q1 = >=24` di semua `13`; `riil` `2020Q1 = 9` di semua `13`. Sampel `N = 133` tidak mengubah `tingkat` dan hanya menggeser `riil` `2020Q1` baseline `4`q (`9 -> 7`) | Sedang |
| A31 | Sejarawan kebijakan | Periksa nilai lima indikator pada triwulan yang masuk dan keluar dari `10` puncak `2003Q1+` | `riil` membuang seluruh syok BBM `2005Q4-2006Q3` (`infl` `13,86%-16,37%`, kredit riil `-4,56%` sampai `-7,51%`) dan memasukkan `2025Q1` (`infl` `0,56%`, `pdb` `4,94%`, `kredit` `+6,79%`). `selisih` membuang `2003Q1` (masih tertekan gema `1998Q3` di `rm20`) dan memasukkan `2015Q3` (`kurs` `+5,34%`) | Sedang |
| A32 | Reviewer skeptis | Uji semua `32` pola tanda indikator untuk `K1`, `K2`, `K3a`, `K3b` pada `selisih` dan `riil` | `K1` benar pada `29/32` (`selisih`) dan `31/32` (`riil`); `K2` pada `16/32`, `K3a` pada `3/32` dan `2/32`, `K3b` pada `8/32`. Pengeluaran `K1` dari putusan utama tepat | Tidak terbukti |

## Sumber pembanding (A29)
- Borio, Disyatat, dan Rungcharoenkitkul (2019), *What anchors for the natural rate of interest?*, BIS Working Papers No. 777, hlm. 2-3 dan Grafik 1 (`https://www.bis.org/publications/working-paper-777-what-anchors-natural-rate-interest.pdf`). Penulis membedakan secara tegas: dengan suku bunga nominal tertentu, inflasi aktual menentukan bunga riil eks-post sedangkan ekspektasi inflasi menentukan bunga riil eks-ante (hlm. 3); dalam analisis empirisnya (Grafik 1) mereka membangun bunga riil eks-ante dengan proyeksi inflasi, bukan inflasi realisasi, serta menegaskan bahwa perubahan rezim moneter memengaruhi jalur suku bunga jangka panjang (hlm. 2).
- IMF Working Paper 11/170 (Osorio, Pongsaparn, dan Unsal, 2011) dan tautan Chicago Booth untuk Hatzius dkk. (2010) gagal dibuka (HTTP 403 dan HTTP 404), sehingga tidak dikutip sebagai naskah yang dibaca. String pencarian dicatat di `../../agen/log-pencarian-literatur.csv`, L23 sampai L26.

## Catatan atas `hasil.md`
- Tidak ada angka yang salah pada `eksplorasi/B07/hasil.md` maupun lima CSV-nya.
- Status pada tajuk `hasil.md` mencerminkan posisi sebelum audit (`belum diaudit`); berkas ini (`audit.md`) menutup audit B07 pada 26 Desember 2026.
- Jangan membaca baris `riil` (`2020Q1` pulih `9` triwulan) sebagai bukti pemulihan ekonomi yang lebih cepat tanpa menyebut bahwa pemulihan itu terjadi saat inflasi melonjak pada `2022Q2-2022Q3` akibat bobot bersih inflasi yang negatif.

## Kalimat yang aman untuk skripsi
- "Puncak 1998-T3 dan 2020-T2 serta rata-rata jendela 1997-1999 yang lebih tinggi daripada 2020-2021 tetap sama pada tiga ukuran suku bunga (tingkat, selisih dari rata-rata 5 tahun, dan bunga riil)."
- "Status pemulihan 2020-T1 dan urutan lama pulih antara 1997-T3 dan 2020-T1 berubah menurut ukuran suku bunga, sehingga ketiga versi dilaporkan berdampingan."
- "Versi bunga riil memakai inflasi masa lalu dan memasukkan inflasi dua kali dengan tanda berlawanan (bobot bersih negatif), sehingga lonjakan inflasi seperti 2005-2006 dan 2022 justru menurunkan nilai indeks."
- "Pada versi selisih 5 tahun, lonjakan suku bunga 1998 tetap berada di rata-rata 20 triwulan sampai 2003-T2, sehingga mempercepat titik pulih 1997-T3 dibandingkan versi tingkat."

## Kalimat yang tidak boleh dipakai
- "Penurunan suku bunga jangka panjang membuktikan bahwa indeks 1.0 bias."
- "Versi bunga riil membuktikan bahwa Indonesia sudah pulih dari guncangan 2020 dalam 9 triwulan."
- "Versi selisih membuktikan bahwa pemulihan 2020 lebih lama daripada 1997."
- "Indeks 1.0 mengukur stres keuangan."

## Belum diperiksa
- Bunga riil eks-ante berbasis survei ekspektasi inflasi atau pasar obligasi Indonesia (tidak tersedia pada `data-inti-1991-2025.csv`).
- Versi data `2026` (arsip `2026` tetap ditutup, menunggu B09).
- Audit independen oleh manusia atau penyedia model AI lain.

## Cara menjalankan ulang
Dari folder ini: `python3 -I skrip-audit/hitung-ulang.py <folder rancangan-riset>`, lalu `python3 -I skrip-audit/serangan.py <folder rancangan-riset>`.
String pencarian: `../../agen/log-pencarian-literatur.csv`, L23 sampai L26.
