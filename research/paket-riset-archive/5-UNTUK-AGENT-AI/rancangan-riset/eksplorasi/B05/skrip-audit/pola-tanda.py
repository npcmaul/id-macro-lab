"""Are C1-C3 informative? Try every sign pattern. Also: ratio path before 1997, and warning share without 2020."""
import csv,sys,json,itertools,numpy as np
R=sys.argv[1]; B=f'{R}/eksplorasi/B05'
c=list(csv.DictReader(open(f'{R}/kode-inti/data-inti-1991-2025.csv')));Q=[r['triwulan'] for r in c];pos={q:i for i,q in enumerate(Q)};P=json.load(open(f'{R}/kode-inti/parameter-indeks.json'));K=P['indikator']
Z={k:np.array([(float(r[k])-P['rata_rata'][k])/P['simpangan_baku'][k]*P['tanda'][k] for r in c]) for k in K}
A=slice(pos['1997Q3'],pos['1999Q4']+1);C=slice(pos['2020Q1'],pos['2021Q4']+1)
h=dict(C1=0,C2=0,C3a=0,C3b=0);bad=[]
for s in itertools.product((1,-1),repeat=5):
    x=sum(a*Z[k] for a,k in zip(s,K))/5
    r=dict(C1=x[A].max()>x[C].max(),C2=x[A].mean()>x[C].mean(),C3a=Q[A][int(x[A].argmax())]=='1998Q3',C3b=Q[C][int(x[C].argmax())]=='2020Q2')
    for k in h:h[k]+=bool(r[k])
print('of 32 sign patterns, holds in',h)
for k in K:
    x=sum(Z[j] for j in K if j!=k)/4;print('without',k,Q[A][int(x[A].argmax())],round(x[A].max(),2),Q[C][int(x[C].argmax())],round(x[C].max(),2),x[A].max()>x[C].max(),x[A].mean()>x[C].mean())
g=list(csv.DictReader(open(f'{B}/celah-kredit-b05.csv')));ra={r['triwulan']:float(r['rasio_kredit_pdb_pct']) for r in g};gap=np.array([float(r['celah_hp_pp']) for r in g])
print({q:ra[q] for q in('1993Q1','1997Q2','1997Q3','1998Q2','1999Q4')})
m=np.zeros(140,bool)
for a in('1997Q3','2008Q3','2013Q3'):m[pos[a]-12:pos[a]]=1
n=~m;n[pos['2020Q1']-12:pos['2020Q1']]=0
print('three shocks without 2020: >2pp',int((gap[m]>2).sum()),'/36; >10pp',int((gap[m]>10).sum()),'/36; outside',int((gap[n]>2).sum()),int((gap[n]>10).sum()),'/',int(n.sum()))
