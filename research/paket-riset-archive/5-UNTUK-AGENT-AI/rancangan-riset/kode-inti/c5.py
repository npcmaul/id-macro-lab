from core import *
C=['infl','pdb','kurs','kredit','bunga'];sg=np.array([1,-1,1,-1,1]);X=D[C].values;ix=list(D.index)
def idx(tr,al,eq=False):
    m,s=tr.mean(0),tr.std(0);Z=(tr-m)/s;w=sg/5. if eq else np.linalg.svd(Z,full_matrices=False)[2][0]
    if w[0]<0:w=-w
    return (al-m)/s@w,w
r=lambda a,b:(round(np.corrcoef(a,b)[0,1],2),round(pd.Series(a).rank().corr(pd.Series(b).rank()),2))
for eq,n in((0,'komponen utama'),(1,'bobot sama')):
    f,w=idx(X,X,eq);print('\n#',n,'bobot',w.round(2),'puncak',[str(ix[i]) for i in np.argsort(-f)[:6]])
    for e,(a,b) in EPS.items():
        k=np.array([not(pd.Period(a)<=t<=pd.Period(b)) for t in ix]);g,w2=idx(X[k],X,eq);print('buang',e,'(pearson,spearman) pada triwulan sisa',r(f[k],g[k]),'bobot',w2.round(2))
    k=np.array([t.year>=2003 for t in ix]);g,_=idx(X[k],X,eq);print('estimasi 2003+ vs penuh, triwulan 2003+',r(f[k],g[k]))
    # luar sampel: AR1 vs random walk untuk indeks realtime
    t0=ix.index(pd.Period('2005Q1'));E={'rw':[], 'ar1':[]}
    for t in range(t0,len(X)):
        h,_=idx(X[:t],X[:t+1],eq);A=np.c_[np.ones(t-1),h[:t-1]];b=np.linalg.lstsq(A,h[1:t],rcond=None)[0];E['rw'].append(abs(h[t]-h[t-1]));E['ar1'].append(abs(h[t]-b@[1,h[t-1]]))
    print('MAE',{k:round(np.mean(v),3) for k,v in E.items()})
    for y in('2008Q4','2013Q4','2015Q3','2020Q2'):print(y,'persentil sejak 2003',round((f[k]<=f[ix.index(pd.Period(y))]).mean(),2),end=' | ')
f,_=idx(X,X);g,_=idx(X,X,True);print('\nPCA vs bobot sama',r(f,g),'2003+',r(f[k],g[k]))
