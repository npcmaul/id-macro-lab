# B05. Rencana pemisahan konsep tanda kredit dan celah kredit-terhadap-PDB

Ditulis pada 26 Desember 2026 sebelum pengunduhan data FRED, sebelum pembuatan skrip perhitungan, dan sebelum hasil empiris apa pun dilihat.
Status dokumen: terkunci sebelum jalan pertama di Google Colab CPU.
Batas peran: sesi pembangun hanya menulis folder `eksplorasi/B05/` dan satu entri rencana di `../../agen/log-sesi.md`. Audit mandiri dilarang; `audit.md`, `klaim.csv`, `riset-lanjutan.csv`, `temuan-audit.csv`, `kunci.json`, file terkunci, dan `../../kode-inti/arsip/` tidak disentuh. B07 belum dimulai.

## Tujuan dan dua konsep terpisah
B05 menyelesaikan temuan `A04`/`K07` dan `A17`/`K17` (audit B14): lama pulih indeks 1.0 sangat bergantung pada tanda kredit (`29` lawan `7` triwulan setelah `1997Q3`; belum pulih lawan `5` triwulan setelah `2020Q1`).
Dua ukuran dipisahkan secara tegas:

1. **Tekanan siklus (`cyclical pressure`):** pertumbuhan kredit riil yang melambat atau terkontraksi berarti kondisi makrofinansial kontemporer lebih buruk (`tanda = -1`, sesuai tanda yang sudah terkunci di `indeks-1.0`). Indeks 1.0 tidak diubah dan tidak disebut ukuran stres keuangan.
2. **Penumpukan kerentanan (`vulnerability build-up`):** rasio kredit terhadap PDB yang berada di atas tren jangka panjangnya berarti kerentanan keuangan menumpuk (`celah positif = lebih rentan`). Ukuran ini berdiri sendiri dan tidak dimasukkan ke indeks 1.0.

Apabila sumber teori tidak mendukung satu tanda tunggal untuk semua konsep, hal tersebut dinyatakan apa adanya dan ketiga versi indeks dilaporkan berdampingan.

## Sumber teori yang diperiksa (sebelum hasil dilihat)
Semua tanggal akses: `2026-12-26`. String pencarian lengkap (termasuk hasil kosong/gagal) dicatat di `pencarian.csv`.

### Konsep 1 - Tekanan siklus (pertumbuhan kredit riil melambat = lebih buruk)
1. **Brave dan Butters (2011)**, *Monitoring financial stability: A financial conditions index approach*, Federal Reserve Bank of Chicago *Economic Perspectives* 35(1), hlm. 22-43.
   - URL: `https://www.chicagofed.org/-/media/publications/economic-perspectives/2011/1qtr2011-part2-brave-butters-pdf.pdf`
   - Bagian yang dibaca: Box 2 dan bagian *Systemically important indicators* (PDF hlm. 4-6; hlm. dokumen 25-27).
   - Dukungan: dalam NFCI, ukuran likuiditas dan leverage/kredit umumnya berbobot negatif sehingga kontraksi atau *deleveraging* menandakan memburuknya kondisi keuangan saat ini; penulis sekaligus mencatat bahwa penumpukan leverage cenderung berbalik pada horizon lebih panjang.
2. **Adrian, Boyarchenko, dan Giannone (2016, rev. 2017; terbit *AER* 2019)**, *Vulnerable Growth*, Federal Reserve Bank of New York Staff Report No. 794.
   - URL: `https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr794.pdf`
   - Bagian yang dibaca: Abstrak, Bagian 1, dan Gambar 1 (PDF hlm. 2-4).
   - Dukungan: pengetatan kondisi keuangan (kenaikan NFCI, termasuk *deleveraging* dan pengetatan kredit) berkaitan dengan turunnya rata-rata bersyarat dan memburuknya ekor bawah pertumbuhan PDB riil jangka pendek.
3. **Drehmann, Borio, dan Tsatsaronis (2012)**, *Characterising the financial cycle: don't lose sight of the medium term!*, BIS Working Papers No. 380.
   - URL: `https://www.bis.org/publications/working-paper-380-characterising-financial-cycle-dont-lose-sight-medium-term.pdf`
   - Bagian yang dibaca: Abstrak, Bagian 3.3 Tabel 8, Bagian 4 Tabel 9 (PDF hlm. 3, 21-27).
   - Dukungan: resesi siklus bisnis yang bertepatan dengan fase kontraksi siklus keuangan (kontraksi kredit riil dan harga properti) jauh lebih dalam dan lebih panjang (pasca-1985: `-3,6%` selama `4,6` triwulan dibanding `-1,8%` selama `3,5` triwulan).

### Konsep 2 - Penumpukan kerentanan (rasio kredit-PDB di atas tren = lebih rentan)
1. **Basel Committee on Banking Supervision / BCBS (2010)**, *Guidance for national authorities operating the countercyclical capital buffer*, BIS, Desember 2010 (`bcbs187`).
   - URL: `https://www.bis.org/publications/201012-guidelines-guidance-national-authorities-operating-countercyclical-capital-buffer.pdf`
   - Bagian yang dibaca: Bagian 1-3 dan Lampiran 1 Bagian 1-2(b)-(c) (hlm. dokumen 1-2 dan 8-14; PDF hlm. 7-8 dan 14-20).
   - Dukungan: mendefinisikan `RATIO_t = CREDIT_t / GDP_t * 100%`, tren HP satu sisi dengan `lambda = 400.000`, serta memverifikasi garis acuan `L = 2` poin persentase (penyangga `0%`) dan `H = 10` poin persentase (penyangga maksimum `2,5%`) sebagai panduan awal, bukan aturan mekanis.
2. **Drehmann, Borio, dan Tsatsaronis (2011)**, *Anchoring countercyclical capital buffers: the role of credit aggregates*, BIS Working Papers No. 355.
   - URL: `https://www.bis.org/publications/working-paper-355-anchoring-countercyclical-capital-buffers-role-credit-aggregates.pdf`
   - Bagian yang dibaca: Bagian III.1-III.2 Grafik 2, Bagian IV Tabel 2, Bagian V.1-V.2 Tabel 8 (PDF hlm. 14-19, 24, 29-31).
   - Dukungan: celah kredit-PDB satu sisi (`lambda = 400.000`) berkinerja terbaik sebagai indikator tunggal untuk fase penumpukan kerentanan (Tabel 2), sementara pertumbuhan kredit riil jatuh saat krisis/fase pelepasan (Grafik 2) sehingga menjelaskan mengapa kedua konsep memakai tanda berbeda.
3. **Catatan kandidat Schularick dan Taylor (2012)**, *Credit Booms Gone Bust: Monetary Policy, Leverage Cycles, and Financial Crises, 1870-2008*, *American Economic Review* 102(2), hlm. 1029-1061.
   - URL yang dapat dibuka (abstrak saja): `https://ideas.repec.org/a/aea/aecrev/v102y2012i2p1029-61.html`
   - Status akses: PDF penuh di NBER dan UC Davis mengembalikan HTTP 403 (`2026-12-26`). Abstrak menyatakan bahwa pertumbuhan kredit adalah penanda kuat krisis keuangan. Rincian spesifikasi empiris penuh dalam naskah berstatus: *Belum dapat diverifikasi berdasarkan sumber yang tersedia.*

### Kritik terhadap celah HP dan penerapannya di ekonomi berkembang
1. **Hamilton (2017/2018)**, *Why You Should Never Use the Hodrick-Prescott Filter*, naskah UCSD (revisi Mei 2017; terbit *Review of Economics and Statistics* 100(5), hlm. 831-843).
   - URL: `https://econweb.ucsd.edu/~jhamilto/hp.pdf`
   - Bagian yang dibaca: Abstrak, Bagian 2-3.3 (termasuk 3.2 HP satu sisi), Bagian 4-4.3 persamaan (22), Gambar 4 (PDF hlm. 1-12, 16-19, 44).
   - Kritik: filter HP dua sisi maupun satu sisi menghasilkan dinamika siklis palsu, masalah ujung sampel, dan parameter `lambda` yang arbitrer; menyarankan proyeksi linier atau perubahan multi-periode `y_{t+h} - y_t` sebagai pembanding.
2. **Gersl dan Seidler (2012)**, *Excessive Credit Growth and Countercyclical Capital Buffers in Basel III: An Empirical Evidence from Central and East European Countries*, *Acta VSFS* 6(2), hlm. 91-119 (MPRA Paper 43689).
   - URL: `https://mpra.ub.uni-muenchen.de/43689/1/MPRA_paper_43689.pdf`
   - Bagian yang dibaca: Abstrak, Pendahuluan, Bagian 2 (PDF hlm. 2-3, 8-13).
   - Kritik: celah HP Basel kurang cocok untuk ekonomi berkembang/konvergen karena proses pendalaman keuangan struktural (*financial deepening*), kepekaan terhadap panjang sampel dan periode krisis sebelumnya, serta bias ujung sampel.
3. **Edge dan Meisenzahl (2011)**, *The unreliability of credit-to-GDP ratio gaps in real-time: Implications for countercyclical capital buffers*, Federal Reserve Board FEDS 2011-37 (terbit *IJCB* Des 2011).
   - URL: `https://www.federalreserve.gov/pubs/feds/2011/201137/201137pap.pdf`
   - Bagian yang dibaca: Abstrak, Bagian 1, Bagian 6 (PDF hlm. 2-4, 21).
   - Kritik: revisi ex-post celah kredit-PDB sangat besar (sebanding dengan nilai celahnya sendiri), terutama akibat ketidakstabilan tren ujung sampel secara *real-time*, sehingga rawan memicu alarm palsu.
4. **Drehmann dan Tsatsaronis (2014)**, *The credit-to-GDP gap and countercyclical capital buffers: questions and answers*, *BIS Quarterly Review*, Maret 2014.
   - URL: `https://www.bis.org/publications/credit-gdp-gap-and-countercyclical-capital-buffers-questions-and-answers_0.pdf`
   - Bagian yang dibaca: Pendahuluan, Tabel 1, bagian EME, Grafik 5 (*The Indonesian experience*) (PDF hlm. 1-4, 10-12, 14-16).
   - Kritik/peringatan: kinerja EME lebih lemah daripada ekonomi maju; patahan statistik `10` poin persentase mendistorsi celah lebih dari `20` tahun; dan krisis Asia 1997-1998 di Indonesia (pinjaman valas, depresiasi cepat, gagal bayar) mendistorsi celah kredit-PDB sekitar `10` tahun.

## Aturan tetap A sampai G (tidak boleh diubah setelah hasil dilihat)

### A. Data dan batas tanggal
- Data inti terkunci: `../../kode-inti/data-inti-1991-2025.csv`, `../../kode-inti/indeks-1.0.csv`, dan `../../kode-inti/parameter-indeks.json`.
- Unduhan BIS lewat FRED dengan batas tanggal `coed=2025-12-31` agar tidak ada data `2026` yang diambil (dieksekusi di Google Colab CPU):
  - Rasio kredit-terhadap-PDB: `https://fred.stlouisfed.org/graph/fredgraph.csv?id=QIDPAM770A&coed=2025-12-31`
  - Kredit nominal: `https://fred.stlouisfed.org/graph/fredgraph.csv?id=CRDQIDAPABIS&coed=2025-12-31`
- Simpan berkas mentah (`QIDPAM770A.csv`, `CRDQIDAPABIS.csv`), URL lengkap, waktu akses UTC, dan SHA-256 pada `unduhan-fred.json`.
- Pemeriksaan paksa (`assert`): tepat `200` triwulan berurutan `1976Q1-2025Q4`, tanpa celah, tanpa baris tahun `>= 2026`, semua nilai `> 0`, median `QIDPAM770A` berada di rentang poin persentase `10..200`.
- `../../kode-inti/arsip/` dilarang dibuka.

### B. Celah utama (HP satu sisi, `lambda = 400.000`)
- Hitung `gap_hp(t) = R(t) - trend_hp_1sisi(t)` dengan filter Hodrick-Prescott satu sisi (`lambda = 400000.0`) menggunakan seluruh data yang tersedia hanya dari `1976Q1` sampai `t`.
- Laporkan periode `1991Q1-2025Q4` (`140` triwulan; awal `1991Q1` sudah memiliki `60` triwulan / `15` tahun sejarah sejak `1976Q1`).
- Uji sistem linier: pastikan residu maksimum `|(A * tau - y)_i| < 1e-7` pada setiap triwulan yang dilaporkan.
- Bukti anti-bocor (`no look-ahead`): untuk setiap triwulan `t` pada `1991Q1-2025Q4`, ubah seluruh nilai setelah `t` menjadi `9999999.0` dan `-9999999.0` (serta tambahkan data palsu `2026Q1-2026Q4` untuk `2025Q4`), lalu `assert` nilai `gap_hp(t)` identik bit-demi-bit (`==`).

### C. Ukuran ketahanan kedua (perubahan 20 triwulan)
- Hitung `delta20(t) = R(t) - R(t - 20)` untuk `1991Q1-2025Q4` (`R` tersedia sejak `1976Q1`).
- Laporkan seluruh triwulan di mana arah `delta20` bertentangan dengan `gap_hp`:
  - Definisi utama (beda tanda terhadap nol): `gap_hp(t) * delta20(t) < 0` (atau salah satu tepat nol dan lainnya tidak nol).
  - Kolom pendamping (beda arah gerak antar-triwulan): `diff1(gap_hp(t)) * diff1(delta20(t)) < 0`.

### D. Garis acuan Basel
- Garis acuan tetap `2` dan `10` poin persentase (diverifikasi langsung di BCBS 2010 Lampiran 1 hlm. 14 / PDF hlm. 20: `L = 2`, `H = 10`).
- Tidak boleh diubah atau disetel setelah melihat hasil.

### E. Uji deskriptif (tanpa nilai-p, tanpa prediksi, tanpa klaim sebab-akibat)
1. **Korelasi:** Pearson dan Spearman antara pertumbuhan kredit riil (`kredit`) dan `gap_hp` (plus `delta20` sebagai pendamping), pada sampel penuh (`1991Q1-2025Q4`, `N = 140`) dan tanpa `1997Q3-1999Q4` (`N = 130`).
2. **Pra-shock dan alarm palsu:** ringkas `gap_hp` (nilai awal, akhir, min, maks, jumlah triwulan `> 2` dan `> 10`) pada `12` triwulan sebelum setiap awal shock (`[t0 - 12, t0 - 1]`: `1994Q3-1997Q2`, `2005Q3-2008Q2`, `2010Q3-2013Q2`, `2017Q1-2019Q4`), berdampingan dengan pangsa SELURUH triwulan (`N = 140`), pangsa di dalam jendela pra-shock (`N = 48`), dan pangsa di luar jendela pra-shock (`N = 92`) di atas `2` dan `10` poin persentase.
3. **Tiga versi indeks:** memakai `rata_rata` dan `simpangan_baku` terkunci dari `parameter-indeks.json`:
   - `terkunci`: seri `indeks-1.0.csv` (bobot `0,2` untuk `infl`, `pdb`, `kurs`, `kredit`, `bunga` dengan `tanda['kredit'] = -1.0`; lakukan cek silang terhadap rumus tak-dibulatkan dari `parameter-indeks.json`).
   - `tanda_kredit_dibalik`: bobot `0,2` untuk 5 indikator dengan `tanda['kredit'] = +1.0`.
   - `tanpa_kredit`: bobot sama `0,25` untuk 4 indikator lain (`infl`, `pdb`, `kurs`, `bunga`).
   Untuk `1997Q3-1999Q4` dan `2020Q1-2021Q4`: triwulan puncak, nilai puncak, rata-rata jendela, dan lama pulih aturan B14 (`eval_spell`, toleransi `1e-12`, penanda `rapuh`) pada baseline `4`, `8`, dan `12` triwulan. Laporkan juga `10` triwulan tertinggi sejak `2003Q1` (`2003Q1-2025Q4`) dan jumlah irisan tiap versi dengan versi terkunci.
4. **Kesimpulan studi kasus yang diuji (dikunci sebelum hasil dilihat):**
   - `C1`: nilai puncak `1997Q3-1999Q4` lebih tinggi daripada nilai puncak `2020Q1-2021Q4`.
   - `C2`: rata-rata jendela `1997Q3-1999Q4` lebih tinggi daripada rata-rata jendela `2020Q1-2021Q4`.
   - `C3a`: triwulan puncak `1997Q3-1999Q4` sama persis dengan versi terkunci.
   - `C3b`: triwulan puncak `2020Q1-2021Q4` sama persis dengan versi terkunci.
   - `C4`: pada baseline `8` triwulan, lama pulih setelah `1997Q3` lebih dari `12` triwulan (`durasi > 12` atau tersensor `>= m > 12`).
   - `C5`: pada baseline `8` triwulan, kondisi setelah `2020Q1` belum pulih sampai `2025Q4` (`status == 'tersensor'`).
   - `C6`: pada ketiga baseline (`4`, `8`, `12` triwulan), lama pulih `1997Q3` pasti lebih lama daripada `2020Q1` (bila ada status tersensor sehingga urutan tidak pasti, dicatat tidak pasti/gagal).
   - `C7`: lama pulih indeks tidak rapuh antar-baseline (`rapuh == 'tidak'` menurut aturan B14) baik pada `1997Q3` maupun `2020Q1`.
   - `C8`: sedikitnya `8` dari `10` triwulan tertinggi sejak `2003Q1` sama dengan versi terkunci (`irisan >= 8`).

### F. Cek penyebut (kredit nominal lawan PDB tersirat)
- Dari rasio `R_t` (`QIDPAM770A`, persen) dan kredit nominal `C_t` (`CRDQIDAPABIS`, miliar rupiah), bentuk PDB nominal tahunan tersirat `Y_t = 100 * C_t / R_t`.
- Pecah perubahan rasio `Delta R = R_b - R_a` menjadi bagian kredit dan bagian PDB tanpa residu (galat `< 1e-9`):
  - Metode utama LMDI: `bagian_kredit = L(R_b, R_a) * ln(C_b / C_a)` dan `bagian_pdb = -L(R_b, R_a) * ln(Y_b / Y_a)`, dengan `L(a, b) = (a - b) / (ln(a) - ln(b))` (atau `a` bila `a == b`).
  - Cek silang titik tengah Shapley: `bagian_kredit = 100 * (C_b - C_a) * 0,5 * (1/Y_a + 1/Y_b)` dan `bagian_pdb = 100 * 0,5 * (C_a + C_b) * (1/Y_b - 1/Y_a)`.
- Jendela yang dipecah: `1997Q3-1999Q4` (jangkar pra-shock `1997Q2`) dan `2020Q1-2021Q4` (jangkar pra-shock `2019Q4`), mencakup `pra -> puncak rasio`, `puncak rasio -> akhir`, `pra -> akhir`, `awal -> akhir`, dan setiap transisi antar-triwulan di dalam jendela, didampingi `kurs` kumulatif, `infl`, `pdb`, dan `kredit`.

### G. Cek revisi dan lompatan data
- Catat nilai `CRDQIDAPABIS` pada `2025Q4` (dibanding catatan revisi `9.665` ke `12.117` triliun rupiah antara rilis Juni dan Desember 2026).
- Pindai seluruh `1976Q2-2025Q4` untuk lompatan satu triwulan pada `diff1(ln C_t)`, `diff1(R_t)`, dan `diff1(ln Y_t)`. Tandai outlier di luar krisis `1997Q3-1999Q4` memakai aturan `|x - median| > 3 * 1,4826 * MAD` dan catat `10` lompatan absolut terbesar pada tiap seri.
- Uji konsistensi vintage terhadap `data-inti-1991-2025.csv`: hitung selisih `|(kredit + infl) - diff4(ln C_t) * 100|` pada `1991Q1-2025Q4`.
- Uji kepekaan dampak lompatan non-`1997Q3-1999Q4` yang terdeteksi (beserta jendela propagasinya: `+3Q` untuk `kredit`, `+19Q` untuk `delta20`, dan `>= t_lompat` untuk HP satu sisi) terhadap hasil E.1, E.2, E.3, E.4, dan F, baik dengan mengeluarkan triwulan terdampak maupun dengan penyambungan penyesuaian lompatan diskret pada `ln C_t` dan `R_t`.

## Larangan dan batas klaim
- Tidak ada nilai-p, klaim signifikansi, prediksi, atau sebab-akibat.
- Tidak menyebut indeks 1.0 sebagai ukuran stres keuangan.
- Tidak menurunkan atau menyetel ambang setelah melihat hasil.
- Tidak membuka `kode-inti/arsip/` atau menjalankan `periksa.py --kunci`.
- Komputasi dan unduhan FRED dilakukan di Google Colab CPU dua kali dengan hash keluaran identik dan nol sesi tersisa.

## Keluaran wajib di `eksplorasi/B05/`
- `rencana.md` (dikunci sebelum hasil), `pencarian.csv`, `hitung_b05.py`.
- Unduhan mentah berbatas tanggal dan metadata hash: `QIDPAM770A.csv`, `CRDQIDAPABIS.csv`, `unduhan-fred.json`.
- Lima CSV hasil deterministik: `celah-kredit-b05.csv`, `korelasi-dan-ambang-b05.csv`, `tiga-versi-indeks-b05.csv`, `dekomposisi-penyebut-b05.csv`, `revisi-lompatan-b05.csv`.
- Laporan ringkas dalam Bahasa Indonesia sederhana: `hasil.md`.
