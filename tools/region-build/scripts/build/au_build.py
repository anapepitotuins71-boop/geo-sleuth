import re,json,os
OUT='/home/user/orbis-terrae/skills/orbis-terrae/regions/au/'
os.makedirs(OUT+'data',exist_ok=True)
t=open('/tmp/tau.txt').read()
S={'NSW':'New South Wales','ACT':'Australian Capital Territory','VIC':'Victoria','QLD':'Queensland','SA':'South Australia','WA':'Western Australia','TAS':'Tasmania','NT':'Northern Territory'}
# place -> state (only for places not in the zone's default state)
OTH={'Canberra':'ACT','Queanbeyan':'NSW','Yass':'NSW','Albury':'NSW','Corryong':'VIC','Wodonga':'VIC','Mildura':'VIC','Balranald':'NSW','Deniliquin':'NSW','Tweed Heads':'NSW','Broken Hill':'NSW',
 'Cocos/Keeling':'Cocos (Keeling) Islands','Christmas Islands':'Christmas Island','Numurkah':'VIC'}
TAS={'Hobart','Launceston','Devonport','Burnie','Queenstown'}
NT={'Northern Territory','Alice Springs','Darwin'}
def clean(s):
    s=re.sub(r"<ref[^>]*?/>|<ref.*?</ref>|\{\{refn.*?\}\}|\{\{[^{}]*\}\}|<!--.*?-->","",s)
    s=re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]",r"\1",s)
    return re.sub(r"\s+"," ",s.replace('\t',' ')).strip()
ent={}
sect=None
for line in t.split('\n'):
    h=re.match(r"===(Central-East|South-east|North-east|Central and West) region \((0\d)\)===",line)
    if h: sect=h.group(2); continue
    if line.startswith('==Non-geographic'): sect=None
    m=re.match(r"\*\s*(0\d) ?(\d{1,2}) –\s*(.*)",line)
    if sect and m:
        z,d,txt=m.group(1),m.group(2),m.group(3)
        txt=clean(txt)
        txt=re.sub(r"\[inc\. (.*?)\]\.?",r"incl. \1",txt)
        key=z+d
        default={'02':'NSW','03':'VIC','07':'QLD','08':None}[z]
        places=[p.strip() for p in re.split(r",| and ",re.sub(r"\(NSW\)|\(Alice Springs, Darwin\)","",txt)) if p.strip()]
        groups={}
        for p in places:
            p0=re.sub(r"\s*\(.*?\)","",p).strip()
            st=OTH.get(p0)
            if st is None:
                if p0 in TAS: st='TAS'
                elif z=='08':
                    if p0 in ('Adelaide','Riverland','Murraylands','Barossa Valley','Ceduna','South East','Mid North'): st='SA'
                    elif p0 in NT or 'Northern Territory' in txt and p0 in('Northern Territory',): st='NT'
                    else: st='WA'
                else: st=default
            if p0.startswith('Lord Howe'): st='NSW'
            groups.setdefault(st,[]).append(p0)
        if 'Wodonga' in groups.get('VIC',[]): groups['VIC'].remove('Wodonga'); groups['VIC'].insert(0,'Wodonga')
        ent[key]=[]
        for st,pl in groups.items():
            nm=S.get(st,st)
            e={"admin1":nm,"city":pl[0] if pl[0] not in ('Northern Territory','Riverland','South East','Mid North','Lord Howe Island') else (pl[0])}
            e["note"]="zone covers: "+', '.join(pl) if len(pl)>1 else "zone covers: "+pl[0]
            ent[key].append(e)
# the NT 08 29/79/89 rows: city Alice Springs and Darwin
for k in ('0829','0879','0889'):
    ent[k]=[{"admin1":"Northern Territory","city":"Darwin","note":"Northern Territory zone (Darwin and the north)"},{"admin1":"Northern Territory","city":"Alice Springs","note":"Northern Territory zone (Alice Springs and the centre)"}]
# fix: external territories for 0891
ent['0891']=[{"admin1":"Western Australia","city":"Derby","note":"zone covers Derby and the Kimberley"},{"admin1":"Christmas Island","note":"zone also serves Christmas Island"},{"admin1":"Cocos (Keeling) Islands","note":"zone also serves the Cocos (Keeling) Islands"}]
# 2-digit fallbacks
ent['02']=[{"admin1":"New South Wales","note":"02 region: most of NSW and the ACT; fine zone not listed"},{"admin1":"Australian Capital Territory","note":"02 region also covers the ACT"}]
ent['03']=[{"admin1":"Victoria","note":"03 region: Victoria and Tasmania; fine zone not listed"},{"admin1":"Tasmania","note":"03 region also covers Tasmania"}]
ent['07']=[{"admin1":"Queensland","note":"07 region: all of Queensland"}]
ent['08']=[{"admin1":"South Australia","note":"08 region: South Australia, Western Australia, Northern Territory and the Broken Hill area of NSW; fine zone not listed"},{"admin1":"Western Australia","note":"08 region also covers WA"},{"admin1":"Northern Territory","note":"08 region also covers the NT"}]
# Sydney / Melbourne / Brisbane one-digit keys
ent=dict(sorted(ent.items()))
for k,v in list(ent.items()):
    for e in v:
        if e["city"] if "city" in e else False:
            pass
meta={"kind":"area-code","normalize":{"strip":" ()-.","drop_prefix":["+610","+61","0061"],"digits_only":True,"ensure_prefix":"0"},
 "key_pattern":"^0[2378]\\d*",
 "usage":"an Australian landline (02 9xxx xxxx, (03) 9xxx xxxx, +61 7 3xxx xxxx, 08 8xxx xxxx) or its area code with the first digits of the local number (029, 0361, 08 82); the bare area code alone (02, 03, 07, 08) gives the region only",
 "note":"Australia has only four geographic area codes (02 central east, 03 south east, 07 north east, 08 central and west) and they do not follow state borders. The first two digits of the 8-digit local number (or one digit for the capitals: 02 7/8/9 Sydney, 03 7/8/9 Melbourne, 07 2/3 Brisbane) narrow the code to a zone. Twin zones (02 6x and 02 5x, 03 4x and 03 5x, 08 7x and 08 8x) cover the same towns and were added when numbers ran out. The ACMA numbering plan added new zones in 2025, listed here as given by Wikipedia.",
 "miss_note":"04 and 05 are mobile (no place), 13 and 1300/1800 are non-geographic, 0198 data, 014 satellite; a number that starts with the code and has an unlisted second part falls back to the two-digit region, which spans more than one state",
 "source":["https://en.wikipedia.org/wiki/Telephone_numbers_in_Australia (Geographic numbers: Central-East, South-east, North-east, Central and West regions)","https://www.acma.gov.au/telephone-numbering (ACMA numbering plan, referenced by the article)"],
 "fetched":"2026-12-12","license":"Derived from Wikipedia, CC BY-SA 4.0 (ACMA numbering plan)","count":len(ent)}
with open(OUT+'data/area_codes.json','w',encoding='utf-8') as f:
    f.write('{\n "_meta": '+json.dumps(meta,ensure_ascii=False,indent=1).replace('\n','\n ')+',\n "entries": {\n')
    it=list(ent.items())
    for i,(k,v) in enumerate(it):
        f.write('  '+json.dumps(k)+': '+json.dumps(v,ensure_ascii=False)+(',' if i<len(it)-1 else '')+'\n')
    f.write(' }\n}\n')
print(len(ent))
for k in ['0230','0250','0251','0260','0261','0330','0350','0355','0360','0455' ,'0755','0880','0891','0829','0879','027','03','037','07','0585','072','073','0895']:
    print(k,ent.get(k))
