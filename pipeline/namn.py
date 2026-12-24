# Avanzas kortnamn till Yahoos, som appen använder som id. Avanza byter ibland kortnamn på en aktie: lägg då till det nya här och i AL i aktie-kurs.
import json
AL={'ABBNz.ST':'ABB.ST','AZNl.ST':'AZN.ST','ERIBR.ST':'ERIC-B.ST','SAMPO-DKK.ST':'SAMPO-SEK.ST','SSABAH.ST':'SSAB-A.ST','SSABBH.ST':'SSAB-B.ST','TIETO.ST':'TIETOS.ST','BOOZT-DKK.ST':'BOOZT.ST','NDA-DK.ST':'NDA-SE.ST'}
def sym(t):
    s=t.strip().replace(' ','-').replace('.','-')+'.ST'
    return AL.get(s,s)
def listor():return json.load(open('lists.json'))
