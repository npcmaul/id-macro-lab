"""Independent B05 recomputation and attacks. Usage: audit_b05.py <rancangan-riset>. Needs numpy."""
import csv,sys,json,numpy as np
R=sys.argv[1]; B=f'{R}/eksplorasi/B05'
rd=lambda p:list(csv.DictReader(open(p)))
core=rd(f'{R}/kode-inti/data-inti-1991-2025.csv'); Q=[r['triwulan'] for r in core]; n=len(Q); pos={q:i for i,q in enumerate(Q)}
S={c:np.array([float(r[c]) for r in core]) for c in('infl','pdb','kurs','kredit','bunga')}
P=json.load(open(f'{R}/kode-inti/parameter-indeks.json'))
f=lambda s:np.array([float(r[s]) for r in rd(f'{B}/{s}.csv')])
ra,cr=f('QIDPAM770A'),f('CRDQIDAPABIS'); assert len(ra)==len(cr)==200; o=60
AQ=[f'{y}Q{q}' for y in range(1976,2026) for q in range(1,5)]; ap={q:i for i,q in enumerate(AQ)}
def hp(y,l=4e5):
    m=len(y);D=np.zeros((m-2,m))
    for i in range(m-2):D[i,i:i+3]=1,-2,1
    # augmented least squares, better conditioned than the normal equations
    return np.linalg.lstsq(np.vstack([np.eye(m),np.sqrt(l)*D]),np.r_[y,np.zeros(m-2)],rcond=None)[0]
gap=lambda y:np.array([y[t]-hp(y[:t+1])[-1] for t in range(o,200)])
g=gap(ra); d20=np.array([ra[t]-ra[t-20] for t in range(o,200)])
C=rd(f'{B}/celah-kredit-b05.csv')
print('gap max diff',max(abs(g[i]-float(C[i]['celah_hp_pp'])) for i in range(n)),'d20 max diff',max(abs(d20[i]-float(C[i]['perubahan_20q_pp'])) for i in range(n)))
print('sign disagreements',int((g*d20<0).sum()),'move disagreements',int((np.diff(g)*np.diff(d20)<-1e-9).sum()))
rk=lambda x:np.argsort(np.argsort(x)).astype(float)
def sp(a,b):
    def r(x):
        u,inv,c=np.unique(x,return_inverse=True,return_counts=True);e=np.cumsum(c);return ((e-c+1+e)/2)[inv]
    return np.corrcoef(r(a),r(b))[0,1]
k=np.array([not('1997Q3'<=q<='1999Q4') for q in Q])
for nm,x in(('gap',g),('d20',d20)):print('corr',nm,[round(v,4) for v in(np.corrcoef(S['kredit'],x)[0,1],sp(S['kredit'],x),np.corrcoef(S['kredit'][k],x[k])[0,1],sp(S['kredit'][k],x[k]))])
ST=['1997Q3','2008Q3','2013Q3','2020Q1']
def pre(gg):
    m=np.zeros(n,bool);out=[]
    for a in ST:
        i=pos[a];w=gg[i-12:i];m[i-12:i]=1;out.append((a,round(w.min(),2),round(w.max(),2),int((w>2).sum()),int((w>10).sum())))
    return out,'all',int((gg>2).sum()),int((gg>10).sum()),'outside',int((gg[~m]>2).sum()),int((gg[~m]>10).sum())
print('pre-shock',pre(g))
Z={c:(S[c]-P['rata_rata'][c])/P['simpangan_baku'][c]*P['tanda'][c] for c in P['indikator']}
V={'locked':np.array([float(r['indeks']) for r in rd(f'{R}/kode-inti/indeks-1.0.csv')]),'flipped':sum(Z[c]*(-1 if c=='kredit' else 1) for c in Z)/5,'removed':sum(Z[c] for c in Z if c!='kredit')/4}
top=lambda x:{Q[i] for i in sorted(range(pos['2003Q1'],n),key=lambda i:-x[i])[:10]}
for v,x in V.items():
    for a,b in(('1997Q3','1999Q4'),('2020Q1','2021Q4')):
        w=x[pos[a]:pos[b]+1];print(v,a,Q[pos[a]+int(w.argmax())],round(w.max(),4),round(w.mean(),4))
    print('  top10 shared',len(top(x)&top(V['locked'])),'spearman %.4f'%sp(x,V['locked']))
for a,b in(('1997Q2','1998Q2'),('1997Q2','1999Q4'),('2019Q4','2020Q1'),('2020Q1','2020Q2'),('2019Q4','2021Q4')):
    i,j=ap[a],ap[b];L=(ra[j]-ra[i])/np.log(ra[j]/ra[i]);y=100*cr/ra
    print('decomp',a,b,round(ra[j]-ra[i],2),round(L*np.log(cr[j]/cr[i]),2),round(-L*np.log(y[j]/y[i]),2))
d4=100*(np.log(cr[o:])-np.log(cr[o-4:196]));print('vintage max diff',abs(d4-S['kredit']-S['infl']).max())
print('\n== ATTACKS ==')
a,b=ap['1997Q3'],ap['1999Q4'];r2=ra.copy();r2[a:b+1]=np.interp(range(a,b+1),[a-1,b+1],[ra[a-1],ra[b+1]])
g2=gap(r2);print('H1 crisis spike in ratio replaced by straight line:',pre(g2))
for s in('1980Q1','1984Q1'):
    j=ap[s];gg=np.array([ra[t]-hp(ra[j:t+1])[-1] for t in range(o,200)]);print('H2 trend starts',s,pre(gg))
print('H3 5-year change >0 before shocks:',[(a,round(d20[pos[a]-12:pos[a]].min(),1),round(d20[pos[a]-12:pos[a]].max(),1)) for a in ST])
print('H4 nominal vs real credit, credit z-contribution to locked index (positive = worse) and yoy rupiah:')
kc=np.cumsum(S['kurs'])
for q in Q[pos['1997Q1']:pos['2000Q4']+1]:
    i=pos[q];print('  ',q,'real credit %.1f'%S['kredit'][i],'contrib %.2f'%(Z['kredit'][i]/5),'index %.2f'%V['locked'][i],'rupiah 4q log %.1f'%(kc[i]-kc[i-4]),'gap %.1f'%g[i])
kk=np.array([kc[i]-kc[i-4] for i in range(4,n)]);m=k[4:]
print('H4 corr real credit vs 4q rupiah change: full %.2f, without 97-99 %.2f'%(np.corrcoef(S['kredit'][4:],kk)[0,1],np.corrcoef(S['kredit'][4:][m],kk[m])[0,1]))
