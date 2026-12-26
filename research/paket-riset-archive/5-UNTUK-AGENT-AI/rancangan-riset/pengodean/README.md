# Pengodean kebijakan

## Putaran 1
- kode-claude-putaran-1.csv: kode Claude. Tidak buta, karena Claude sudah melihat data ekonomi.
- kode-gemini-putaran-1.csv: kode dari file "Pengode Kedua.docx" kiriman pemilik proyek, 25 Desember 2026. Skrip di file itu menyebut Gemini. Versi model tidak tercatat.
- hasil-alpha-putaran-1.txt: domain 0,882. Sikap makro 0,749. Arah aturan 0,605, belum lolos.
- Angka itu adalah kesepakatan antarmodel AI. Pengode Gemini tidak membuka tautan sumber dan sudah membaca dokumen rancangan, termasuk jumlah total kode putaran 1.

## Putaran 2, revisi codebook satu kali
- lembar-pengode-v2.xlsx: 33 kebijakan, aturan berurutan, dan ringkasan sumber yang sama untuk semua pengode.
- P33 keluar dari uji alpha. Kebijakan itu memuat suku bunga 2026, dan 2026 adalah data uji akhir. Keputusan ini dibuat sebelum putaran 2.
- kode-claude-putaran-2.csv: kode Claude versi 2, dikunci sebelum ada jawaban pengode berikutnya. Jangan berikan file ini kepada pengode.
  SHA256: 42f735816a136e2c8298e42d84775faf926116cee2e84ba770ac9d047c180afe
- Aturan v2 dibuat setelah Claude melihat jawaban Gemini. Karena itu, kode v2 tidak boleh dibandingkan dengan kode Gemini putaran 1. Uji v2 butuh pengode baru.
- Jika arah aturan tetap di bawah 0,67, hapus kolom itu. Tidak ada revisi kedua.

## Hitung alpha
python hitung_alpha.py kode-claude-putaran-2.csv lembar-pengode-v2.xlsx

## Keputusan 25 Desember 2026: tidak ada pengode manusia
- Syarat dua pengode manusia dicabut. Syarat itu tidak pernah lolos.
- dataset-kebijakan-v1.csv adalah dataset yang dipakai. Tanggal dan sumber adalah fakta. Domain dan sikap makro adalah interpretasi AI.
- Status sepakat berarti Claude putaran 1, Gemini putaran 1, dan Claude putaran 2 memberi kode yang sama. Domain: 30. Sikap makro: 28.
- Status diperdebatkan hanya untuk uji sensitivitas. P33 tidak dipakai karena memuat data 2026.
- Arah aturan tidak masuk dataset. Kolom itu gagal pada putaran 1.
- Uji versi 2 bersifat opsional. Lihat B16 di ../agen/riset-lanjutan.csv.
- lembar-pengode-kedua.xlsx sudah diganti oleh lembar-pengode-v2.xlsx.

## Batas uji v2
Semua pengode membaca ringkasan yang ditulis Claude. Uji v2 mengukur apakah aturan memberi hasil yang sama. Uji itu tidak memeriksa apakah ringkasannya benar.
Ringkasan P31, P32, dan P34 berasal dari berita, bukan naskah undang-undang.
