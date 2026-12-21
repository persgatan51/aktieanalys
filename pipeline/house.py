import re,os,json,collections as C
S=json.load(open('app/stocks.json'))
SPLIT=re.compile(r'^(.{2,45}?) (höjer|sänker|inleder|återupptar|återinleder|upprepar|rekommenderar|köprekommenderar|säljrekommenderar|ser|justerar|tar|startar|initierar|behåller|nedgraderar|uppgraderar|sätter|slopar|avslutar|har|anser|tror|ändrar|vidhåller|stryker|plockar|adderar|lyfter|spår|väljer|gör|går|byter|drar|pausar|placerar|tycker|fortsätter|råder|tilldelar|lägger|dubbelhöjer|dubbelsänker|bedömer|är) (.*)$')
rows=[];bad=[]
for f in sorted(os.listdir('pl')):
    L=[x.strip() for x in open('pl/'+f).read().split('\n')]
    if 'Rekommendationer och riktkurser' not in L: 
        if len(L)>5: bad.append((f,'NOTABLE'))
        continue
    i=L.index('Rekommendationer och riktkurser')+1
    while i+1<len(L):
        n,t=L[i],L[i+1]
        if n in('Nyhetsbyrån Finwire','Finwire','Dela') or L[i+1] in('Nyhetsbyrån Finwire','Finwire'):break
        rows.append((f[:8],n,t));i+=2
if __name__=='__main__':
    print(len(rows),len(set(r[0] for r in rows)),bad[:5])
    h=C.Counter();un=[]
    for d,n,t in rows:
        m=SPLIT.match(t)
        if m:h[m[1]]+=1
        else:un.append((d,n,t))
    print(len(un));[print(u) for u in un[:40]]
    print(len(h),h.most_common(130))
