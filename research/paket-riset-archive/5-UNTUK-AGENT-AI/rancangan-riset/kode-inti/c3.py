from core import *
import ruptures as rpt
X=D.values;Z=(X-X.mean(0))/X.std(0);ix=list(D.index)
for p in(10,20,40):print('PELT pen',p,[str(ix[i]) for i in rpt.Pelt('l2',min_size=4).fit(Z).predict(pen=p)[:-1]])
S=Z*np.array([1,-1,1,-1,-1,1]);u,d,vt=np.linalg.svd(Z,full_matrices=False);f=u[:,0]*d[0];f*=np.sign(np.corrcoef(f,Z[:,0])[0,1]);print('PC1 varians',round(d[0]**2/(d**2).sum(),2),'bobot',dict(zip(D,(vt[0]*np.sign(vt[0][0])).round(2))))
s=fit(X,2)[1];hi=np.bincount(s).argmin()==s;print('PC1>p85 vs HMM2 ARI',round(ari(f>np.quantile(f,.85),hi),2))
sb=D[:'2023Q4'].values;s2=fit(sb,2)[1];s3=fit(sb,3)[1];n=len(sb);print('akhir 2023Q4 ARI K2,K3',round(ari(s2,s[:n]),2),round(ari(s3,fit(X,3)[1][:n]),2))
