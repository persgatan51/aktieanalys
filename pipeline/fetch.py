# Yahoo: kurser, bokslut och bolagsfakta för alla svenska aktier. Kan köras om: hoppar över det som redan är hämtat.
import yfinance as yf,json,os,time
from concurrent.futures import ThreadPoolExecutor
from yfinance.data import YfData
D=YfData();T0=int(time.time());os.makedirs('raw',exist_ok=True)
TY="TotalRevenue GrossProfit OperatingIncome EBIT NetIncomeCommonStockholders DilutedEPS DilutedAverageShares InterestExpense TotalAssets CurrentAssets CurrentLiabilities StockholdersEquity TotalDebt LongTermDebt CashCashEquivalentsAndShortTermInvestments OperatingCashFlow CapitalExpenditure FreeCashFlow CashDividendsPaid NetPPE OrdinarySharesNumber RetainedEarnings NetIncome".split()
V2={"TotalRevenue":"EQ2CG","DilutedEPS":"EQ4P8","DilutedAverageShares":"EQAFC","DividendPerShare":"EQNN0"}
V2T=[c+"_"+p for c in V2.values() for p in("12M","TTM")]
TT="TotalRevenue OperatingIncome EBIT NetIncomeCommonStockholders DilutedEPS FreeCashFlow OperatingCashFlow".split()
QT=['StockholdersEquity','TotalDebt','CashCashEquivalentsAndShortTermInvestments','CurrentAssets','CurrentLiabilities']
U='https://query2.finance.yahoo.com/';F=U+'ws/fundamentals-timeseries/v1/finance/timeseries/'
sy=lambda t:t.strip().replace(' ','-').replace('.','-')+'.ST'
AL={'ABBNz.ST':'ABB.ST','AZNl.ST':'AZN.ST','ERIBR.ST':'ERIC-B.ST','SAMPO-DKK.ST':'SAMPO-SEK.ST','SSABAH.ST':'SSAB-A.ST','SSABBH.ST':'SSAB-B.ST','TIETO.ST':'TIETOS.ST','BOOZT-DKK.ST':'BOOZT.ST'}
L=[(AL.get(sy(r['t']),sy(r['t'])),r['n']) for r in json.load(open('lists.json'))]
L=[x for x in L if '-PREF' not in x[0] and not os.path.exists(f'raw/{x[0]}.json')]
def v2(s):
    r=D.get(F+s,params=dict(symbol=s,type=','.join(V2T),period1=1483142400,period2=T0)).json();inv={v:k for k,v in V2.items()};o={}
    for t in r['timeseries']['result']:
        k=t['meta']['type'][0];c,p=k.split('_')
        o[('annual' if p=='12M' else 'trailing')+inv[c]]=[dict(asOfDate=x['asOfDate'],currencyCode=x.get('currencyCode'),raw=(x.get('reportedValue') or x.get('restatedValue') or {}).get('raw')) for x in t.get(k,[]) if x]
    return o
def warm():
    # Yahoo kan neka de första frågorna; vänta tills bolagsfakta svarar
    for a in range(6):
        try:
            if yf.Ticker('VOLV-B.ST').info.get('marketCap'):return True
        except Exception:pass
        D._crumb=None;D._cookie=None;time.sleep(10+10*a)
    print('bolagsfakta svarar inte, fortsätter ändå')
if L:warm()
err={};done=[0]
def one(x):
    s,n=x
    for a in range(4):
        try:
            r=D.get(U+'v8/finance/chart/'+s,params=dict(range='5y',interval='1wk',events='div,split')).json()
            if not r['chart']['result']: err[s]='saknas';return
            ch=r['chart']['result'][0]
            ty=','.join(['annual'+t for t in TY]+['trailing'+t for t in TT]+['quarterly'+t for t in QT])
            ts=D.get(F+s,params=dict(symbol=s,type=ty,period1=1483142400,period2=T0)).json()['timeseries']['result']
            nx=[t for t in ts if t['meta']['type'][0]=='annualNetIncome'];K='annualNetIncomeCommonStockholders'
            if nx and nx[0].get('annualNetIncome') and not any(t['meta']['type'][0]==K and any(t.get(K,[])) for t in ts):
                ts=[t for t in ts if t['meta']['type'][0]!=K]+[{'meta':{'type':[K]},K:[z for z in nx[0]['annualNetIncome'] if z]}]
            vv=v2(s);i=yf.Ticker(s).info
            json.dump(dict(q=dict(symbol=s,mk='se',longName=n),i=i,ts=ts,ch=ch,v2=vv),open(f'raw/{s}.tmp','w'));os.replace(f'raw/{s}.tmp',f'raw/{s}.json');done[0]+=1
            if done[0]%100==0:print(done[0],int(time.time()-T0),'s',flush=True)
            time.sleep(.2);return
        except Exception as e:err[s]=repr(e)[:120];time.sleep(12*2**a)
with ThreadPoolExecutor(4) as p:list(p.map(one,L))
fx={}
for c in 'USD EUR GBP NOK DKK CHF CAD JPY CNY AUD PLN HKD INR BRL ISK SGD'.split():
    try:fx[c]=float(yf.Ticker(c+'SEK=X').history(period='5d').Close.dropna().iloc[-1])
    except Exception:
        try:fx[c]=fx['USD']/float(yf.Ticker(c+'=X').history(period='5d').Close.dropna().iloc[-1])
        except Exception:print('valuta saknas',c)
json.dump(fx,open('fx.json','w'))
# utan börsindex stannar build.py, så försök flera gånger
for a in range(5):
    try:c=D.get(U+'v8/finance/chart/^OMXSPI',params=dict(range='1y',interval='1d')).json()['chart']['result'][0];break
    except Exception as e:
        print('index, försök',a+1,repr(e)[:120])
        if a==4:raise
        time.sleep(10*(a+1))
p=[(t,x) for t,x in zip(c['timestamp'],c['indicators']['quote'][0]['close']) if x]
json.dump(dict(all=dict(t=[a for a,_ in p],p=[round(b,2) for _,b in p])),open('idx2.json','w'))
bad={k:v for k,v in err.items() if not os.path.exists(f'raw/{k}.json')}
print('KLAR',len(os.listdir('raw')),'saknas',sum(v=='saknas' for v in bad.values()),'fel',{k:v for k,v in bad.items() if v!='saknas'},int(time.time()-T0),'s')
