# B05. Audit

Tanggal: 26 Desember 2026.
Auditor: @orchestrator, Claude Opus 5.6. Pembuat hitungan: @ds, sesi terpisah.
Batas kemandirian: auditor tidak menulis skrip atau hasil B05, tetapi menulis aturan tugasnya. Audit oleh orang atau penyedia model lain belum ada.
Ambang: Tidak ditetapkan sebelum uji, kecuali garis 2 dan 10 poin persentase dari Basel. Serangan dibuat setelah hasil terlihat. Hasilnya dipakai untuk membatasi klaim, bukan untuk meluluskannya.

## Putusan
Hitungannya benar. Pemisahan dua konsep diterima. Tafsirnya harus dibatasi:

1. **Tanda kredit pada indeks 1.0 adalah pilihan definisi, bukan hasil yang dibuktikan sumber.** Sumber mendukungnya untuk fase krisis. Untuk fase pemulihan, dua sumber tidak mendukungnya.
2. **Lama pulih indeks wajib ditulis dalam tiga versi.** Angka 29 triwulan setelah 1997-T3 datang dari fase pemulihan, yaitu fase dengan dukungan teori paling lemah.
3. **Celah kredit-PDB adalah ukuran terpisah untuk kerentanan, tetapi bukan tanda peringatan yang terbukti untuk Indonesia.**

## Serangan
| ID | Peran | Serangan | Hasil | Tingkat |
|---|---|---|---|---|
| A20 | Auditor data | Hitung ulang dengan kode terpisah: celah, perubahan 20 triwulan, korelasi, ambang, tiga versi indeks, penyebut, versi data | Semua angka yang diperiksa cocok. Selisih celah terbesar 0,0000005 poin persentase, sebatas pembulatan | Tidak terbukti |
| A21 | Ekonom | Cari sumber yang membantah "kredit melambat = kondisi memburuk" | Dua sumber membatasinya. Lihat bagian berikut | Berat |
| A22 | Ahli statistik | Mulai tren pada 1980-T1 atau 1984-T1, bukan 1976-T1 | Sebelum 1997-T3, triwulan di atas 2 poin turun dari 5 menjadi 0 dan 0. Jumlahnya untuk 2008, 2013, dan 2020 tidak berubah | Sedang |
| A23 | Auditor data | Keluarkan efek kurs dari kredit 1997-T3 sampai 1999-T4, dengan andaian porsi valas 20, 40, dan 60 persen | Pertumbuhan kredit riil 1998-T2 turun dari 56,1 menjadi 3,9, -30,2, dan -55,6. Puncak tetap 1998-T3 dan lama pulih tetap 29 atau 7. Nilai puncak naik dari 3,90 menjadi 4,53 sampai 5,16 | Sedang |
| A24 | Sejarawan kebijakan | Apakah 1997 didahului ledakan kredit? | Rasio naik dari 66,3 persen (1993-T1) ke 83,2 persen (1997-T2), lalu melonjak ke 164,0 persen (1998-T2) setelah rupiah jatuh. BIS WP 416 menghitung seluruh kenaikan sampai 1998-T2 sebagai satu ledakan kredit | Sedang |
| A25 | Reviewer skeptis | Apakah C1 sampai C3 hampir pasti lulus? Coba semua 32 pola tanda lima indikator | C1 benar pada 29 dari 32 pola, jadi hampir tidak menguji apa pun. C2 benar pada 16, C3a pada 2, C3b pada 8 | Sedang |
| A26 | Peneliti risiko keuangan | Buang 2020 dari uji peringatan karena pandemi bukan krisis kredit | Di atas 2 poin: 16 dari 36 triwulan sebelum shock (44 persen), lawan 38 persen pada triwulan lain. Di atas 10 poin: 14 persen lawan 25 persen. Tidak ada daya pembeda yang jelas | Sedang |

## A21: sumber yang membatasi tanda terkunci
- Drehmann, Borio, dan Tsatsaronis (2011), BIS WP 355, Tabel 1. Sumber ini juga dikutip di `hasil.md`, tetapi bagian ini tidak disebut. Dari 156 resesi, median pertumbuhan kredit riil 1,0 persen. Pada lebih dari separuh resesi, kredit riil tetap tumbuh.
- Takats dan Upper (2013), BIS WP 416, abstrak. Pada 39 krisis yang didahului ledakan kredit, perubahan kredit bank tidak berkorelasi dengan pertumbuhan selama dua tahun pertama pemulihan. Pada tahun ketiga dan keempat korelasinya nyata, tetapi kecil. Indonesia 1997 masuk sampel (Tabel A1). https://www.bis.org/publications/working-paper-416-credit-and-growth-after-financial-crises.pdf

Yang mendukung tanda terkunci: Brave dan Butters (2011) memberi bobot umumnya negatif pada likuiditas dan leverage. Batasnya: itu indeks kondisi keuangan Amerika Serikat, dan leverage di sana berarti utang terhadap ekuitas, bukan pertumbuhan kredit riil. Adrian dkk. memakai indeks yang sama, jadi bukan bukti yang berdiri sendiri.

## Koreksi atas `hasil.md`
- **C6 bukan kesimpulan yang gagal.** Urutan "1997 lebih lama dari 2020" benar pada dua versi. Pada versi terkunci belum dapat diputuskan, karena 2020-T1 belum pulih sampai data berakhir.
- **"Empat kesimpulan bertahan" jangan dibaca sebagai empat bukti.** C1 hampir pasti benar (A25).
- **Data yang dipakai adalah versi akhir.** Uji anti-bocor membuktikan tren tidak melihat triwulan berikutnya. Uji itu tidak membuktikan bahwa angka celah sudah tersedia pada waktunya.
- **"PDB riil tahunan jatuh -13,47%" adalah perubahan logaritma.** Tulis "sekitar 12,6 persen".

## Kalimat yang aman untuk skripsi
- "Skripsi ini mendefinisikan kredit yang melambat sebagai tekanan siklus. Pilihan ini memengaruhi hasil, jadi indeks dilaporkan dalam tiga versi."
- "Puncak 1998-T3 dan 2020-T2 tidak berubah ketika tanda kredit dibalik atau kredit dikeluarkan."
- "Lonjakan rasio kredit terhadap PDB pada 1997-1998 terjadi bersama jatuhnya rupiah. Rasio itu tidak dapat dibaca langsung sebagai kredit baru."

## Kalimat yang tidak boleh dipakai
- "Teori membuktikan bahwa kredit yang melambat berarti kondisi memburuk."
- "Celah kredit memberi peringatan sebelum krisis di Indonesia."
- "Ledakan kredit menyebabkan krisis 1997."

## Belum diperiksa
- Porsi valas yang sebenarnya dalam kredit 1997-1998. Belum dapat diverifikasi berdasarkan sumber yang tersedia. Porsi pada A23 adalah andaian.
- Data seperti yang tersedia pada waktunya (real-time).
- Naskah penuh Schularick dan Taylor (2012), Gersl dan Seidler (2012), Hamilton (2018), serta Edge dan Meisenzahl (2011) tidak dibuka ulang oleh auditor.

## Cara menjalankan ulang
Dari folder ini: `uv run --no-project --with numpy python -I skrip-audit/hitung-ulang.py <folder rancangan-riset>`, lalu `valuasi.py` dan `pola-tanda.py` dengan argumen yang sama.
String pencarian: `../../agen/log-pencarian-literatur.csv`, L21 dan L22.
