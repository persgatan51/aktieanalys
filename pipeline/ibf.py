from curl_cffi import requests
import json,time,sys
B='https://ibindex.se/ibi//'
def P(p,b):
    r=requests.post(B+p+'.req',data=json.dumps(b),headers={'content-type':'application/json'},timeout=20);time.sleep(.3)
    try:return r.json()
    except Exception:return {'ERR':r.status_code}
if __name__=='__main__':
    import os;os.makedirs('ibi',exist_ok=True);PR=requests.get('https://ibindex.se/ibi/index/getProducts.req',timeout=20).json();out={}
    for x in PR:
        c=x['product'];
        if c=='SON':continue
        out[c]={k:P('company/'+k,c) for k in('getHoldings','getHoldingsDate','getHoldingsCategories','getRebatePremiums','getNetAssetValue')}
    out['_trends']=P('index/getTrends',{});json.dump(out,open('ibi/all.json','w'),ensure_ascii=False)
    for c,v in out.items():
        if c[0]!='_':print(c,len(v['getHoldings']) if isinstance(v['getHoldings'],list) else v['getHoldings'],str(v['getHoldingsDate'])[:60],str(v['getRebatePremiums'])[:80])
