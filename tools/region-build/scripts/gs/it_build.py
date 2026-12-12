import json,collections,re,unicodedata
com=json.load(open('/tmp/comuni.json')); osm=json.load(open('it_osm.json'))
def f(s): return unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower().replace("'",' ').replace('-',' ').strip()
# ---------- names
REG_OSM={"Valle d'Aosta/Vallée d'Aoste":"Valle d'Aosta","Trentino-Alto Adige/Südtirol":"Trentino-Alto Adige"}
REG_EN={"Lombardia":"Lombardy","Piemonte":"Piedmont","Toscana":"Tuscany","Sicilia":"Sicily","Puglia":"Apulia","Sardegna":"Sardinia","Trentino-Alto Adige":"Trentino-South Tyrol"}
regions={}  # osm name -> (istat code, istat name)
prov={}     # sigla -> dict(name, region)
for c in com:
    s=c['sigla']; rn=c['regione']['nome']; ro=REG_OSM.get(rn,rn)
    regions[ro]=(c['regione']['codice'],rn)
    prov.setdefault(s,{"istat":c['provincia']['nome'],"region":ro})
for s,v in osm['prov'].items():
    o=v['osm']
    if o: prov[s]['name']=o[0]['name']; prov[s]['official']=o[0]['alt'].get('official_name'); prov[s]['alt']=o[0]['alt']
    else: prov[s]['name']=None
prov['AO']['name']=None
prov['SU']['name']=None
prov['RE']['name']="Reggio Emilia"
prov['RE']['official']="Provincia di Reggio Emilia"
# Sardinia, OSM (2025+ provinces)
SARD=[("Cagliari","CA"),("Sassari","SS"),("Nuoro","NU"),("Oristano","OR"),("Gallura Nord-Est Sardegna","OT"),("Ogliastra","OG"),("Medio Campidano","VS"),("Sulcis Iglesiente","CI")]
SARD_REG="Sardegna"
def pname(s):
    return prov[s]['name']
# check names
METRO={'TO','MI','GE','VE','BO','FI','RM','NA','BA','RC','CT','ME','PA'}
items=[]
for ro,(code,rn) in sorted(regions.items(),key=lambda x:x[1][0]):
    al=[rn] if rn!=ro else []
    al+= [REG_EN[ro]] if ro in REG_EN else []
    if ro=="Sardegna": al+=["Sardigna/Sardegna","Sardinia","Sardigna"]
    if ro.startswith("Valle d'Aosta"): al+=["Valle d'Aosta / Vallée d'Aoste","Vallée d'Aoste","Aosta Valley"]
    if ro.startswith("Trentino"): al+=["Trentino-Alto Adige/Südtirol","Trentino-South Tyrol","Trentino-Südtirol","Südtirol"]
    it={"name":ro,"code":code,"level":4,"parent":""}
    if al: it["aliases"]=sorted(set(al))
    items.append(it)
EN={"Torino":"Turin","Milano":"Milan","Roma Capitale":"Rome","Napoli":"Naples","Firenze":"Florence","Venezia":"Venice","Genova":"Genoa","Mantova":"Mantua","Padova":"Padua","Siracusa":"Syracuse"}
for s,v in sorted(prov.items(),key=lambda x:(regions[x[1]['region']][0],x[1]['istat'])):
    if s in("AO","SU","SS","NU","OR","CA") and v['region']==SARD_REG or s in("AO","SU"): continue
    nm=v['name']; al=set()
    for x in [v['istat'],v.get('official'),"Provincia di "+v['istat'],("Città metropolitana di "+v['istat'] if s in METRO else None),v['alt'].get('name:it') if v.get('alt') else None,v['alt'].get('name:de') if v.get('alt') else None,v['alt'].get('name:en') if v.get('alt') else None]:
        if x and x!=nm: al.add(x)
    if nm in EN: al.add(EN[nm])
    if s=='RM': al|={"Roma","Rome"}
    it={"name":nm,"code":s,"level":6,"parent":v['region']}
    if al: it["aliases"]=sorted(al)
    items.append(it)
S_AL={"CA":["Casteddu/Cagliari","Città metropolitana di Cagliari"],"SS":["Tàttari/Sassari","Città metropolitana di Sassari"],"NU":["Provincia di Nuoro"],"OR":["Aristanis/Oristano","Provincia di Oristano"],"OT":["Gallura","Olbia-Tempio","Provincia di Olbia-Tempio","Provincia della Gallura Nord-Est Sardegna"],"OG":["Provincia dell'Ogliastra"],"VS":["Provincia del Medio Campidano"],"CI":["Carbonia-Iglesias","Provincia di Carbonia-Iglesias","Provincia del Sulcis Iglesiente"]}
for n,s in SARD:
    it={"name":n,"code":s,"level":6,"parent":SARD_REG}
    if s in S_AL: it["aliases"]=S_AL[s]
    items.append(it)
json.dump({"items":items},open("it_admin_items.json","w"),ensure_ascii=False,indent=1)
print(len(items),[i['name'] for i in items if i['level']==6 and not i['name']])
# name lookups
NAME={s:v['name'] for s,v in prov.items() if v['name']}
for n,s in SARD: NAME[s]=n
def rows(s,note=None,unv=False):
    """sigla -> list of match rows"""
    if s=="AO": r=[{"admin1":"Valle d'Aosta"}]
    elif s=="SU": r=[{"admin1":SARD_REG,"admin2":"Sulcis Iglesiente","unverified":True},{"admin1":SARD_REG,"admin2":"Medio Campidano","unverified":True},{"admin1":SARD_REG,"admin2":"Cagliari","unverified":True}]
    else:
        r=[{"admin1":prov[s]['region'] if s in prov and s not in dict((b,a) for a,b in SARD) else SARD_REG,"admin2":NAME[s]}]
    for x in r:
        if note: x.setdefault("note",note)
        if unv: x["unverified"]=True
    return r
json.dump({"NAME":NAME},open("it_names.json","w"),ensure_ascii=False)
