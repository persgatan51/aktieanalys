from house import *
CUR={'kronor':'SEK','krona':'SEK','danska kronor':'DKK','norska kronor':'NOK','euro':'EUR','dollar':'USD','kanadensiska dollar':'CAD','pund':'GBP','pence':'GBX','schweizerfranc':'CHF'}
KOP='köp buy övervikt outperform öka accumulate ackumulera overweight sector outperform|strong buy|starkt köp|add|köpråd|market outperform|positiv|spekulativ köp|spekulativt köp|top pick|sector overweight'
R={}
for w in ['köp','buy','övervikt','outperform','öka','accumulate','ackumulera','overweight','sector outperform','strong buy','starkt köp','starkt köpråd','add','köpråd','market outperform','positiv','spekulativt köp','sector overweight','stark köp','moderate buy']:R[w]='k'
for w in ['behåll','hold','neutral','jämvikt','market perform','sector perform','equal weight','equal-weight','in line','inline','in-line','peer perform','marknadsvikt','marknadsvikta','sector weight','sector neutral','equalweight','sektorvikt','perform']:R[w]='b'
for w in ['sälj','sell','undervikt','underperform','minska','reduce','underweight','sector underperform','market underperform','reducera','säljråd','starkt sälj']:R[w]='s'
W='|'.join(sorted(map(re.escape,R),key=len,reverse=True))
NUM=r'(\d+(?: \d{3})*(?:,\d+)?)'
CU='(?: ('+'|'.join(sorted(CUR,key=len,reverse=True))+'))?'
A={'Citi':'Citigroup','SB1':'SB1 Markets','DNB':'DNB Carnegie','Carnegie':'DNB Carnegie','Pareto':'Pareto Securities','BofA':'Bank of America','Di':'Dagens industri','BNP Paribas Exane':'BNP Paribas','Panmure':'Panmure Liberum','KBW':'Keefe, Bruyette & Woods','ABG':'ABG Sundal Collier'}
def parse(t):
    m=SPLIT.match(t);h=m[1] if m else None
    if h:
        x=re.match(r'^(Aktiespararna|EFN|Di|Dagens industri)\b',h);h=x[1] if x else h
    else:
        x=re.search(r'\b(Aktiespararna|EFN|Dagens industri|Di)\b',t);h=x[1] if x else ('SEB' if t.startswith('SEB:') else None)
    if not h:return None
    h=A.get(h,h);low=t.lower();r=old=tgt=c=ot=None
    # target
    m=re.search(r'(?:riktkurs(?:en)?|motiverat värde)\b(?: för .+?)?(?: till| på| om)? '+NUM+CU+r'(?: \('+NUM+r'[^)]*\))?',t)
    if m:tgt=float(m[1].replace(' ','').replace(',','.'));c=CUR.get(m[2]);ot=float(m[3].strip().replace(' ','').replace(',','.')) if m[3] else None
    for p in [r'(?:återupptar|sätter|rekommenderar) ('+W+r')\b',r'upprepar (?:rekommendationen |sin |rådet )*('+W+r')\b',r' till ('+W+r')\b',r' med (?:rekommendationen |rekommendation |rådet )?('+W+r')\b',r'rekommendation(?:en)?:? ('+W+r')\b']:
        m=re.search(p,low)
        if m:r=m[1];break
    m=re.search(r' till (?:'+W+r') \(('+W+r')\)',low);old=m[1] if m else None
    if not r:
        if re.search(r'säljråd|rekommenderar sälj|säljrekommend|ta hem vinsten',low):r='sälj'
        elif re.search(r'köpråd|köpstämp|rekommenderar köp|köprekommend',low):r='köp'
        elif 'avvakta' in low:r='avvakta'
        elif re.search(r'behåll',low):r='behåll'
    k=R.get(r,'b' if r=='avvakta' else None)
    return dict(h=h,r=r,k=k,old=old,ok=R.get(old),t=tgt,c=c,ot=ot,mv=int('motiverat värde' in t))
if __name__=='__main__':
    nr=[];nt=C.Counter();cc=C.Counter();P=[]
    for d,n,t in rows:
        if '@' in t:continue
        p=parse(t)
        if not p:print('NOHOUSE',t);continue
        if not p['k']:nr.append((d,t))
        if not p['t']:nt[bool(re.search('riktkurs',t))]+=1; 
        if not p['t'] and 'riktkurs' in t and nt[True]<25:print('NT',t)
        cc[p['c']]+=1
    print(len(nr),nt,cc);import random;random.seed(2);[print(x) for x in random.sample(nr,min(70,len(nr)))]
