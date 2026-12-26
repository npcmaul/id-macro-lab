import pandas as pd,numpy as np,warnings,sys,logging
warnings.filterwarnings('ignore');logging.disable(50)
from hmmlearn.hmm import GaussianHMM
from sklearn.metrics import adjusted_rand_score as ari
from scipy.stats import norm
R=lambda s:pd.read_csv(s+'.csv',parse_dates=[0],index_col=0).iloc[:,0].pipe(pd.to_numeric,errors='coerce')
q=lambda s:s.groupby(s.index.to_period('Q')).mean()
def cpi_full():
    import re
    c=R('IDNCPIALLMINMEI');t=dict(re.findall(r'TIME_PERIOD="(\d{4}-M\d\d)"[^>]*OBS_VALUE="([^"]+)"',open('t4.txt').read()))
    i=pd.Series({pd.Timestamp(k.replace('-M','-')+'-01'):float(v) for k,v in t.items()}).sort_index()
    j=pd.concat([c,i],axis=1).dropna();r=(j.iloc[:,0]/j.iloc[:,1]);print('sambungan CPI: tumpang tindih',len(j),'variasi rasio maks/min-1',round(r.max()/r.min()-1,5))
    e=i[i.index>c.index[-1]]*r.iloc[-1];return pd.concat([c,e])
cp=q(cpi_full());rate=q(R('IRSTCB01IDM156N'));ib=q(R('IR3TIB01IDM156N'));rate=pd.concat([rate,(ib-0.79)[ib.index>rate.index[-1]]])
cr=R('CRDQIDAPABIS');cr.index=cr.index.to_period('Q')
g=R('IDNGDPRQPSMEI');g.index=g.index.to_period('Q')
D=pd.DataFrame({'infl':np.log(cp).diff(4)*100,'pdb':g,'kurs':np.log(q(R('CCUSMA02IDM618N'))).diff()*100,'reer':np.log(q(R('CCRETT01IDM661N'))).diff()*100,'kredit':(np.log(cr)-np.log(cp)).diff(4)*100,'bunga':rate}).loc['1991Q1':'2025Q4']
print('T',len(D),'kosong',D.isna().sum().to_dict());D=D.dropna();print(D.corr().round(2).to_string())
print('VIF',dict(zip(D,np.diag(np.linalg.inv(D.corr())).round(1))))
def fit(X,K,n=20):
    m,s=X.mean(0),X.std(0);Z=(X-m)/s;b=None
    for r in range(n):
        try:
            h=GaussianHMM(K,'diag',n_iter=200,tol=1e-3,random_state=r,min_covar=1e-2).fit(Z);l=h.score(Z)
            if b is None or l>b[0]:b=(l,h)
        except Exception:pass
    l,h=b;p=K*K-1+2*K*Z.shape[1];return -2*l+p*np.log(len(Z)),h.predict(Z),h,m,s
def runs(ix,s):
    o=[];a=0
    for i in range(1,len(s)+1):
        if i==len(s) or s[i]!=s[a]:o.append(f'{ix[a]}..{ix[i-1]}:{s[a]}');a=i
    return ' '.join(o)
EPS={'1997-99':('1997Q3','1999Q4'),'2008-09':('2008Q3','2009Q4'),'2013-15':('2013Q3','2015Q4'),'2020-21':('2020Q1','2021Q4')}
