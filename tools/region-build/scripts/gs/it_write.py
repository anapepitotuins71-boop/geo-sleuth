import json,re,collections,os
exec(open('it_tables.py').read().split("# ----- area-code entries")[0])
area=json.load(open('it_area_entries.json'))
OUT="/home/user/orbis-terrae/skills/orbis-terrae/regions/it"
os.makedirs(OUT+"/data",exist_ok=True)
def dump(p,o): open(p,"w",encoding="utf-8").write(json.dumps(o,ensure_ascii=False,indent=1)+"\n")
# ---- admin
adm=json.load(open('it_admin_items.json'))['items']
dump(OUT+"/data/admin.json",{"_meta":{"source":["https://github.com/matteocontrini/comuni-json (ISTAT-based list of comuni, provinces and regions as of 2020)","https://nominatim.openstreetmap.org (OpenStreetMap relations: names as the `name` tag spells them, admin_level 4 regions and 6 provinces; Sardinia follows OSM's 2025 province set)"],"fetched":"2026-12-12","license":"ISTAT data (CC BY 3.0 IT) via comuni-json / ODbL (OpenStreetMap names)","count":len(adm)},"items":adm})
# ---- plates
P={}
sig=sorted(prov)
def plate_rows(s):
    if s in("OT","OG","VS","CI"):
        return rows(s)
    return rows(s)
for s in sig:
    if s=="SU":
        P["SU"]=[dict(r,note="Sud Sardegna plates (2016–2025 province, abolished): the comuni now belong to the provinces listed") for r in rows("SU")]
    elif s=="AO": P["AO"]=rows("AO")
    elif s in("SS","NU","OR","CA"):
        P[s]=rows(s)
    elif prov[s]['region']==SARD_REG: pass
    else: P[s]=rows(s)
P["SS"]=[dict(r,note="plate SS was also issued to Olbia-Tempio (Gallura) comuni until 2005") for r in rows("SS")]
for s,note in [("OT","Olbia-Tempio province (2005–2016): Gallura"),("OG","Ogliastra province, plates 2005–2016"),("VS","Medio Campidano province, plates 2005–2016"),("CI","Carbonia-Iglesias province, plates 2005–2016")]:
    P[s]=[dict(r,note=note) for r in rows(s)]
# sanity: all names exist
names={i['name'] for i in adm}
for k,v in P.items():
    for r in v:
        for lv in("admin1","admin2"):
            if lv in r and r[lv] not in names: print("MISSING",k,r)
sigre="|".join(sorted(P,key=lambda x:(-len(x),x)))
dump(OUT+"/data/plates.json",{"_meta":{"kind":"plate","normalize":{"strip":" -·.","upper":True},
 "key_pattern":"^(?![A-Z]{2}\\d{3}[A-Z]{2}$)(?:"+sigre+")(?=[A-Z0-9]{0,6}$)",
 "usage":"an old provincial plate (MI 123456, TO A12345) or just its two-letter sigla (MI, TO)",
 "note":"Province where the car was registered, not where the photo was taken. Only the provincial system 1927 to 28 Feb 1994 (two letters + up to six characters) carries a province in the registration. Since 1994 the national serial AA 000 AA carries none; since 7 Feb 1999 an optional province code and registration year can sit in the right-hand band, and in most cases it is empty. Provinces created after 1927 (for example PN, LC, LO, RN, BI, PO, VB, KR, VV) only have their own sigla from their creation, so older cars from those areas carry the parent province. OT, OG, VS, CI were the Sardinian sigle of 2005-2016, SU of 2016-2025. AO is the Aosta Valley.",
 "miss_note":"a national plate (AB 123 CD) carries no province; EE (export), CD and CC (diplomatic and consular), EI/AM/MM (army, air force, navy, red letters) and other special series are not provincial",
 "source":["https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Italy (system dates 1927, 1994, 1999; right band optional)","https://github.com/matteocontrini/comuni-json (sigla automobilistica of every province, ISTAT-based list)"],
 "fetched":"2026-12-12","license":"Derived from Wikipedia (CC BY-SA 4.0) and ISTAT data (CC BY 3.0 IT)","count":len(P)},"entries":P})
# ---- area codes
E=area['entries']
dump(OUT+"/data/area_codes.json",{"_meta":{"kind":"area-code","normalize":{"drop_prefix":["+39","0039"],"digits_only":True},
 "key_pattern":"^(?:"+"|".join(sorted(E,key=lambda k:(-len(k),k)))+"|0\\d{1,3})",
 "usage":"an Italian landline written with its leading 0 (06 6988 1234, +39 02 1234 5678, 0471 123456) or just the prefix (06, 011, 0471)",
 "note":"Italian prefixes are 2 to 4 digits and the 0 is part of the number, also from abroad. There are 232 numbering districts (distretti) built around a seat; a district follows the old telephone exchanges, not the province boundary, so about a sixth of the prefixes cover comuni of two or more provinces (02 reaches Varese, Lodi, Pavia, Bergamo, Como and Monza). Every province listed for a prefix is a candidate; the board keeps them all. Prefixes of provinces whose per-comune list was not read (see source) only show the district seat and may reach into a neighbouring province. Numbers keep working after a move, so a faded sign can carry an old prefix. 0549 is San Marino (its own +378 country), 06 698 is Vatican City, Campione d'Italia uses Swiss +41 91.",
 "miss_note":"3xx mobile numbers, 80x free and shared-cost numbers, 89x premium numbers and 5x VoIP/IP numbers are not geographic; an 0xx prefix that misses is usually a misread digit or a prefix pasted together with the first digits of the subscriber number",
 "source":["https://github.com/google/libphonenumber/blob/master/resources/geocoding/it/39.txt (232 districts, seat per prefix; derived from it.wikipedia 'Elenco degli indicativi geografici in Italia')","https://www.tuttitalia.it/lombardia/provincia-di-varese/59-prefisso/ (per-province prefix pages: comuni of a province by prefix; 41 provinces read, see note)","https://en.wikipedia.org/wiki/List_of_dialling_codes_in_Italy (multi-province districts: 0363, 0375, 0431, 0439, 0571, 0572, 0578, 0934)","https://en.wikipedia.org/wiki/Telephone_numbers_in_Italy (structure, San Marino, Vatican, Campione)"],
 "fetched":"2026-12-12","license":"Apache 2.0 (libphonenumber geocoding data); facts from tuttitalia.it and Wikipedia (CC BY-SA 4.0), hand-compiled","count":len(E)},"entries":E})
json.dump(sorted(E),open('it_area_keys.json','w'))
# ---- postal codes
caps3=collections.defaultdict(set); caps2=collections.defaultdict(set)
for c in com:
    for cap in c['cap']:
        if len(cap)==5 and cap.isdigit():
            caps3[cap[:3]].add(c['sigla']); caps2[cap[:2]].add(c['sigla'])
def cap_rows(key,sigs):
    out=[];seen=set()
    def a(r):
        t=(r['admin1'],r.get('admin2'))
        if t not in seen: seen.add(t); out.append(r)
    for s in sorted(sigs, key=lambda x: (regions[prov[x]['region']][0], prov[x]['istat'])):
        if prov[s]['region']==SARD_REG or s=="SU":
            if s=="SU":
                for r in rows("SU"): a(r)
            else:
                for r in rows(s): a(r)
                if s=="SS" and key[:3]=="070" or (s=="SS" and len(key)==2 and key=="07"): a({"admin1":SARD_REG,"admin2":"Gallura Nord-Est Sardegna","unverified":True,"note":"former Olbia-Tempio comuni, inferred from the 2025 province change"})
                if s=="NU" and (key[:3]=="080" or key=="08"): a({"admin1":SARD_REG,"admin2":"Ogliastra","unverified":True,"note":"Ogliastra comuni (CAP 08040-08049), inferred from the 2025 province change"})
        else:
            for r in rows(s): a(r)
    return out
C={}
for k in sorted(caps3): C[k]=cap_rows(k,caps3[k])
for k in sorted(caps2): C[k]=cap_rows(k,caps2[k])
for k,v in C.items():
    for r in v:
        for lv in("admin1","admin2"):
            if lv in r and r[lv] not in names: print("MISSING cap",k,r)
dump(OUT+"/data/postal_codes.json",{"_meta":{"kind":"postal-code","normalize":{"strip":" ","drop_prefix":["IT-","I-","IT","I"],"digits_only":True},
 "key_pattern":"^(?:"+"|".join(sorted(C,key=lambda k:(-len(k),k)))+"|(?:0\\d|[1-9]\\d)\\d?)",
 "usage":"a 5-digit CAP (20121, I-20121, IT-20121) or its first 2 or 3 digits (201, 20)",
 "note":"The CAP's first digits go with the province: the 3-digit key usually names one province, the 2-digit key a few. Big cities use a block of 3-digit prefixes (Rome 001xx, Milan 201xx, Turin 101xx) and the rest of the province shares one code per comune. Postal codes follow Poste Italiane's delivery routes, not the legal boundary: a few comuni use the neighbouring province's CAP (see 238 Lecco/Bergamo, 120 Cuneo/Savona, 180 Imperia/Cuneo, 330 Udine/Pordenone, 340/341 Gorizia/Trieste, 860 Campobasso/Isernia, 090 Cagliari/Oristano/Sud Sardegna). Sardinian codes follow the pre-2025 provinces; the new provinces (Gallura Nord-Est Sardegna, Ogliastra, Medio Campidano, Sulcis Iglesiente) are marked unverified.",
 "miss_note":"not 00xxx to 98xxx or not 5 digits: a foreign code (France and Germany also use 5 digits, Switzerland 4), an internal reference or a misread digit",
 "source":["https://github.com/matteocontrini/comuni-json (CAP per comune, based on ISTAT and ANCI data, December 2019; the author warns completeness is not guaranteed)"],
 "fetched":"2026-12-12","license":"Derived from comuni-json (ISTAT/ANCI-based public data, CC BY 3.0 IT for the ISTAT part); prefix aggregation by this pack","count":len(C)},"entries":C})
# ---- counts
print(len(adm),len(P),len(E),len(C))
