"""Kunci indeks bobot sama, lalu uji dengan dua seri yang tidak dipakai indeks.

Harapan yang ditulis sebelum uji dijalankan (25 Desember 2026):
 H-a indeks lebih tinggi saat harga saham turun (korelasi dengan imbal hasil 4 triwulan negatif)
 H-b indeks lebih tinggi saat cadangan devisa turun (korelasi dengan pertumbuhan 4 triwulan negatif)
 Lolos jika kedua tanda negatif dan |Spearman| >= 0,30 pada sampel penuh DAN tanpa 1997Q3-1999Q4.
"""
import json,hashlib,sys
from core import *
C=['infl','pdb','kurs','kredit','bunga'];sg=np.array([1,-1,1,-1,1.])
X=D[C];m,s=X.mean(),X.std(ddof=0);f=((X-m)/s*sg/5).sum(axis=1)
ref=f['2003Q1':];P={'versi':'indeks-1.0','dikunci':'2026-12-25','sampel_parameter':'1991Q1-2025Q4','indikator':C,'tanda':dict(zip(C,sg.tolist())),'bobot':0.2,'rata_rata':m.round(6).to_dict(),'simpangan_baku':s.round(6).to_dict(),'ambang_tertekan_persentil90_2003_2025':round(float(ref.quantile(.9)),4)}
json.dump(P,open('parameter-indeks.json','w'),indent=1);print(json.dumps(P))
sp=lambda a,b:a.rank().corr(b.rank())
k=~((f.index>='1997Q3')&(f.index<='1999Q4'));L=pd.Series(k,f.index)
def ext(name,fn):
    try:z=q(R(name))
    except Exception as e:print(name,'tidak ada',e);return
    z=(np.log(z).diff(4)*100).rename('z');d=pd.concat([f.rename('f'),z],axis=1).dropna();d2=d[L.reindex(d.index)]
    print(fn,'n',len(d),d.index[0],d.index[-1],'penuh %.2f'%sp(d.f,d.z),'| tanpa 1997-99 n',len(d2),'%.2f'%sp(d2.f,d2.z),'| 2003+ %.2f'%sp(d['2003Q1':].f,d['2003Q1':].z))
ext('SPASTT01IDM661N','harga saham');ext('TRESEGIDM052N','cadangan devisa')
print('buang satu indikator (Spearman penuh | tanpa 1997-99):')
for c in C:
    g=((X-m)/s*sg).drop(columns=c).mean(axis=1);print(' tanpa',c,'%.2f | %.2f'%(sp(f,g),sp(f[k],g[k])))
print('triwulan di atas ambang sejak 2003:',[str(i) for i in ref.index[ref>=ref.quantile(.9)]])
