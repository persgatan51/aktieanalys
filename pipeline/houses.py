from match import *
import datetime as dt
A2={'Handelsbanken':'SHB-A','Avanza':'AZA','SCA':'SCA-B','H&M':'HM-B','Ericsson':'ERIC-B','Ericcson':'ERIC-B','Nibe':'NIBE-B','Nordea':'NDA-SE','Astra Zeneca':'AZN','Volvo Cars':'VOLCAR-B','Volvo':'VOLV-B','SEB':'SEB-A','Sobi':'SOBI','Wihlborgs':'WIHL','Asker':'ASKER','Paradox':'PDX','NP3':'NP3','Balder':'BALD-B','Stendörren':'STEF-B','Vitec':'VIT-B','Platzer':'PLAZ-B','MTG':'MTG-B','Hoist':'HOFI','IPC':'IPCO','Surgical Science':'SUS','Lime':'LIME','SLP':'SLP-B','Cibus':'CIBUS','Diös':'DIOS','Revolution Race':'RVRC','Intea':'INTEA-B','Latour':'LATO-B','John Mattson':'JOMA','Silex':'SILEX','Wesports':'WSG','Corem':'CORE-B','Raysearch':'RAY-B','Absolent':'ABSO','Lundbergs':'LUND-B','Nivika':'NIVI-B','Nordtech':'NTECH','Coor':'COOR','Astor':'ASTOR','Verve Group':'VER','Genova':'GPG','Arenit':'ARENIT-SDB','Trianon':'TRIAN-B','Devyser':'DVYSR','Heba':'HEBA-B','Octave':'OCTV-SDB','Emilshus':'EMIL-B','Studentbostäder':'STUDBO','Viscaria':'VISC','Neobo':'NEOBO','SBB':'SBB-B','Netel':'NINFRA','Proact':'PACT','Linjemontage':'LMGAB','Synthetic MR':'SYNT','Public Property Invest':'PUBLI','Stenhus Fastigheter':'SFAST','Shamaran':'SNM-SDB','Solid Försäkring':'SFAB','SSAB B':'SSAB-B','Brinova':'BRIN-B','Spiltan':'SPLTN','Episurf':'EPIS-B'}
A2={k:v+'.ST' for k,v in A2.items()}
fx=json.load(open('fx.json'));fx['SEK']=1
by={o['s']:o for o in S};miss=[v for v in A2.values() if v not in by];print('SAKNAS I LISTAN',miss);A2={k:v for k,v in A2.items() if v in by}
NORD='DNB Carnegie|Nordea|SEB|Pareto Securities|Danske Bank|SB1 Markets|Handelsbanken|Inderes|Arctic|ABG Sundal Collier|Fearnley|OP Corporate Bank|Norne Securities|Jyske Bank|Clarksons Platou Securities|Redeye|Nykredit|Evli|Ålandsbanken|Mangold|Sydbank'.split('|')
PRESS=['Aktiespararna','Dagens industri','EFN']
ev=C.defaultdict(list);skip=C.Counter();verbs=C.Counter()
for d,n,t in rows:
    if '@' in t:continue
    s=A2.get(n) or (ex.get(n) or [None])[0]
    if not s:continue
    p=parse(t)
    if not p:skip['nohouse']+=1;print('SKIP',t);continue
    if re.search(r'avslutar|slopar|upphör|pausar|stryker',t):print('END?',d,t)
    if not p['k'] and not p['t']:skip['tom']+=1;print('TOM',t);continue
    if p['t'] and not p['c']:print('NOCUR',t);p['t']=None
    ev[s,p['h']].append((d,t,p))
if __name__=='__main__':
    print(skip,len(ev),len({k[0] for k in ev}),sum(map(len,ev.values())))
    hc=C.Counter(k[1] for k in ev);print(len(hc),hc.most_common())
    d0=json.load(open('raw/'+os.listdir('raw')[0]));print(d0.keys() if isinstance(d0,dict) else type(d0))
    r=[]
    for (s,h),e in ev.items():
        d,t,p=e[-1]
        if p['t']:r.append((p['t']*fx.get(p['c'],0)/by[s]['px'],s,h,d,t,by[s]['px']))
    r.sort();print(*r[:25],sep='\n');print(*r[-30:],sep='\n')
