import json,subprocess,sys,time,urllib.parse
def q(s,cc):
    u="https://nominatim.openstreetmap.org/search?"+urllib.parse.urlencode({"q":s,"format":"jsonv2","limit":5,"extratags":1,"countrycodes":cc,"accept-language":"es" if cc=="ar" else "pt"})
    r=subprocess.run(["curl","-s","-m","20","-A","region-pack-research/1.0",u],capture_output=True,text=True).stdout
    try: return json.loads(r)
    except: return []
names=sys.argv[2:]
for n in names:
    res=q(n,sys.argv[1])
    out=[(x.get('name'),x.get('extratags',{}).get('admin_level'),x.get('type')) for x in res if x.get('category')=='boundary']
    print(n,'->',out[:3]); time.sleep(1.1)
