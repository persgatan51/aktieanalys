# Hämtar gårdagens siffror (get) eller skickar godkända filer (put) till Supabase-funktionen aktie-ingest.
# Inloggning: GitHub Actions egen identitet (OIDC). Inga lösenord eller nycklar behövs.
import json,os,sys,glob,urllib.request as u
URL='https://qgwhualdscphhwvfwvbd.supabase.co/functions/v1/aktie-ingest'
def tok():
    r=u.Request(os.environ['ACTIONS_ID_TOKEN_REQUEST_URL']+'&audience=aktie-ingest',headers={'Authorization':'Bearer '+os.environ['ACTIONS_ID_TOKEN_REQUEST_TOKEN']})
    return json.load(u.urlopen(r,timeout=30))['value']
def call(data=None):
    return json.load(u.urlopen(u.Request(URL,data=data,headers={'Authorization':'Bearer '+tok(),'Content-Type':'application/json'}),timeout=120))
if sys.argv[1]=='get':
    os.makedirs('prev',exist_ok=True);d=call()['files']
    for k,v in d.items():json.dump(v,open(f'prev/{k}.json','w'),ensure_ascii=False)
    print('hämtade',len(d),'filer')
else:
    f={os.path.basename(p)[:-5]:json.load(open(p)) for p in glob.glob(sys.argv[2]+'/*.json')}
    print(call(json.dumps({'files':f},ensure_ascii=False).encode()))
