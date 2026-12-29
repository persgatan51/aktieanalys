# Hämtar gårdagens siffror (get) eller skickar godkända filer (put) till Supabase-funktionen aktie-ingest.
# Inloggning: GitHub Actions egen identitet (OIDC). Inga lösenord eller nycklar behövs.
import json,os,sys,glob,time,urllib.request as u
URL='https://qgwhualdscphhwvfwvbd.supabase.co/functions/v1/aktie-ingest'
def tok():
    r=u.Request(os.environ['ACTIONS_ID_TOKEN_REQUEST_URL']+'&audience=aktie-ingest',headers={'Authorization':'Bearer '+os.environ['ACTIONS_ID_TOKEN_REQUEST_TOKEN']})
    return json.load(u.urlopen(r,timeout=30))['value']
def call(data=None):
    return json.load(u.urlopen(u.Request(URL,data=data,headers={'Authorization':'Bearer '+tok(),'Content-Type':'application/json'}),timeout=120))
MAX=1_500_000
def skicka(d):
    # samma filer kan skickas igen utan skada
    for i in range(3):
        try:print(call(json.dumps({'files':d},ensure_ascii=False).encode()),' '.join(d),flush=True);return
        except (u.HTTPError,OSError) as e:
            print('försök',i+1,'misslyckades:',e,e.read().decode()[:300] if isinstance(e,u.HTTPError) else '',flush=True)
            if i==2 or (isinstance(e,u.HTTPError) and e.code<500):raise
            time.sleep(15*(i+1))
if sys.argv[1]=='get':
    os.makedirs('prev',exist_ok=True);d=call()['files']
    for k,v in d.items():json.dump(v,open(f'prev/{k}.json','w'),ensure_ascii=False)
    print('hämtade',len(d),'filer')
else:
    f={os.path.basename(p)[:-5]:json.load(open(p)) for p in glob.glob(sys.argv[2]+'/*.json')}
    # Databasen avbryter det som tar över 8 sekunder, så allt på en gång är för stort. Kurser och aktier hör ihop:
    # de skickas tillsammans och sist, så att "stocks" bara blir ny när allt annat redan är sparat.
    size=lambda k:len(json.dumps(f[k],ensure_ascii=False).encode())
    sist=[k for k in f if k in('stocks','markets','meta','inv','linjer') or k.startswith('detail-')]
    delar=[];n=0
    for k in sorted(set(f)-set(sist)):
        if not delar or n+size(k)>MAX:delar.append([]);n=0
        delar[-1].append(k);n+=size(k)
    for d in delar+[sist]:
        if d:skicka({k:f[k] for k in d})
