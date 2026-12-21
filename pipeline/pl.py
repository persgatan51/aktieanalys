import datetime as dt,os;os.makedirs('pl',exist_ok=True)
import os,time,re,html,json
from curl_cffi import requests
from concurrent.futures import ThreadPoolExecutor
T=dt.date.today();D=[T-dt.timedelta(i) for i in range(366) if (T-dt.timedelta(i)).weekday()<5]
def g(d):
    f=f'pl/{d:%Y%m%d}.txt'
    if os.path.exists(f):return
    try:
        r=requests.get(f'https://www.placera.se/telegram/dagens-aktierekommendationer-i-oversikt-{d:%Y%m%d}',timeout=20)
        if r.status_code==200:
            s=re.sub(r'(?s)<(script|style|svg).*?</\1>','',r.text);s=html.unescape(re.sub(r'<[^>]+>','\n',s));open(f,'w').write(re.sub(r'\s*\n\s*','\n',s))
        elif r.status_code==404: open(f,'w').write('')
        else: print(d,r.status_code)
    except Exception as e: print(d,repr(e)[:80])
    time.sleep(.6)
with ThreadPoolExecutor(3) as p:list(p.map(g,D))
print('DONE',len(os.listdir('pl')),sum(os.path.getsize('pl/'+f)>0 for f in os.listdir('pl')))
