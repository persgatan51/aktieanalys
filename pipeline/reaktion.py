# Så brukar aktien reagera: rapportdagar, börsras och de största dagarna, mätt mot börsen (OMXSPI) med tio års dagskurser.
# Skriver app/reaktion-<lista>.json: {aktie:{v:vanlig dag, r:[[dag, mot börsen, kursen, 20 dagar efter mot börsen]], c:[[ras-nr, kurs %, månader till återhämtning eller null]], b:[[dag, kursen, börsen, rubrik, id]]}}
# app/besked.json: {aktie:[[tid, rubrik, id, 2 eller 1 om rapport, språk]]}, det som behövs till nästa kväll. Appen läser den inte
# app/kalender.json: {d, ras:[[från, botten, börsen %, månader]], k:{aktie:[nästa rapport, typ, bekräftad, förra rapporten, typisk rapportrörelse, antal rapporter, vanlig dag]}}
import json,os,re,sys,time,bisect,glob,statistics as st,datetime as dt,urllib.parse as q
from concurrent.futures import ThreadPoolExecutor
from curl_cffi import requests as rq
J=lambda f,d=None:json.load(open(f)) if os.path.exists(f) else d
T0=time.time();ses=rq.Session(impersonate='chrome');D=dt.date.fromisoformat;AR=dt.timedelta(days=1)
S=[(o['s'],o['mk']) for o in J('app/stocks.json')];KAL=J('kal.json',{})
FOR={};[FOR.update(J(f)) for f in glob.glob('prev/reaktion-*.json')];MIN=J('prev/besked.json',{})
NAMN=(J('app/nyheter.json') or J('prev/nyheter.json') or {}).get('namn',{});BOLAG={}
for c,l in NAMN.items():
    for s in l:BOLAG.setdefault(s,[]).append(c)
RAPKAT=re.compile(r'^(Interim report|Quarterly report|Half Year financial|Financial Statement Release|Interim information|Year-end)',re.I)
RAPRUB=re.compile(r'delårsrapport|kvartalsrapport|halvårsrapport|bokslutskommuniké|niomånadersrapport|interim report|year[- ]end report|quarterly report|half[- ]year(ly)? report',re.I)
EJRAP=re.compile(r'inbjud|bjuder in|invit|preliminär|preliminary|vinstvarning|profit warning|\bdatum\b|\bdate\b|tidigarelägg|senarelägg|flyttar|postpone|reschedul|rättelse|korrigering|correction|webcast|presentation av|telefonkonferens|conference call|årsredovisning|annual report|återköp|repurchase|buyback|kallelse|notice|valberedning|kommer att (publicera|offentliggöra)|to (publish|announce|release)|will (publish|announce|release)|trading update|unit sales|brings? forward|\bhosts?\b|\bhosting\b|publishes (its|the|interim)? ?report .{0,40}\b\d{1,2}(st|nd|rd|th)? (jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)|\bon (january|february|march|april|may|june|july|august|september|october|november|december)\b|den \d{1,2} (jan|feb|mar|apr|maj|jun|jul|aug|sep|okt|nov|dec)|finansiell kalender|financial calendar',re.I)
RUT=re.compile(r'återköp|repurchase|buy-?back|antal(et)? (aktier och )?röster|number of (shares and )?votes|inbjud|invit|kallelse|notice|valberedning|nomination',re.I)
def hamta(url,par):
    for i in range(5):
        try:
            r=ses.get(url,params=par,timeout=30)
            if r.status_code==404:return None
            r.raise_for_status();return r.json()
        except Exception as e:
            if i==4:raise
            time.sleep(3*2**i)
def kurs(s,falt='adjclose'):
    j=hamta('https://query1.finance.yahoo.com/v8/finance/chart/'+q.quote(s),dict(range='10y',interval='1d'))
    r=((j or {}).get('chart',{}).get('result') or [None])[0]
    if not r or not r.get('timestamp'):return ({},{}) if falt=='adjclose' else {}
    i=r['indicators'];v=i['adjclose'][0]['adjclose'] if falt=='adjclose' and i.get('adjclose') and i['adjclose'][0].get('adjclose') else i['quote'][0]['close']
    P={dt.datetime.fromtimestamp(a,dt.UTC).date():b for a,b in zip(r['timestamp'],v) if b and b>0};k=sorted(P)
    # enstaka trasiga kurser: ett hopp på minst 40 % som är borta dagen efter
    for a,b,c in zip(k,k[1:],k[2:]):
        if a in P and b in P and abs(P[b]/P[a]-1)>.4 and abs(P[c]/P[a]-1)<.08:del P[b]
    if falt!='adjclose':return P
    # utan utdelningar, för jämförelsen med börsindex under ett ras (indexet räknar inte heller med dem)
    U={dt.datetime.fromtimestamp(a,dt.UTC).date():b for a,b in zip(r['timestamp'],i['quote'][0]['close']) if b and b>0}
    return P,{d:U.get(d,P[d]) for d in P}
def news(bolag):
    # hela historiken för ett bolag. Behövs bara första gången
    ut=[]
    for start in range(0,5000,200):
        j=hamta('https://api.news.eu.nasdaq.com/news/query.action',dict(type='json',showAttachments='false',showCnsSpecific='true',showCompany='true',countResults='false',freeText='',company=bolag,market='',cnscategory='',fromDate='',toDate='',globalGroup='exchangeNotice',globalName='NordicAllMarkets',displayLanguage='en',language='',timeZone='CET',dateMask='yyyy-MM-dd HH:mm:ss',limit='200',start=str(start),dir='DESC'))
        l=j['results']['item'];ut+=l
        if len(l)<200 or l[-1]['published']<str(dt.date.today().year-10):break
    return ut
def rad(x):
    # [tid, rubrik, id, 1 om rapport, språk]
    i=re.search(r'[?&]id=(\w+)',x.get('messageUrl') or '');h=re.sub(r'\s+',' ',x.get('headline') or '').strip()
    if not i or not h or RUT.search(h) and not RAPRUB.search(h):return None
    # 2 = både rätt kategori och rubrik, 1 = bara det ena, 0 = ingen rapport
    rap=0 if EJRAP.search(h) else bool(RAPKAT.search(x.get('cnsCategory') or ''))+bool(RAPRUB.search(h))
    return [x['published'][:16],h[:140],i[1],rap,x.get('language') or '']
IX=kurs('^OMXSPI','close')
if len(IX)<2000:sys.exit('börsindex saknas')
ID=sorted(IX)
# börsras: börsen faller minst 15 % från en topp. Slut när toppen är passerad
RAS=[];topp=ID[0];bot=None
for d in ID:
    if IX[d]>=IX[topp]:
        if bot and IX[bot]/IX[topp]<=.85:RAS.append([topp,bot,round((IX[bot]/IX[topp]-1)*100,1),round((d-topp).days/30.4)])
        topp=d;bot=None
    elif bot is None or IX[d]<IX[bot]:bot=d
if bot and IX[bot]/IX[topp]<=.85:RAS.append([topp,bot,round((IX[bot]/IX[topp]-1)*100,1),None])
NYA={}
for x in J('nya.json',[]):
    r=rad(x)
    if r:
        for s in NAMN.get(x.get('company'),[]):NYA.setdefault(s,[]).append(r)
idag=dt.date.today().isoformat()
def hdag(t,K):
    # handelsdagen då beskedet kunde märkas i kursen: efter stängning räknas nästa dag
    g=D(t[:10]);i=bisect.bisect_left(K,g+AR if t[11:16]>='17:25' else g);return i if i<len(K) else None
def en(a):
    s,mk=a;f=FOR.get(s)
    try:
        P,PU=kurs(s);K=[d for d in sorted(P) if d in IX]
        if len(K)<60:return s,mk,None
        # nyheterna: rapporter sparas alltid, andra bara om de hör till en av de största dagarna
        if s in MIN:N=MIN[s]+NYA.get(s,[])
        else:N=[r for c in BOLAG.get(s,[]) for x in news(c) if (r:=rad(x))]+NYA.get(s,[])
        N=list({r[2]:r for r in N if r[0]>=str(dt.date.today().year-10)}.values());N.sort()
        rel=[None]+[((P[b]/P[a])-(IX[b]/IX[a]))*100 for a,b in zip(K,K[1:])];kv=[None]+[(P[b]/P[a]-1)*100 for a,b in zip(K,K[1:])]
        # det senaste året finns rapportdagarna i Avanzas kalender. De styr, och Nasdaqs besked ger klockslaget
        AV=[D(e[0]) for e in KAL.get(s,[]) if e[0]<=idag] if not os.environ.get('UTAN_KALENDER') else []
        kand=[]
        for d in AV:
            h=[r for r in N if r[3] and abs((D(r[0][:10])-d).days)<=1];h.sort(key=lambda r:(-r[3],r[0]));kand.append((9,h[0][0] if h else d.isoformat()+' 08:00'))
        g=min(AV)-dt.timedelta(days=45) if len(AV)>=2 else dt.date.max
        kand+=[(r[3],r[0]) for r in N if r[3] and D(r[0][:10])<g]
        # bäst besked först, och minst 45 dagar mellan två rapporter
        tag=[]
        for v,t in sorted(kand,key=lambda z:(-z[0],z[1])):
            i=hdag(t,K)
            if i is None or i<1 or (K[i]-D(t[:10])).days>7 or any(abs((K[i]-K[j]).days)<=45 for j in tag):continue
            tag.append(i)
        R=[]
        for i in sorted(tag):
            e=((P[K[i+20]]/P[K[i]])-(IX[K[i+20]]/IX[K[i]]))*100 if i+20<len(K) else None
            R.append([K[i].isoformat(),round(rel[i],1),round(kv[i],1),None if e is None else round(e,1)])
        C=[]
        for n,(a,b,_,_) in enumerate(RAS):
            i=bisect.bisect_right(K,a)-1;j=bisect.bisect_right(K,b)-1
            if i<0 or (a-K[i]).days>10 or j<=i:continue
            p0=PU[K[i]];z=next((d for d in K[j:] if PU[d]>=p0),None);C.append([n,round((PU[K[j]]/p0-1)*100),0 if PU[K[j]]>=p0 else round((z-a).days/30.4) if z else None])
        G=K[max(0,bisect.bisect_left(K,dt.date.today()-dt.timedelta(days=1826))):];L=len(K)-len(G)
        T=sorted(range(max(1,L),len(K)),key=lambda i:-abs(rel[i]))[:6];B=[];spar={r[2]:r for r in N if r[3]}
        for i in sorted(T,reverse=True):
            c=[r for r in N if hdag(r[0],K)==i];c.sort(key=lambda r:(-r[3],r[4]!='sv',r[0]));r=c[0] if c else None
            if r:spar[r[2]]=r
            B.append([K[i].isoformat(),round(kv[i],1),round((IX[K[i]]/IX[K[i-1]]-1)*100,1),r[1] if r else '',r[2] if r else ''])
        # beskeden från den senaste veckan sparas också: kursen de påverkar kanske inte finns än
        ny=(dt.date.today()-dt.timedelta(days=8)).isoformat();spar.update({r[2]:r for r in N if r[0]>=ny})
        return s,mk,dict(v=round(st.median(abs(x) for x in rel[-1250:] if x is not None),1),r=R[-40:],c=C,b=B,n=[r if r[0]>=G[0].isoformat() else [r[0],'',r[2],r[3],''] for r in sorted(spar.values())])
    except Exception as e:
        print('hoppar över',s,repr(e)[:120]);return s,mk,{**f,'n':MIN.get(s,[])} if f else None
with ThreadPoolExecutor(5) as p:U=list(p.map(en,S))
B0={s:x.pop('n') for s,_,x in U if x};json.dump(B0,open('app/besked.json','w'),ensure_ascii=False,separators=(',',':'))
UT={}
for s,mk,x in U:UT.setdefault(mk,{}).update({s:x} if x else {})
for mk,x in UT.items():json.dump(x,open(f'app/reaktion-{mk}.json','w'),ensure_ascii=False,separators=(',',':'))
A={s:x for m in UT.values() for s,x in m.items()};k={}
for s,_ in S:
    e=KAL.get(s,[]);n=next((z for z in e if z[0]>=idag),None);x=A.get(s,{});r=[abs(z[1]) for z in x.get('r',[])][-20:];f=max([z[0] for z in e if z[0]<idag]+[z[0] for z in x.get('r',[])],default=None)
    if n or f:k[s]=[n and n[0],1 if n and n[1]=='ANNUAL_REPORT' else 0,n[2] if n else 0,f,round(st.median(r),1) if len(r)>=6 else None,len(r),x.get('v')]
json.dump(dict(d=idag,ras=[[str(a),str(b),c,d] for a,b,c,d in RAS],k=k),open('app/kalender.json','w'),ensure_ascii=False,separators=(',',':'))
print('REAKTION',len(A),'av',len(S),'rapporter',sum(len(x['r']) for x in A.values()),'minst 8 rapporter',sum(len(x['r'])>=8 for x in A.values()),'nästa rapport känd',sum(1 for x in k.values() if x[0]),'ras',RAS,int(time.time()-T0),'s')
if len(A)<.9*len(S):sys.exit('för få aktier')
