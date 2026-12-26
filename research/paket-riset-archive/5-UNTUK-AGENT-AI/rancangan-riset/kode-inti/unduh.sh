#!/bin/bash
# Mengunduh seri dari FRED, World Bank, dan IMF ke folder kerja. Jalankan sebelum skrip lain.
set -e
for s in CCUSMA02IDM618N IDNCPIALLMINMEI CCRETT01IDM661N RBIDBIS CRDQIDAPABIS IRSTCB01IDM156N IR3TIB01IDM156N IDNGDPRQPSMEI NAEXKP01IDQ661S NGDPRSAXDCIDQ QIDN628BIS TRESEGIDM052N SPASTT01IDM661N; do curl -sSf -o $s.csv "https://fred.stlouisfed.org/graph/fredgraph.csv?id=$s"; done
for i in FP.CPI.TOTL.ZG NY.GDP.MKTP.KD.ZG FI.RES.TOTL.CD FB.AST.NPER.ZS FB.BNK.CAPA.ZS; do curl -sSf -o wb_$i.json "https://api.worldbank.org/v2/country/IDN/indicator/$i?format=json&per_page=100"; done
curl -sSf -o t4.txt "https://api.imf.org/external/sdmx/2.1/data/CPI/IDN.CPI._T.IX.M?startPeriod=2024-01"
sha256sum *.csv wb_*.json t4.txt > SHA256SUMS
