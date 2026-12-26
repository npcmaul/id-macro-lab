# B14. Rencana pengukuran waktu pemulihan indikator setelah shock

Ditulis pada 25 Desember 2026 sebelum skrip dihitung dan sebelum hasil apa pun dilihat.
Status dokumen: terkunci sebelum jalan pertama di Google Colab CPU.
Batas peran: sesi pembangun hanya menulis folder ini dan satu entri rencana di `../../agen/log-sesi.md`. Audit mandiri dilarang; `audit.md`, `klaim.csv`, `riset-lanjutan.csv`, `temuan-audit.csv`, dan `kunci.json` dibiarkan utuh untuk peninjauan terpisah.

## Pertanyaan dan tujuan
Berapa triwulan yang dibutuhkan tiap indikator untuk kembali ke rata-rata sebelum shock selama 2 triwulan berturut-turut?
Hasil ini menjadi tabel waktu pemulihan pertama untuk skripsi, dengan fokus studi kasus pada `1997Q3` dan `2020Q1`.
Shock `2008Q3` dan `2013Q3` ikut dihitung dan disimpan penuh di CSV untuk riset lanjutan.

## Aturan tetap (tidak boleh diubah setelah hasil dilihat)

### 1. Masukan dan seri (10 baris seri-arah)
- Data inti: `../../kode-inti/data-inti-1991-2025.csv` (140 triwulan, `1991Q1` sampai `2025Q4`, tanpa celah).
- Seri tambahan dari indeks terkunci: `../../kode-inti/indeks-1.0.csv` (indeks kondisi makro 1.0; bukan ukuran stres keuangan).
- Arah memburuk mengikuti tanda pada `../../kode-inti/parameter-indeks.json`:
  - `infl` (`diff(4)`): memburuk jika naik (`+1`).
  - `pdb` (`diff(4)`): memburuk jika turun (`-1`).
  - `kurs` (`diff(1)`): memburuk jika naik (`+1`).
  - `bunga` (`level`): memburuk jika naik (`+1`).
  - `index` (`gabungan`): memburuk jika naik (`+1`).
  - `kredit` (`diff(4)`): tanda diperdebatkan (`K07`, `A04`), jadi kedua arah dilaporkan: `turun` (`-1`, sesuai parameter terkunci) dan `naik` (`+1`, sensitivitas).
  - `reer` (`diff(1)`): tidak memiliki tanda terkunci, jadi kedua arah dilaporkan: `turun` (`-1`) dan `naik` (`+1`).
- Baris tambahan jebakan level kurs:
  - `kurs_kumulatif` (`kumulatif_diff1`): jumlah kumulatif `kurs` sejak `1991Q1`, memburuk jika naik (`+1`), dilabeli jelas sebagai baris tambahan (`tambahan = ya`).
  - Alasan: `kurs` dan `reer` adalah perubahan log triwulanan (`diff(1)`), sehingga dapat tampak pulih padahal level rupiah tidak pernah kembali.
- Ketidaksebandingan antar kelompok transformasi:
  - `kurs` dan `reer` adalah perubahan 1 triwulan (`diff(1)`).
  - `infl`, `pdb`, dan `kredit` adalah perubahan 4 triwulan tahunan (`diff(4)`) yang membawa efek basis 4 triwulan sebelum lonjakan hilang dari hitungan.
  - `bunga` adalah tingkat (`level`).
  - Durasi pemulihan tidak dapat dibandingkan lintas kelompok transformasi tersebut. Dilarang memeringkat kecepatan pulih antar indikator lintas kelompok ini.

### 2. Titik awal shock
- Empat shock yang dapat dihitung (tanggal awal dari `EPS` pada `../../kode-inti/core.py`):
  - `1997Q3` (jendela `EPS` `1997Q3-1999Q4`)
  - `2008Q3` (jendela `EPS` `2008Q3-2009Q4`)
  - `2013Q3` (jendela `EPS` `2013Q3-2015Q4`)
  - `2020Q1` (jendela `EPS` `2020Q1-2021Q4`)
- Shock kelima (`2026`) dilaporkan sebagai `tidak_dapat_dihitung` karena data inti berhenti pada `2025Q4` dan arsip 2026 (`../../kode-inti/arsip/`) wajib tetap tertutup.

### 3. Baseline sebelum shock
- Baseline utama: rata-rata `8` triwulan tepat sebelum triwulan awal shock (`[t0 - 8, t0 - 1]`).
- Diulang dengan jendela `4` triwulan (`[t0 - 4, t0 - 1]`) dan `12` triwulan (`[t0 - 12, t0 - 1]`).
- Toleransi numerik titik-ambang IEEE-754 ditetapkan `1e-12`:
  - Lebih buruk dari baseline: `tanda * (x_t - baseline) > 1e-12`.
  - Sama atau lebih baik dari baseline: `tanda * (x_t - baseline) <= 1e-12`.
- Uji anti-bocor: mengubah nilai dari `t0` ke depan menjadi `9999999.0` tidak boleh mengubah nilai baseline sama sekali.

### 4. Jam pemulihan (clock)
- Cari triwulan pertama yang lebih buruk dari baseline (`tw`) pada jendela `[t0, min(t0 + 4, 2025Q4)]`.
- Jika tidak ada triwulan yang lebih buruk pada jendela itu, laporkan status `tidak_memburuk` (`did not worsen`), bukan angka nol.
- Jika ada `tw`, triwulan pemulihan (`tr`) adalah triwulan pertama dari `2` triwulan berturut-turut setelah `tw` (`tr >= tw + 1` dan `tr + 1 <= 2025Q4`) yang nilainya sama atau lebih baik dari baseline.
- Laporkan dua hitungan durasi:
  - `durasi_dari_awal_shock = tr - t0` (triwulan sejak awal shock).
  - `durasi_dari_pertama_memburuk = tr - tw` (triwulan sejak pertama kali memburuk).

### 5. Penyensoran dan tumpang-tindih shock berikutnya
- Jika belum ditemukan `2` triwulan berturut-turut yang sama atau lebih baik dari baseline sampai `2025Q4`, laporkan status `tersensor` beserta durasi minimum yang mungkin:
  - Bila `tw < 2025Q4` dan nilai `2025Q4` sudah sama atau lebih baik dari baseline (`2025Q4` masih mungkin menjadi awal 2 triwulan pulih jika `2026Q1` mengonfirmasi): `durasi_min_dari_awal = 2025Q4 - t0`, `durasi_min_dari_memburuk = 2025Q4 - tw`.
  - Bila `2025Q4` masih lebih buruk dari baseline atau `tw == 2025Q4`: `durasi_min_dari_awal = 2025Q4 - t0 + 1`, `durasi_min_dari_memburuk = 2025Q4 - tw + 1`.
- Penanda shock berikutnya (`lewat_shock_berikutnya`):
  - Pasangan shock berikutnya: `1997Q3 -> 2008Q3`, `2008Q3 -> 2013Q3`, `2013Q3 -> 2020Q1`. Untuk `2020Q1` dan `2026`, nilainya `tidak_berlaku`.
  - Tandai `ya` jika pemulihan (`tr`) jatuh pada atau setelah awal shock terdaftar berikutnya, atau jika episode `tersensor` bertahan melewati awal shock terdaftar berikutnya (`2025Q4 >= t_berikut`). Tandai `tidak` jika `pulih` sebelum `t_berikut`. Tandai `tidak_berlaku` jika `tidak_memburuk`.

### 6. Kerapuhan antar baseline (`rapuh`)
- Untuk setiap pasangan `(shock, seri, arah)`, tandai `rapuh = ya` jika salah satu syarat terpenuhi:
  - Ketiga baseline (`4`, `8`, `12` triwulan) berbeda status (`tidak_memburuk`, `pulih`, `tersensor`).
  - Ketiganya berstatus `pulih`, tetapi selisih durasi maksimum dan minimum melampaui `4` triwulan (baik diukur sejak awal shock maupun sejak pertama memburuk).
- Selain itu tandai `rapuh = tidak`.

### 7. Plasebo deskriptif (tiga kolam dan aturan putusan terkunci)
- Jalankan aturan yang sama pada seluruh kuartal awal yang memiliki minimal `12` triwulan sebelumnya (`>= 1994Q1`) di luar keempat jendela `EPS`:
  1. `literal` (`N = 94`): seluruh triwulan `>= 1994Q1` di luar `EPS`.
  2. `bersih` (`N = 72`): kolam `literal` dikurangi `16` triwulan pra-shock (`[t0 - 4, t0 - 1]` sebelum `1997Q3`, `2008Q3`, `2013Q3`, `2020Q1`) yang jendela `[q, q+4]`-nya menyentuh shock, serta dikurangi `6` triwulan akhir sampel (`2024Q3-2025Q4`) yang tidak memiliki `6` triwulan lanjutan (`4` pemburukan + `2` pemulihan).
  3. `ketat` (`N = 56 / 40 / 28` untuk baseline `4 / 8 / 12` triwulan): kolam `bersih` dikurangi triwulan awal yang jendela baseline `[q - B, q - 1]`-nya tumpang-tindih dengan salah satu jendela `EPS`.
- Skrip wajib memeriksa dengan `assert` bahwa jumlah kuartal pada ketiga kolam tepat `94`, `16`, `6`, `72`, `56`, `40`, dan `28`; bila berbeda, skrip harus langsung berhenti.
- Ringkasan tiap kolam (durasi dari awal shock):
  - Laporkan proporsi triwulan awal yang memburuk.
  - Hitung kuantil Kaplan-Meier waktu-diskrit untuk median (`p50`) dan persentil ke-90 (`p90`):
    - **Tak-bersyarat:** `tidak_memburuk` dicatat sebagai kejadian pada `k = 0` (di bawah `1` triwulan), `pulih` sebagai kejadian pada `k = durasi_dari_awal_shock`, dan `tersensor` sebagai sensor kanan pada `k = durasi_min_dari_awal - 1`. Jika kuantil jatuh di `k = 0`, laporkan `tidak_memburuk`. Jika fungsi bertahan hidup tetap di atas `0,50` (untuk `p50`) atau `0,10` (untuk `p90`), laporkan `tersensor`.
    - **Bersyarat:** dihitung khusus di antara kuartal awal yang memburuk (`k >= 1`) dengan aturan himpunan berisiko yang sama.
  - Laporkan posisi deskriptif tiap shock pada kolam `ketat` sebagai proporsi kuartal plasebo yang pulih lebih cepat daripada durasi shock tersebut (berdasarkan kurva Kaplan-Meier tak-bersyarat).
- Aturan putusan utama (dievaluasi pada baseline `8` triwulan, durasi dari awal shock, dan kuantil `p90` Kaplan-Meier tak-bersyarat):
  - `biasa`: shock `tidak_memburuk`, atau shock `pulih` dengan durasi `<= p90`.
  - `tidak_biasa`: `p90` terdefinisi dan (`pulih` dengan durasi `> p90`, atau `tersensor` dengan durasi minimum `> p90`).
  - `belum_dapat_diputuskan`: kondisi lain, termasuk jika `p90` tidak terdefinisi (`tersensor`) pada shock yang memburuk, atau jika shock `tersensor` dengan durasi minimum `<= p90`.
  - Putusan dilaporkan untuk ketiga kolam (`ketat`, `bersih`, `literal`). Jika ketiga kolam tidak sepakat, `putusan_keseluruhan` adalah `belum_dapat_diputuskan`.
- Sifat plasebo: murni deskriptif. Kuartal-kuartal awal yang bertetangga saling berbagi sebagian besar data, sehingga `N = 40` jauh lebih kecil daripada `40` kasus yang saling bebas. Tidak ada nilai-p atau klaim signifikansi statistik.

## Larangan dan batas klaim
- Tidak ada klaim sebab-akibat.
- Tidak menyebut indeks 1.0 sebagai ukuran stres keuangan.
- Tidak membuat sumber, kutipan, atau angka baru.
- Tidak memodifikasi file terkunci atau membuka arsip 2026.
- Jika suatu aturan ternyata tidak dapat dijalankan setelah hasil diperiksa, perubahan beserta alasannya dicatat di bagian bawah dokumen ini dan keluaran asli tetap disimpan.

## Keluaran wajib
- Skrip tunggal yang dapat dijalankan ulang: `hitung_b14.py` (dijalankan dua kali terpisah di Google Colab CPU dengan bukti SHA-256 identik).
- Tabel hasil lengkap (`150` baris = `5` shock x `10` seri-arah x `3` baseline): `pemulihan-b14.csv`.
- Laporan ringkas dalam Bahasa Indonesia sederhana: `hasil.md`.
