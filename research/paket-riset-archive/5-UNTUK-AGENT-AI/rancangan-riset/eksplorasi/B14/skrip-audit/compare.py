"""Row-by-row check of the builder's CSV against the independent rule, plus GDP level check."""
import csv,sys,io,contextlib,os
R=sys.argv[1]
with contextlib.redirect_stdout(io.StringIO()):
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'recheck.py')).read())
B=list(csv.DictReader(open(f'{R}/eksplorasi/B14/pemulihan-b14.csv')))
print('rows',len(B),'2026 rows',sum(r['status']=='tidak_dapat_dihitung' for r in B))
def qt(v): return '' if v is None else 'tidak_memburuk' if v==0 else str(v)
def pl(o):  # censoring at last quarter KNOWN not recovered
    return o
diff=0;cmpn=0
def full(x,s,t,w):
    o=rule(x,s,t,w); b=sum(x[t-w:t])/w
    if o[0]!='cens': return o,None
    add=1 if (x[-1]-b)*s>1e-12 or o[2]==0 else 0
    return o,(o[1]+add,o[2]+add)
def cens_adj(x,s,t,w):
    o,m=full(x,s,t,w)
    return o if m is None else ('cens',m[0]-1,0)
VT={'ordinary':'biasa','unusual':'tidak_biasa','undecided':'belum_dapat_diputuskan'}
for r in B:
    if r['status']=='tidak_dapat_dihitung': continue
    cmpn+=1
    nm=r['seri']; sg=-1 if r['arah_memburuk']=='turun' else 1; w=int(r['baseline_triwulan']); t=pos[r['shock']]
    o,m=full(S[nm],sg,t,w)
    exp={'none':('tidak_memburuk','','','',''),'rec':('pulih',str(o[1]),str(o[2]),'',''),'cens':('tersensor','','',*(map(str,m or ())),)}[o[0]]
    got=(r['status'],r['durasi_dari_awal_shock'],r['durasi_dari_pertama_memburuk'],r['durasi_min_dari_awal'],r['durasi_min_dari_memburuk'])
    pools=(strict[w],clean,lit); q=[]
    for pool in pools:
        ob=[cens_adj(S[nm],sg,u,w) for u in pool]
        q+= [p(ob,.5),p(ob,.9)]
    q=['tersensor' if v is None else qt(v) for v in q]
    gq=[r[k] for k in ('plasebo_ketat_km_p50_tak_bersyarat','plasebo_ketat_km_p90_tak_bersyarat','plasebo_bersih_km_p50_tak_bersyarat','plasebo_bersih_km_p90_tak_bersyarat','plasebo_literal_km_p50_tak_bersyarat','plasebo_literal_km_p90_tak_bersyarat')]
    bad=[]
    if tuple(exp)!=got: bad.append(('spell',exp,got))
    if abs(float(r['nilai_baseline'])-sum(S[nm][t-w:t])/w)>1e-5: bad.append('baseline')
    if q!=gq: bad.append(('quant',q,gq))
    if w==8:
        oo=(o[0],m[0] if m else o[1],0)
        v=[VT[verdict(oo,None if z=='tersensor' else 0 if z=='tidak_memburuk' else int(z))] for z in (q[1],q[3],q[5])]
        v.append(v[0] if len(set(v))==1 else 'belum_dapat_diputuskan')
        gv=[r[k] for k in ('putusan_ketat_8q','putusan_bersih_8q','putusan_literal_8q','putusan_keseluruhan_8q')]
        if v!=gv: bad.append(('verdict',v,gv))
    if bad: diff+=1; print(r['shock'],nm,sg,w,bad)
print('compared',cmpn,'rows with any difference',diff)
g=S['pdb']
for a in ('1997Q3','2020Q1'):
    t=pos[a]; out=[]
    lev={t-4+k:0. for k in range(4)}
    for i in range(t,min(t+40,n)): lev[i]=lev[i-4]+g[i]
    first=next((i for i in range(t+1,n-1) if i in lev and i+1 in lev and any(lev[j]<0 for j in range(t,i)) and lev[i]>=0 and lev[i+1]>=0),None)
    print(a,'GDP level vs same quarter of last pre-shock year, low %.1f'%min(lev.values()),'back at',Q[first] if first else None,'after',first-t if first else None)
print('pdb baseline 1997',sum(g[pos['1997Q3']-8:pos['1997Q3']])/8,'max growth after 1999',max((g[i],Q[i]) for i in range(pos['2000Q1'],n)), 'quarters at/above', [Q[i] for i in range(pos['1997Q4'],n) if g[i]>=7.612621])
