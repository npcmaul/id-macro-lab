"""Pemeriksa jalur inti. Jalankan pada awal dan akhir tiap sesi.

python periksa.py          memeriksa checksum, skema, rujukan, dan menghitung ulang angka utama
python periksa.py --kunci  menulis ulang kunci.json, hanya setelah syarat di MULAI-DI-SINI.md bagian 5 terpenuhi
"""
import csv
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

AGEN = Path(__file__).resolve().parent
AKAR = AGEN.parent
TERKUNCI = [
    'kode-inti/parameter-indeks.json', 'kode-inti/data-inti-1991-2025.csv', 'kode-inti/indeks-1.0.csv',
    'kode-inti/hasil-inti.txt', 'kode-inti/hasil-indeks-kontinu.txt', 'kode-inti/hasil-serangan-indeks.txt',
    'kode-inti/SHA256SUMS-25des2026', 'pengodean/kode-claude-putaran-1.csv', 'pengodean/kode-claude-putaran-2.csv',
    'pengodean/kode-gemini-putaran-1.csv', 'pengodean/lembar-pengode-v2.xlsx',
]
LABEL = {'Verified fact', 'Research interpretation', 'Hypothesis', 'Forecast', 'Unverified', 'Unknown', 'Contradicted', 'Not applicable'}
gagal = []


def cek(nama, benar, info=''):
    print('LOLOS' if benar else 'GAGAL', nama, info)
    if not benar:
        gagal.append(nama)


def sha(p):
    return hashlib.sha256((AKAR / p).read_bytes()).hexdigest()


def tabel(p):
    with open(AKAR / p, newline='') as f:
        return list(csv.DictReader(f))


def spearman(a, b):
    return a.rank().corr(b.rank())


if '--kunci' in sys.argv:
    (AGEN / 'kunci.json').write_text(json.dumps({p: sha(p) for p in TERKUNCI}, indent=1))
    print('kunci.json ditulis ulang. Catat alasannya di log-sesi.md.')

kunci = json.loads((AGEN / 'kunci.json').read_text())
for p in TERKUNCI:
    cek('checksum ' + p, (AKAR / p).exists() and kunci.get(p) == sha(p))

# rujukan antarfile
klaim, riset, audit = tabel('agen/klaim.csv'), tabel('agen/riset-lanjutan.csv'), tabel('agen/temuan-audit.csv')
idk, idr = [k['klaim_id'] for k in klaim], [r['id'] for r in riset]
cek('ID unik', len(set(idk)) == len(idk) and len(set(idr)) == len(idr))
cek('label klaim baku', all(k['label'] in LABEL for k in klaim))
cek('tiap klaim punya pembatal dan riset terkait', all(k['yang_akan_membatalkan'] and k['riset_terkait'] in idr for k in klaim))
cek('tiap riset punya kriteria terima dan berhenti', all(r['kriteria_terima'] and r['kriteria_berhenti'] for r in riset))
cek('ketergantungan riset dikenal', all(d in idr or d == '-' for r in riset for d in r['bergantung_pada'].replace(' ', '').split(',')))
cek('audit merujuk klaim yang ada', all(a['klaim_id'] in idk for a in audit))
for d in sorted((AKAR / 'eksplorasi').iterdir()):
    if d.is_dir():
        cek('eksplorasi ' + d.name, d.name in idr and (d / 'rencana.md').exists(), 'butuh ID terdaftar dan rencana.md')

# data dan indeks
P = json.loads((AKAR / 'kode-inti/parameter-indeks.json').read_text())
D = pd.read_csv(AKAR / 'kode-inti/data-inti-1991-2025.csv', index_col=0)
D.index = pd.PeriodIndex(D.index, freq='Q')
C = P['indikator']
tanda = pd.Series(P['tanda'])
cek('data inti 140 triwulan tanpa celah dan tanpa 2026', len(D) == 140 and not D.isna().any().any() and str(D.index[-1]) == '2025Q4')
cek('parameter indeks dapat dihitung ulang', np.allclose(D[C].mean(), pd.Series(P['rata_rata'])[C], atol=1e-4) and np.allclose(D[C].std(ddof=0), pd.Series(P['simpangan_baku'])[C], atol=1e-4))


def indeks(X, latih=None, t=tanda):
    L = X if latih is None else latih
    return ((X - L.mean()) / L.std(ddof=0) * t).mean(axis=1)


X = D[C]
f = indeks(X)
simpan = pd.read_csv(AKAR / 'kode-inti/indeks-1.0.csv', index_col=0).iloc[:, 0]
cek('nilai indeks 1.0 sama', np.allclose(f, simpan, atol=1e-3))
luar = ~((X.index >= '1997Q3') & (X.index <= '1999Q4'))
r5 = np.corrcoef(f[luar], indeks(X, X[luar])[luar])[0, 1]
cek('K05 korelasi tanpa 1997-1999', abs(r5 - .99) < .01, f'{r5:.3f}')
r7 = spearman(f, indeks(X, t=tanda * pd.Series({c: -1 if c == 'kredit' else 1 for c in C})))
cek('K07 korelasi saat tanda kredit dibalik', abs(r7 - .50) < .01, f'{r7:.3f}')

# pengodean
_alpha_spec = importlib.util.spec_from_file_location(
    'hitung_alpha', AKAR / 'pengodean' / 'hitung_alpha.py'
)
assert _alpha_spec is not None and _alpha_spec.loader is not None
_alpha_mod = importlib.util.module_from_spec(_alpha_spec)
_alpha_spec.loader.exec_module(_alpha_mod)
alpha, baca = _alpha_mod.alpha, _alpha_mod.baca

a = baca(str(AKAR / 'pengodean/kode-claude-putaran-1.csv'))
b = baca(str(AKAR / 'pengodean/kode-gemini-putaran-1.csv')).reindex(a.index)
for k, v in (('domain', .882), ('sikap_makro', .749), ('arah_aturan', .605)):
    n = alpha(a[k], b[k])[0]
    cek('K09 alpha ' + k, abs(n - v) < .001, f'{n:.3f}')

print('\nRiset siap dikerjakan:')
selesai = {r['id'] for r in riset if r['status'] == 'selesai'}
for r in sorted(riset, key=lambda r: r['prioritas']):
    tunggu = [d for d in r['bergantung_pada'].replace(' ', '').split(',') if d != '-' and d not in selesai]
    if r['status'] in ('terbuka', 'sebagian') and not tunggu:
        print(f"  {r['id']} prioritas {r['prioritas']}, {r['jenis']}, untuk {r['karya']}: {r['pertanyaan']}")
print('\nAudit terbuka:', ', '.join(f"{x['audit_id']} ({x['klaim_id']})" for x in audit if x['status'] == 'terbuka') or '-')
print('\nHASIL:', 'GAGAL pada ' + ', '.join(gagal) if gagal else 'semua pemeriksaan lolos')
sys.exit(bool(gagal))
