"""Krippendorff alpha nominal untuk dua pengode.

Pakai:
  python hitung_alpha.py kode-claude-putaran-1.csv kode-gemini-putaran-1.csv
  python hitung_alpha.py kode-claude-putaran-2.csv lembar-pengode-v2.xlsx

"tidak dapat dikode" dihitung sebagai kategori biasa. Batas lolos 0,67 memakai angka ini.
"""
import sys
from collections import Counter

import numpy as np
import pandas as pd


def alpha(a, b):
    p = [(x, y) for x, y in zip(a, b) if pd.notna(x) and pd.notna(y)]
    if len(p) < 2:
        return float('nan'), len(p)
    n = 2 * len(p)
    c = Counter(v for q in p for v in q)
    do = sum(x != y for x, y in p) / len(p)
    de = 1 - sum(k * (k - 1) for k in c.values()) / (n * (n - 1))
    return (1 - do / de if de else float('nan')), len(p)


def baca(path):
    d = pd.read_csv(path) if path.endswith('.csv') else pd.read_excel(path, sheet_name='Isi di sini')
    return d.set_index('policy_id')


if __name__ == '__main__':
    a = baca(sys.argv[1])
    b = baca(sys.argv[2]).reindex(a.index)
    rng = np.random.default_rng(1)
    for k in ('domain', 'sikap_makro', 'arah_aturan'):
        x, y = a[k].to_numpy(object), b[k].to_numpy(object)
        nilai, n = alpha(x, y)
        ulang = [alpha(x[i], y[i])[0] for i in (rng.integers(0, len(x), len(x)) for _ in range(2000))] if n > 1 else [np.nan]
        lo, hi = np.nanpercentile(ulang, [2.5, 97.5]) if n > 1 else (np.nan, np.nan)
        beda = [i for i, p, q in zip(a.index, x, y) if pd.notna(q) and p != q]
        print(f'{k}: alpha {nilai:.3f} (rentang 95% {lo:.2f} sampai {hi:.2f}), n={n}, lolos 0,67: {nilai >= .67}, beda: {", ".join(beda) or "-"}')
