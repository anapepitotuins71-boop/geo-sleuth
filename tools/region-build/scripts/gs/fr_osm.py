import json
from nom import q
exec(open('fr_deps.py').read())
regs=sorted({r for _,_,r in DEPS})+["Saint-Pierre-et-Miquelon","Saint-Barthélemy","Saint-Martin","Wallis-et-Futuna","Polynésie française","Nouvelle-Calédonie"]
res={"reg":{},"dep":{}}
for r in regs:
    o=q(f"{r}, France","fr,gp,mq,gf,re,yt,pm,bl,mf,wf,pf,nc",None)
    res["reg"][r]=[x for x in o][:4]
for c,n,r in DEPS:
    o=q(f"{n}, {r}, France" if int(c[:2].replace('2A','20').replace('2B','20'))<96 else f"{n}","fr,gp,mq,gf,re,yt",None)
    res["dep"][c]=[x for x in o if x['lvl'] in('6','5','4','3')][:3]
json.dump(res,open("fr_osm.json","w"),ensure_ascii=False,indent=1)
