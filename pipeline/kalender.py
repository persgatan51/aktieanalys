# Rapportdagar från Avanzas öppna aktiesidor. Skriver kal.json: {aktie: [[datum, typ, 1 om bekräftad]]}. reaktion.py lägger in dem i appen.
import json,time,sys,concurrent.futures as cf,urllib.request as u
sy=lambda t:t.strip().replace(' ','-').replace('.','-')+'.ST'
AL={'ABBNz.ST':'ABB.ST','AZNl.ST':'AZN.ST','ERIBR.ST':'ERIC-B.ST','SAMPO-DKK.ST':'SAMPO-SEK.ST','SSABAH.ST':'SSAB-A.ST','SSABBH.ST':'SSAB-B.ST','TIETO.ST':'TIETOS.ST','BOOZT-DKK.ST':'BOOZT.ST'} # samma som i build.py
def en(r):
    s=AL.get(sy(r['t']),sy(r['t']))
    for i in range(4):
        try:
            d=json.load(u.urlopen(u.Request(f"https://www.avanza.se/_api/stock-guide/{r['id']}/details",None,{'user-agent':'Mozilla/5.0'}),timeout=25))
            return s,sorted([e['date'],e['type'],1 if e.get('isConfirmed') else 0] for e in d.get('companyEvents') or [] if e.get('type') in('INTERIM_REPORT','ANNUAL_REPORT') and e.get('date'))
        except Exception as e:
            if getattr(e,'code',0)==404:return s,None
            time.sleep(3*(i+1))
    return s,None
L=[r for r in json.load(open('lists.json')) if r.get('id')]
with cf.ThreadPoolExecutor(5) as p:R=dict(p.map(en,L))
n=sum(v is not None for v in R.values());print('rapportdagar svar',n,'av',len(L),'med datum',sum(bool(v) for v in R.values()))
if n<.8*len(L):sys.exit('för få svar')
json.dump({k:v for k,v in R.items() if v},open('kal.json','w'))
