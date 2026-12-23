# Fonder: Avanzas öppna fondlista och Pensionsmyndighetens fondtorg (PPM). Skriver app/fonder.json, app/ppm.json, app/fond-0..7.json och app/fond-p.json.
# Listorna har en rad per fond (kolumnerna i K). Detaljerna (innehav, länder, beskrivning) ligger för sig, eftersom de är stora och sällan behövs.
import json,re,time,sys,collections,urllib.request as u,concurrent.futures as cf
AV='https://www.avanza.se/_api/fund-guide/';PM='https://www.pensionsmyndigheten.se/service/fondtorg/api/'
def get(url,b=None):
    for i in range(6):
        try:return json.load(u.urlopen(u.Request(url,json.dumps(b).encode() if b else None,{'content-type':'application/json','user-agent':'Mozilla/5.0'}),timeout=25))
        except Exception as e:
            if i==5 or getattr(e,'code',0)==404:raise
            time.sleep(3*(i+1))
def alla(f,L,n):
    def en(x):
        try:return f(x)
        except Exception as e:print('hoppar över',x,repr(e)[:80]);return None
    with cf.ThreadPoolExecutor(n) as e:return list(e.map(en,L))
rd=lambda x,k=2:None if x is None else round(x,k)
def tal(x):
    x=re.sub(r'\s','',str(x or '')).replace(',','.').replace('−','-').replace('%','')
    try:return float(x)
    except ValueError:return None
sy=lambda t:t.strip().replace(' ','-').replace('.','-')+'.ST'
AL={'ABBNz.ST':'ABB.ST','AZNl.ST':'AZN.ST','ERIBR.ST':'ERIC-B.ST','SAMPO-DKK.ST':'SAMPO-SEK.ST','SSABAH.ST':'SSAB-A.ST','SSABBH.ST':'SSAB-B.ST','TIETO.ST':'TIETOS.ST','BOOZT-DKK.ST':'BOOZT.ST'} # samma som i build.py
OB={r['id']:AL.get(sy(r['t']),sy(r['t'])) for r in json.load(open('lists.json')) if r.get('id')}
# Avanza har egna rader för dubbelnoterade bolag. Då kopplas de på namnet
NB={r['n']:AL.get(sy(r['t']),sy(r['t'])) for r in json.load(open('lists.json'))}
K=['id','n','kat','jf','typ','fee','risk','y1','y5','sd','ix','ag','nav','cur','nd','d1','ppm','mb','upp','stopp']
TYP={'EQUITY_FUND':'Aktiefond','INTEREST_FUND':'Räntefond','MIXED_FUND':'Blandfond'}
rena=lambda k:{'Branchfond, Industri':'Industri','Branschfond, Private Equity Notert':'Riskkapital','Storbritannien, Flexibel storlex':'Storbritannien'}.get(k) or re.sub(r'^(Branschfond|Tematisk), ','',re.sub(r'^Ränte - ','Räntor: ',re.sub(r'^Blandfond - ','Blandat: ',k)))
versal=lambda t:t[:1].upper()+t[1:]
def topp(L,n):return [[x['name'],rd(x['y'],1)] for x in L[:n] if x.get('y') and x['y']>=.5]
def avanza():
    F=dict(startIndex=0,indexFund=False,lowCo2=False,sortField='numberOfOwners',sortDirection='DESCENDING',name='',**{k+'Filter':[] for k in 'region country alignment industry fundType interestType recommendedHoldingPeriod company productInvolvements rating sustainabilityRating environmentalRating socialRating governanceRating'.split()})
    F['productInvolvementsFilter']=F.pop('productInvolvementsFilter')
    U={};i=0;n=1
    while i<n and i<4000:
        j=get(AV+'list?shouldCheckFondExcludeListed=false',{**F,'startIndex':i});n=j['totalNoFunds']
        if not j['fundListViews']:break
        for f in j['fundListViews']:U[f['orderbookId']]=f
        i+=len(j['fundListViews']);time.sleep(.1)
    L=list(U.values());print('fonder i listan',len(L),'av',n)
    G=alla(lambda f:get(AV+'guide/'+f['orderbookId']),L,5)
    antal=collections.Counter(f['category'] for f in L);R=[];D=collections.defaultdict(dict)
    for f,g in zip(L,G):
        if not g or not g.get('nav'):continue
        la=g.get('countryChartData') or [];se=sum(x['y'] for x in la if x.get('countryCode')=='SE');typ=TYP.get(f['fundType'],'Annan fond');kat=versal(rena(f['category']))
        # jämför med samma sorts fond. Små grupper, och branschfonder som bara äger svenskt, jämförs bredare
        jf=kat
        if typ=='Aktiefond' and se>70 and re.match('Bransch|Branch|Tematisk',f['category']) and antal[f['category']]<20:jf='Sverige'
        elif antal[f['category']]<8:jf='alla:'+typ
        R.append([f['orderbookId'],f['name'].strip(),kat,jf,typ,rd(f['totalFee']),f['risk'],rd(f['developmentOneYear'],1),rd(f['developmentFiveYears'],1),rd(f['standardDeviation'],1),1 if f['indexFund'] else 0,f['nrOfOwners'],g['nav'],g['currency'],g['navDate'][:10],rd(g.get('developmentOneDay')),g.get('ppmCode') or '',f['minimumBuy'] or 0,0,0])
        # [namn, aktie i appen, andel, 1 om innehavet är en fond]
        h=[[x['name'],OB.get(x.get('orderbookId') or '') or (NB.get(x['name'],'') if x['type']=='HOLDING_TYPE_EQUITY' else ''),rd(x['y'],2)]+([1] if x['type']=='HOLDING_TYPE_FUND' else []) for x in g.get('holdingChartData') or [] if x.get('y') and x['y']>=.1][:25]
        D[int(f['orderbookId'])%8][f['orderbookId']]={'h':h,'l':topp(la,4),'b':topp(g.get('sectorChartData') or [],4),'t':(g.get('description') or '').strip()[:400],'pd':(g.get('portfolioDate') or '')[:10],'hp':g.get('recommendedHoldingPeriod') or ''}
    return R,D
RI={'VERY_LOW':1,'LOW':2,'MEDIUM':3,'HIGH':4,'VERY_HIGH':5}
def ppm(avd):
    L=get(PM+'searchFunds?resultSize=1000')['fondLista'];print('ppm i listan',len(L))
    G=[(x or {}).get('fondVM') for x in alla(lambda f:get(PM+'fond/'+f['fondId']),L,4)];antal=collections.Counter(f['fondKategoriNamn'] for f in L);R=[];D={};FX={}
    for f,g in zip(L,G):
        g=g or {};i='p'+f['fondId'];kat=f['fondKategoriNamn'];r5=tal(g.get('avkSnitt5arMedRabatt'));r5=tal(f['avkSnitt5ar']) if r5 is None else r5
        typ=f['fondTypNamn'].replace('fonder','fond') if f.get('fondTypNamn') else 'Fond';nav=tal(g.get('kopkurs'));vk=tal(g.get('valutaKurs'));m=re.search(r'\((\w{3})\)',g.get('valutaNamn') or '')
        if m and vk and m[1]!='SEK':FX.setdefault(m[1],[]).append(vk)
        R.append([i,f['fondNamn'].strip(),kat,kat if antal[kat]>=8 else 'alla:'+typ,typ,tal(f['forvaltningsArvode']),RI.get(f['riskLevel']),tal(f['avk12man']),None if r5 is None else rd(((1+r5/100)**5-1)*100,1),tal(g.get('risk36man')),1 if g.get('aktivtForvaltad') is False else 0,0,nav,m[1] if m else 'SEK',g.get('kursUppdaterad') or '',None,f['fondId'],0,1 if f['upphandlad'] else 0,1 if f['showStoppedForBuyLink'] else 0])
        a=avd.get(f['fondId'])
        D[i]=a or {'h':[[x['vardepappersNamn'],'',tal(x['andel'])] for x in g.get('innehav') or [] if tal(x['andel'])],'l':[],'b':[[x['namn'],tal(x['andel'])] for x in (g.get('indelning') or [])[:4] if tal(x['andel'])],'t':(g.get('placeringsInriktning') or '').strip()[:400],'pd':g.get('rapportDatum') or '','hp':''}
    # AP7 Såfa är bara AP7 Aktiefond till och med 55 år. Därefter blandas räntor in, och då finns ingen egen kurs att följa
    k={n:j for j,n in enumerate(K)};A=next((r for r in R if r[1]=='AP7 Aktiefond'),None)
    for r in [r for r in R if r[1]=='AP7 Såfa']:
        o=list(r);o[0]+='g';o[1]='AP7 Såfa (från 56 år)';o[k['fee']]=.05;o[k['nav']]=None;R.append(o);D[o[0]]={'h':[],'l':[],'b':[],'t':'Statens förval. Från 56 års ålder byts aktier stegvis mot räntor, så att risken sjunker.','pd':'','hp':''}
        if A:
            for n in('fee','risk','y1','y5','sd','nav','cur','nd','d1'):r[k[n]]=A[k[n]]
            D[r[0]]={**D[A[0]],'t':'Statens förval för den som inte väljer egna fonder. Till och med 55 års ålder är allt placerat i AP7 Aktiefond, som äger aktier i hela världen.'}
        r[1]='AP7 Såfa (till och med 55 år)'
    return R,D,{c:sorted(v)[len(v)//2] for c,v in FX.items()}
if __name__=='__main__':
    dag=time.strftime('%Y-%m-%d');R,D=avanza();J=lambda f,x:json.dump(x,open('app/'+f+'.json','w'),ensure_ascii=False,separators=(',',':'))
    for i in range(8):J(f'fond-{i}',D[i])
    print('FONDER',len(R),flush=True)
    kod={r[16]:D[int(r[0])%8][r[0]] for r in R if r[16]}
    P,E,fx=ppm(kod);J('fonder',{'d':dag,'k':K,'f':R,'fx':fx});J('ppm',{'d':dag,'k':K,'f':P});J('fond-p',E);print('PPM',len(P),'med egen kurs',sum(1 for r in P if r[12]),'växelkurser',fx,'kopplade till Avanza',sum(1 for r in P if r[16] in kod))
