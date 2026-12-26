import sys;O=sys.argv[1]
from core import *
import json
P=json.load(open('parameter-indeks.json'));D.round(6).rename_axis('triwulan').to_csv(O+'/data-inti-1991-2025.csv')
C=P['indikator'];f=sum((D[c]-P['rata_rata'][c])/P['simpangan_baku'][c]*P['tanda'][c]*P['bobot'] for c in C)
f.round(4).rename('indeks').rename_axis('triwulan').to_csv(O+'/indeks-1.0.csv');print(len(f),f.idxmax())
