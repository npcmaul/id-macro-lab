"""How far is each case-study result from flipping? Also last-quarter status for censored rows."""
import csv,sys,json
sys.argv=[sys.argv[0],sys.argv[1]]
R=sys.argv[1]
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'recheck.py')).read())
P=json.load(open(f'{R}/kode-inti/parameter-indeks.json'))
S['index_unrounded']=[sum((S[c][i]-P['rata_rata'][c])/P['simpangan_baku'][c]*P['tanda'][c]*.2 for c in P['indikator']) for i in range(n)]
t=pos['2020Q1']
for nm in ('index','index_unrounded'):
    x=S[nm]
    for w in (4,8,12):
        b=sum(x[t-w:t])/w
        print(nm,w,'baseline %.5f'%b,rule(x,1,t,w),'last quarter worse:',x[-1]>b,{Q[i]:round(x[i]-b,5) for i in range(pos['2024Q1'],n)})
print('baseline length sweep, index 2020Q1:',{w:rule(S['index_unrounded'],1,t,w)[:2] for w in range(4,17)})
sd=(sum((v-sum(S['index_unrounded'])/n)**2 for v in S['index_unrounded'])/n)**.5
print('index sd',round(sd,3))
print('tolerance sweep (baseline + k):')
def rt(x,s,t,w,k):
    b=sum(x[t-w:t])/w+s*k; bad=[(v-b)*s>0 for v in x]
    f=next((i for i in range(t,min(t+5,n)) if bad[i]),None)
    if f is None:return 'none'
    for i in range(f+1,n-1):
        if not bad[i] and not bad[i+1]:return i-t
    return '>=%d'%(n-t-(0 if bad[-1] else 1))
for s0 in ('1997Q3','2020Q1'):
    for nm,sg in SER:
        x=S[nm]; m=sum(x)/n; sd=(sum((v-m)**2 for v in x)/n)**.5
        pre=x[pos[s0]-8:pos[s0]]; mp=sum(pre)/8; sp=(sum((v-mp)**2 for v in pre)/7)**.5
        print(s0,nm,sg,'pre-shock sd %.2f'%sp,{k:rt(x,sg,pos[s0],8,k*sp) for k in (0,.1,.25,.5,1)})
print('censored rows whose last quarter is NOT worse:')
for s0 in ST:
    for nm,sg in SER:
        for w in (4,8,12):
            if rule(S[nm],sg,s0,w)[0]=='cens':
                b=sum(S[nm][s0-w:s0])/w
                if (S[nm][-1]-b)*sg<=0: print(Q[s0],nm,sg,w)
