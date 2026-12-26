"""Seleksi tahap 2 untuk B02. Keputusan masuk atau buang ditulis manual menurut judul,
lalu abstrak untuk judul yang dekat. Alasan buang diberi otomatis menurut kata pada judul.

Pemakaian: python seleksi.py <folder berisi tahap1b.json dan tahap1c.json> <keluaran.csv>
Nomor pada daftar di bawah merujuk pada urutan judul di dua berkas itu.
"""
import csv
import json
import re
import sys

masukan, keluaran = sys.argv[1:3]
B = json.load(open(masukan + '/tahap1b.json'))
C = json.load(open(masukan + '/tahap1c.json'))

# N2: rezim, indeks kondisi, siklus, atau titik patah pada tingkat makro atau sistem keuangan
N2B = [0, 3, 7, 14, 15, 20, 22, 25, 29, 31, 32, 40, 46, 51, 53, 54, 55, 56, 61, 62, 63, 65, 70, 72, 73, 74, 76, 77, 85, 90, 91, 92, 94,
       101, 102, 110, 111, 118, 123, 124, 125, 128, 131, 133, 139, 140, 147, 152, 154, 156, 158, 160, 163, 169, 173, 176, 180,
       182, 183, 184, 185, 187]
N2C = [100, 139, 144, 165, 167, 173, 188, 277]
# N1: kronologi atau sejarah kebijakan ekonomi
N1B = [39, 153, 174]
N1C = [39, 89, 99, 115, 125, 141, 198, 200, 255]
DIBUKA = {('B', 3): 'Teks dibuka. 1990 sampai 2008. Krisis ada di sampel. Tidak ada estimasi ulang tanpa krisis',
          ('B', 29): 'Teks dibuka. Sampel mulai 2002. Krisis di luar sampel',
          ('B', 72): 'Teks dibuka. 1990 sampai 2016. Tidak ada estimasi ulang tanpa krisis',
          ('B', 85): 'Teks dibuka. 2003 sampai 2020. Krisis di luar sampel',
          ('B', 102): 'Teks dibuka. 1994 sampai 2018. Tidak ada estimasi ulang tanpa krisis'}
ABSTRAK = {('B', 61): 'Abstrak: 1997 sampai Juni 1999 dibuang, lalu sampel dibelah. Bukan estimasi rezim atau indeks',
           ('B', 158): 'Abstrak: sampel mulai 2000. Krisis di luar sampel', ('B', 25): 'Abstrak: sampel mulai 2006. Krisis di luar sampel',
           ('B', 15): 'Abstrak: sampel mulai 2004. Krisis di luar sampel', ('B', 185): 'Abstrak: 2000 sampai 2015. Krisis di luar sampel',
           ('B', 76): 'Abstrak: 2006 sampai 2012. Krisis di luar sampel', ('B', 184): 'Abstrak: 2017 sampai 2025. Krisis di luar sampel',
           ('C', 100): 'Abstrak: 2016 sampai 2022. Krisis di luar sampel', ('C', 167): 'Abstrak: menilai 2015 sampai 2016. Awal sampel tidak disebut',
           ('B', 160): 'Abstrak: 1990 sampai 2008. Titik patah diuji. Tidak terlihat estimasi ulang tanpa krisis',
           ('B', 183): 'Abstrak: 1969 sampai 2024. Krisis masuk sebagai dummy'}
BUANG = [('Tingkat bank, perusahaan, atau rumah tangga', r'\bbank|perbankan|insurance|asuransi|umkm|msme|firm|company|companies|fintech|distress|fraud|leverage|corporate|financing|microfinance|inklusi|inclusion|accounting|akuntansi|credit card|e-money'),
         ('Pasar saham, komoditas, atau portofolio', r'stock|saham|portfolio|portofolio|pasar modal|gold|emas|oil|ihsg|equity|market return|market regime|volatility transmission|sentiment'),
         ('Pengaruh variabel pada stabilitas, tanpa rezim atau indeks baru', r'stabilitas|stability'),
         ('Ekonomi atau kebijakan, tetapi tanpa rezim, indeks, siklus, titik patah, atau dataset kebijakan makro', r'cris|krisis|monet|econom|ekonomi|exchange|currency|fiscal|fiskal|inflatio|inflasi|macro|makro|trade|tax|pajak|capital|money|financ|growth|tariff|asia'),
         ('Bidang lain', r'.')]


def alasan(j):
    return next(a for a, p in BUANG if re.search(p, j, re.I))


baris = []
for nama, D, n1, n2 in (('B', B, N1B, N2B), ('C', C, N1C, N2C)):
    for i, x in enumerate(D):
        k = 'N1' if i in n1 else 'N2' if i in n2 else ''
        if k == 'N2':
            ket = DIBUKA.get((nama, i)) or ABSTRAK.get((nama, i)) or ('Abstrak tidak memuat estimasi ulang tanpa krisis (tidak terlihat)' if x['abstrak'] else 'Abstrak tidak tersedia')
        elif k == 'N1':
            ket = 'Judul dan abstrak menunjukkan narasi atau analisis. Tidak terlihat dataset berkode'
        else:
            ket = alasan(x['judul'])
        baris.append([f'{nama}{i:03d}', x['tahun'], x['penulis'], x['judul'], x['url'], ' '.join(x['asal']), 'masuk' if k else 'buang', k, ket])
with open(keluaran, 'w', newline='') as f:
    csv.writer(f).writerows([['no', 'tahun', 'penulis', 'judul', 'tautan', 'asal_pencarian', 'keputusan', 'dugaan', 'keterangan'], *baris])
