from sp import *
print('=HB')
SP={}
for s in sy:
    f=f'raw/{s}.json'
    if os.path.exists(f):
        for v in ((json.load(open(f))['ch'].get('events') or {}).get('splits') or {}).values():
            if v['date']>T:SP.setdefault(s,[]).append((f"{dt.datetime.fromtimestamp(v['date']):%Y%m%d}",v['denominator']/v['numerator']))
# källfel: "Moment Group" 189 kr är Momentum Group
mm=ex.get('Momentum Group');e=ev.pop(('MOMENT.ST','Handelsbanken'),None)
if e and mm: ev[mm[0],'Handelsbanken']=sorted(ev.get((mm[0],'Handelsbanken'),[])+e,key=lambda x:x[0])
hs=C.Counter(k[1] for k in ev);H=[h for h,_ in hs.most_common()];ix={h:i for i,h in enumerate(H)}
out=C.defaultdict(list);drop=[];adj=0
for (s,h),e in ev.items():
    d,t,p=e[-1];k,w=p['k'],p['r'];tg,c,ot,a=p['t'],p['c'],p['ot'],0
    if not k and not p['mv']:
        for x in e[::-1]:
            if x[2]['k']:k,w=x[2]['k'],x[2]['r'];break
    tt=None
    if tg:
        o=det[s];r=None
        for D,f in SP.get(s,[]):
            if d<D:tg=round(tg*f,4);ot=round(ot*f,4) if ot else ot;a=1;adj+=1
        tt=tg*fx[c]/fx.get(by[s]['cur'],1)
        P=o.get('p')
        if P and 't0' in o:
            i=int((dt.datetime.strptime(d,'%Y%m%d').timestamp()-o['t0'])/(7*86400))
            if 0<=i<len(P) and P[i]:r=tt/P[i]
        if r and not .25<r<8:drop.append((s,h,d,t,r));tg=tt=ot=None
        else:tt=float(f'{tt:.5g}')
    out[s].append([ix[h],d,k,w,p['old'],tg,c if tg else None,ot,p['mv'],a,tt])
G=lambda h:'n' if h in NORD else 'p' if h in PRESS else 'u'
for v in out.values():v.sort(key=lambda r:r[1],reverse=True)
J=dict(fr=min(r[0] for r in rows),to=max(r[0] for r in rows),h=[[h,G(h)] for h in H],r=out)
json.dump(J,open('app/houses.json','w'),ensure_ascii=False,separators=(',',':'))
print('drop',drop,'adj',adj,len(out),sum(map(len,out.values())),os.path.getsize('app/houses.json'),J['fr'],J['to'])
print(C.Counter(r[2] for v in out.values() for r in v))
import random;random.seed(5)
for s,h in random.sample(sorted(ev),14):print(ev[s,h][-1][:2],[r for r in out[s] if r[0]==ix[h]])
