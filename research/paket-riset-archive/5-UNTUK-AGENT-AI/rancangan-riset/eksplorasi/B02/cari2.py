import sys,json,re,csv;sys.path.insert(0,'/tmp/w')
from cari import get,oa,run
import urllib.parse;from concurrent.futures import ThreadPoolExecutor
O='/tmp/lit';e=urllib.parse.quote
Q={'Q5b':'Indonesia structural break crisis 1997','Q9b':'Indonesia regime switching crisis','Q11':'Indonesia economic policy chronology','Q12':'Indonesia currency crisis early warning Markov','Q13':'Indonesia financial cycle credit business cycle','Q14':'Indonesia policy uncertainty index historical'}
jobs=[(k,q,db) for db in('OpenAlex','DOAJ') for k,q in Q.items()]
def pg(p):j=get(f"https://api.openalex.org/works?filter=title_and_abstract.search:{e('Indonesia Markov switching regime')}&per-page=50&page={p}");return ('Q2 hal '+str(p),'Indonesia Markov switching regime','OpenAlex'),j.get('meta',{}).get('count'),[oa(x) for x in j.get('results',[])]
def find(t):
    j=get(f"https://api.openalex.org/works?filter=title.search:{e(t)}&per-page=3");return [(x['id'].split('/')[-1],x['title'],x['publication_year'],x['cited_by_count'],x.get('referenced_works',[])) for x in j.get('results',[])]
seeds=["Indonesia's Financial Stress Events and Macroeconomic Dynamics","Monetary Policy and Financial Conditions in Indonesia","Introducing the Revised and Updated Financial Reform Database","A New Database of Financial Reforms"]
def cit(w,nm):
    out=[]
    for p in(1,2):
        j=get(f"https://api.openalex.org/works?filter=cites:{w},title_and_abstract.search:Indonesia&per-page=50&page={p}");out+=j.get('results',[])
        if len(j.get('results',[]))<50:break
    return ('sitasi maju '+nm,w,'OpenAlex'),len(out),[oa(x) for x in out]
def back(refs,nm):
    out=[]
    for i in range(0,len(refs),50):
        j=get("https://api.openalex.org/works?filter=openalex:"+'|'.join(r.split('/')[-1] for r in refs[i:i+50])+"&per-page=50");out+=[x for x in j.get('results',[]) if 'indones' in ((x.get('title') or '')+' '.join(x.get('abstract_inverted_index') or {})).lower()]
    return ('sitasi mundur '+nm,'','OpenAlex'),len(refs),[oa(x) for x in out]
with ThreadPoolExecutor(5) as p:
    res=list(p.map(run,jobs))+list(p.map(pg,(2,3)));fs=list(p.map(find,seeds))
    T=[]
    for s,f in zip(seeds,fs):
        print(s[:50],[(x[0],x[1][:60],x[2],x[3],len(x[4])) for x in f])
        if f:x=max(f,key=lambda x:x[3]);T.append((x[0],s[:25],x[4]))
    res+=list(p.map(lambda t:cit(t[0],t[1]),T))+list(p.map(lambda t:back(t[2],t[1]),T[:2]))
K=json.load(open(O+'/kandidat.json'));S={re.sub(r'[^a-z0-9]','',x['judul'].lower())[:90]:x for x in K};al=[]
for (k,q,db),n,r in res:
    al.append([db,k,q,n,len(r)]);print(*al[-1],sep=' | ')
    for x in r:
        key=re.sub(r'[^a-z0-9]','',x['judul'].lower())[:90]
        if key:
            s=S.setdefault(key,dict(x,asal=[]));s['asal']=sorted(set(s['asal'])|{db+':'+k})
            for f in('abstrak','doi','oid'):
                if len(str(x[f]))>len(str(s[f])):s[f]=x[f]
json.dump(list(S.values()),open(O+'/kandidat2.json','w'));csv.writer(open(O+'/alur2.csv','w',newline='')).writerows(al)
print('unik',len(S))
# seleksi tahap 1
kw=r'markov|regime|rezim|switching|financial stress|stress index|stres keuangan|tekanan keuangan|financial condition|kondisi keuangan|financial cycle|siklus|business cycle|structural break|perubahan struktur|early warning|peringatan dini|deteksi krisis|crisis detection|stabilitas sistem keuangan|financial stability index|policy (database|dataset|index)|narrative|chronolog|kronologi|sejak kemerdekaan|since independence|policy uncertainty|reform'
A=[x for x in S.values() if 'indones' in (x['judul']+' '+x['abstrak']).lower() and re.search(kw,(x['judul']+' '+x['abstrak']).lower())]
print('lolos kata kunci',len(A));json.dump(A,open(O+'/tahap1.json','w'))
