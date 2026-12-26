import pandas as pd,numpy as np,warnings,sys;warnings.filterwarnings('ignore')
from hmmlearn.hmm import GaussianHMM
from sklearn.metrics import adjusted_rand_score as ari
import ruptures as rpt
D='data/'
f=lambda p:(lambda d:d[d['Country Code']=='IDN'].set_index('Year')['Inflation'])(pd.read_csv(D+p))
cpi=f('datasets_inflation_main_data_inflation-consumer.csv');dfl=f('infdef.csv')
m=pd.read_csv(D+'mad.csv');m=m[m.Entity=='Indonesia'].set_index('Year');g=(np.log(m.GDP).diff()*100).loc[1950:]
print('cek konsistensi CPI vs deflator |selisih log|>0.10');x=pd.DataFrame({'cpi':np.log1p(cpi/100),'def':np.log1p(dfl/100)}).dropna();x['d']=x.cpi-x['def'];print((x[abs(x.d)>.10]).round(2).T.to_string());print('korelasi 1970+',x.loc[1970:].corr().iloc[0,1].round(3),'semua tanpa 1966',x.drop(1966).corr().iloc[0,1].round(3))
def fit(X,K,seeds=20):
    Z=(X-X.mean(0))/X.std(0);best=None
    for s in range(seeds):
        try:
            h=GaussianHMM(K,'diag',n_iter=300,random_state=s,min_covar=1e-2).fit(Z);l=h.score(Z)
            if best is None or l>best[0]:best=(l,h)
        except Exception:pass
    l,h=best;d=Z.shape[1];p=K*K-1+2*K*d;return -2*l+p*np.log(len(Z)),h.predict(Z),h
def runs(y,s):
    o=[];a=0
    for i in range(1,len(s)+1):
        if i==len(s) or s[i]!=s[a]:o.append(f'{y[a]}-{y[i-1]}:{s[a]}');a=i
    return ' '.join(o)
S={'infl 1960-2025':(cpi.index,np.log1p(cpi.values/100)[:,None])}
b=pd.DataFrame({'p':np.log1p(cpi/100),'g':g}).dropna()
S['infl+growth 1960-2018']=(b.index,b.values)
for st in (1970,1980):
    c=b.loc[st:];S[f'infl+growth {st}-2018']=(c.index,c.values)
c=b.loc[1970:].drop([1998,1999]);S['1970-2018 tanpa 1998-99']=(c.index,c.values)
res={}
for n,(y,X) in S.items():
    print('\n==',n,'T=',len(X))
    for K in (1,2,3,4):
        bic,s,h=fit(X,K);res[n,K]=(y,s);print(K,'BIC',round(bic,1),'| ukuran',np.bincount(s,minlength=K),'|',runs(list(y),s) if K>1 else '')
print('\nARI tumpang tindih antar sampel, K=2/3')
for K in (2,3):
    a=pd.Series(res['infl+growth 1960-2018',K][1],index=res['infl+growth 1960-2018',K][0])
    for n in list(S)[2:]:
        q=pd.Series(res[n,K][1],index=res[n,K][0]);i=a.index.intersection(q.index);print(K,n,round(ari(a[i],q[i]),2))
print('\nPELT rbf/l2 pada log inflasi')
Z=np.log1p(cpi.values/100);
for lab,yy,zz in (('1960+',cpi.index,Z),('1970+',cpi.index[10:],Z[10:])):
    z=(zz-zz.mean())/zz.std()
    for pen in (2,4,8):
        bk=rpt.Pelt('l2',min_size=3).fit(z).predict(pen=pen);print(lab,'pen',pen,[int(yy[i]) for i in bk[:-1]])
