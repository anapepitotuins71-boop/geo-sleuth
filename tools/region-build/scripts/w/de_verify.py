import json,time,urllib.parse,urllib.request,sys
from de_spec import SPEC
def q(s):
    u="https://nominatim.openstreetmap.org/search?format=jsonv2&countrycodes=de&limit=8&accept-language=de&q="+urllib.parse.quote(s)
    r=urllib.request.Request(u,headers={"User-Agent":"orbis-terrae-pack-builder/1.0"})
    for i in range(3):
        try: return json.load(urllib.request.urlopen(r,timeout=40))
        except Exception as e: time.sleep(3)
    return []
out={}
for land,(lks,sts) in SPEC.items():
    for kind,names in (("LK",lks),("ST",sts)):
        for b in names:
            cands=[b] if kind=="ST" else [ "Landkreis "+b, "Kreis "+b, b]
            if kind=="ST": cands=[b]
            found=None; seen=[]
            for c in cands:
                res=q(c+", "+land); time.sleep(1.1)
                hits=[r for r in res if r['place_rank']==12 and r['category']=='boundary' and land in r['display_name']]
                seen+= [h['name'] for h in hits]
                ex=[h for h in hits if h['name'].lower()==c.lower()]
                if ex: found=ex[0]; break
            out[f"{land}|{kind}|{b}"]={"osm_name":found and found['name'],"id":found and found['osm_id'],"seen":seen[:6]}
            print(land,kind,b,'->',found and found['name'],'' if found else seen[:6],flush=True)
json.dump(out,open('de_verify.json','w'),ensure_ascii=False,indent=0)
