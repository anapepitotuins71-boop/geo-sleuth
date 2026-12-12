import json,collections
from nom import q
com=json.load(open('/tmp/comuni.json'))
prov={}
for c in com:
    prov[c['sigla']]=(c['provincia']['nome'],c['regione']['nome'])
res={}
for s,(p,r) in sorted(prov.items()):
    out=q(f"Provincia di {p}, {r}, Italia","it",None)
    l6=[o for o in out if o["lvl"]=="6"]
    if not l6: out=q(f"{p}, Italia","it",None); l6=[o for o in out if o["lvl"]=="6"]
    pick=[o for o in l6 if o["alt"].get("short_name")==s] or l6
    res[s]={"istat":p,"region":r,"osm":pick[:2]}
regs=sorted({r for p,r in prov.values()})
rr={}
for r in regs:
    out=q(f"{r}, Italia","it",None)
    rr[r]=[o for o in out if o["lvl"]=="4"][:2]
json.dump({"prov":res,"reg":rr},open("it_osm.json","w"),ensure_ascii=False,indent=1)
