# B05. Pemisahan konsep tanda kredit dan celah kredit-terhadap-PDB

Tanggal: 26 Desember 2026.
Status dokumen: hasil pembangun (`@ds`), telah diaudit pada 26 Desember 2026 oleh `@orchestrator` (lihat `audit.md`).
Rencana terkunci sebelum pengunduhan FRED dan sebelum hasil dilihat: `rencana.md` (waktu kunci UTC `2026-12-25T22:36:27Z`, SHA-256 `48cc857cc0c36869f983abcf18bd407edee78389c8511b6be9cda00de1edd879`).

## Ringkasan utama
Sumber teori **tidak mendukung satu tanda kredit tunggal untuk semua konsep**.
Pertumbuhan kredit riil dan celah rasio kredit-terhadap-PDB menjawab dua pertanyaan ekonomi yang berbeda:

1. **Tekanan siklus (`cyclical pressure`):** saat pertumbuhan kredit riil melambat atau turun, kondisi makrofinansial berjalan memburuk (`tanda = -1`, sudah terkunci di `indeks-1.0`). Indeks 1.0 tetap tidak diubah dan **bukan ukuran stres keuangan**.
2. **Penumpukan kerentanan (`vulnerability build-up`):** saat rasio kredit terhadap PDB berada di atas tren jangka panjangnya, kerentanan keuangan menumpuk (`celah positif = lebih rentan`). Ukuran ini berdiri sendiri dan **tidak dimasukkan ke indeks 1.0**.

Dampaknya untuk skripsi (menjawab `A04`/`K07` dan `A17`/`K17` dari audit B14):
- Empat kesimpulan dasar **bertahan di ketiga versi indeks**: puncak `1997Q3-1999Q4` lebih tinggi dari `2020Q1-2021Q4` (`C1`), rata-rata jendela `1997Q3-1999Q4` lebih tinggi dari `2020Q1-2021Q4` (`C2`), triwulan puncak `1998Q3` (`C3a`), dan triwulan puncak `2020Q2` (`C3b`).
- Empat kesimpulan tentang lama pulih dan puncak pasca-2003 **gagal pada versi non-terkunci** (`C4`, `C5`, `C7`, `C8`), sedangkan `C6` **belum dapat diputuskan pada versi terkunci (karena `2020Q1` belum pulih sampai `2025Q4`) dan berlaku pada dua versi lainnya**, bukan kesimpulan yang gagal. Oleh karena itu, lama pulih indeks dan daftar `10` puncak sejak `2003Q1` **wajib dilaporkan berdampingan** untuk ketiga versi, bukan sebagai satu angka tunggal.

## 1. Jawaban per konsep dan sumber teori yang dibuka
Semua sumber di bawah ini diakses pada `2026-12-26`. Seluruh string pencarian (termasuk yang kosong atau gagal dibuka) dicatat lengkap di `pencarian.csv`.

### Konsep 1 - Tekanan siklus (`kredit` turun = kondisi berjalan lebih buruk)
| Sumber | URL dan bagian yang dibaca | Hal yang didukung |
|---|---|---|
| Brave dan Butters (2011), *Monitoring financial stability: A financial conditions index approach*, FRB Chicago *Economic Perspectives* 35(1), hlm. 22-43 | `https://www.chicagofed.org/-/media/publications/economic-perspectives/2011/1qtr2011-part2-brave-butters-pdf.pdf` (Box 2 dan *Systemically important indicators*, PDF hlm. 4-6 / hlm. 25-27) | Dalam NFCI, likuiditas dan *leverage*/kredit umumnya berbobot negatif sehingga kontraksi kredit menandakan kondisi keuangan saat ini memburuk; penulis juga mencatat penumpukan *leverage* cenderung berbalik pada horizon lebih panjang. |
| Adrian, Boyarchenko, dan Giannone (2016, rev. 2017; *AER* 2019), *Vulnerable Growth*, FRBNY Staff Report No. 794 | `https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr794.pdf` (Abstrak, Bagian 1, Gambar 1, PDF hlm. 2-4) | Pengetatan kondisi keuangan (kenaikan NFCI yang mencakup *deleveraging* dan pengetatan kredit) berkaitan dengan turunnya rata-rata bersyarat dan memburuknya ekor bawah pertumbuhan PDB riil jangka pendek. |
| Drehmann, Borio, dan Tsatsaronis (2012), *Characterising the financial cycle: don't lose sight of the medium term!*, BIS Working Papers No. 380 | `https://www.bis.org/publications/working-paper-380-characterising-financial-cycle-dont-lose-sight-medium-term.pdf` (Abstrak, Bagian 3.3 Tabel 8, Bagian 4 Tabel 9, PDF hlm. 3, 21-27) | Resesi siklus bisnis yang bersamaan dengan kontraksi siklus keuangan (kredit dan harga properti) lebih dalam dan lebih panjang (pasca-1985: `-3,6%` selama `4,6` triwulan vs `-1,8%` selama `3,5` triwulan). |

### Konsep 2 - Penumpukan kerentanan (rasio kredit-PDB di atas tren = lebih rentan)
| Sumber | URL dan bagian yang dibaca | Hal yang didukung |
|---|---|---|
| BCBS (2010), *Guidance for national authorities operating the countercyclical capital buffer*, BIS (`bcbs187`) | `https://www.bis.org/publications/201012-guidelines-guidance-national-authorities-operating-countercyclical-capital-buffer.pdf` (Bagian 1-3 dan Lampiran 1 Bagian 1-2(b)-(c), hlm. 1-2, 8-14 / PDF hlm. 7-8, 14-20) | Mendefinisikan `RATIO_t = CREDIT_t / GDP_t * 100%`, tren HP satu sisi `lambda = 400.000`, serta memverifikasi garis acuan `L = 2` poin persentase (penyangga `0%`) dan `H = 10` poin persentase (penyangga maksimum `2,5%`) sebagai panduan awal, bukan aturan mekanis. |
| Drehmann, Borio, dan Tsatsaronis (2011), *Anchoring countercyclical capital buffers: the role of credit aggregates*, BIS Working Papers No. 355 | `https://www.bis.org/publications/working-paper-355-anchoring-countercyclical-capital-buffers-role-credit-aggregates.pdf` (Bagian III.1-III.2 Grafik 2, Bagian IV Tabel 2, Bagian V.1-V.2 Tabel 8, PDF hlm. 14-19, 24, 29-31) | Celah kredit-PDB satu sisi (`lambda = 400.000`) berkinerja terbaik sebagai indikator tunggal untuk fase penumpukan kerentanan (Tabel 2), sementara pertumbuhan kredit riil turun pada fase krisis/pelepasan (Grafik 2), sehingga kedua konsep memakai tanda berbeda. |
| Catatan kandidat: Schularick dan Taylor (2012), *Credit Booms Gone Bust*, *AER* 102(2), hlm. 1029-1061 | Hanya abstrak terbuka di `https://ideas.repec.org/a/aea/aecrev/v102y2012i2p1029-61.html`; PDF NBER dan UC Davis HTTP 403 | Abstrak menyebut pertumbuhan kredit sebagai penanda kuat krisis keuangan. Rincian spesifikasi penuh di dalam naskah: **Belum dapat diverifikasi berdasarkan sumber yang tersedia.** |

### Kritik terhadap celah HP dan ekonomi berkembang
| Sumber | URL dan bagian yang dibaca | Kritik utama |
|---|---|---|
| Hamilton (2017/2018), *Why You Should Never Use the Hodrick-Prescott Filter*, naskah UCSD (*REStat* 100(5):831-843) | `https://econweb.ucsd.edu/~jhamilto/hp.pdf` (Abstrak, Bagian 2-3.3 termasuk 3.2 HP satu sisi, Bagian 4-4.3 pers. 22, Gambar 4, PDF hlm. 1-12, 16-19, 44) | Filter HP dua sisi dan satu sisi menciptakan dinamika siklis palsu, masalah ujung sampel, dan `lambda` yang arbitrer; menyarankan proyeksi linier atau perubahan multi-periode `y_{t+h} - y_t`. |
| Gersl dan Seidler (2012), *Excessive Credit Growth and Countercyclical Capital Buffers in Basel III*, *Acta VSFS* 6(2):91-119 (MPRA 43689) | `https://mpra.ub.uni-muenchen.de/43689/1/MPRA_paper_43689.pdf` (Abstrak, Pendahuluan, Bagian 2, PDF hlm. 2-3, 8-13) | Celah HP Basel rawan keliru pada ekonomi berkembang/konvergen karena pendalaman keuangan struktural (*financial deepening*), panjang sampel, krisis masa lalu, dan bias ujung sampel. |
| Edge dan Meisenzahl (2011), *The unreliability of credit-to-GDP ratio gaps in real-time*, FRB FEDS 2011-37 | `https://www.federalreserve.gov/pubs/feds/2011/201137/201137pap.pdf` (Abstrak, Bagian 1, Bagian 6, PDF hlm. 2-4, 21) | Revisi ex-post celah kredit-PDB sebanding dengan nilai celahnya sendiri akibat ketidakstabilan tren ujung sampel *real-time*, sehingga memicu alarm palsu. |
| Drehmann dan Tsatsaronis (2014), *The credit-to-GDP gap and countercyclical capital buffers: questions and answers*, *BIS Quarterly Review* Maret 2014 | `https://www.bis.org/publications/credit-gdp-gap-and-countercyclical-capital-buffers-questions-and-answers_0.pdf` (Pendahuluan, Tabel 1, bagian EME, Grafik 5 *The Indonesian experience*, PDF hlm. 1-4, 10-12, 14-16) | Kinerja di EME lebih lemah daripada ekonomi maju; patahan statistik `10` pp mendistorsi celah lebih dari `20` tahun; dan krisis Asia 1997-1998 di Indonesia (pinjaman valas, depresiasi cepat, gagal bayar) mendistorsi celah sekitar `10` tahun. |

Sumber lain yang sempat dicari tetapi tidak berhasil dibuka (tidak dikutip sebagai bukti yang dibuka): Repullo dan Saurina (2011, koneksi CEMFI gagal), Claessens, Kose, dan Terrones (2011, IMF HTTP 403), Hatzius dkk. (2010, NBER HTTP 403), dan tautan PDF Bank Indonesia S03/S04 (koneksi gagal). Lihat `pencarian.csv`.

## 2. Celah kredit-PDB, bukti anti-bocor, korelasi, dan alarm palsu
- Data rasio kredit-PDB (`QIDPAM770A`) dan kredit nominal (`CRDQIDAPABIS`) berbatas `coed=2025-12-31`: tepat `200` triwulan berurutan (`1976Q1-2025Q4`), tanpa celah dan tanpa baris `2026`. Metadata lengkap di `unduhan-fred.json`.
- Celah HP satu sisi (`lambda = 400.000`) diestimasi rekursif dari `1976Q1` sampai `t` untuk tiap triwulan dan dilaporkan pada `1991Q1-2025Q4` (`celah-kredit-b05.csv`).
- **Bukti anti-bocor (`no look-ahead`): LOLOS.** Mengubah seluruh nilai setelah `t` menjadi `9.999.999` dan `-9.999.999` (serta menambah 4 baris palsu `2026` untuk menguji `2025Q4`) tidak mengubah nilai `gap_hp(t)` sama sekali (`==`) pada seluruh `140` triwulan. Residu linier maksimum sistem HP: `5,81e-08` (jauh di bawah batas `1e-07`).

### Ukuran ketahanan perubahan 20 triwulan (`delta20`)
- **Beda tanda terhadap nol (`gap_hp` vs `delta20`):** `21` dari `140` triwulan (`15,0%`): `1993Q4`, `1994Q1-1994Q3`, `1995Q1-1995Q2`, `1998Q4-1999Q1`, `2007Q1-2009Q1` (`9` triwulan berurutan menjelang dan saat GFC), `2010Q2-2010Q4`, dan `2022Q3`.
- **Beda arah gerak 1 triwulan:** `40` dari `139` transisi (`28,8%`); daftar lengkap di `korelasi-dan-ambang-b05.csv`.

### E.1 Korelasi deskriptif dengan pertumbuhan kredit riil (tanpa nilai-p)
| Pasangan seri | Sampel | N | Pearson | Spearman |
|---|---|---:|---:|---:|
| `kredit` riil vs `celah_hp` | Penuh `1991Q1-2025Q4` | 140 | 0,5948 | 0,4033 |
| `kredit` riil vs `celah_hp` | Tanpa `1997Q3-1999Q4` | 130 | 0,4891 | 0,3040 |
| `kredit` riil vs `delta20` | Penuh `1991Q1-2025Q4` | 140 | 0,3674 | 0,3785 |
| `kredit` riil vs `delta20` | Tanpa `1997Q3-1999Q4` | 130 | 0,4071 | 0,3305 |
| `kredit` riil vs `celah_hp` | Buang jendela lompatan non-1997 | 103 | 0,6568 | 0,3660 |
| `kredit` riil vs `celah_hp` | Tanpa 1997-99 dan lompatan non-1997 | 93 | 0,4275 | 0,2087 |
| `kredit` riil vs `celah_hp` disambung | Penuh (rasio disesuaikan lompatan non-1997) | 140 | 0,6187 | 0,4448 |
| `kredit` riil vs `celah_hp` disambung | Tanpa 1997-99 (rasio disesuaikan) | 130 | 0,5165 | 0,3559 |

Korelasi positif sedang ini bersifat deskriptif dan turun ketika `1997Q3-1999Q4` serta jendela lompatan non-krisis dibuang (Spearman menjadi `0,2087` pada `N = 93`).

### E.2 Celah pada 12 triwulan pra-shock dan pangsa alarm palsu (garis Basel 2 dan 10 pp)
| Jendela | Rentang | N | Awal | Akhir | Min | Maks | > 2 pp (pangsa) | > 10 pp (pangsa) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 12q sebelum `1997Q3` | `1994Q3-1997Q2` | 12 | -0,10 | 4,41 | -0,59 | 4,41 | 5 (41,7%) | 0 (0,0%) |
| 12q sebelum `2008Q3` | `2005Q3-2008Q2` | 12 | -11,85 | -2,95 | -14,28 | -2,95 | 0 (0,0%) | 0 (0,0%) |
| 12q sebelum `2013Q3` | `2010Q3-2013Q2` | 12 | 1,19 | 14,39 | 1,19 | 14,39 | 11 (91,7%) | 5 (41,7%) |
| 12q sebelum `2020Q1` | `2017Q1-2019Q4` | 12 | 9,49 | 7,78 | 7,78 | 10,86 | 12 (100,0%) | 5 (41,7%) |
| **Semua triwulan** | `1991Q1-2025Q4` | **140** | 15,41 | -0,44 | -47,65 | 73,28 | **63 (45,0%)** | **33 (23,6%)** |
| Gabungan 12q pra-shock | 4 x 12 triwulan | 48 | -0,10 | 7,78 | -14,28 | 14,39 | 28 (58,3%) | 10 (20,8%) |
| **Di luar 12q pra-shock** | Bukan pra-shock | **92** | 15,41 | -0,44 | -47,65 | 73,28 | **35 (38,0%)** | **23 (25,0%)** |
| Sensitivitas disambung: semua | `1991Q1-2025Q4` | 140 | 12,17 | -0,96 | -44,09 | 76,69 | 67 (47,9%) | 28 (20,0%) |

Catatan kejujuran alarm palsu: garis `2` pp aktif pada `45,0%` seluruh triwulan (dan `38,0%` triwulan di luar jendela pra-shock), sedangkan garis `10` pp bahkan lebih sering aktif di **luar** jendela pra-shock (`25,0%`) dibanding di dalam jendela pra-shock (`20,8%`), dan **tidak** aktif sama sekali sebelum `1997Q3` maupun `2008Q3`. Ambang tidak diturunkan atau disetel.

## 3. Studi kasus tiga versi indeks dan kesimpulan praregistrasi (E.3 dan E.4)
Cek silang pembulatan: selisih maksimum antara `indeks-1.0.csv` dan rumus tak-dibulatkan dari `parameter-indeks.json` hanya `0,000050`, dengan hasil lama pulih, puncak, dan irisan top-10 yang identik persis. Seluruh angka versi terkunci cocok tepat dengan B14 (`29/29/28` dan `18/>=24/18`).

| Versi indeks | Jendela | Puncak | Nilai puncak | Rerata jendela | Pulih 4/8/12q | Rapuh | Irisan top-10 2003+ | Spearman vs terkunci |
|---|---|---|---:|---:|---|---|---:|---:|
| `terkunci` | `1997Q3-1999Q4` | `1998Q3` | 3,9044 | 1,8731 | `29 / 29 / 28` | Tidak | 10/10 | 1,0000 |
| `terkunci` | `2020Q1-2021Q4` | `2020Q2` | 0,3319 | -0,0727 | `18 / >=24 / 18` | Ya (status) | 10/10 | 1,0000 |
| `tanda_kredit_dibalik` | `1997Q3-1999Q4` | `1998Q3` | 3,8445 | 1,3664 | `7 / 7 / 7` | Tidak | 3/10 | 0,5008 |
| `tanda_kredit_dibalik` | `2020Q1-2021Q4` | `2020Q2` | 0,2653 | -0,1655 | `5 / 5 / 5` | Tidak | 3/10 | 0,5008 |
| `tanpa_kredit` | `1997Q3-1999Q4` | `1998Q3` | 4,8430 | 2,0247 | `38 / 9 / 9` | Ya (selisih>4) | 7/10 | 0,8690 |
| `tanpa_kredit` | `2020Q1-2021Q4` | `2020Q2` | 0,3733 | -0,1489 | `5 / 5 / 5` | Tidak | 7/10 | 0,8690 |

Daftar 10 triwulan tertinggi sejak `2003Q1` (urutan dari tertinggi):
- `terkunci`: `2020Q2`, `2005Q4`, `2006Q3`, `2006Q2`, `2008Q4`, `2006Q1`, `2020Q3`, `2020Q4`, `2021Q1`, `2003Q1`.
- `tanda_kredit_dibalik` (irisan `3/10`): `2008Q4`, `2020Q2`, `2005Q4`, `2013Q4`, `2008Q3`, `2009Q1`, `2013Q3`, `2004Q2`, `2005Q3`, `2008Q2`.
- `tanpa_kredit` (irisan `7/10`): `2008Q4`, `2020Q2`, `2005Q4`, `2006Q2`, `2006Q3`, `2013Q4`, `2006Q1`, `2020Q3`, `2009Q1`, `2013Q3`.

### Hasil kesimpulan yang dikunci sebelum melihat data (E.4)
| ID | Kesimpulan yang diuji | Terkunci | Dibalik | Tanpa kredit | Bertahan semua versi? |
|---|---|---|---|---|---|
| `C1` | Nilai puncak `1997-99` > `2020-21` | Ya | Ya | Ya | **Ya** |
| `C2` | Rerata jendela `1997-99` > `2020-21` | Ya | Ya | Ya | **Ya** |
| `C3a` | Triwulan puncak `1997-99` sama dengan terkunci (`1998Q3`) | Ya | Ya | Ya | **Ya** |
| `C3b` | Triwulan puncak `2020-21` sama dengan terkunci (`2020Q2`) | Ya | Ya | Ya | **Ya** |
| `C4` | Lama pulih `1997Q3` (baseline 8q) > 12 triwulan | Ya (`29`) | Tidak (`7`) | Tidak (`9`) | **Tidak** |
| `C5` | `2020Q1` (baseline 8q) tersensor sampai `2025Q4` | Ya (`>=24`) | Tidak (`5`) | Tidak (`5`) | **Tidak** |
| `C6` | `1997Q3` lebih lama dari `2020Q1` pada 4/8/12q | Belum dapat diputuskan | Ya | Ya | **Belum dapat diputuskan pada versi terkunci; berlaku pada dua versi lain** |
| `C7` | Tidak rapuh antar-baseline pada `1997Q3` dan `2020Q1` | Tidak | Ya | Tidak | **Tidak** |
| `C8` | Irisan top-10 sejak 2003 >= 8 dari 10 | Ya (`10/10`) | Tidak (`3/10`) | Tidak (`7/10`) | **Tidak** |

Cara pelaporan yang aman untuk skripsi:
- Pertahankan `indeks-1.0` terkunci sebagai ukuran **kondisi makro** (tekanan siklus), jangan disebut stres keuangan.
- Untuk lama pulih indeks dan daftar 10 puncak pasca-2003, laporkan ketiga versi berdampingan.
- Laporkan `celah_hp` sebagai ukuran kerentanan tersendiri disertai peringatan HP/EME dan alarm palsu.

## 4. Cek penyebut (aturan F: LMDI dan Shapley tanpa residu)
Residu dekomposisi LMDI dan titik tengah Shapley pada seluruh `26` baris `dekomposisi-penyebut-b05.csv` berada di bawah `1,3e-13` pp (tepat nol secara numerik).

| Jendela | Rentang | Rasio awal -> akhir (%) | Delta R (pp) | LMDI kredit (pp) | LMDI PDB (pp) | Kredit nom. (%) | PDB tersirat (%) | Delta kurs log (%) |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `1997Q3-1999Q4` | Pra -> puncak (`1997Q2`->`1998Q2`) | 83,2 -> 164,0 | +80,8 | +114,86 | -34,06 | +162,40 | +33,12 | +148,85 |
| `1997Q3-1999Q4` | Puncak -> akhir (`1998Q2`->`1999Q4`) | 164,0 -> 41,1 | -122,9 | -90,89 | -32,01 | -64,07 | +43,39 | -39,63 |
| `1997Q3-1999Q4` | Pra -> akhir (`1997Q2`->`1999Q4`) | 83,2 -> 41,1 | -42,1 | -3,51 | -38,59 | -5,71 | +90,88 | +109,22 |
| `2020Q1-2021Q4` | Pra -> puncak (`2019Q4`->`2020Q1`) | 53,6 -> 56,2 | +2,6 | +3,14 | -0,54 | +5,89 | +0,99 | +1,34 |
| `2020Q1-2021Q4` | Puncak -> akhir (`2020Q1`->`2021Q4`) | 56,2 -> 52,0 | -4,2 | -0,97 | -3,23 | -1,78 | +6,16 | +0,04 |
| `2020Q1-2021Q4` | Pra -> akhir (`2019Q4`->`2021Q4`) | 53,6 -> 52,0 | -1,6 | +2,07 | -3,67 | +4,00 | +7,21 | +1,38 |

Temuan kunci cek penyebut:
- Pada `1997Q2 -> 1998Q2`, lonjakan rasio `+80,8` pp tampak sangat besar di sisi pembilang (`LMDI kredit +114,86` pp, kredit nominal rupiah `+162,40%`), padahal pada rentang yang sama `kurs` kumulatif melonjak `+148,85%` (pelemahan tajam rupiah) sementara PDB riil tahunan mencatat perubahan logaritma `-13,47%` (sekitar `12,6` persen) dan inflasi mencapai `40,32%`. Artinya, lonjakan kredit nominal rupiah ini **tidak dapat dibaca sebagai ledakan penyaluran kredit baru**, sejalan dengan peringatan Drehmann dan Tsatsaronis (2014, Grafik 5 Indonesia) tentang efek revaluasi pinjaman valas dan depresiasi nilai tukar. Porsi utang valas persis dalam `CRDQIDAPABIS` tidak tersedia di paket ini: *Belum dapat diverifikasi berdasarkan sumber yang tersedia.*
- Pada `2019Q4 -> 2021Q4`, rasio puncak jatuh tepat di `2020Q1` (`56,2%`, naik tipis `+2,6` pp akibat kenaikan kredit nominal `+5,89%`), bukan pada saat puncak kontraksi PDB `2020Q2`. Khusus transisi `2020Q1 -> 2020Q2`, penurunan PDB tersirat (`-1,78%`, kontribusi `+1,00` pp ke rasio) memang mendorong rasio ke atas tetapi tertutup oleh penurunan kredit nominal (`-4,40%`, kontribusi `-2,50` pp), sehingga rasio justru turun `-1,5` pp ke `54,7%`. Pada akhir jendela (`2021Q4`), rasio turun ke `52,0%` terutama karena PDB nominal pulih (`-3,67` pp dari `2019Q4`).

## 5. Cek revisi dan lompatan data (aturan G)
- **Nilai `2025Q4` pada `CRDQIDAPABIS`:** `12.117,2868` triliun rupiah (cocok dengan angka rilis Desember 2026 sebesar `12.117` triliun rupiah, bukan `9.665` triliun rupiah pada rilis Juni 2026).
- **Cek konsistensi vintage terhadap `data-inti-1991-2025.csv`:** selisih absolut maksimum antara `kredit + infl` (dari data inti terkunci) dan `diff4(ln CRDQIDAPABIS) * 100` (unduhan FRED hari ini) hanya **`0,000001` pp** (`2021Q1`), tepat sebatas pembulatan enam desimal. Artinya, `data-inti-1991-2025.csv` sudah berasal dari seri vintage yang sama; tidak ada konflik vintage dengan Rule F atau G.
- **Lompatan 1 triwulan di luar `1997Q3-1999Q4` (aturan `3 * 1,4826 * MAD`):**
  - `diff1_ln_kredit_pct` (median `+4,18%`, batas `[-5,81%, +14,17%]`): `1978Q4` (`+16,90%`), `1982Q2` (`+18,27%`), `1986Q3` (`+18,60%`), `1990Q2` (`+14,61%`), dan `2001Q3` (`-8,16%`).
  - `diff1_rasio_pp` (median `+0,30` pp, batas `[-3,70, +4,30]` pp): `1982Q2` (`+5,20`), `1986Q3` (`+7,10`), `1990Q2` (`+6,30`), dan `2001Q3` (`-4,40`).
  - `diff1_ln_pdb_tersirat_pct` (median `+3,51%`, batas `[-1,46%, +8,48%]`): `1979Q2-1980Q3` (6 triwulan berurutan sekitar `+8,65%` sampai `+10,00%`) dan `2020Q2` (`-1,80%`, kontraksi COVID-19).
  - Tidak ada lompatan 1 triwulan ekstrem di `2025Q4` dalam rilis saat ini; revisi `9.665 -> 12.117` triliun rupiah adalah revisi tingkat lintas rilis yang juga tercermin pada `data-inti-1991-2025.csv`.
- **Hasil mana yang bergantung pada lompatan non-`1997-99`:**
  - Di dalam sampel laporan `1991Q1-2025Q4`, satu-satunya lompatan kredit/rasio diskret non-1997-99 adalah **`2001Q3`** (yang sudah memengaruhi `5` triwulan untuk `kredit_3q` dan bersama ekor `1990Q2` memengaruhi `37` triwulan untuk `delta20_20q`, lihat `revisi-lompatan-b05.csv`).
  - **E.1 korelasi:** tetap positif bila disambung (`Pearson 0,6187`, `Spearman 0,4448` penuh; `0,5165` dan `0,3559` tanpa 1997-99), tetapi melemah saat seluruh jendela lompatan dan 1997-99 dibuang (`Pearson 0,4275`, `Spearman 0,2087`, `N = 93`).
  - **E.2 ambang Basel:** pangsa alarm palsu di luar pra-shock hampir tidak berubah saat disambung (`> 2` pp: `38,0%` -> `37,0%`; `> 10` pp: `25,0%` -> `22,8%`).
  - **E.3/E.4 dan F:** **tidak terpengaruh** oleh `2001Q3` (seluruh `C1-C8` memakai `data-inti-1991-2025.csv` dan jendela dekomposisi `1997Q3-1999Q4` maupun `2020Q1-2021Q4` memiliki penanda `lompatan_non97_pada_rentang = tidak`).

## 6. Bukti reproduksibilitas, kegagalan, dan hal yang belum diperiksa
- `rencana.md`: dikunci `2026-12-25T22:36:27Z`, SHA-256 `48cc857cc0c36869f983abcf18bd407edee78389c8511b6be9cda00de1edd879`.
- `hitung_b05.py`: SHA-256 `4c3b31d1ae347c4b6346a2c2339138ddb2a62af034072c77f41b683869d76a56`.
- Input SHA-256: `data-inti` `ba4951c8e952935a43c5465bba1c493ce038089afd57fc8e4e3bdc68ea93270b`, `indeks-1.0` `16414119647d60f8dac296bbc06df3902053dc9f88b8d1908bc4eff4e968be53`, `parameter-indeks` `aa563e1024598315f28619c69786825240a4b94968f1f0f0d5fce2915ec1ddf5`, `QIDPAM770A.csv` `c7b42f5994895e276f15a26e08b24338479f4ad20f95bc2bd8bc2e2c9d333217`, `CRDQIDAPABIS.csv` `3787d047c0b31a862fb1860f543d7725d0e8b2feed5a3e84d4f8febb19623dea`.
- **Dua kali jalan Google Colab CPU (identik bit-demi-bit):**
  - Run 1 (`20261225T224158Z-hitung_b05_.json`, `exit_code=0`, `active_assignments_after=0`)
  - Run 2 (`20261225T224211Z-hitung_b05_.json`, `exit_code=0`, `active_assignments_after=0`)
  - Hash gabungan 5 CSV (`OUT_SHA256_BUNDLE`): `79ee02194b5e4b9a13a64958c394f479d8936ad9db0b422975363f03d2454fee` (identik di Run 1, Run 2, dan berkas di disk).
  - Rincian hash CSV: `celah-kredit-b05.csv` `a220cf192738fd3844e7c5299cda4c1f5e920339e54e421717096b81a0a05f03`, `korelasi-dan-ambang-b05.csv` `a996d8cbe83a42a70f57443d8f758e5805d18c9c245e9f38489b91b54df96e8f`, `tiga-versi-indeks-b05.csv` `ebded30571dfe777cf3575b13fab3765a684267ab03b394bfe6c46b312ec5c80`, `dekomposisi-penyebut-b05.csv` `280ac86368aa7da0dd6cb257c028ae9154e4e430522c898f5974e4a7e8b25171`, `revisi-lompatan-b05.csv` `fb7c063a6680044befc90b55fcb6f5d36d36422ae75fd969102f62a0a6f9f621`.
- **Kegagalan teknis yang tercatat jujur:**
  - Percobaan awal Run 1 di Colab gagal karena `__file__` tidak terdefinisi di kernel IPython Colab (sudah diperbaiki sebelum unduhan berhasil).
  - Percobaan kedua Run 1 di Colab (`20261225T223944Z`, tanda terima gagal sudah dibersihkan) mengalami `TimeoutError` pada `urllib.request.urlopen` menuju `fred.stlouisfed.org` setelah 30 detik. Kedua CSV publik (~4 KB) lalu diunduh dengan `curl -sSf` berbatas `coed=2025-12-31` (sesuai `kode-inti/unduh.sh`) dan 100% komputasi dijalankan ulang dua kali di Google Colab CPU.
- **Belum diperiksa atau di luar cakupan:**
  - Naskah penuh Schularick dan Taylor (2012) diblokir HTTP 403; hanya abstrak IDEAS/RePEc yang terbaca.
  - Pangsa pinjaman valas persis dalam `CRDQIDAPABIS` pada 1997-1998 belum dapat diverifikasi berdasarkan sumber yang tersedia.
  - File `kode-inti/arsip/`, `kunci.json`, `klaim.csv`, `riset-lanjutan.csv`, `temuan-audit.csv`, dan B07 tidak disentuh.
  - Audit oleh `@orchestrator` pada 26 Desember 2026 telah dicatat di `audit.md`; audit oleh manusia atau penyedia model lain belum ada.
