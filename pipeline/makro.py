# Styrräntan (Riksbanken) och inflationen (SCB) till sidan Vädret. Läggs i app/meta.json under "makro", så att ingen ny rad behövs i aktie_data.
# Går hämtningen fel behålls gårdagens siffror. Branschernas utveckling i makro.json är två avslutade perioder och räknas inte om.
import json,os,sys,csv,io,time,datetime as D,urllib.request as u
RB='https://api.riksbank.se/swea/v1/';SCB='https://statistikdatabasen.scb.se/api/v2/tables/'
def get(url):
    for i in range(3):
        try:return u.urlopen(u.Request(url,headers={'User-Agent':'aktieanalys'}),timeout=60).read().decode('utf-8-sig')
        except OSError:
            if i==2:raise
            time.sleep(10*(i+1))
def serie(m,minst,lo,hi):
    # månaderna måste följa på varandra, annars hamnar kurvan fel i appen
    k=sorted(m);n=[int(x[:4])*12+int(x[5:]) for x in k]
    assert len(k)>=minst and n==list(range(n[0],n[0]+len(n))),f'luckor eller för få månader: {len(k)}'
    assert all(lo<=m[x]<=hi for x in k),'orimligt värde'
    return {'t0':k[0],'v':[m[x] for x in k]}
def reserv(k):
    # månaderna i makro.json, som följer med appen
    s=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','makro.json')))[k];y,m=map(int,s['t0'].split('-'))
    return {f'{y+(m-1+i)//12}-{(m-1+i)%12+1:02d}':v for i,v in enumerate(s['v'])}
def scb(tab,code,minst,fyll={}):
    h,v=list(csv.reader(io.StringIO(get(f'{SCB}{tab}/data?lang=sv&outputFormat=csv&valueCodes[ContentsCode]={code}&valueCodes[Tid]=*'))))[:2]
    N={c.split()[-1].replace('M','-'):float(x.replace(',','.')) for c,x in zip(h,v) if c.split() and 'M' in c.split()[-1] and x not in('','.','..')}
    # SCB saknar 12-månaderstakten för 1980. De månaderna ändras aldrig och tas ur makro.json. Nyare luckor fylls inte
    return serie({**{k:v for k,v in fyll.items() if k<min(N)},**N},minst,-10,30)
def hamta():
    idag=D.date.today();R=json.loads(get(f'{RB}ObservationAggregates/SECBREPOEFF/M/1994-06-01/{idag}'))
    rate=serie({f"{x['year']}-{x['seqNr']:02d}":round(x['average'],3) for x in R},390,-2,15)
    # senaste ändringen: [dag, dag den gäller från, ny ränta, ändring]. Åtta år räcker, räntan har aldrig stått still så länge
    L=sorted((x['date'],x['value']) for x in json.loads(get(f'{RB}Observations/SECBREPOEFF/{idag.year-8}-01-01/{idag}')))
    i=max(j for j in range(1,len(L)) if abs(L[j][1]-L[j-1][1])>.001);d,v=L[i]
    return dict(upd=idag.isoformat(),rate=rate,kpi=scb('TAB6596','00000804',560,reserv('kpi')),kpif=scb('TAB6590','000007ZM',460),dec=[[d,d,v,round(v-L[i-1][1],3)]])
if __name__=='__main__':
    M=json.load(open('app/meta.json'));fel=0
    try:M['makro']=hamta();print('makro ok',M['makro']['dec'],M['makro']['kpif']['v'][-1])
    except Exception as e:
        fel=1;print('makro misslyckades, behåller de gamla siffrorna:',repr(e)[:300])
        g=json.load(open('prev/meta.json')).get('makro') if os.path.exists('prev/meta.json') else None
        if g:M['makro']=g
    json.dump(M,open('app/meta.json','w'),ensure_ascii=False,separators=(',',':'));sys.exit(fel)
