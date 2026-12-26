from core import *
def fitl(X,K,L,n=20):
    Z=(X-X.mean(0))/X.std(0);b=None
    for r in range(n):
        try:
            h=GaussianHMM(K,'diag',n_iter=200,tol=1e-3,random_state=r,min_covar=1e-2).fit(Z,L);l=h.score(Z,L)
            if b is None or l>b[0]:b=(l,h)
        except Exception:pass
    return b[1].predict(Z,L)
X=D.values;ix=list(D.index);k=np.array([not('1997Q3'<=str(t)<='1999Q4') for t in ix]);a=int((np.array([str(t)<'1997Q3' for t in ix])).sum());L=[a,k.sum()-a]
for K in(2,3):
    s=fit(X,K)[1][k];z=fitl(X[k],K,L);print('dua segmen, tanpa 1997-99 K',K,'ARI',round(ari(z,s),2),runs([t for t,b in zip(ix,k) if b],z))
# skala tetap dari sampel penuh
m,sd=X.mean(0),X.std(0)
