import contextlib,io
with contextlib.redirect_stdout(io.StringIO()): exec(open('pilot.py').read())
r=np.random.default_rng(0)
y,s=res['infl 1960-2025',2]; y=np.array(y); hi=np.bincount(s).argmin(); H=(s==hi)
for th in (15,20,25): print('aturan inflasi >',th,'%: ARI vs HMM K2',round(ari((cpi.values>th).astype(int),H.astype(int)),2))
tr=y[1:][s[1:]!=s[:-1]];print('transisi',tr)
pres=np.array([1967,1998,1999,2001,2004,2014,2024]);ev=np.array([1963,1965,1966,1967,1968,1970,1971,1974,1978,1983,1983,1986,1988,1997,1997,1998,1999,2004,2005,2011,2016,2020,2020,2023])
def near(a,b,w=1):return sum(any(abs(t-e)<=w for e in b) for t in a)
for n,e in(('presiden',pres),('kebijakan',np.unique(ev))):
    o=near(tr,e);nul=[near(1961+(tr-1961+k)%65,e) for k in range(65)];print(n,'transisi dalam ±1 th:',o,'dari',len(tr),'| rerata geser melingkar',round(np.mean(nul),2),'p',round(np.mean(np.array(nul)>=o),2))
e=np.unique(ev);print('tahun kebijakan didahului rezim volatil (t-1):',round(np.mean([H[y==x-1][0] for x in e]),2),'| proporsi dasar',round(H.mean(),2))
X=S['infl 1960-2025'][1]
print('leave-one-year-out K2, ARI minimum:');o=[]
for i in range(len(X)):
    k=np.delete(np.arange(len(X)),i);_,q,_=fit(X[k],2,20);o.append((ari(q,s[k]),y[i]))
print(sorted(o)[:4])
c=np.array([t not in(1998,1999) for t in y]);_,q,_=fit(X[c],2);print('tanpa 1998-99 inflasi saja ARI',round(ari(q,s[c]),2),runs(list(y[c]),q))
c=y>=1970;_,q,_=fit(X[c],2);print('1970+ inflasi saja ARI',round(ari(q,s[c]),2),runs(list(y[c]),q))
