import contextlib,io
with contextlib.redirect_stdout(io.StringIO()):
    from houses import *
import datetime as dt,bisect,statistics
det={}
for k in 'large mid small fn ngm spot'.split():
    x=json.load(open(f'app/detail-{k}.json'))
    for o in (x if isinstance(x,list) else x.values()):det[o['s']]=o
out=[]
for (s,h),e in ev.items():
    o=det.get(s)
    if not o or not o.get('p') or 't0' not in o:continue
    for d,t,p in e:
        if not p['t']:continue
        i=int((dt.datetime.strptime(d,'%Y%m%d').timestamp()-o['t0'])/(7*86400))
        if 0<=i<len(o['p']) and o['p'][i]:
            out.append((p['t']*fx.get(p['c'],0)/fx.get(by[s]['cur'],1)/o['p'][i],s,d,t,o['p'][i],by[s]['px']))
out.sort();print(len(out),statistics.median(x[0] for x in out));print(*[x for x in out if x[0]<.55 or x[0]>2.6],sep='\n')
