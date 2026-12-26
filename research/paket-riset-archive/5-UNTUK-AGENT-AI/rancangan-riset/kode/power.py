import numpy as np
r=np.random.default_rng(1)
def sim(T,E,ntr,HR,w=12,n=400,B=199):
    rej=0
    for _ in range(n):
        ev=r.choice(T,E,replace=False);W=np.zeros(T,bool)
        for e in ev:W[e:e+w]=1
        b=ntr/(W.sum()*HR+(~W).sum());tr=r.random(T)<np.where(W,HR*b,b)
        s=(tr&W).sum();null=np.array([(np.roll(tr,k)&W).sum() for k in r.integers(1,T,B)])
        rej+=(1+(null>=s).sum())/(B+1)<=.05
    return rej/n
for T,l in((552,'bulanan 1980-2025'),(312,'bulanan 2000-2025')):
  for E in(10,20):
    for nt in(8,15):
      print(l,'kebijakan',E,'transisi',nt,{h:round(sim(T,E,nt,h),2) for h in(1,2,3,5)})
