# B07. Rencana uji ketahanan kesimpulan studi kasus terhadap tiga ukuran suku bunga

Ditulis pada 26 Desember 2026 sebelum pembuatan skrip perhitungan B07 dan sebelum menjalankan komputasi B07 apa pun.
Waktu kunci awal (UTC): `2026-12-25T22:56:19Z`.
Status dokumen: terkunci sebelum jalan pertama di Google Colab CPU.
Batas peran: sesi pembangun hanya menulis folder `eksplorasi/B07/`, tiga perbaikan redaksi yang diminta pada `eksplorasi/B05/hasil.md` (tanpa mengubah angka), dan satu entri rencana di `../../agen/log-sesi.md`. Audit mandiri dilarang; `audit.md`, `klaim.csv`, `riset-lanjutan.csv`, `temuan-audit.csv`, `kunci.json`, file terkunci, dan `../../kode-inti/arsip/` tidak disentuh.

## Pengungkapan terbuka: bukan uji buta
Sebelum rencana ini ditulis, hasil `../../kode-inti/c7.py` dan `../../kode-inti/hasil-serangan-indeks.txt` (serta baris `A05` di `../../agen/temuan-audit.csv`) **sudah diketahui**:
- Ukuran **selisih** (`bunga` dikurangi rata-rata bergulir 20 triwulan): korelasi Spearman `0,76` (sampel penuh), `0,70` (tanpa `1997-1999`), `0,75` (sejak `2003Q1`), dan `9` dari `10` puncak sejak `2003Q1` sama dengan versi tingkat.
- Ukuran **bunga riil** (`bunga` dikurangi `infl`): korelasi Spearman `0,84` (sampel penuh), `0,80` (tanpa `1997-1999`), `0,72` (sejak `2003Q1`), dan `6` dari `10` puncak sejak `2003Q1` sama dengan versi tingkat.
- Rata-rata 5 tahun indeks versi tingkat sudah tercatat di `hasil-serangan-indeks.txt`.

Oleh karena itu, **B07 bukan uji buta**.
Rencana ini mengunci definisi kesimpulan `K1-K6`, aturan pemulihan, uji samping pembakuan, dan aturan putusan sebelum menghitung waktu pulih B07, rata-rata/puncak jendela untuk selisih dan bunga riil, dampak pembakuan, kontribusi bunga per 5 tahun, serta tabel sensitivitas 9 versi.

## Aturan terkunci A sampai H (tidak boleh diubah setelah hasil dilihat)

### A. Data
- Hanya memakai `../../kode-inti/data-inti-1991-2025.csv` (`1991Q1-2025Q4`, `N = 140` triwulan lengkap tanpa celah).
- Baca-saja untuk verifikasi silang: `../../kode-inti/indeks-1.0.csv` dan `../../kode-inti/parameter-indeks.json`.
- `../../kode-inti/arsip/` dan seluruh data tahun `2026` tetap tertutup.
- `indeks-1.0` tetap tidak diubah.

### B. Tiga ukuran suku bunga (definisi persis seperti `c7.py`)
1. `tingkat`: `bunga` (`1991Q1-2025Q4`, `N = 140`).
2. `selisih`: `bunga - rolling_mean(bunga, window=20, min_periods=8)`. Tujuh triwulan pertama yang bernilai kosong (`1991Q1-1992Q3`) dibuang (`Y.dropna()`), menyisakan `1992Q4-2025Q4` (`N = 133`).
3. `riil`: `bunga - infl` (`1991Q1-2025Q4`, `N = 140`).

Tanda indikator tetap memakai tanda terkunci: `infl = +1`, `pdb = -1`, `kurs = +1`, `kredit = -1`, `bunga = +1`, dengan bobot sama `0,2`.
Setiap versi dibakukan memakai rata-rata dan simpangan baku populasi (`ddof=0`) miliknya sendiri pada seluruh baris yang tersedia (`N = 140` untuk `tingkat` dan `riil`; `N = 133` untuk `selisih`), persis seperti `c7.py`.
Versi `tingkat` wajib mereproduksi `../../kode-inti/indeks-1.0.csv` dalam batas pembulatan `4` desimal (`<= 0,00005`).

### C. Uji samping pembakuan (skala tetap untuk empat indikator lain)
Hitung pula `selisih_skala_terkunci` (`1992Q4-2025Q4`, `N = 133`) dan `riil_skala_terkunci` (`1991Q1-2025Q4`, `N = 140`) dengan menjaga empat indikator selain suku bunga (`infl`, `pdb`, `kurs`, `kredit`) pada `rata_rata` dan `simpangan_baku` terkunci di `parameter-indeks.json` (plus cek silang terhadap rata-rata/simpangan baku `1991Q1-2025Q4` tak-dibulatkan), sedangkan hanya ukuran suku bunga baru yang dibakukan memakai rata-rata dan `std(ddof=0)` miliknya sendiri.
Laporkan apakah ada kesimpulan `K1-K6`, lama pulih, atau daftar `10` puncak sejak `2003Q1` yang bergantung pada pilihan pembakuan ini.

### D. Kesimpulan studi kasus (`K1-K6`) dan aturan putusan berhenti
Bandingkan jendela `1997Q3-1999Q4` (awal shock `1997Q3`, `10` triwulan) terhadap `2020Q1-2021Q4` (awal shock `2020Q1`, `8` triwulan).
Aturan pemulihan persis seperti B14 (`eval_spell`, `TOL = 1e-12`, memburuk dalam `[t0, t0 + 4]`, pulih pada triwulan pertama dari `2` triwulan berurutan `<= baseline`, serta aturan `+1` di ujung sampel untuk status tersensor: batas bawah `(n_obs - 1) - t0` bila `2025Q4 <= baseline`, selain itu `(n_obs - 1) - t0 + 1`) pada baseline `4`, `8`, dan `12` triwulan sebelum `t0`.
Penanda `rapuh_antar_baseline` mengikuti B14 (beda status, atau selisih durasi antar-baseline `> 4` triwulan).

Daftar kesimpulan:
- `K1`: nilai puncak `1997Q3-1999Q4` lebih tinggi dari `2020Q1-2021Q4`. **Label wajib: hampir pasti** (berdasar temuan `A25` pada B05, di mana perbandingan puncak hampir selalu benar pada hampir semua pola tanda), sehingga `K1` **tidak** dimasukkan ke syarat putusan utama.
- `K2`: rata-rata aritmetika jendela `1997Q3-1999Q4` lebih tinggi dari `2020Q1-2021Q4` (`ya` / `tidak`).
- `K3a`: triwulan puncak `1997Q3-1999Q4` adalah `1998Q3` (`ya` / `tidak`).
- `K3b`: triwulan puncak `2020Q1-2021Q4` adalah `2020Q2` (`ya` / `tidak`).
- `K4`: lama pulih `1997Q3` pada baseline `8` triwulan lebih dari `12` triwulan (`ya` / `tidak` / `belum_dapat_diputuskan`).
- `K5`: `2020Q1` pada baseline `8` triwulan belum pulih sampai `2025Q4` (`status == 'tersensor'`) (`ya` / `tidak`).
- `K6`: lama pulih `1997Q3` pasti lebih lama daripada `2020Q1` pada ketiga baseline (`4`, `8`, `12` triwulan), bernilai `ya` / `tidak` / `belum_dapat_diputuskan`.

**Aturan putusan (`sama` lawan `berubah`):**
- Putusan **`sama`** HANYA jika `K2`, `K3a`, `K3b`, `K4`, `K5`, dan `K6` masing-masing menghasilkan nilai yang persis sama pada ketiga versi suku bunga (`tingkat`, `selisih`, `riil`).
- Selain itu putusan **`berubah`**: sebutkan kesimpulan mana saja yang berbeda dan laporkan ketiga versi berdampingan sesuai kriteria berhenti B07 pada `riset-lanjutan.csv`.
- Aturan ini tidak boleh dilonggarkan setelah hasil dilihat.

### E. Daftar puncak sejak `2003Q1` dan korelasi peringkat Spearman
- Untuk setiap versi (tiga versi utama dan dua versi uji samping aturan C), laporkan `10` triwulan tertinggi pada `2003Q1-2025Q4` (`N = 92`).
- Hitung jumlah irisan terhadap versi `tingkat`, serta catat persis triwulan mana yang masuk dan triwulan mana yang keluar.
- Hitung korelasi Spearman terhadap versi `tingkat` (disertai Pearson sebagai informasi deskriptif tanpa nilai-p) pada tiga sampel:
  1. Sampel penuh yang tersedia (`N = 140` untuk `riil`; `N = 133` untuk `selisih`).
  2. Tanpa `1997Q3-1999Q4` (`N = 130` untuk `riil`; `N = 123` untuk `selisih`).
  3. Sejak `2003Q1` (`2003Q1-2025Q4`, `N = 92`).

### F. Pertanyaan bias penurunan suku bunga (rata-rata 5 tahunan)
- Kelompokkan per blok `(tahun // 5) * 5` seperti `c7.py`: `1990`, `1995`, `2000`, `2005`, `2010`, `2015`, `2020`, `2025` (laporkan pula rentang dan jumlah triwulan nyata tiap blok, misalnya `1991Q1-1994Q4` = `16` triwulan atau `1992Q4-1994Q4` = `9` triwulan untuk blok `1990`, dan `2025Q1-2025Q4` = `4` triwulan untuk blok `2025`).
- Hitung rata-rata tiap blok untuk: (1) nilai indeks, (2) kontribusi suku bunga (`0,2 * z_bunga`), (3) kontribusi empat indikator lain, dan (4) masing-masing ukuran suku bunga mentah (`tingkat`, `selisih`, `riil`), plus konteks rata-rata `infl`.
- Bersifat deskriptif saja: penurunan suku bunga jangka panjang **bukan bukti bias**.

### G. Sensitivitas 9 versi (di luar putusan)
- Hitung tabel `K1-K6` dan lama pulih `4/8/12` triwulan (`1997Q3` dan `2020Q1`) untuk `3` ukuran suku bunga (`tingkat`, `selisih`, `riil`) x `3` versi kredit (`terkunci`, `tanda_kredit_dibalik`, `tanpa_kredit`).
- Tandai secara eksplisit bahwa tabel 9 versi ini adalah analisis sensitivitas **di luar putusan utama**.
- Laporkan pula apakah pembakuan aturan C mengubah nilai `K1-K6` di dalam tabel 9 versi.

### H. Pengungkapan keterbatasan secara lugas
- `bunga_riil = bunga - infl` memakai **inflasi masa lalu (realisasi tahunan)**, bukan ekspektasi inflasi ke depan; akibatnya, `infl` masuk ke dalam indeks **dua kali dengan tanda berlawanan** (`+0,2 / sigma_infl` langsung dan `-0,2 / sigma_riil` lewat bunga riil). Laporkan simpangan baku dan bobot efektif netonya.
- Pada `bunga_selisih`, lonjakan suku bunga krisis `1998-1999` tetap berada di dalam jendela rata-rata bergulir `20` triwulan hingga `2003Q2-2004Q1`, sehingga menekan nilai `bunga_selisih` menjadi negatif setelah 1998 meskipun tingkat bunga aktual tidak turun secepat itu dibanding periode sebelum krisis.

## Larangan dan batas klaim
- Tidak ada bahasa sebab-akibat, tidak ada nilai-p atau klaim signifikansi, tidak ada pemeringkatan presiden atau kabinet.
- Tidak pernah menyebut indeks 1.0 sebagai ukuran stres keuangan (selalu disebut ukuran kondisi makro).
- Tidak membuat sumber, kutipan, atau angka.
- Tidak mengubah file terkunci, `klaim.csv`, `temuan-audit.csv`, `riset-lanjutan.csv`, atau membuat `audit.md`.
- Tidak menjalankan `periksa.py --kunci`, tidak melakukan commit/push/ganti branch di repositori.
- Komputasi dijalankan dua kali di Google Colab CPU dengan keluaran bit-identik dan nol sesi aktif tersisa. Hentikan seketika bila terjadi galat alokasi Colab (`HTTP 503` / `outcome: 5`, tanpa ulangan buta).

## Keluaran wajib di `eksplorasi/B07/`
- `rencana.md` (dikunci sebelum komputasi)
- `hitung_b07.py` (dapat dijalankan ulang, pustaka standar Python 3.12)
- Lima CSV hasil deterministik:
  1. `seri-indeks-b07.csv`
  2. `kesimpulan-dan-pemulihan-b07.csv`
  3. `puncak-dan-korelasi-b07.csv`
  4. `rerata-5tahun-b07.csv`
  5. `sensitivitas-9versi-b07.csv`
- `hasil.md` (ringkasan lengkap dalam Bahasa Indonesia sederhana, termasuk temuan yang berubah, gagal, dan belum diperiksa)
