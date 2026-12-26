# Panduan untuk agent berikutnya

Dokumen rancangan lengkap: https://claude.ai/artifact/XKw1AL22AJjj1y9xdm6NEU

Baca file ini dahulu. Anda melanjutkan riset tentang kebijakan ekonomi dan kondisi makro Indonesia, 1945 sampai 2026.
Pemilik proyek menulis skripsi, tesis, dan publikasi. Pakai Bahasa Indonesia yang sederhana.

## 1. Langkah awal
1. Jalankan `python periksa.py` dari folder ini. Berhenti jika ada baris GAGAL, lalu cari sebabnya.
2. Baca `klaim.csv`. File itu memuat hal yang sudah diketahui dan hal yang akan membatalkannya.
3. Baca `riset-lanjutan.csv`. Pilih pekerjaan prioritas 1 yang tidak menunggu pekerjaan lain.
4. Baca `temuan-audit.csv`. Jangan mengulang serangan yang sudah selesai pada versi data yang sama.
5. Tulis rencana di `log-sesi.md` sebelum membuka data atau hasil baru.

## 2. Keadaan sekarang
- Skripsi: GO, dengan ruang lingkup sempit.
- Tesis dan publikasi: CONDITIONAL GO. Syaratnya ada pada bagian 7.
- Tidak ada pengode manusia. Pemilik proyek sudah memutuskan ini pada 25 Desember 2026. Jangan memintanya lagi.
- Rezim diskret gagal. Hubungan sebab-akibat tidak diuji.
- Indeks 1.0 adalah ukuran kondisi makro. Indeks itu bukan ukuran stres keuangan.

## 3. Jalur inti, bagian yang terkunci
Jalur inti selalu memberi hasil yang sama dari masukan yang sama. Daftar file dan checksum ada di `kunci.json`.
- Parameter indeks 1.0: `../kode-inti/parameter-indeks.json`
- Data inti: `../kode-inti/data-inti-1991-2025.csv`
- Hasil uji inti dan hasil serangan
- Kode kebijakan putaran 1 dan 2
- Ambang: ARI 0,60. Alpha 0,67. Korelasi dengan tolok ukur luar 0,30.

Jangan mengubah file terkunci. Jangan menurunkan ambang setelah melihat hasil.

## 4. Jalur eksplorasi, bagian yang terbuka
Anda bebas menguji metode, data, dan pertanyaan baru. Simpan semuanya di `../eksplorasi/<ID>/`, misalnya `../eksplorasi/B05/`.
Tiap folder memuat empat hal:
1. `rencana.md`: pertanyaan, data, langkah, ambang, dan hasil yang akan membatalkan dugaan. Tulis ini sebelum melihat hasil.
2. Skrip yang dapat dijalankan ulang.
3. `hasil.md`: semua hasil, termasuk yang gagal.
4. `audit.md`: serangan terhadap hasil itu, menurut `protokol-audit.md`.

Pertanyaan baru boleh Anda tambahkan ke `riset-lanjutan.csv` dengan ID berikutnya. Isi kriteria terima dan kriteria berhenti.

## 5. Cara memindahkan hasil ke jalur inti
Hasil eksplorasi masuk ke jalur inti hanya jika kelima syarat ini terpenuhi:
1. Rencana ditulis sebelum hasil dilihat.
2. Skrip memberi hasil yang sama pada dua kali jalan.
3. Hasil bertahan saat 1997-T3 sampai 1999-T4 dibuang, atau ketergantungannya dilaporkan.
4. Audit dilakukan di sesi terpisah, sebaiknya oleh model lain. Tidak ada temuan berat yang terbuka.
5. Versi naik, misalnya indeks 1.1. Versi lama tetap disimpan dan tetap dilaporkan.

Setelah itu, ubah `klaim.csv`, tambah keputusan di lampiran, lalu jalankan `python periksa.py --kunci`.

## 6. Larangan
- Jangan menulis klaim sebab-akibat sebelum B15 lolos.
- Jangan menyebut hasil Claude dan Gemini sebagai reliabilitas antarpengode manusia.
- Jangan memakai kolom arah aturan pada analisis utama.
- Jangan memakai kode berstatus diperdebatkan pada hasil utama. Tampilkan sebagai uji sensitivitas.
- Jangan membuka data 2026 untuk memilih model. File arsip mentah memuat data 2026.
- Jangan membagikan ulang file Global Macro Database.
- Jangan memeringkat Presiden atau kabinet.
- Jangan membuat sumber, kutipan, atau angka. Tulis "Belum dapat diverifikasi berdasarkan sumber yang tersedia."

## 7. Syarat yang tersisa
| Karya | Status | Syarat |
| --- | --- | --- |
| Skripsi | GO | Tidak ada syarat untuk mulai. Isi kerjanya B14 dan B05. Laporkan ketiga versi suku bunga dari B07. Ketergantungan pada tanda kredit (A04) dilaporkan sebagai hasil |
| Tesis | CONDITIONAL GO | B01 dan B03 selesai. B02 sudah selesai. Audit oleh sesi atau model lain tanpa temuan berat yang terbuka |
| Publikasi | CONDITIONAL GO | Syarat tesis, ditambah B04, B08, dan B06 atau penjelasan mengapa tolok ukur gagal |

## 8. Hal yang sudah diketahui tentang 2026
Tahun 2026 bukan data yang sepenuhnya buta. Berita sudah menunjukkan BI-Rate naik dan rupiah melemah.
Empat triwulan juga terlalu sedikit untuk mengonfirmasi indeks. Uji 2026 hanya memeriksa apakah rumus terkunci tetap berjalan dan apa isinya.

## 9. Jebakan teknis
- HMM butuh minimal 20 titik awal. Enam titik awal pernah memberi ARI 0,08 yang keliru.
- Setel `OMP_NUM_THREADS=1`.
- CPI OECD berhenti April 2025. Sambungannya memakai CPI IMF.
- Suku bunga acuan setelah 2023 disambung dari bunga antarbank dikurangi 0,79 poin.
- Deflator PDB sebelum 1967 rusak.
- API BIS pernah memberi galat 503. Seri BIS diambil lewat FRED.
- Unduhan baru dapat berbeda karena revisi. Pakai arsip untuk mengulang hasil lama.
- Label API SRD IMF bergeser pada kode EXTFIN dan PRDM. Percayai kodenya, bukan labelnya. Lihat `eksplorasi/B02/hasil.md`.
- Garuda menolak akses otomatis. Jangan melewati verifikasinya.
- Halaman JDIH BPK sering gagal. Coba peraturan.go.id atau jdih.kemenkeu.go.id.

## 10. Akhir sesi
1. Perbarui status di `riset-lanjutan.csv` dan `klaim.csv`.
2. Catat serangan baru di `temuan-audit.csv`.
3. Tambah satu catatan di `log-sesi.md`. Jangan menghapus catatan lama.
4. Jalankan `python periksa.py`.
5. Laporkan hasil yang gagal sejelas hasil yang berhasil.

## Peta file
- `agen/`: panduan, klaim, daftar riset, audit, dan pemeriksa
- `kode-inti/`: data 1991 sampai 2025, skrip, hasil, dan arsip mentah
- `kode/`: pilot tahunan 1960 sampai 2025 dan simulasi daya uji
- `pengodean/`: codebook, kode, dan dataset kebijakan
- `lampiran/`: sumber, indikator, keputusan, risiko, dan kabinet
- `eksplorasi/`: pekerjaan baru
