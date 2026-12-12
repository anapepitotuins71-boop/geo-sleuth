import json,re,sys
sys.path.insert(0,'/tmp')
OUT='/home/user/orbis-terrae/skills/orbis-terrae/regions/gb/data/area_codes.json'
exec(open('/tmp/cls.py').read().split("out=[]")[0].replace("rows=[r for r in","rows0=[r for r in").replace("ext=json.load(open('ext.json'))","ext=json.load(open('/tmp/ext.json'))").replace("json.load(open('dr.json'))","json.load(open('/tmp/dr.json'))"))
OVER={'01656':'Wales','01691':'England','01992':'England','01524':'England'}
SKIP={'01534','01624','01481'}
ent={}
def clean(n):
    n=re.sub(r"<!--.*?-->","",n)
    return re.sub(r"\s+"," ",n).strip(" ,")
for code,name,links in rows0:
    if 'See' in name or not links or code in SKIP: continue
    l=links[0]
    n=nation(ext.get(l,'')) if l not in MAN else {MAN[l]:1}
    nat=OVER.get(code) or (list(n)[0] if n else None)
    if not nat: print('NO NATION',code,name); continue
    full=clean(name)
    city=re.split(r",| and ",full)[0].strip()
    city=re.sub(r"\s*\(.*?\)","",city).strip() or full
    ent[code]=[]
    for part in city.split("/"):
        e={"admin1":nat,"city":part.strip()}
        if full!=part.strip(): e["note"]="Ofcom area name: "+full
        ent[code].append(e)
short=[('020','England','London',None),('0113','England','Leeds',None),('0114','England','Sheffield',None),('0115','England','Nottingham',None),('0116','England','Leicester',None),('0117','England','Bristol',None),('0118','England','Reading',None),('0121','England','Birmingham',None),('0131','Scotland','Edinburgh',None),('0141','Scotland','Glasgow',None),('0151','England','Liverpool',None),('0161','England','Manchester',None),('024','England','Coventry','wide area: Coventry numbers begin 75, 76, 77'),('029','Wales','Cardiff','wide area: Cardiff numbers begin 20, 21, 22')]
for c,nat,city,note in short:
    e={"admin1":nat,"city":city}
    if note: e["note"]=note
    ent[c]=[e]
ent['023']=[{"admin1":"England","city":"Southampton","note":"wide area: Southampton numbers begin 80, 81, 82"},{"admin1":"England","city":"Portsmouth","note":"wide area: Portsmouth numbers begin 92, 93, 94"}]
ent['0191']=[{"admin1":"England","city":"Newcastle upon Tyne","note":"Tyneside (numbers begin 2, 4, 6, 8)"},{"admin1":"England","city":"Sunderland","note":"Sunderland numbers"},{"admin1":"England","city":"Durham","note":"Durham numbers"}]
ent['028']=[{"admin1":"Northern Ireland","note":"all of Northern Ireland, one code; eight-digit local numbers"}]
# 2-letter and bare fallbacks
ent=dict(sorted(ent.items()))
meta={"kind":"area-code","normalize":{"strip":" ()-.","drop_prefix":["+440","+44","0044"],"digits_only":True,"ensure_prefix":"0"},
 "key_pattern":"^0(?:1\\d{2,}|2\\d)",
 "usage":"a UK landline (020 7946 0000, 0161 496 0000, 01202 123456, +44 (0)131 496 0000) or just its area code (020, 0161, 01202)",
 "note":"Geographic numbers start 01 or 02. 02x and 011x/01x1 codes are 2-3 digits after the 0 (020 London, 0121 Birmingham, 0131 Edinburgh, 0141 Glasgow, 0161 Manchester, 029 Cardiff, 028 Northern Ireland); all other 01xxx codes are named after a town and often cover a rural catchment (the city field is the first-named place; the full Ofcom area name is in note). Five-digit sub-codes (013873, 016977, 017683…) are matched before their four-digit parent. A code names the exchange area where the line was set up; businesses keep numbers when they move and the 03 and 07 ranges are not geographic.",
 "miss_note":"03 (UK-wide), 07 (mobile), 08 (freephone, shared cost) and 09 (premium) numbers carry no place; 01481 Guernsey, 01534 Jersey and 01624 Isle of Man are Crown Dependencies, not part of the UK; an unlisted 01xxx code is unused, or a typo",
 "source":["https://en.wikipedia.org/wiki/List_of_dialling_codes_in_the_United_Kingdom (area names as in the Ofcom National Telephone Numbering Plan; nations assigned from each place's Wikipedia article)","https://www.ofcom.org.uk/phones-and-broadband/phone-numbers (Ofcom numbering plan, referenced by that article; the data files themselves were not downloaded)"],
 "fetched":"2026-12-12","license":"Derived from Wikipedia, CC BY-SA 4.0 (Ofcom numbering data)","count":len(ent)}
with open(OUT,'w',encoding='utf-8') as f:
    f.write('{\n "_meta": '+json.dumps(meta,ensure_ascii=False,indent=1).replace('\n','\n ')+',\n "entries": {\n')
    items=list(ent.items())
    for i,(k,v) in enumerate(items):
        f.write('  '+json.dumps(k)+': '+json.dumps(v,ensure_ascii=False)+(',' if i<len(items)-1 else '')+'\n')
    f.write(' }\n}\n')
print(len(ent))
from collections import Counter
print(Counter(v[0]['admin1'] for v in ent.values()))
