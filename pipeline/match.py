from house2 import *
def norm(s):
    s=s.lower();s=re.sub(r'\(publ\)|[.,\'’]','',s);s=s.replace('&',' ').replace('-',' ')
    s=re.sub(r'\b(ab|publ|asa|plc|oyj|corporation|corp|inc|ltd|limited|holding|holdings|group|gruppen|a/s|abp|se|sa|nv|international|the|aktiebolag|aktiebolaget|class [ab]|ser [ab]|series [ab]|company|co)\b',' ',s)
    return ' '.join(s.split())
L=json.load(open('lists.json'));print(type(L),str(L)[:300])
N=C.defaultdict(list)
for o in S:N[norm(o['n'])].append(o['s'])
cn=C.Counter(n for d,n,t in rows if '@' not in t)
ex={n:N[norm(n)] for n in cn if norm(n) in N}
print(len(cn),len(ex));print([ (n,v) for n,v in ex.items() if len(v)>1])
print([(n,c) for n,c in cn.most_common() if n not in ex and c>=1 and any(' '+norm(n)+' ' in ' '+k+' ' or (len(k)>3 and ' '+k+' ' in ' '+norm(n)+' ') or k.replace(' ','').startswith(norm(n).replace(' ','')[:6]) for k in N)])
print('=====')
cu=C.defaultdict(C.Counter)
for d,n,t in rows:
    if '@' in t:continue
    p=parse(t)
    if p:cu[n][p['c']]+=1
nm={o['s']:o['n'] for o in S};cr={o['s']:o['cur'] for o in S}
print('EXACT ODD', [(n,nm[v[0]],dict(cu[n])) for n,v in ex.items() if any(c not in('SEK',None) for c in cu[n])])
print('EXACT DIFFNAME',[(n,nm[v[0]]) for n,v in ex.items() if n.lower() not in nm[v[0]].lower()])
print('UNM SEK',[(n,c['SEK']) for n,c in sorted(cu.items(),key=lambda x:-x[1]['SEK']) if n not in ex and c['SEK']])
for q in 'Handelsb Avanza Svenska.Cell Hennes Ericsson Nibe NIBE Nordea Astra Volvo Wihlb Asker Paradox NP3 Balder Stend Vitec Modern.Times Platzer Hoist Lime Surgical Cibus Diös Intea Latour Mattson Silex Wesports Corem Ray Absolent Nordtech Verve Nivika Coor Astor Genova Public Arenit Trianon Octave Devyser Heba Emils Studentb Viscaria Neobo Netel Proact Linjem Spiltan Synthetic Stenhus Shamaran Episurf Solid SSAB Brinova Titan Fast SKF Lundin IPC International ABB Autoliv Millicom Tele'.split():
    print(q,[(s,n) for s,n in nm.items() if re.search(q,n)],end='; ')
