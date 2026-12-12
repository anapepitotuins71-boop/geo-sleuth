import json,sys,time,urllib.request,urllib.parse
def q(text, cc, lvl_ranks):
    u="https://nominatim.openstreetmap.org/search?"+urllib.parse.urlencode({"q":text,"format":"jsonv2","namedetails":1,"extratags":1,"countrycodes":cc,"limit":8,"accept-language":"it"})
    r=urllib.request.Request(u,headers={"User-Agent":"orbis-terrae-pack-builder/1.0"})
    for t in range(3):
        try:
            d=json.load(urllib.request.urlopen(r,timeout=30));break
        except Exception as e:
            time.sleep(3);d=[]
    time.sleep(1.1)
    out=[]
    for x in d:
        if x.get("category")=="boundary" and x.get("type")=="administrative":
            out.append({"name":x["namedetails"].get("name"),"alt":{k:v for k,v in x["namedetails"].items() if k in("official_name","short_name","name:en","name:de","name:fr","name:it","alt_name")},"rank":x["place_rank"],"osm":x["osm_type"][0]+str(x["osm_id"]),"iso":x.get("extratags",{}).get("ISO3166-2"),"lvl":x.get("extratags",{}).get("admin_level") ,"display":x["display_name"][:80]})
    return out
if __name__=="__main__":
    print(json.dumps(q(sys.argv[1],sys.argv[2],None),ensure_ascii=False,indent=1))
