import json,re,sys
sys.path.insert(0,'/tmp/build')
from gb_pc import PC
OUT='/home/user/orbis-terrae/skills/orbis-terrae/regions/gb/'
import os; os.makedirs(OUT+'data',exist_ok=True)
FETCHED='2026-12-12'
def dump(p,o,compact_entries=False):
    with open(OUT+p,'w',encoding='utf-8') as f:
        if compact_entries:
            f.write('{\n "_meta": '+json.dumps(o['_meta'],ensure_ascii=False,indent=1).replace('\n','\n ')+',\n "entries": {\n')
            items=list(o['entries'].items())
            for i,(k,v) in enumerate(items):
                f.write('  '+json.dumps(k)+': '+json.dumps(v,ensure_ascii=False)+(',' if i<len(items)-1 else '')+'\n')
            f.write(' }\n}\n')
        else:
            json.dump(o,f,ensure_ascii=False,indent=1); f.write('\n')
# ---------- admin
adm=[
 {"name":"England","code":"ENG","level":4,"parent":"","aliases":["Lloegr"]},
 {"name":"Scotland","code":"SCT","level":4,"parent":"","aliases":["Alba","Alba / Scotland"]},
 {"name":"Wales","code":"WLS","level":4,"parent":"","aliases":["Cymru","Cymru / Wales"]},
 {"name":"Northern Ireland","code":"NIR","level":4,"parent":"","aliases":["Tuaisceart Éireann","Northern Ireland / Tuaisceart Éireann","Norlin Airlann"]},
]
dump('data/admin.json',{"_meta":{"source":["https://en.wikipedia.org/wiki/Countries_of_the_United_Kingdom","https://en.wikipedia.org/wiki/ISO_3166-2:GB (ENG, SCT, WLS, NIR)","OpenStreetMap boundary=administrative admin_level=4 (constituent countries; OSM may spell Wales and Northern Ireland bilingually, kept as aliases; not re-checked online)"],"fetched":FETCHED,"license":"CC BY-SA 4.0 (Wikipedia) / ODbL (OpenStreetMap names)","count":len(adm)},"items":adm})
# ---------- postal-code
ent={}
for a,(town,rows) in PC.items():
    ent[a]=[{"admin1":n,"city":town if i==0 else None,"note":note} for i,(n,note) in enumerate(rows)]
    for r in ent[a]:
        if r["city"] is None: del r["city"]
    if len(rows)>1:
        ent[a][0]["note"]=ent[a][0]["note"]
for a,v in ent.items():
    if len(v)>1:
        for r in v[1:]: r["note"]="partly: "+r["note"]
    v[0]["note"]=("post town "+PC[a][0]+"; "+v[0]["note"]) if a not in ("E","EC","N","NW","SE","SW","W","WC") else v[0]["note"]
    v[0].pop("city",None)
    v[0]["city"]=PC[a][0]
# order keys: city first
ent={k:[{kk:r[kk] for kk in ("admin1","city","note") if kk in r} for r in v] for k,v in ent.items()}
pcmeta={"kind":"postal-code","normalize":{"strip":" -","upper":True},
 "key_pattern":"^[A-Z]{1,2}(?=\\d|$)",
 "usage":"a UK postcode (SW1A 1AA, M1 1AE, BT1 5GS) or just its leading letters, the postcode area (SW, M, BT)",
 "note":"The letters before the first digit are the postcode area (121 areas), a mnemonic for a post town (AB Aberdeen, CF Cardiff, EH Edinburgh), not a county or a nation boundary. Areas that straddle a border list every nation they touch (CH, DG, GL, HR, LD, LL, NP, SY, TD). The Crown Dependencies GY (Guernsey), JE (Jersey) and IM (Isle of Man) use the same format but are not part of the UK. The digits and the inward code (e.g. 1AA) are ignored here.",
 "miss_note":"letters not among the 121 UK postcode areas: GY, JE and IM are Crown Dependencies (not UK); BFPO is the forces mail; a foreign postcode (Irish Eircode like D02 X285 has the form letter+2 digits), or a misread letter",
 "source":["https://en.wikipedia.org/wiki/List_of_postcode_areas_in_the_United_Kingdom","https://en.wikipedia.org/wiki/<AREA>_postcode_area (one page per area, e.g. https://en.wikipedia.org/wiki/CH_postcode_area, for the cross-border notes; coverage text hand-condensed)"],
 "fetched":FETCHED,"license":"Derived from Wikipedia, CC BY-SA 4.0","count":len(ent)}
dump('data/postal_codes.json',{"_meta":pcmeta,"entries":ent},True)

# ---------- plate (current GB memory tags + Northern Ireland county codes)
OFFICES={ # first letter -> (mnemonic, nation, [(office, letters, note)])
'A':('Anglia',[('Peterborough','ABCDEFGJKMN'),('Norwich','OPRSTU'),('Ipswich','VWXY')]),
'B':('Birmingham',[('Birmingham','ABCDEFGHJKLMNOPRSTUVWX')]),
'C':('Cymru (Wales)',[('Cardiff','ABCDEFGHJKLMNO'),('Swansea','PRSTUV'),('Bangor','WXY')]),
'D':('Deeside to Shrewsbury',[('Chester','ABCDEFGHJK'),('Shrewsbury','LMNOPSTUVWXY')]),
'E':('Essex',[('Chelmsford','ABCEFGJKLMNOPRSTUVWXY')]),
'F':('Forest and Fens',[('Nottingham','ABCDEFGHJKLMNP'),('Lincoln','RSTVWXY')]),
'G':('Garden of England (Kent and Sussex)',[('Maidstone','ABCDEFGHJKLMN'),('Brighton','PRSTUVWXY')]),
'H':('Hampshire and Dorset',[('Bournemouth','ABCDEFGHJ'),('Portsmouth','KLMNPRSTUVXY')]),
'K':('no official name (Northamptonshire, Bedfordshire, Hertfordshire)',[('Borehamwood (formerly Luton)','ABCDEFGHJKL'),('Northampton','MNOPRSTUVWXY')]),
'L':('London',[('Wimbledon','ABCDEFGHJ'),('Borehamwood (formerly Stanmore)','KLMNOPRST'),('Sidcup','UVWXY')]),
'M':('Manchester and Merseyside',[('Manchester','ABCDEFGHJKLMPTUVWX')]),
'N':('North',[('Newcastle','ABCDEGHJKLMNO'),('Stockton','PRSTUVWXY')]),
'O':('Oxford',[('Oxford','ABCDEFGHJLMOPTUVWXY')]),
'P':('Preston',[('Preston','ABCDEFGHJKLMNOPRST'),('Carlisle','UVWXY')]),
'R':('Reading',[('Reading','ABCDEFGHJKLMNOPRSTVWXY')]),
'S':('Scotland',[('Glasgow','ABCDEFGHJ'),('Edinburgh','KLMNO'),('Dundee','PRST'),('Aberdeen','VW'),('Inverness','XY')]),
'V':('Severn Valley',[('Worcester','ABCEFGHJKLMNOPRSTUVXY')]),
'W':('West of England',[('Exeter','ABDEFGHJ'),('Truro','KL'),('Bristol','MNOPRSTUVWXY')]),
'Y':('Yorkshire',[('Leeds','ABCDEFGHJKL'),('Sheffield','MNOPRSTUV'),('Beverley','WXY')]),
}
REGION_NOTE={'A':'East Anglia and Peterborough','B':'Birmingham and the West Midlands','D':'Deeside (Chester) and Shrewsbury','E':'Essex','F':'Nottinghamshire and Lincolnshire','G':'Kent and Sussex','H':'Hampshire and Dorset','K':'Northamptonshire, Bedfordshire, Hertfordshire','L':'London','M':'Manchester and Merseyside','N':'North East England','O':'Oxfordshire and the Thames Valley','P':'Lancashire and Cumbria','R':'Reading and Berkshire','V':'Worcestershire, Severn Valley','W':'South West England','Y':'Yorkshire'}
pl={}
for L,(mn,offs) in OFFICES.items():
    nation='Scotland' if L=='S' else 'Wales' if L=='C' else 'England'
    if L=='C': note='Wales'
    elif L=='S': note='Scotland'
    else: note=f"{mn} region ({REGION_NOTE[L]})"
    pl[L]=[{"admin1":nation,"note":note+": the letter alone, the second letter was not matched (select-issue or unassigned pair)"}]
    for off,letters in offs:
        for l2 in letters:
            e={"admin1":nation,"city":re.sub(r" \(.*\)","",off),"note":f"memory tag {L}{l2}: DVLA {off} office, {mn}; the office has since closed (all local offices closed by Dec 2013)"}
            pl[L+l2]=[e]
pl['HW']=[{"admin1":"England","city":"Isle of Wight","note":"memory tag HW reserved for the Isle of Wight, issued at Portsmouth"}]
for k in ('TF','TJ','TK','TN'):
    pl[k]=[{"admin1":"Scotland","note":f"memory tag {k}: used only for Scottish registrations in the 07 period (March to August 2007), alongside the S tags (TN07 replaced SN07)"}]
# Northern Ireland
NI=[('AZ',None,'Belfast'),('BZ','Down',None),('CZ',None,'Belfast'),('DZ','Antrim',None),('EZ',None,'Belfast'),('FZ',None,'Belfast'),('GZ',None,'Belfast'),('HZ','Tyrone',None),('IA','Antrim',None),('IB','Armagh',None),('IG','Fermanagh',None),('IJ','Down',None),('IL','Fermanagh',None),('IW','Londonderry',None),('JI','Tyrone',None),('JZ','Down',None),('KZ','Antrim',None),('LZ','Armagh',None),('MZ',None,'Belfast'),('NZ','Londonderry',None),('OI',None,'Belfast'),('OZ',None,'Belfast'),('PZ',None,'Belfast'),('RZ','Antrim',None),('SZ','Down',None),('UI',None,'Derry'),('VI',None,'Derry'),('VZ','Tyrone',None),('XI',None,'Belfast'),('XZ','Armagh',None),('YZ','Londonderry',None)]
for code,county,city in NI:
    e={"admin1":"Northern Ireland"}
    if city: e["city"]=city
    e["note"]=(f"county code {code}: County {county}" if county else f"county code {code}: {city} ({'City of Derry' if city=='Derry' else 'Belfast'})")+" (NI plates: the code is the last two letters of the three-letter group, e.g. DVZ 1234 is VZ)"
    pl[code]=[e]
pl['TZ']=[{"admin1":"Northern Ireland","city":"Downpatrick","note":"county code TZ: Downpatrick since 2025, before that Belfast (NI plates: last two letters of the three-letter group)"},{"admin1":"Northern Ireland","city":"Belfast","note":"county code TZ: Belfast until 2025"}]
pl['UZ']=[{"admin1":"Northern Ireland","city":"Ballymena","note":"county code UZ: Ballymena (County Antrim) since 2025, before that Belfast (NI plates: last two letters of the three-letter group)"},{"admin1":"Northern Ireland","city":"Belfast","note":"county code UZ: Belfast until 2025"}]
pl['WZ']=[{"admin1":"Northern Ireland","city":"Armagh","note":"county code WZ: Armagh since 2025, before that Belfast (NI plates: last two letters of the three-letter group)"},{"admin1":"Northern Ireland","city":"Belfast","note":"county code WZ: Belfast until 2025"}]
plmeta={"kind":"plate","normalize":{"strip":" -·.","upper":True},
 "key_pattern":"^(?:[A-Z]{1,2}(?=\\d{2}[A-Z]{3}$|\\d{2}$|$)|(?:[A-Z][IZ]|I[A-Z])(?=\\d{1,4}$))",
 "usage":"Great Britain 2001-format plate (AB12 CDE) or just its memory tag, the first two letters (LA, SK, YO) or the first letter (L, S, Y); Northern Ireland: the two-letter county code that is the last two letters of the three-letter group (DVZ 1234 → VZ), or an old AZ 1234 plate",
 "note":"Where the car was first registered, not where the photo was taken. GB plates since 1 September 2001: first letter = region, first two letters = DVLA local office (Peterborough, Norwich, Ipswich, Birmingham, Cardiff, Swansea, Bangor, Chester, Shrewsbury…); a pair not listed falls back to the region letter. All DVLA local offices closed by December 2013 and memory tags are allocated to dealers in batches, so tags since then track place poorly; personalised plates carry any tag. The two digits are the age identifier (date, not place): March–August = the year (18 = 2018), September–February = year + 50 (68 = Sep 2018–Feb 2019). Northern Ireland plates (AXX 1234) have their own system: two letters from I or Z make the county code. Plates before 2001 (A123 BCD, ABC 123D) are not covered.",
 "miss_note":"a tag whose letters are not allocated (X is personal export and says nothing about place; I, Q and Z are never office letters), a pre-2001 plate (suffix/prefix style), a Northern Ireland plate typed with three letters, or a foreign plate; trade plates, diplomatic (101 D 234) and military plates carry no tag",
 "source":["https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_the_United_Kingdom (Local memory tags table; DVLA INF104)","https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Northern_Ireland (county codes, reassignments from 2025)"],
 "fetched":FETCHED,"license":"Derived from Wikipedia, CC BY-SA 4.0 (facts from DVLA INF104)","count":len(pl)}
dump('data/plates.json',{"_meta":plmeta,"entries":pl},True)
print(len(ent),len(pl))
