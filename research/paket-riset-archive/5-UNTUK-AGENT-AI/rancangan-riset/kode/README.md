# Pilot rezim tahunan
Jalankan dari folder ini: `pip install -r requirements.txt`, lalu `python pilot.py`, `python extra.py`, `python power.py`.
`pilot.py` memuat HMM, BIC, PELT, dan cek CPI terhadap deflator. `extra.py` memuat baseline aturan, plasebo geser melingkar, dan buang satu tahun. `power.py` memuat simulasi daya uji.
Data: World Bank WDI lewat DataHub (CC BY 4.0) dan Maddison Project 2020 lewat Our World in Data, baris Indonesia saja. Diunduh 25 Desember 2026. Checksum ada di data/SHA256SUMS.
