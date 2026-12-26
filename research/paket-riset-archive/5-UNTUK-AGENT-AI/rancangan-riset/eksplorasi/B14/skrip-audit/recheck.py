"""Independent B14 recomputation from the agreed rules (not from the builder's code)."""
import csv, sys, os
R = sys.argv[1]
rows = list(csv.DictReader(open(f'{R}/kode-inti/data-inti-1991-2025.csv')))
idx = list(csv.DictReader(open(f'{R}/kode-inti/indeks-1.0.csv')))
Q = [r['triwulan'] for r in rows]; n = len(Q); pos = {q: i for i, q in enumerate(Q)}
S = {c: [float(r[c]) for r in rows] for c in ('infl', 'pdb', 'kurs', 'reer', 'kredit', 'bunga')}
S['index'] = [float(r['indeks']) for r in idx]
c = 0; cum = []
for v in S['kurs']:
    c += v; cum.append(c)
S['kurs_kumulatif'] = cum
SER = [('infl', 1), ('pdb', -1), ('kurs', 1), ('kurs_kumulatif', 1), ('reer', -1), ('reer', 1), ('kredit', -1), ('kredit', 1), ('bunga', 1), ('index', 1)]
EPS = [('1997Q3', '1999Q4'), ('2008Q3', '2009Q4'), ('2013Q3', '2015Q4'), ('2020Q1', '2021Q4')]
ep = {i for a, b in EPS for i in range(pos[a], pos[b] + 1)}
ST = [pos[a] for a, _ in EPS]


def rule(x, s, t, w):
    b = sum(x[t - w:t]) / w
    bad = [(v - b) * s > 0 for v in x]
    f = next((i for i in range(t, min(t + 5, n)) if bad[i]), None)
    if f is None:
        return ('none', 0, 0)
    for i in range(f + 1, n - 1):
        if not bad[i] and not bad[i + 1]:
            return ('rec', i - t, i - f)
    return ('cens', n - 1 - t, n - 1 - f)


lit = [t for t in range(12, n) if t not in ep]
clean = [t for t in lit if not any(a - 4 <= t < a for a in ST) and t + 6 <= n - 1]
strict = {w: [t for t in clean if not any(i in ep for i in range(t - w, t))] for w in (4, 8, 12)}
print('pools', len(lit), len(clean), {w: len(v) for w, v in strict.items()})


def p(obs, q):
    """KM quantile: smallest time with S(t) <= 1-q. 'none' is an event at 0."""
    s = 1.0
    for d in sorted({d for k, d, _ in obs if k != 'cens'}):
        r = sum(1 for k, e, _ in obs if e >= d); ev = sum(1 for k, e, _ in obs if e == d and k != 'cens')
        s *= 1 - ev / r
        if s <= 1 - q + 1e-12:
            return d
    return None


def verdict(o, p90):
    if o[0] == 'none': return 'ordinary'
    if p90 is None: return 'undecided'
    if o[0] == 'rec': return 'ordinary' if o[1] <= p90 else 'unusual'
    return 'unusual' if o[1] > p90 else 'undecided'


for s0 in ST:
    print('\n==', Q[s0])
    for name, sg in SER:
        o = {w: rule(S[name], sg, s0, w) for w in (4, 8, 12)}
        pq = [p([rule(S[name], sg, t, 8) for t in pool], .9) for pool in (strict[8], clean, lit)]
        v = [verdict(o[8], x) for x in pq]
        print(f'{name:15}{sg:+d}', o[4], o[8], o[12], 'p90', pq, v, '->', v[0] if len(set(v)) == 1 else 'undecided')
print('\nindex vs baselines 2013/2020')
for s0 in ST:
    print(Q[s0], {w: round(sum(S['index'][s0 - w:s0]) / w, 3) for w in (4, 8, 12)}, [round(v, 2) for v in S['index'][s0:s0 + 30]])
