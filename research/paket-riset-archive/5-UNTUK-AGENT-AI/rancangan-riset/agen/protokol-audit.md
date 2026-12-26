# Protokol audit adversarial

Tugas auditor adalah menjatuhkan klaim. Auditor tidak memperbaiki klaim pada sesi yang sama.

## Aturan
1. Pilih satu klaim dari `klaim.csv`.
2. Audit di sesi yang tidak membuat klaim itu. Model lain lebih baik. Catat nama dan versi model.
3. Tulis serangan, ambang, dan akibatnya sebelum menjalankan uji.
4. Jalankan ulang dari data, bukan dari ringkasan hasil.
5. Cari minimal satu sumber yang bertentangan. Catat string pencarian walaupun hasilnya kosong.
6. Laporkan semua serangan, termasuk yang tidak berhasil menjatuhkan klaim.
7. Kesepakatan antarmodel AI bukan bukti kebenaran. Model dapat membuat kesalahan yang sama.

## Enam peran dan pertanyaan pembuka
| Peran | Serangan pertama |
| --- | --- |
| Ekonom | Apakah faktor global menjelaskan hasil tanpa kebijakan domestik? Apakah tanda indikator sesuai teori? |
| Sejarawan kebijakan | Apakah naskah asli mendukung tanggal dan isi? Kebijakan apa yang hilang? |
| Peneliti risiko keuangan | Apakah indeks mengukur hal yang disebut namanya? Tolok ukur luar apa yang menolaknya? |
| Ahli statistik | Apakah hasil bertahan tanpa satu krisis, dengan jendela lain, dan dengan plasebo? Berapa daya ujinya? |
| Auditor data | Apakah versi data lain mengubah hasil? Apakah definisi atau sambungan berubah? |
| Reviewer skeptis | Apa hal baru yang tersisa jika semua orang sudah tahu bahwa 1998 adalah krisis? |

## Tingkat temuan
- Berat: klaim utama gugur atau berubah arah. Turunkan label klaim pada hari yang sama.
- Sedang: klaim bertahan dengan batas baru. Tulis batas itu di klaim.
- Ringan: angka atau kata perlu diperbaiki. Hasil tidak berubah.
- Tidak terbukti: serangan gagal. Tetap dicatat.

## Tanda bahaya pada kerja agent sendiri
- Ambang berubah setelah hasil terlihat.
- Kata lolos dipakai untuk uji yang hampir pasti lolos karena rancangannya.
- Hasil gagal dipindah ke lampiran tanpa disebut di ringkasan.
- Ringkasan AI dipakai sebagai satu-satunya bukti.
- Pencarian berhenti setelah menemukan sumber yang setuju.

## Kapan audit selesai
Audit satu klaim selesai jika keenam peran sudah mengajukan satu serangan yang dapat diuji, atau menulis alasan mengapa tidak ada. Setelah itu, dua serangan baru berturut-turut tidak mengubah label klaim.

## Format catatan di temuan-audit.csv
audit_id, tanggal, auditor, klaim_id, peran, serangan, ambang_sebelum_uji, hasil, tingkat, tindakan, status
