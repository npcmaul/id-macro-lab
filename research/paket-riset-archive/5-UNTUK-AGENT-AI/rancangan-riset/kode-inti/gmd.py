import pandas as pd,numpy as np
d=pd.read_csv('/tmp/gmd/g.csv',low_memory=False);d=d[d.ISO3=='IDN'].set_index('year');d.to_csv('/tmp/gmd/idn.csv')
e=d.loc[1945:2025]
for c in e.columns:
    s=pd.to_numeric(e[c],errors='coerce').dropna()
    if len(s):
        y=np.array(s.index);gap=[int(a) for a in range(y[0],y[-1]) if a not in set(y)]
        print(c,len(s),y[0],y[-1],'celah',gap[:12])
i=[c for c in('infl','CPI','rGDP','cgovdebt_GDP','govdef_GDP','cgovdef_GDP','USDfx','M2','BankingCrisis','CurrencyCrisis','SovDebtCrisis') if c in e]
print(e.loc[1945:1970,i].to_string());print(e.loc[1996:2002,i].to_string())
for c in i:
    if 'Crisis' in c:print(c,list(e.index[pd.to_numeric(e[c],errors='coerce')==1]))
