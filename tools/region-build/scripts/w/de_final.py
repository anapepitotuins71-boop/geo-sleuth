import csv,json,re,collections,os,sys
sys.path.insert(0,'/tmp/w')
import de_build as B
from de_spec import SPEC
from de_post import map_comm, land_of, fold
from de_area import M as AREA3, ext as AREAX, data as ONKZ
OUT='/home/user/orbis-terrae/skills/orbis-terrae/regions/de'
os.makedirs(OUT+'/data',exist_ok=True)
V=json.load(open('de_verify.json'))
OSM={}
for k,v in V.items():
    land,kind,base=k.split('|')
    if v['osm_name']: OSM[(land,kind,base)]=v['osm_name']
OSM.update(B.MANUAL)
OSM[('Niedersachsen','LK','Nienburg (Weser)')]='Landkreis Nienburg (Weser)'
OSMNAME_ALIAS={'Landkreis Nienburg (Weser)':['Landkreis Nienburg/Weser']}
B.OSM.clear(); B.OSM.update(OSM)
def osmn(land,kind,base):
    if kind=='STATE': return None
    return OSM[(land,kind,base)]
def ent(land,kind,base,note=None):
    e={"admin1":land}
    if kind!='STATE': e["admin2"]=osmn(land,kind,base)
    if note: e["note"]=note
    return e
FETCHED="2026-12-12"
# ---------------- plates
rows=list(csv.DictReader(open('dl/de_kfz.csv',encoding='utf-8')))
out,unr=B.plate_rows(); out.pop('_notes',None)
assert not unr,unr
entries={}
for code,ents in out.items():
    entries[code]=[dict(e) for e in ents]
for code,e_list in entries.items():
    for e in e_list: e.pop('note',None)
# notes
tok_rows={x['Unterscheidungszeichen'].upper():x for x in rows}
for code,e_list in entries.items():
    x=tok_rows[code]; fn=x['Fußnoten']
    if len(e_list)>1:
        if fn in('1','2') or code in('H','MZ','DA','OF','OL','SR','TR','N','L'):
            for e in e_list: e['note']='city and district share the code' if code not in('N',) else 'city plus a neighbouring district'
        elif fn.startswith('3') or fn.startswith('4'):
            for e in e_list: e['note']='reactivated/shared code, issued in several districts'
        elif code=='HB':
            for e in e_list: e['note']='both cities of the Land Bremen use HB'
        elif code in('CO','NEC'):
            for e in e_list: e['note']='joint registration office (Zweckverband) for Stadt and Landkreis Coburg'
for code,txt in {
 'BÜS':'Büsingen am Hochrhein, a German exclave inside Switzerland, belongs to Landkreis Konstanz',
 'HST':'Hansestadt Stralsund is not kreisfrei any more; code now registered by Landkreis Vorpommern-Rügen',
 'HGW':'Hansestadt Greifswald, a city inside Landkreis Vorpommern-Greifswald',
 'HWI':'Hansestadt Wismar, a city inside Landkreis Nordwestmecklenburg',
 'NB':'Neubrandenburg, a city inside Landkreis Mecklenburgische Seenplatte (registered there)',
 'HU':'Hanau (Sonderstatusstadt) lies inside Main-Kinzig-Kreis',
 'IGB':'St. Ingbert lies inside Saarpfalz-Kreis',
 'VK':'Völklingen lies inside Regionalverband Saarbrücken',
 'EA':'Eisenach, merged into Wartburgkreis in 2021',
 'H':'Region Hannover includes the city of Hannover',
 'AC':'Aachen, now part of Städteregion Aachen',
 'OVP':'Landkreis Vorpommern-Greifswald without the city of Greifswald (HGW)',
 'UER':'Landkreis Vorpommern-Greifswald without the city of Greifswald (HGW)',
}.items():
    if code in entries and len(entries[code])>=1: entries[code][0]['note']=(entries[code][0].get('note','')+'; ' if entries[code][0].get('note') else '')+txt
# VIB: Wikipedia list names Mühldorf too
entries['VIB'].append({"admin1":"Bayern","admin2":osmn('Bayern','LK','Mühldorf am Inn'),"note":"named in Wikipedia's list of codes, not in the KBA-derived CSV","unverified":True})
# phased-out codes
aus=list(csv.DictReader(open('gh/kfz-kennzeichen/src/de/kennzeichen.auslaufend.csv',encoding='utf-8')))
AUSMAP={'Märkischer Kreis':('Nordrhein-Westfalen','LK'),'Gießen und Lahn-Dill-Kreis':None,'Westerwald':('Rheinland-Pfalz','LK','Westerwaldkreis'),'Stadt Mönchengladbach':('Nordrhein-Westfalen','ST','Mönchengladbach'),'Passau und Deggendorf':('Bayern','LK','Passau')}
lk_idx=collections.defaultdict(list)
for land,(lk,st) in SPEC.items():
    for b in lk: lk_idx[b].append(land)
added_aus=0
for r in aus:
    code=r['Unterscheidungszeichen'].upper()
    if code in entries or code=='L': continue
    t=r['Abwicklung'].replace('Zulassungsbehörde des Kreises ','').strip()
    if t=='Westerwald': land,kind,base='Rheinland-Pfalz','LK','Westerwaldkreis'
    elif t=='Stadt Mönchengladbach': land,kind,base='Nordrhein-Westfalen','ST','Mönchengladbach'
    elif t=='Passau und Deggendorf': land,kind,base='Bayern','LK','Passau'
    else:
        base=t
        if base not in lk_idx: print('AUS unmapped',code,t); continue
        land,kind=lk_idx[base][0],'LK'
    was=r['BisherigerVerwaltungsbezirkOderKreis'].strip() or 'a former registration office'
    entries[code]=[ent(land,kind,base,f"old code, no longer issued (phasing out, still on older cars); former district/office: {was}")]
    added_aus+=1
print('aus added',added_aus)
# manual: HÜN, etc included by loop; Check VOF text
plates_meta={
 "kind":"plate",
 "normalize":{"strip":"·.,","upper":True},
  "usage":"the district letters of a German plate with their separator (M-AB 1234, B XY 123, HH AB 123E) or just the letters (M, HH, ÜB); without a space or hyphen after the letters the cut is ambiguous",
 "note":"The 1–3 letters before the first space or hyphen are the Unterscheidungszeichen of the registering district (Zulassungsbehörde), not where the photo was taken. German plates carry it. Since the 2012 'Kennzeichenliberalisierung' (full effect 2013+) old codes have been reintroduced, so one district can have several codes and one code can be valid in several districts (those keys list every place). Cities and districts of the same name often share one code (footnote 1/2 in the KBA list). Codes of abolished districts that are no longer issued but still sit on older cars are marked 'old code'. The Stempelplakette (state coat of arms plus the name of the registering authority) between the letters and the digits names the Land and district more exactly.",
 "miss_note":"not a district code: a hyphen/space is missing after the letters, or a special plate: Y Bundeswehr, X NATO, 0 or a diplomatic number (e.g. 0-123-4, BN/B with 0), BD/BP/BG/BW/THW federal, BWL/BYL/HEL/LSA/LSN/MVL/NL/NRW/RPL/SAL/SH/THL Land governments and parliaments, personalised plates still use their district code",
 "source":["https://github.com/openpotato/kfz-kennzeichen (src/de/kennzeichen.csv, kennzeichen.fussnoten.csv, kennzeichen.auslaufend.csv; derived from the Kraftfahrt-Bundesamt list and Fahrzeug-Zulassungsverordnung Anlage 2; last commit 2026-12-11)",
          "https://www.kba.de/DE/Service/Kennzeichen/kennzeichen_node.html (KBA, source of the CSV, not re-read)",
          "https://github.com/MarkTiedemann/unterscheidungszeichen (Wikipedia 'Liste der Kfz-Kennzeichen in Deutschland' as JSON, 2023, used only to cross-check; one extra district for VIB marked unverified)",
          "https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Germany (format, reintroduced codes)"],
 "fetched":FETCHED,
 "license":"ODbL 1.0 (openpotato/kfz-kennzeichen, data derived from KBA/FZV Anlage 2); cross-check against Wikipedia, CC BY-SA 4.0",
}
ent_sorted=dict(sorted(entries.items()))
import re as _re
codes=sorted(ent_sorted,key=lambda c:(-len(c),c))
plates_meta['key_pattern']='^(?:'+'|'.join(_re.escape(c) for c in codes)+')(?=[ -]|$)'
plates_meta['count']=len(ent_sorted)
json.dump({"_meta":plates_meta,"entries":ent_sorted},open(OUT+'/data/plates.json','w'),ensure_ascii=False,indent=1)
print('plates',len(ent_sorted))
# ---------------- area codes
ae={}
def add_area(num,lst,notes=None):
    key='0'+str(num)
    es=[]
    for land,kind,base in lst:
        n=None
        if kind=='ST' and any(base==b for b in SPEC[land][0]): n='the numbering area is the city and part of the surrounding district'
        es.append(ent(land,kind,base,n))
    ae[key]=es
for n,l in AREA3.items(): add_area(n,l)
for n,l in AREAX.items():
    if n==34782: continue
    add_area(n,l)
area_meta={
 "kind":"area-code",
 "normalize":{"drop_prefix":["+49","0049"],"digits_only":True,"ensure_prefix":"0"},
 "key_pattern":"^0[2-9]\\d*",
 "usage":"a German landline with area code (030 1234567, 089/123456, +49 211 1234, (0201) 12345) or the code alone; only the 89 area codes of two or three digits plus 113 longer codes named after a district town are in the table",
 "note":"Ortsnetzkennzahlen (ONKz) are 2–5 digits after the trunk 0 and prefix-free, so the longest match is the exact code. The table holds the 4 two-digit codes (030 Berlin, 040 Hamburg, 069 Frankfurt, 089 München), all 85 three-digit codes, and 4–5-digit codes whose network name equals a district name or kreisfreie city (113 entries). The other ~5000 four- and five-digit codes are not mapped to districts because a network often spans several Kreise. The network of a city also reaches into neighbouring places; the code shows where the number was allocated, and numbers can be ported or be VoIP.",
 "miss_note":"a miss means a 4/5-digit code not in this table (try the ONKz list at the Bundesnetzagentur or `gazetteer.py` for the town name), or a non-geographic number: 015x/016x/017x mobile, 0800 free, 0900 premium, 032 national, 018x shared-cost, 0700 personal",
 "source":["https://github.com/pigulla/ortsnetzkennzahlen (data.json, the Bundesnetzagentur list, snapshot 2017, 5200 active codes)",
           "https://en.wikipedia.org/wiki/Telephone_numbers_in_Germany (structure, 2–5 digits, non-geographic ranges)"],
 "fetched":FETCHED,
 "license":"ISC (pigulla/ortsnetzkennzahlen, list of Bundesnetzagentur data); district assignment hand-made",
}
area_meta['count']=len(ae)
json.dump({"_meta":area_meta,"entries":dict(sorted(ae.items()))},open(OUT+'/data/area_codes.json','w'),ensure_ascii=False,indent=1)
print('area',len(ae))
# ---------------- postal
z=list(csv.DictReader(open('x/de/zipcodes.de.csv',encoding='utf-8')))
by2=collections.defaultdict(lambda: collections.defaultdict(set))
by3=collections.defaultdict(lambda: collections.defaultdict(set))
code_of=collections.defaultdict(collections.Counter)
for x in z:
    if not x['zipcode'] or not x['state']: continue
    land=land_of(x['state'])
    m=map_comm(land,x['community'],x['community_code'])
    if not m: continue
    key=m[0]
    zc=x['zipcode']
    by2[zc[:2]][land].add(zc)
    by3[zc[:3]][key].add(zc)
    code_of[key][x['community_code']]+=1
pe={}
for p2,d in sorted(by2.items()):
    lands=[l for l,s in sorted(d.items(),key=lambda t:-len(t[1])) if len(s)>=4 or len(d)==1]
    pe[p2]=[{"admin1":l,**({"note":f"{len(d[l])} postcodes in this region"} if len(lands)>1 else {})} for l in lands]
for p3,d in sorted(by3.items()):
    items=sorted(d.items(),key=lambda t:-len(t[1]))
    top=len(items[0][1])
    keep=[k for k,s in items if len(s)>=max(2,0.15*top) or len(items)==1]
    if len(keep)==0: keep=[items[0][0]]
    if len(keep)>6:
        lands=[]
        for k in keep:
            if k[0] not in lands: lands.append(k[0])
        pe[p3]=[{"admin1":l} for l in lands]
    else:
        pe[p3]=[ent(l,k,b) for l,k,b in keep]
post_meta={
 "kind":"postal-code",
 "normalize":{"strip":" -","drop_prefix":["D","DE"],"digits_only":True},
 "key_pattern":"^(?:\\d{5}|\\d{2,3})$",
 "usage":"a 5-digit Postleitzahl (80331, D-80331, DE 80331) or its first 2–3 digits",
 "note":"Two digits give the Leitregion and name one or more Länder (a Leitregion often crosses a Land border, then all Länder with at least two postcodes are listed); three digits also name the districts (Kreise) where several postcodes fall, up to six districts. Derived from GeoNames postcode places (place → district); Berlin and Hamburg are city-states without a second level. Big customers (mail-order firms, ministries) hold their own codes that name the firm's address.",
 "miss_note":"not 5 digits: a foreign postal code (Austria 4 digits, Switzerland 4, Poland 2+3 with a dash), a phone number, or a house number",
 "source":["https://github.com/zauberware/postal-codes-json-xml-csv (data/DE.zip, GeoNames postal codes, last update 2026-11-10)","https://download.geonames.org/export/zip/ (original GeoNames data)","https://en.wikipedia.org/wiki/Postal_codes_in_Germany (structure: zones and Leitregionen)"],
 "fetched":FETCHED,
 "license":"CC BY 4.0 (GeoNames postal codes via zauberware/postal-codes-json-xml-csv); district names mapped by hand",
}
post_meta['count']=len(pe)
json.dump({"_meta":post_meta,"entries":pe},open(OUT+'/data/postal_codes.json','w'),ensure_ascii=False,indent=1)
print('postal',len(pe))
# ---------------- admin
LAENDER=[("Baden-Württemberg","08",["Baden-Wurttemberg"]),("Bayern","09",["Bavaria"]),("Berlin","11",[]),("Brandenburg","12",[]),("Bremen","04",["Free Hanseatic City of Bremen"]),("Hamburg","02",["Hamburg"]),("Hessen","06",["Hesse"]),("Mecklenburg-Vorpommern","13",["Mecklenburg-Western Pomerania"]),("Niedersachsen","03",["Lower Saxony"]),("Nordrhein-Westfalen","05",["North Rhine-Westphalia","NRW"]),("Rheinland-Pfalz","07",["Rhineland-Palatinate"]),("Saarland","10",[]),("Sachsen","14",["Saxony"]),("Sachsen-Anhalt","15",["Saxony-Anhalt"]),("Schleswig-Holstein","01",[]),("Thüringen","16",["Thuringia","Thueringen"])]
ENG={"Köln":["Cologne"],"München":["Munich"],"Nürnberg":["Nuremberg"],"Frankfurt am Main":["Frankfurt","Frankfurt/Main","Frankfurt a. M."],"Halle (Saale)":["Halle"],"Kempten (Allgäu)":["Kempten"],"Freiburg im Breisgau":["Freiburg"],"Brandenburg an der Havel":["Brandenburg"],"Frankfurt (Oder)":["Frankfurt/Oder"],"Weiden in der Oberpfalz":["Weiden"],"Region Hannover":["Hannover","Hanover"],"Oldenburg (Oldenburg)":[],"Mülheim an der Ruhr":["Mülheim"],"Ludwigshafen am Rhein":["Ludwigshafen"],"Landau in der Pfalz":["Landau"],"Neustadt an der Weinstraße":["Neustadt"],"Offenbach am Main":["Offenbach"],"Frankenthal (Pfalz)":["Frankenthal"],"Düsseldorf":["Duesseldorf"]}
items=[]
for l,c,al in LAENDER:
    it={"name":l,"code":c,"level":4,"parent":""}
    if al: it["aliases"]=al
    items.append(it)
# district codes from GeoNames
def best_code(key):
    c=code_of.get(key)
    if not c: return ""
    return c.most_common(1)[0][0]
cities={}
for land,(lk,st) in SPEC.items():
    for kind,names in (('ST',st),('LK',lk)):
        for b in names:
            name=OSM[(land,kind,b)]
            al=[]
            if kind=='LK':
                if b!=name and not any(b==s for s in SPEC[land][1]): al.append(b)
                if name.startswith(('Landkreis ','Kreis ')) and not any(b==s for s in SPEC[land][1]):
                    al.append(b)
                al.append(b+' (Landkreis)') if False else None
            else:
                al+=ENG.get(b,[])
                al.append('Stadt '+b)
            if kind=='LK' and b in ENG: al+=ENG[b]
            al+=OSMNAME_ALIAS.get(name,[])
            al=[a for a in dict.fromkeys(al) if a and a!=name]
            it={"name":name,"code":best_code((land,kind,b)),"level":6,"parent":land}
            if al: it["aliases"]=al
            items.append(it)
admin_meta={"source":["Hand-compiled list of the 400 Kreise and kreisfreie Städte (state 2026; Eisenach merged into Wartburgkreis in 2021) with the 16 Länder, each name then checked against OpenStreetMap through https://nominatim.openstreetmap.org (boundary=administrative, place_rank 12, `name` tag spelling, 2026-12-12)","https://github.com/zauberware/postal-codes-json-xml-csv (GeoNames Kreisschlüssel used as `code`; empty where no unique match)"],"fetched":FETCHED,"license":"ODbL (OpenStreetMap names) / CC BY 4.0 (GeoNames codes)","count":len(items)}
json.dump({"_meta":admin_meta,"items":items},open(OUT+'/data/admin.json','w'),ensure_ascii=False,indent=1)
print('admin',len(items))
