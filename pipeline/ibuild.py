import json,datetime as dt,re
A=json.load(open('ibi/all.json'));S=json.load(open('app/stocks.json'))
by={o['s']:o for o in S};base=lambda t:re.sub(r'[ -]([A-D]|SDB|STAM)$','',t).replace(' ','-')
bb={base(o['s'][:-3]):o['s'] for o in S}
d=lambda ms:dt.datetime.fromtimestamp(ms/1000,dt.timezone(dt.timedelta(hours=1))).strftime('%Y%m%d')
C={};un=[]
for k,v in A.items():
    if k[0]=='_':continue
    s=k.replace(' ','-')+'.ST';o=by.get(s)
    if not o or not isinstance(v['getHoldings'],list) or not isinstance(v['getRebatePremiums'],list):print('HOPPAR',k);continue
    n=v['getNetAssetValue'];P={x['label']:x for x in v['getRebatePremiums']}
    H=v['getHoldings'];tot=sum(h['holdingValue'] for h in H);rows=[]
    for h in H:
        if h['category'] not in('LST','ULT'):continue
        q=None
        if h['holdingExchange'] in('OMX_STOCKHOLM','SPOTLIGHT','NGM') or 'STOCK' in h['holdingExchange']:
            q=bb.get(base(h['holdingProduct']));q or un.append((k,h['holdingName'],h['holdingProduct'],h['holdingExchange']))
        rows.append([h['holdingName'],q or 0,round(h['holdingValue']/tot*100,2)])
    rows.sort(key=lambda r:-r[2])
    a=lambda l:round(P[l]['calculatedRebatePremiumAverage'],1) if l in P else None
    C[s]=dict(n=n['netAssetValue'],c=round(n['netAssetValueCalculated'],3),d=d(n['netAssetValueChangeDate']),a1=a('1 år'),a5=a('5 år'),hd=d(v['getHoldingsDate']),h=rows)
    src=P['Nuvarande']['calculatedRebatePremium'];m=(1-o['px']/C[s]['c'])*100
    print(s,o['px'],'rabatt vår',round(m,2),'källa',round(src,2),'!!' if abs(m-src)>1 else '','a1',C[s]['a1'],'a5',C[s]['a5'],'pb-rabatt',o['pb'] and round((1-1/o['pb'])*-100),list(P)[-3:],[(r[0],r[1],r[2]) for r in rows[:3]],round(sum(r[2] for r in rows)))
json.dump(dict(d=dt.date.today().strftime('%Y%m%d'),c=C),open('app/inv.json','w'),ensure_ascii=False,separators=(',',':'))
print('omatchade svenska',un)
