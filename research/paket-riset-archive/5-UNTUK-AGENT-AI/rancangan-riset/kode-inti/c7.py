"""Serangan pada indeks-1.0. Tiap serangan mengganti satu pilihan, lalu membandingkan urutan triwulan."""
from core import *
C=['infl','pdb','kurs','kredit','bunga'];sg=pd.Series([1,-1,1,-1,1.],C);X=D[C]
f=lambda X,s=sg:(((X-X.mean())/X.std(ddof=0))*s).mean(axis=1)
b=f(X);k=~((X.index>='1997Q3')&(X.index<='1999Q4'));late=X.index>='2003Q1';sp=lambda a,c:a.rank().corr(c.rank())
top=lambda s:set(s[late].nlargest(10).index.astype(str))
A={}
Y=X.copy();Y['bunga']=X.bunga-X.bunga.rolling(20,min_periods=8).mean();A['bunga sebagai selisih dari rata-rata 5 tahun']=(Y.dropna(),sg)
Y=X.copy();Y['bunga']=X.bunga-X.infl;A['bunga riil']=(Y,sg)
A['tanda kredit dibalik (kredit cepat = rentan)']=(X,sg*pd.Series([1,1,1,-1,1],C))
Y=X.copy();Y['kurs']=X.kurs.rolling(4).sum();A['kurs perubahan 4 triwulan']=(Y.dropna(),sg)
A['standardisasi median dan MAD']=None
Y=X.clip(X.quantile(.05),X.quantile(.95),axis=1);A['nilai ekstrem dipotong 5 persen']=(Y,sg)
print('puncak dasar sejak 2003',sorted(top(b)))
for n,v in A.items():
    if v is None:
        g=(((X-X.median())/((X-X.median()).abs().median()*1.4826))*sg).mean(axis=1)
    else:g=f(*v)
    i=g.index;kk=pd.Series(k,X.index)[i];ll=i>='2003Q1'
    print(f"{n}: penuh {sp(b[i],g):.2f} | tanpa 1997-99 {sp(b[i][kk],g[kk]):.2f} | 2003+ {sp(b[i][ll],g[ll]):.2f} | 10 puncak yang sama {len(top(b)&set(g[ll].nlargest(10).index.astype(str)))}")
# kontribusi tiap indikator pada puncak
z=((X-X.mean())/X.std(ddof=0))*sg/5
for t in('1998Q3','2005Q4','2008Q4','2013Q4','2015Q3','2020Q2'):print(t,'indeks %.2f'%b[t],z.loc[t].round(2).to_dict())
print('rata-rata indeks per 5 tahun',b.groupby((b.index.year//5)*5).mean().round(2).to_dict())
