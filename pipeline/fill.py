# Kompletterar bolagsfakta som Yahoo inte lämnade: först ett nytt försök, sedan gårdagens uppgifter i ./prev
import json,glob,os,time
import yfinance as yf
from concurrent.futures import ThreadPoolExecutor
P,DT={},{}
if os.path.exists('prev/stocks.json'):
    P={o['s']:o for o in json.load(open('prev/stocks.json'))}
    for f in glob.glob('prev/detail-*.json'):DT.update({o['s']:o for o in json.load(open(f))})
ok=lambda i:i.get('marketCap') and i.get('sector')
def one(f):
    d=json.load(open(f));s=d['q']['symbol']
    if ok(d['i']):return
    for a in range(2):
        try:
            i=yf.Ticker(s).info
            if len(i)>len(d['i']):d['i']=i
            if ok(i):break
        except Exception:pass
        time.sleep(2)
    r='nytt försök' if ok(d['i']) else ''
    o,x=P.get(s),DT.get(s,{})
    if not r and o:
        i=d['i'];m=(d['ch'] or {}).get('meta',{});px=i.get('currentPrice') or m.get('regularMarketPrice')
        new=dict(longName=o['n'],sector=o['sec'],industry=o['ind'],longBusinessSummary=x.get('d'),website=x.get('w'),country=x.get('co'),fullTimeEmployees=x.get('emp'),beta=o.get('beta'),fiftyTwoWeekHigh=m.get('fiftyTwoWeekHigh'),averageVolume=m.get('regularMarketVolume'))
        if px and o['cur']=='SEK' and o.get('mc'):new['marketCap']=o['mc']*1e9*px/o['px']
        if px and m.get('regularMarketChangePercent') is not None:new['previousClose']=px/(1+m['regularMarketChangePercent']/100)
        c=[z for z in d['ch']['indicators']['quote'][0].get('close',[]) if z][-40:] if d.get('ch') else []
        if len(c)==40:new['twoHundredDayAverage']=sum(c)/40
        for k,v in new.items():
            if v not in(None,'') and i.get(k) in(None,''):i[k]=v
        r='gårdagens'
    json.dump(d,open(f,'w'));return s,r or 'saknas'
with ThreadPoolExecutor(3) as p:R=[x for x in p.map(one,sorted(glob.glob('raw/*.json'))) if x]
print('FYLLDE',len(R),{k:sum(r==k for _,r in R) for k in('nytt försök','gårdagens','saknas')},[s for s,r in R if r=='saknas'][:40])
