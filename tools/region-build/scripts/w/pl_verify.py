import json,time,urllib.parse,urllib.request
from pl_spec import UNITS
def q(s):
    u="https://nominatim.openstreetmap.org/search?format=jsonv2&countrycodes=pl&limit=10&accept-language=pl&q="+urllib.parse.quote(s)
    r=urllib.request.Request(u,headers={"User-Agent":"orbis-terrae-pack-builder/1.0"})
    for i in range(3):
        try: return json.load(urllib.request.urlopen(r,timeout=40))
        except Exception: time.sleep(3)
    return []
out={}
# voivodeships first
for w in sorted({u[0] for u in UNITS}):
    res=q("województwo "+w); time.sleep(1.1)
    hits=[r for r in res if r['category']=='boundary' and r['place_rank']==8]
    print('WOJ',w,'->',[h['name'] for h in hits][:3],flush=True)
    out['WOJ|'+w]=[h['name'] for h in hits][:3]
for woj,name,typ,codes,_,_ in UNITS:
    cands=["powiat "+name] if typ=='powiat' else [name,"powiat "+name]
    found=None;seen=[]
    for c in cands:
        res=q(c+", województwo "+woj); time.sleep(1.1)
        hits=[r for r in res if r['category']=='boundary' and r['place_rank']==12 and ('województwo '+woj in r['display_name'])]
        seen+=[h['name'] for h in hits]
        ex=[h for h in hits if h['name'].lower()==c.lower()]
        if ex: found=ex[0];break
    out[f"{woj}|{name}"]={'osm':found and found['name'],'seen':seen[:5]}
    print(woj,name,'->',found and found['name'],'' if found else seen[:5],flush=True)
json.dump(out,open('pl_verify.json','w'),ensure_ascii=False,indent=0)
