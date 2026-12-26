import pandas as pd,glob
for f in sorted(glob.glob('/tmp/gmd/raw_*.csv')):
    try:d=pd.read_csv(f,low_memory=False)
    except Exception as e:print(f,'x');continue
    if 'ISO3' not in d:print(f,list(d.columns)[:5]);continue
    d=d[(d.ISO3=='IDN')&d.year.between(1943,1972)].dropna(axis=1,how='all').set_index('year').drop(columns=['ISO3','countryname','id'],errors='ignore');print(f);print(d.loc[[y for y in(1945,1947,1948,1949,1951,1958,1960,1966,1970) if y in d.index]].T.to_string()[:2600])
