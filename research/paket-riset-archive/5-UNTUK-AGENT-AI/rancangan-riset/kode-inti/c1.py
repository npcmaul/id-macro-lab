from core import *
for nm,cols in {'enam':list(D),'tanpa kurs':['infl','pdb','reer','kredit','bunga'],'tanpa bunga':['infl','pdb','reer','kredit']}.items():
    X=D[cols].values;ix=list(D.index);print('\n#',nm)
    for K in(1,2,3,4):
        bic,s,h,_,_=fit(X,K);print(K,'BIC',round(bic,1),np.bincount(s).tolist(),runs(ix,s) if 1<K<4 else '')
        if K in(2,3):
            if nm=='enam':print(D[cols].groupby(s).mean().round(1).to_string())
            for e,(a,b) in EPS.items():
                k=np.array([not(pd.Period(a)<=t<=pd.Period(b)) for t in ix]);qq=fit(X[k],K)[1];print('   buang',e,'ARI',round(ari(qq,s[k]),2),np.bincount(qq).tolist())
