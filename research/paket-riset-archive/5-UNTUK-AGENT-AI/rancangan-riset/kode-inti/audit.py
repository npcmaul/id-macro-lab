import pandas as pd,numpy as np
R=lambda s:pd.read_csv(s+'.csv',parse_dates=[0],index_col=0).iloc[:,0].pipe(pd.to_numeric,errors='coerce')
import glob
for f in sorted(glob.glob('[A-Z]*.csv')):
    s=R(f[:-4]);d=s.index.to_series().diff().dt.days.max();x=np.log(s.where(s>0)).diff().abs()
    print(f[:-4],'n',len(s),'kosong',int(s.isna().sum()),'jeda maks',d,'| lompatan log terbesar',[(str(k)[:7],round(v,2)) for k,v in x.nlargest(3).items()])
import json
wb=lambda i:pd.Series({int(x['date']):x['value'] for x in json.load(open(f'wb_{i}.json'))[1]}).dropna().sort_index()
c=R('IDNCPIALLMINMEI');a=c.groupby(c.index.year).agg(['mean','count']);a=a[a['count']==12]['mean'].pct_change()*100;w=wb('FP.CPI.TOTL.ZG')
d=(a-w).dropna();print('CPI OECD vs WB beda abs median',d.abs().median().round(2),'maks',d.abs().nlargest(3).round(2).to_dict())
g=R('IDNGDPRQPSMEI');ga=g.groupby(g.index.year).agg(['mean','count']);ga=ga[ga['count']==4]['mean'];d=(ga-wb('NY.GDP.MKTP.KD.ZG')).dropna();print('PDB OECD vs WB',d.abs().median().round(2),d.abs().nlargest(4).round(2).to_dict())
r=R('IRSTCB01IDM156N');b=R('IR3TIB01IDM156N');j=pd.concat([r,b],axis=1).dropna();print('bunga vs antarbank korelasi',j.corr().iloc[0,1].round(3),'beda median 2015+',(j.iloc[:,1]-j.iloc[:,0])['2015':].median().round(2));print(r['2005-05':'2005-09'].tolist(),r['1997-06':'1998-09'].tolist(),r['2016-06':'2016-10'].tolist())
o=R('CCRETT01IDM661N');bb=R('RBIDBIS');j=pd.concat([np.log(o).diff(),np.log(bb).diff()],axis=1).dropna();print('REER OECD vs BIS korelasi perubahan',j.corr().iloc[0,1].round(3))
k=R('CRDQIDAPABIS');print(k.head(3).tolist(),k['2025':].to_dict())
