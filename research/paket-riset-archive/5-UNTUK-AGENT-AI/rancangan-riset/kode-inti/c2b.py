from core import *
import sys;KS=[int(sys.argv[1])]
from scipy.special import logsumexp
X=D.values;ix=list(D.index);t0=ix.index(pd.Period('2005Q1'));S={k:[] for k in('AR1','ambang','HMM2','HMM3')};E={k:[] for k in S}
H={}
def lp(Zt,m,v):return norm.logpdf(Zt,m,np.sqrt(v)).sum(-1)
for t in range(t0,len(X)):
    tr=X[:t];m,s=tr.mean(0),tr.std(0);Z=(tr-m)/s;z=(X[t]-m)/s
    # AR1
    mu=[];sd=[]
    for j in range(X.shape[1]):
        A=np.c_[np.ones(t-1),Z[:-1,j]];b=np.linalg.lstsq(A,Z[1:,j],rcond=None)[0];mu.append(b@[1,Z[-1,j]]);sd.append((Z[1:,j]-A@b).std(ddof=2))
    S['AR1'].append(norm.logpdf(z,mu,sd).sum());E['AR1'].append(np.abs(z-mu).mean())
    # ambang p85 inflasi atau depresiasi
    c=np.quantile(Z[:,[0,2]],.85,0);st=(Z[:,[0,2]]>c).any(1).astype(int);P=np.array([[((st[:-1]==i)&(st[1:]==j)).sum()+1 for j in(0,1)] for i in(0,1)],float);P/=P.sum(1,keepdims=True);w=P[st[-1]]
    M=np.array([Z[st==k].mean(0) for k in(0,1)]);V=np.array([Z[st==k].var(0)+1e-2 for k in(0,1)])
    S['ambang'].append(logsumexp(np.log(w)+lp(z,M,V)));E['ambang'].append(np.abs(z-w@M).mean())
    for K in KS:
        if (t-t0)%4==0:H[K]=fit(tr,K)[2:]
        h,mm,ss=H[K];Zh=(tr-mm)/ss;zz=(X[t]-mm)/ss;w=h.predict_proba(Zh)[-1]@h.transmat_;V=np.array([np.diag(c) for c in h.covars_])
        S[f'HMM{K}'].append(logsumexp(np.log(w+1e-300)+lp(zz,h.means_,V))+np.log(s/ss).sum());E[f'HMM{K}'].append(np.abs((w@h.means_*ss+mm-m)/s-z).mean())
print('n uji',len(S['AR1']));
for k in [q for q in S if S[q]]:print(k,'rerata log density',round(np.mean(S[k]),2),'median',round(np.median(S[k]),2),'tanpa 2020-21',round(np.mean([v for v,p in zip(S[k],ix[t0:]) if p.year not in(2020,2021)]),2),'MAE',round(np.mean(E[k]),3))
