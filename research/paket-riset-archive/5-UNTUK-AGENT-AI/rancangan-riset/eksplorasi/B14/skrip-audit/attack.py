"""Adversarial tests on B14: what drives index recovery, and does the shock date matter?"""
import csv,sys,io,contextlib,os,json
R=sys.argv[1]
with contextlib.redirect_stdout(io.StringIO()):
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'recheck.py')).read())
P=json.load(open(f'{R}/kode-inti/parameter-indeks.json')); C=P['indikator']
Z={c:[(v-P['rata_rata'][c])/P['simpangan_baku'][c]*P['tanda'][c] for v in S[c]] for c in C}
def ix(w): return [sum(w[c]*Z[c][i] for c in w)/len(w) for i in range(n)]
V={'locked':ix({c:1 for c in C}),'credit flipped':ix({c:(-1 if c=='kredit' else 1) for c in C})}
for d in C: V['without '+d]=ix({c:1 for c in C if c!=d})
def f(o): return {'none':'not worse','rec':str(o[1]),'cens':'>=%d'%(o[1]+1)}[o[0]]
print('start of shock, index variant, duration at baselines 4/8/12 (cens printed as elapsed+1)')
for a in ('1997Q3','2020Q1'):
    for k,x in V.items(): print(a,f'{k:18}',[f(rule(x,1,pos[a],w)) for w in (4,8,12)])
print('\nshifted start date: recovery quarter (8q baseline)')
for a in ('1997Q3','2020Q1'):
    for nm,sg in SER:
        out=[]
        for d in (-2,-1,0,1,2):
            t=pos[a]+d; o=rule(S[nm],sg,t,8)
            out.append(Q[t+o[1]] if o[0]=='rec' else o[0])
        print(a,f'{nm:15}{sg:+d}',out)
