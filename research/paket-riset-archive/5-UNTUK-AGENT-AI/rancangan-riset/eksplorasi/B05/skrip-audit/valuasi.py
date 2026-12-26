"""How much of the locked index in 1997-98 is rupiah valuation of credit? Illustration only: FX share is assumed, not measured."""
import csv,sys,json,numpy as np
R=sys.argv[1]
c=list(csv.DictReader(open(f'{R}/kode-inti/data-inti-1991-2025.csv')));Q=[r['triwulan'] for r in c];n=len(Q);pos={q:i for i,q in enumerate(Q)}
S={k:np.array([float(r[k]) for r in c]) for k in('infl','pdb','kurs','kredit','bunga')};P=json.load(open(f'{R}/kode-inti/parameter-indeks.json'))
z=lambda k,x:(x-P['rata_rata'][k])/P['simpangan_baku'][k]*P['tanda'][k]
base=sum(z(k,S[k]) for k in S if k!='kredit')
def rec(x,s,w=8):
    t=pos[s];b=x[t-w:t].mean()
    for h in range(1,n-t-1):
        if x[t+h]<=b and x[t+h+1]<=b:return h
    return None
L=np.array([float(r['CRDQIDAPABIS']) for r in csv.DictReader(open(f'{R}/eksplorasi/B05/CRDQIDAPABIS.csv'))]);o=60
e=np.r_[np.zeros(0),np.cumsum(S['kurs'])/100]
for w in(0,.2,.4,.6):
    # assumed FX share w at 1997Q2; FX part follows the rupiah rate, remainder unchanged. Strip valuation from 1997Q3 on.
    b=pos['1997Q2'];adj=np.zeros(n)
    share=w
    for i in range(b+1,n):
        if i<=pos['1999Q4']:
            g=np.exp(e[i]-e[i-1]);v=share*(g-1);adj[i]=adj[i-1]+np.log1p(v);share=share*g/(1+v)
        else: adj[i]=adj[i-1]
    k=S['kredit'].copy();k[4:]-=100*(adj[4:]-adj[:-4])
    x=(base+z('kredit',k))/5;a,d=pos['1997Q3'],pos['1999Q4']
    y=(base-z('kredit',k))/5
    print(f'FX share {w:.0%}: credit growth 1998Q2 {k[pos["1998Q2"]]:.1f}; locked-sign peak {Q[a+int(x[a:d+1].argmax())]} {x[a:d+1].max():.2f}, recovery {rec(x,"1997Q3")}; flipped peak {Q[a+int(y[a:d+1].argmax())]} {y[a:d+1].max():.2f}, recovery {rec(y,"1997Q3")}')
