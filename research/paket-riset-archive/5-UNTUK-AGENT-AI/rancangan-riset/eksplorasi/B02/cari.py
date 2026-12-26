"""Cari di OpenAlex, Crossref, DOAJ. Keluaran: kandidat.csv dan alur.csv"""
import json,urllib.request,urllib.parse,csv,re,sys,time
from concurrent.futures import ThreadPoolExecutor
O=(sys.argv+['/tmp/lit'])[1]
Q={'Q1':'Indonesia economic policy dataset narrative history','Q2':'Indonesia Markov switching regime','Q3':'Indonesia financial conditions index','Q4':'Indonesia financial stress index','Q5':'Indonesia business cycle structural break 1997 crisis','Q6':'Indonesia monetary policy regime change','Q7':'indeks stabilitas sistem keuangan Indonesia','Q8':'kebijakan ekonomi Indonesia sejak kemerdekaan','Q9':'Indonesia hidden Markov model economy','Q10':'Indonesia policy reform database'}
def get(u):
    for i in range(4):
        try:return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'literature-review-script/1.0'}),timeout=40))
        except Exception as e:err=e;time.sleep(2+3*i)
    return {'galat':str(err)}
strip=lambda t:re.sub(r'\s+',' ',re.sub('<[^>]+>',' ',t or '')).strip()
def inv(a):
    if not a:return ''
    p=[(i,w) for w,l in a.items() for i in l];return ' '.join(w for _,w in sorted(p))
def oa(x):return dict(doi=(x.get('doi') or '').replace('https://doi.org/','').lower(),judul=strip(x.get('title')),tahun=x.get('publication_year'),penulis='; '.join(a['author']['display_name'] for a in x.get('authorships',[])[:4]),abstrak=strip(inv(x.get('abstract_inverted_index'))),url=x.get('doi') or x['id'],oid=x['id'].split('/')[-1])
def run(a):
    k,q,db=a;e=urllib.parse.quote
    if db=='OpenAlex':
        j=get(f'https://api.openalex.org/works?filter=title_and_abstract.search:{e(q)}&per-page=50');return a,j.get('meta',{}).get('count',j.get('galat')),[oa(x) for x in j.get('results',[])]
    if db=='Crossref':
        j=get(f'https://api.crossref.org/works?query.bibliographic={e(q)}&rows=50').get('message',{})
        return a,j.get('total-results','galat'),[dict(doi=x.get('DOI','').lower(),judul=strip((x.get('title') or [''])[0]),tahun=(x.get('issued',{}).get('date-parts') or [[None]])[0][0],penulis='; '.join(p.get('family','') for p in x.get('author',[])[:4]),abstrak=strip(x.get('abstract')),url='https://doi.org/'+x.get('DOI',''),oid='') for x in j.get('items',[])]
    j=get(f'https://doaj.org/api/search/articles/{e(q)}?pageSize=50');r=[]
    for x in j.get('results',[]):
        b=x['bibjson'];d=next((i['id'] for i in b.get('identifier',[]) if i.get('type')=='doi' and i.get('id')),'')
        r.append(dict(doi=d.lower(),judul=strip(b.get('title')),tahun=b.get('year'),penulis='; '.join(p.get('name','') for p in b.get('author',[])[:4]),abstrak=strip(b.get('abstract')),url='https://doi.org/'+d if d else (b.get('link') or [{}])[0].get('url',''),oid=''))
    return a,j.get('total',j.get('galat')),r
if __name__=='__main__':
    jobs=[(k,q,db) for db in('OpenAlex','Crossref','DOAJ') for k,q in Q.items()]
    with ThreadPoolExecutor(5) as p:res=list(p.map(run,jobs))
    S={};al=[]
    for (k,q,db),n,r in res:
        al.append([db,k,q,n,len(r)])
        for x in r:
            key=re.sub(r'[^a-z0-9]','',x['judul'].lower())[:90]
            if not key:continue
            s=S.setdefault(key,dict(x,asal=set()));s['asal'].add(db+':'+k)
            for f in('abstrak','doi','oid'):
                if len(str(x[f]))>len(str(s[f])):s[f]=x[f]
    json.dump([dict(v,asal=sorted(v['asal'])) for v in S.values()],open(O+'/kandidat.json','w'))
    csv.writer(open(O+'/alur.csv','w',newline='')).writerows([['basis_data','id','string','total_hasil','diambil'],*al])
    for a in al:print(*a,sep=' | ')
    print('unik',len(S))
