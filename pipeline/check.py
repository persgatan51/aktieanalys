# Jämför nya ./app med den version som ligger i appen (./prev). Godkända filer läggs i ./ut. Avslutar med fel om kurserna inte duger.
import json,os,shutil,glob,statistics as st,datetime as dt
if not os.path.exists('prev/stocks.json'):
    # allra första körningen: inget att jämföra med, kräv en rimlig mängd bolag i stället
    shutil.copytree('app','prev',dirs_exist_ok=True)
    if len(json.load(open('app/stocks.json')))<640:print('STOPP, för få bolag');raise SystemExit(1)
J=lambda p:json.load(open(p));bad=[];ut=[];shutil.rmtree('ut',ignore_errors=True);os.makedirs('ut')
LISTOR=('large','mid','small','fn')
S=J('app/stocks.json');P=[o for o in J('prev/stocks.json') if o['mk'] in LISTOR]
a={o['s']:o for o in S};b={o['s']:o for o in P};both=[s for s in a if s in b]
def need(ok,t):
    print('ok ' if ok else 'FEL',t)
    if not ok:bad.append(t)
def cnt(L,k):return sum(o.get(k) is not None and o.get(k)!='' for o in L)
bo=[o for o in P if o['s'] not in a];print('BORTA sedan sist:',', '.join(f"{o['n']} ({o['s']}, {o['mk']})" for o in bo) or 'ingen') # har Avanza bytt kortnamn? Se namn.py
need(len(S)>=.95*len(P),f'antal aktier {len(S)} (förut {len(P)})')
for m in LISTOR:
    x,y=[sum(o['mk']==m for o in L) for L in(S,P)];need(x>=.9*y,f'lista {m}: {x} (förut {y})')
for k in('px','mc','sec','d1','y1','pe','pb','dy','roe','om','beta','hi','m200'):
    x,y=cnt(S,k),cnt(P,k);need(x>=.9*y,f'uppgiften {k}: {x} (förut {y})')
r=[a[s]['px']/b[s]['px'] for s in both if b[s]['px']];need(.8<st.median(r)<1.25,f'kursändring i mitten {st.median(r):.3f}')
hop=[(s,b[s]['px'],a[s]['px']) for s in both if not .4<a[s]['px']/b[s]['px']<2.5];need(len(hop)<=12,f'stora kurshopp {len(hop)}: {hop[:8]}')
w=[s for s in both if a[s]['mc'] and b[s]['mc'] and not .33<a[s]['mc']/b[s]['mc']/(a[s]['px']/b[s]['px'])<3];need(len(w)<=15,f'börsvärde i otakt med kursen {len(w)}: {w[:8]}')
det={o['s'] for f in glob.glob('app/detail-*.json') for o in J(f)};need(set(a)<=det,'detaljer finns för alla aktier')
nw=[x for f in glob.glob('app/detail-*.json') for o in J(f) for x in o.get('nw',[])];need(all(len(x) in(5,6) and all(isinstance(z,str) and z for z in x[:5]) for x in nw),f'nyheter {len(nw)}')
M=J('app/meta.json');need(M['date']==dt.date.today().isoformat() and M['fx'].get('EUR',0)>5,'datum och växelkurs')
need(len(J('app/markets.json'))==1+len(LISTOR),'markets')
if bad:print('\nSTOPP, inget får laddas upp:',bad);raise SystemExit(1)
ut+=['stocks.json','markets.json','meta.json']+[os.path.basename(f) for f in glob.glob('app/detail-*.json')]
def opt(f,test):
    # valfria delar: duger de inte behåller appen gårdagens fil
    try:
        n=J('app/'+f);p=J('prev/'+f) if os.path.exists('prev/'+f) else n;ok,t=test(n,p)
        ok=ok and os.path.getmtime('app/'+f)>=os.path.getmtime('app/stocks.json')
    except Exception as e:ok,t=False,repr(e)[:200]
    print('ok ' if ok else 'HOPPAR ÖVER',f,t)
    if ok:ut.append(f)
def th(n,p):
    x,y=[sum(len(v) for s,v in z['r'].items() if s in a or s in b) for z in(n,p)];return x>=.9*y and n['to']>=p['to'] and set(n['r'])<=set(a),f"råd {x} (förut {y}), till {n['to']}"
def ti(n,p):
    q=[abs((1-a[s]['px']/x['c'])*100) for s,x in n['c'].items()];return len(n['c'])>=.8*len(p['c']) and max(q)<95 and all(x['h'] for x in n['c'].values()),f"investmentbolag {len(n['c'])} (förut {len(p['c'])})"
opt('algoritmer.json',lambda n,p:(len(n)>=5 and all(x['id'] and x['name'] and x['rules'] for x in n),f'algoritmer {len(n)}'))
opt('linjer.json',lambda n,p:(len(n)>=.8*len(S) and set(n)<=set(a) and all(6<=len(v)<=14 and all(0<=x<=99 for x in v) for v in n.values()),f'kurslinjer {len(n)}'))
opt('nyheter.json',lambda n,p:(len(n['namn'])>=.9*len(p['namn']) and len(n['namn'])>500 and all(set(v)<=set(a) for v in n['namn'].values()),f"nyheter, bolag {len(n['namn'])} (förut {len(p['namn'])})"))
opt('houses.json',th);opt('inv.json',ti)
def tf(n,p):
    i=n['k'].index('nav');g={r[0]:r[i] for r in p['f']};q=[r[i]/g[r[0]] for r in n['f'] if r[i] and g.get(r[0])];m=st.median(q) if q else 0;v=sum(1 for r in n['f'] if r[i])
    return len(n['f'])>=.9*len(p['f']) and v>=.9*len(n['f']) and .85<m<1.15 and n['d']>=p['d'] and all(len(r)==len(n['k']) for r in n['f']),f"fonder {len(n['f'])} (förut {len(p['f'])}), kursändring i mitten {m:.3f}"
def td(n,p):return len(n)>=.9*len(p) and sum(1 for x in n.values() if x['h'])>=.9*len(n),f"fonddetaljer {len(n)} (förut {len(p)})"
opt('fonder.json',tf);opt('ppm.json',tf)
for x in [*range(8),'p']:opt(f'fond-{x}.json',td)
def tr(n,p):
    x,y=[sum(len(z['r']) for z in d.values()) for d in(n,p)];return len(n)>=.9*len(p) and x>=.9*y and set(n)<=set(a) and all(z['v'] is not None and all(abs(q[1])<1000 for q in z['r']) for z in n.values()),f"reaktioner {len(n)} (förut {len(p)}), rapporter {x} (förut {y})"
def tk(n,p):
    x,y=[sum(1 for z in d['k'].values() if z[0]) for d in(n,p)];return len(n['k'])>=.9*len(p['k']) and x>=.6*y and len(n['ras'])>=len(p['ras'])-1,f"rapportdagar {x} (förut {y})"
opt('kalender.json',tk);opt('besked.json',lambda n,p:(len(n)>=.9*len(p) and sum(map(len,n.values()))>=.9*sum(map(len,p.values())),f'besked {sum(map(len,n.values()))} (förut {sum(map(len,p.values()))})'))
for x in LISTOR:opt(f'reaktion-{x}.json',tr)
for f in ut:shutil.copy('app/'+f,'ut/'+f)
print('\nGODKÄNT:',' '.join(sorted(ut)))
