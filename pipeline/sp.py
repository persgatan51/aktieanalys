from chk import *
print('=SPL')
T=dt.datetime.now().timestamp()-366*86400;sy={k[0] for k in ev}
for s in sorted(sy):
    f=f'raw/{s}.json'
    if not os.path.exists(f):continue
    d=json.load(open(f));x=(d['ch'].get('events') or {}).get('splits') or {}
    for v in x.values():
        if v['date']>T:
            D=f"{dt.datetime.fromtimestamp(v['date']):%Y%m%d}";print(s,D,v.get('splitRatio'),[(q[0],q[2]['t'],q[2]['c'],k[1][:8]) for k,e in ev.items() if k[0]==s for q in e if q[2]['t']][:9],by[s]['px'])
