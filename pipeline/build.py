import json,glob,os,re,time,math,collections,datetime as dt
fx=json.load(open('fx.json')) if os.path.exists('fx.json') else {}
fx['SEK']=1.0
sy=lambda t:t.strip().replace(' ','-').replace('.','-')+'.ST'
LS={sy(r['t']):r['l'].replace('ngmm','ngm') for r in json.load(open('lists.json'))}
AL={'ABB.ST':'ABBNz.ST','AZN.ST':'AZNl.ST','ERIC-B.ST':'ERIBR.ST','SAMPO-SEK.ST':'SAMPO-DKK.ST','SSAB-A.ST':'SSABAH.ST','SSAB-B.ST':'SSABBH.ST','TIETOS.ST':'TIETO.ST','BOOZT.ST':'BOOZT-DKK.ST'}
for a,b in AL.items(): LS[a]=LS[b]
AV={sy(r['shortName']):r for r in json.load(open('ngmspot.json'))}
now=time.time()
INV=set("INVE-B INVE-A INDU-A INDU-C LATO-B LUND-B KINV-B KINV-A SVOL-B SVOL-A ORES CRED-A BURE TRAC-B SPLTN VNV RATO-B RATO-A LINC FLAT-B NAXS HAV-B HAVS-B AJA-B VEFAB IDUN-B FLERIE COLLAX".split())
def n(x): return x if isinstance(x,(int,float)) and math.isfinite(x) else None
def div(a,b): return a/b if a is not None and b not in(None,0) else None
def rd(x,k=2):
    if x is None or not math.isfinite(x): return None
    return round(x,k) if abs(x)<1000 else round(x)
def conv(v,a,b):
    if v is None or a not in fx or b not in fx: return None
    return v*fx[a]/fx[b]
rows=[];det=collections.defaultdict(list);why=collections.Counter()
for f in sorted(glob.glob('raw/*.json'))+[s for s in AV if not os.path.exists(f'raw/{s}.json')]:
    d=json.load(open(f)) if f[:4]=='raw/' else dict(q=dict(symbol=f,mk='se'),i={},ts=[],v2={},ch=dict(meta={}));q,i=d['q'],d['i'];s=q['symbol'];mk=q['mk']
    if q['mk']!='se' or s not in LS: why['ej svensk lista '+(s if q['mk']=='se' else '')]+=1;continue
    mk=LS[s];av=AV.get(s)
    if av:
        i=dict(i,currency=av['currency'],currentPrice=av['lastPrice'],marketCap=av.get('marketCap'),longName=i.get('longName') or av['name'],dividendYield=(av.get('directYield') or 0)*100,averageVolume=av['totalVolumeTraded'],quoteType='EQUITY',previousClose=None,regularMarketPreviousClose=None,beta=None,fiftyTwoWeekHigh=None,twoHundredDayAverage=None,forwardPE=None)
        d['ch']=dict(meta=dict(currency=av['currency'],regularMarketTime=av['lastPriceUpdated']/1000),indicators=dict(quote=[{}]))
    if not d.get('ch') or (i.get('quoteType') not in(None,'EQUITY')): why['ej aktie']+=1;continue
    co=i.get('country')
    if mk=='de' and co!='Germany': why['utl']+=1;continue
    if mk=='gb' and co not in(None,'United Kingdom','Ireland','Jersey','Guernsey','Switzerland','Isle of Man'): why['utl']+=1;continue
    T={}
    for t in d['ts']:
        k=t['meta']['type'][0];v=[(x['asOfDate'],x['reportedValue']['raw'],x.get('currencyCode')) for x in t.get(k,[]) if x and x.get('reportedValue')]
        if v:T[k]=sorted(v)
    for k,l in (d.get('v2') or {}).items():
        v=sorted((x['asOfDate'],x['raw'],x['currencyCode']) for x in l if x['raw'] is not None)
        if v:T[k]=v
    A=lambda k:T.get('annual'+k,[])
    m=d['ch']['meta'];cur=i.get('currency') or m['currency'];minor=cur in('GBp','GBX');cc='GBP' if minor else cur
    px=n(i.get('currentPrice')) or n(m.get('regularMarketPrice'));rt=m.get('regularMarketTime',0)
    if not px or now-rt>21*86400: why['ej handlad']+=1;continue
    fc=(A('StockholdersEquity') or A('NetIncomeCommonStockholders') or [(0,0,None)])[-1][2] or i.get('financialCurrency') or cc
    mc=n(i.get('marketCap')) or n(q.get('marketCap'))
    if re.search(r'-P[A-Z]?$|-PREF',s.split('.')[0]): why['preferensaktie']+=1;continue
    if not mc and A('OrdinarySharesNumber'): mc=px/(100 if minor else 1)*A('OrdinarySharesNumber')[-1][1]
    if not mc: why['inget börsvärde']+=1;continue
    mF=conv(mc,cc,fc);mS=conv(mc,cc,'SEK')
    if mF is None: why['valuta '+str(fc)]+=1;continue
    yr=sorted({x[0] for k in('NetIncomeCommonStockholders','StockholdersEquity') for x in A(k)})[-5:]
    # samma bokslutsdatum för alla rader
    st0='' if any(A('NetIncomeCommonStockholders')) else 'saknas'
    if yr and (now-dt.datetime.fromisoformat(yr[-1]).timestamp())>600*86400: st0='gamla'
    if st0: T.clear();yr=[];why['utan aktuella bokslut']+=1
    H=lambda k:[next((v for a,v,_ in A(k) if a==y),None) for y in yr]
    def ttm(k):
        a=T.get('trailing'+k);b=A(k)
        c=[z[-1] for z in(a,b) if z]
        return max(c,key=lambda z:z[0])[1] if c else None
    def bal(k):
        c=[z[-1] for z in(T.get('quarterly'+k),A(k)) if z]
        return max(c,key=lambda z:z[0])[1] if c else None
    rev,ni,eps,fcf,eq,oi,ebit,ta,ca,cl,td,cash,ocf,gp,ltd,sh,ppe=[H(k) for k in 'TotalRevenue NetIncomeCommonStockholders DilutedEPS FreeCashFlow StockholdersEquity OperatingIncome EBIT TotalAssets CurrentAssets CurrentLiabilities TotalDebt CashCashEquivalentsAndShortTermInvestments OperatingCashFlow GrossProfit LongTermDebt OrdinarySharesNumber NetPPE'.split()]
    # för gamla bokslut (>20 mån) är inte jämförbara
    R,N,F,E,OI=ttm('TotalRevenue'),ttm('NetIncomeCommonStockholders'),ttm('FreeCashFlow'),ttm('EBIT'),ttm('OperatingIncome')
    Q,TD,C,CA,CL=[bal(k) for k in('StockholdersEquity','TotalDebt','CashCashEquivalentsAndShortTermInvestments','CurrentAssets','CurrentLiabilities')]
    if R is not None and R<=0:R=None
    ev=mF+(TD or 0)-(C or 0);nd=(TD or 0)-(C or 0) if TD is not None or C is not None else None
    pc=lambda x:None if x is None else x*100
    pos=lambda x:x if x is not None and x>0 else None
    fin=i.get('sector')=='Financial Services';ree=i.get('sector')=='Real Estate'
    def cagr(v):
        if not v:return None
        w=[(j,x) for j,x in enumerate(v) if x is not None]
        if len(w)<3 or w[0][1]<=0 or w[-1][1]<=0:return None
        return ((w[-1][1]/w[0][1])**(1/(w[-1][0]-w[0][0]))-1)*100
    yoy=lambda v:pc(div(v[-1]-v[-2],v[-2])) if len(v)>1 and None not in v[-2:] and v[-2]>0 else None
    cnt=lambda v:sum(1 for x in v if x is not None and x>0)
    k=lambda v:[x for x in v if x is not None]
    share=lambda v:round(100*cnt(v)/len(k(v))) if len(k(v))>=3 else None
    dv=[(e['date'],e['amount']) for e in (d['ch'].get('events',{}).get('dividends',{}) or {}).values()]
    dy=n(i.get('dividendYield'))
    if dy is None: dy=sum(a for t,a in dv if now-t<370*86400)/px*100
    if dy>40: dy=None
    by=collections.Counter()
    for t,a in dv: by[dt.datetime.fromtimestamp(t,dt.UTC).year]+=a
    Y=dt.datetime.now().year;dyr=0
    for y in range(Y,Y-5,-1):
        if by.get(y,0)>0:dyr+=1
        elif y==Y:continue
        else:break
    roes=[div(a,b) for a,b in zip(ni,eq) if a is not None and b and b>0]
    roeA=pc(sum(roes)/len(roes)) if len(roes)>=3 else None
    roe=pc(div(N,pos(Q)))
    oms=[div(a,b) for a,b in zip(oi,rev) if a is not None and b and b>0]
    omA=pc(sum(oms)/len(oms)) if len(oms)>=3 else None
    ic=(Q or 0)+(TD or 0)-(C or 0) if Q is not None else None
    roic=pc(div(E*.78,ic)) if E is not None and ic and ic>0 and not fin else None
    nwc=max((CA or 0)-(CL or 0)-(C or 0)+0,0);P=ppe[-1] if ppe else None
    roc=pc(E/(nwc+P)) if E is not None and P and CA is not None and not fin and not ree and nwc+P>0 else None
    ie=A('InterestExpense');ic2=div(ebit[-1],pos(ie[-1][1])) if ie and ebit else None
    pe=div(mF,pos(N));g=cagr(eps) if cagr(eps) is not None else cagr(ni)
    fs=None
    try:
        l=-1;p=-2;o=[ni[l]>0,ocf[l]>0,ocf[l]>ni[l],ni[l]/ta[l]>ni[p]/ta[p],(ltd[l] or 0)/ta[l]<=(ltd[p] or 0)/ta[p],sh[l]<=sh[p]*1.005,rev[l]/ta[l]>rev[p]/ta[p],ca[l]/cl[l]>ca[p]/cl[p],((gp[l]/rev[l]>gp[p]/rev[p]) if None not in(gp[l],gp[p]) else oi[l]/rev[l]>oi[p]/rev[p])]
        fs=sum(o)
    except Exception: pass
    r=d['ch'];ad=(r['indicators'].get('adjclose') or [{}])[0].get('adjclose') or [];cl_=r['indicators']['quote'][0].get('close') or [];ts=r.get('timestamp') or []
    ser=[(t,x) for t,x in zip(ts,cl_) if x];aj=[(t,x) for t,x in zip(ts,ad) if x]
    if len(ser)<2 and not av: why['kort kurs']+=1;continue
    def ret(days):
        if av: return pc(n(av.get({91:'threeMonthsChangePercent',182:'sixMonthsChangePercent',365:'oneYearChangePercent'}[days])))
        t0=ser[-1][0]-days*86400
        if ser[0][0]>t0+10*86400:return None
        b=min(ser,key=lambda z:abs(z[0]-t0))[1];return (px/b-1)*100
    tr=None
    if aj and aj[0][0]<now-1700*86400 and aj[0][1]>0: tr=((aj[-1][1]/aj[0][1])**(365.25*86400/(aj[-1][0]-aj[0][0]))-1)*100
    hi=n(i.get('fiftyTwoWeekHigh'));m200=n(i.get('twoHundredDayAverage'));pcl=n(i.get('previousClose')) or n(i.get('regularMarketPreviousClose'))
    fpe=n(i.get('forwardPE'));fpe=fpe if fpe and fpe>0 else None
    # forwardEps kan ligga i bokslutsvalutan: använd bara när valutorna är samma
    if fc!=cc: fpe=None
    base=s.split('.')[0]
    if av:
        dyr=0
        for z in reversed(H('CashDividendsPaid')):
            if z: dyr+=1
            else: break
    o=dict(s=s,n=(i.get('longName') or q.get('longName') or q.get('shortName') or s).replace(' (publ)','').replace(' (publ.)','').strip(),mk=mk,sec=i.get('sector') or '',ind=i.get('industry') or '',cur='GBp' if minor else cur,px=rd(px,5 if px<.1 else 3 if px<10 else 2),inv=1 if base in INV else 0,fc=fc,yr=[y[:7] for y in yr],
      d1=rd(pc(av.get('oneDayChangePercent'))) if av else rd(pc(px/pcl-1)) if pcl else None,m3=rd(ret(91)),m6=rd(ret(182)),y1=rd(ret(365)),tr5=rd(tr),
      hi=rd(pc(px/hi-1)) if hi else None,m200=rd(pc(px/m200-1)) if m200 else None,
      mc=rd(mS/1e9,3 if mS<1e10 else 2),liq=rd(conv((n(i.get('averageVolume')) or 0)*px/(100 if minor else 1),cc,'SEK')/1e6,3),pe=rd(pe),fpe=rd(fpe),pb=rd(div(mF,pos(Q))),ps=rd(div(mF,R)) if not fin else None,evebit=rd(div(ev,pos(E))) if not fin and ev>0 else None,ey=rd(pc(div(E,ev))) if not fin and ev>0 and E is not None else None,
      peg=rd(div(pe,pos(g))),fcfy=rd(pc(div(F,mF))) if not fin else None,
      dy=rd(dy),pay=rd(pc(dy/100*pe)) if pe and dy is not None else None,dyr=dyr,
      roe=rd(roe),roeA=rd(roeA),roic=rd(roic),roc=rd(roc),gm=rd(pc(div(gp[-1],rev[-1]))) if gp and rev[-1] and not fin and gp[-1] is not None and gp[-1]<=rev[-1] else None,om=rd(pc(div(OI,R))) if not fin else None,omA=rd(omA) if not fin else None,nm=rd(pc(div(N,R))),
      de=rd(div(TD,pos(Q))),cr=rd(div(CA,CL)),nde=rd(div(nd,pos(E))) if not fin and nd is not None else None,icv=rd(ic2) if not fin else None,sol=rd(pc(div(eq[-1],ta[-1]))) if ta and ta[-1] else None,
      rg=rd(cagr(rev)),eg=rd(g),rg1=rd(yoy(rev)),eg1=rd(yoy(ni)),pp=share(ni),fp=share(fcf),fs=fs,beta=rd(n(i.get('beta'))),
      sc=rd(((sh[-1]/sh[0])**(1/max(len(sh)-1,1))-1)*100) if len(sh)>2 and sh[0] and sh[-1] else None)
    b=lambda v:[None if x is None else round(x/1e6,1) if abs(x)<1e9 else round(x/1e6) for x in v]
    o['h']=dict(rev=b(rev),ni=b(ni),fcf=b(fcf),eps=[rd(x,3) for x in eps])
    if roe is not None and abs(roe)>500:o['roe']=None
    # orimliga tal när omsättning eller kapital är nära noll
    for k_,g_ in dict(om=200,nm=200,omA=200,roc=1000,ps=200,icv=1000,roic=500,roeA=500).items():
        if o[k_] is not None and abs(o[k_])>g_:o[k_]=None
    vol=(n(i.get('averageVolume')) or 0)*px
    rows.append((o,vol,re.sub(r'\W','',o['n'].lower())))
    det[mk].append(dict(s=s,t0=ser[0][0] if ser else 0,p=[float(f'{x:.4g}') for _,x in ser[:-1]]+[o['px']] if ser else [],d=(i.get('longBusinessSummary') or '')[:900],w=i.get('website') or '',co=co or '',emp=i.get('fullTimeEmployees'),dv=[[y,rd(a,3)] for y,a in sorted(by.items())]))
best={}
for o,v,k in rows:
    if (o['mk'],k) not in best or v>best[(o['mk'],k)][1]: best[(o['mk'],k)]=(o,v)
R=sorted((o for o,_ in best.values()),key=lambda o:-(o['mc'] or 0));keep={o['s'] for o in R}
HOME={'Sweden':'se','United States':'us','Norway':'no','Denmark':'dk','Finland':'fi','Germany':'de','United Kingdom':'gb','France':'fr'}
co={x['s']:x['co'] for l in det.values() for x in l};gr=collections.defaultdict(list)
def nk(t): return ' '.join(w for w in re.sub(r'[^a-z0-9]+',' ',t.lower()).split() if w not in('ab','plc','ltd','limited','inc','corp','corporation','oyj','abp','asa','as','a','s','publ','ag','se','sa','nv','n','v','the','company','co'))
for o in R: gr[nk(o['n'])].append(o)
for g in gr.values():
    if len(g)>1:
        g.sort(key=lambda o:(HOME.get(co[o['s']])!=o['mk'],-(o['mc'] or 0)))
        for o in g[1:]:
            if o['mk']!=g[0]['mk']: o['x']=1;print('dubbel',o['s'],'->',g[0]['s'])
W=lambda f,L:open('app/'+f,'w').write('[\n'+',\n'.join(json.dumps(x,ensure_ascii=False,separators=(',',':')) for x in L)+'\n]')
W('stocks.json',R)
for m,l in det.items(): W(f'detail-{m}.json',[x for x in l if x['s'] in keep])
import statistics as S_
pp={x['s']:x for l in det.values() for x in l};W1=7*86400;IX=[]
for m in ['all','large','mid','small','fn','ngm','spot']:
    l=[o for o in R if m in('all',o['mk'])];g=[]
    y1=round(S_.median(o['y1'] for o in l if o['y1'] is not None),2)
    base_=dict(mk=m,d1=round(S_.median(o['d1'] for o in l if o['d1'] is not None),2),n=len(l),mc=round(sum(o['mc'] or 0 for o in l)),up=sum((o['d1'] or 0)>0 for o in l),dn=sum((o['d1'] or 0)<0 for o in l))
    if m=='all': z=json.load(open('idx2.json'))['all'];IX.append(dict(base_,y1=y1,t=z['t'],p=z['p']));print(m,len(l),y1);continue
    if m in('ngm','spot'):
        K=[(182,'sixMonthsChangePercent'),(91,'threeMonthsChangePercent'),(30,'oneMonthChangePercent'),(7,'oneWeekChangePercent')];vv=[AV[o['s']] for o in l];vv=[v for v in vv if v.get('oneYearChangePercent') is not None and all(v.get(k) is not None and v[k]>-1 for _,k in K)]
        p=[100]+[round(S_.median((1+v['oneYearChangePercent'])/(1+v[k])*100 for v in vv),2) for _,k in K]+[round(S_.median((1+v['oneYearChangePercent'])*100 for v in vv),2)]
        IX.append(dict(base_,y1=round(p[-1]-100,2),t=[int(now-x*86400) for x in(365,182,91,30,7,0)],p=p));print(m,len(l),len(vv),p);continue
    end=max(pp[o['s']]['t0']+(len(pp[o['s']]['p'])-1)*W1 for o in l);end=min(end,int(now));T_=[end-W1*k for k in range(52,-1,-1)]
    for o in l:
        d=pp[o['s']];p=d['p'];ix=[(t-d['t0'])/W1 for t in T_]
        if ix[0]<0 or not p[int(ix[0])]:continue
        v=[p[min(len(p)-1,int(z+.5))] for z in ix];v[-1]=p[-1];g.append([x/v[0]*100 for x in v])
    IX.append(dict(base_,t=T_,p=[round(S_.median(c),2) for c in zip(*g)]));IX[-1]['y1']=round(IX[-1]['p'][-1]-100,2);print(m,len(l),len(g),IX[-1]['p'][-1])
W('markets.json',IX)
q_=json.load(open('idx2.json'))['all']['p']
json.dump(dict(date=dt.datetime.now().strftime('%Y-%m-%d'),omxd=round((q_[-1]/q_[-2]-1)*100,2),omxy=round((q_[-1]/q_[0]-1)*100,2),fx={k:round(v,5) for k,v in fx.items() if k in{o['cur'] for o in R}}),open('app/meta.json','w'))
print(len(R),collections.Counter(o['mk'] for o in R),why)
miss={k:sum(o[k] is None for o in R) for k in R[0] if k not in('s','n','h','x')};print({k:v for k,v in miss.items() if v})
