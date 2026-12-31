# Råvarupriser till sidan Vädret. Läggs i app/meta.json under "ravaror", så att ingen ny rad behövs i aktie_data. Körs efter makro.py.
# {id: {d: dag, p: pris, w: % på en vecka, y: % på ett år}}. En råvara som inte går att hämta behåller gårdagens siffror.
import json,os,sys,time,datetime as D
from concurrent.futures import ThreadPoolExecutor
from curl_cffi import requests
S=requests.Session(impersonate='chrome')
# id: (Yahoos löpande serie, kontraktets rot och börs, omräkning till appens enhet, lägsta och högsta rimliga pris)
R={'olja':('BZ=F','BZ','NYM',1,10,300),              # dollar per fat
   'gas':('TTF=F','TTF','NYM',1,2,500),              # euro per MWh
   'koppar':('HG=F','HG','CMX',2204.62,2000,40000),  # dollar per pund -> per ton
   'guld':('GC=F','GC','CMX',1,500,20000),           # dollar per uns
   'vete':('ZW=F','ZW','CBT',.367437,80,1000)}       # cent per bushel -> dollar per ton
IDAG=D.date.today()
def get(url,n=3):
    for i in range(n):
        try:
            r=S.get(url,timeout=30)
            if r.status_code==200:return r.json()
            if r.status_code==404:return None
        except Exception:pass
        time.sleep(4*(i+1))
    raise OSError('inget svar: '+url[:90])
def kurser(s,tid):
    j=get(f'https://query1.finance.yahoo.com/v8/finance/chart/{s}?range={tid}&interval=1d');r=((j or {}).get('chart',{}).get('result') or [None])[0]
    if not r or not r.get('timestamp'):return []
    o=r['meta'].get('gmtoffset',0);return [(D.datetime.fromtimestamp(t+o,D.timezone.utc).date(),v) for t,v in zip(r['timestamp'],r['indicators']['quote'][0]['close']) if v]
def fore(L,d):
    # sista kursen den dagen eller närmast före, högst en vecka gammal
    x=[z for z in L if z[0]<=d];return x[-1][1] if x and (d-x[-1][0]).days<=7 else None
def kontrakt(rot,bors,d,p):
    # Den löpande serien byter kontrakt då och då, och kontrakten kostar olika. Veckan måste jämföra samma kontrakt.
    # Rätt kontrakt är det som kostar lika mycket som serien samma dag.
    for m in range(0,7):
        n=d.month-1+m;L=kurser(f"{rot}{'FGHJKMNQUVXZ'[n%12]}{(d.year+n//12)%100:02d}.{bors}",'1mo')
        if any(x==d and abs(v/p-1)<1e-5 for x,v in L):return L
def vara(id):
    s,rot,bors,f,lo,hi=R[id];L=kurser(s,'2y');d,p=L[-1];assert (IDAG-d).days<=7,f'gammalt pris {d}'
    K=kontrakt(rot,bors,d,p)
    if not K:print(id,'hittar inte kontraktet, veckan räknas på den löpande serien')
    w=fore(K or L,d-D.timedelta(7));y=fore(L,d-D.timedelta(365));assert w and y and lo<=p*f<=hi,f'orimligt eller för kort: {p*f} {w} {y}'
    return dict(d=d.isoformat(),p=round(p*f,2),w=round((p/w-1)*100,1),y=round((p/y-1)*100,1))
def eldag(d):
    r=get(f'https://www.elprisetjustnu.se/api/v1/prices/{d:%Y/%m-%d}_SE4.json');v=[x['SEK_per_kWh']*100 for x in r or []]
    assert len(v)>=23,f'elpris saknas {d}';return sum(v)/len(v)
def el():
    # Elpriset hoppar mycket från dag till dag. Därför jämförs snittet för sju dagar med veckan före och med samma vecka i fjol (364 dagar: samma veckodagar)
    with ThreadPoolExecutor(4) as x:v=list(x.map(lambda n:eldag(IDAG-D.timedelta(n)),[*range(14),*range(364,371)]))
    a,b,c=[sum(v[i:i+7])/7 for i in(0,7,14)];assert -100<v[0]<2000 and b>1 and c>1,'orimligt elpris'
    return dict(d=IDAG.isoformat(),p=round(v[0],1),w=round((a/b-1)*100,1),y=round((a/c-1)*100,1))
if __name__=='__main__':
    M=json.load(open('app/meta.json'));g=(json.load(open('prev/meta.json')).get('ravaror') if os.path.exists('prev/meta.json') else None) or {};U={};fel=0
    for id in('olja','gas','el','koppar','guld','vete'):
        try:U[id]=el() if id=='el' else vara(id)
        except Exception as e:
            fel=1;print(id,'misslyckades, behåller de gamla siffrorna:',repr(e)[:200])
            if id in g:U[id]=g[id]
    print('ravaror',U);M['ravaror']=U;json.dump(M,open('app/meta.json','w'),ensure_ascii=False,separators=(',',':'));sys.exit(fel)
