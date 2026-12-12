import json,os
exec(open('fr_deps.py').read())
OUT="/home/user/orbis-terrae/skills/orbis-terrae/regions/fr"
os.makedirs(OUT+"/data",exist_ok=True)
def dump(p,o): open(p,"w",encoding="utf-8").write(json.dumps(o,ensure_ascii=False,indent=1)+"\n")
REGCODE={R_ARA:"84",R_BFC:"27",R_BRE:"53",R_CVL:"24",R_COR:"94",R_GES:"44",R_HDF:"32",R_IDF:"11",R_NOR:"28",R_NAQ:"75",R_OCC:"76",R_PDL:"52",R_PAC:"93","Guadeloupe":"01","Martinique":"02","Guyane":"03","La Réunion":"04","Mayotte":"06"}
REGAL={R_IDF:["Ile-de-France","Île de France"],R_COR:["Corsica"],R_NOR:["Normandy"],R_BRE:["Brittany"],R_PAC:["PACA","Provence-Alpes-Cote d'Azur"],R_CVL:["Centre"],R_GES:["Alsace-Champagne-Ardenne-Lorraine"],"Guyane":["Guyane française","French Guiana"],"La Réunion":["Réunion","Reunion"],"Guadeloupe":[],"Martinique":[],"Mayotte":[]}
items=[]
for r,c in sorted(REGCODE.items(),key=lambda x:x[1]):
    it={"name":r,"code":c,"level":4,"parent":""}
    if REGAL.get(r): it["aliases"]=REGAL[r]
    items.append(it)
DEPNAME={}
for c,n,r in DEPS:
    if c.startswith("97"): continue
    nm="Territoire-de-Belfort" if c=="90" else n
    DEPNAME[c]=nm
    it={"name":nm,"code":c,"level":6,"parent":r}
    al=[]
    if c=="90": al.append("Territoire de Belfort")
    if "'" in nm: al.append(nm.replace("'","’"))
    if c=="2A": al.append("Corse du Sud")
    if c=="2B": al+=["Haute Corse"]
    if al: it["aliases"]=al
    items.append(it)
dump(OUT+"/data/admin.json",{"_meta":{"source":["https://en.wikipedia.org/wiki/Departments_of_France (departments, numbering)","https://nominatim.openstreetmap.org (OpenStreetMap relations: names as the `name` tag spells them, admin_level 4 regions and 6 departments; checked 2026-12-12)","https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_France (codes 2A, 2B, 971 to 978)"],"fetched":"2026-12-12","license":"CC BY-SA 4.0 (Wikipedia) / ODbL (OpenStreetMap names)","count":len(items)},"items":items})
def dep_row(c,note=None):
    for cc,n,r in DEPS:
        if cc==c:
            if c.startswith("97"): row={"admin1":n}
            else: row={"admin1":r,"admin2":DEPNAME[c]}
            if note: row["note"]=note
            return row
P={}
for cc,n,r in DEPS:
    P[cc]=[dep_row(cc)]
P["75"][0]["note"]="Seine before 1968: also the inner suburbs now in 92, 93 and 94; since 1968 Paris only"
P["78"][0]["note"]="Seine-et-Oise before 1968: also the areas now in 91 and 95; since 1968 Yvelines only"
for c in("91","92","93","94","95"): P[c][0]["note"]="Before 1968 these codes were the French départements of Algeria in the FNI system (91 Alger, 92 Oran, 93 Constantine, 94 southern territories); the Paris-region départements got the numbers in 1968"
P["20"]=[dep_row("2A","Corse (20) before 1976, split into 2A and 2B"),dep_row("2B","Corse (20) before 1976, split into 2A and 2B")]
P["97"]=[dep_row(c,"97 was the single code of all overseas départements before it was split") for c in("971","972","973","974")]
P["60"][0]["note"]="Oise: corporate fleets were registered here for the low vehicle tax until 1999, so a 60 plate says little about the car's real location"
keys=sorted(P,key=lambda k:(-len(k),k))
dump(OUT+"/data/plates.json",{"_meta":{"kind":"plate","normalize":{"strip":" -·.","upper":True},
 "key_pattern":"^(?:"+"|".join(keys)+")$",
 "usage":"just the département number at the right end of an old FNI plate (75 from 123 ABC 75, 2A, 971); the table cannot read the whole plate because the code is at its end",
 "note":"Old FNI plates (format adopted in 1950; one to four digits, one to three letters, two-digit département number at the right, in use until 2009) name the département where the car was registered; owners had to re-register when they moved. SIV plates since 15 April 2009 (AA-123-AA) carry no location in the registration: the number in the blue right-hand band with a region logo is chosen freely by the owner, so it only shows where the owner has ties. Corsica uses 2A and 2B since 1976 (20 before), overseas départements 971 to 974 and 976 (97 before), Mayotte 976 since 2011.",
 "miss_note":"not a département number: 00 and 96 to 99 are not metropolitan codes; SIV plates have no code in the registration; special FNI series (WW temporary, diplomatic green plates, armed forces plates starting with a unit digit, police and fire plates) are not departmental; 975, 977, 978 (overseas collectivities) are not in the table",
 "source":["https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_France (FNI 1950 to 2009 and SIV since 2009, codes 2A/2B/971 to 978, 1968 Paris-region changes, Algerian codes 91 to 94, Oise tax quirk)","https://en.wikipedia.org/wiki/Departments_of_France (department numbers and regions)"],
 "fetched":"2026-12-12","license":"Derived from Wikipedia, CC BY-SA 4.0","count":len(P)},"entries":P})
# ---------------- area code
REG=lambda r:{"admin1":r}
A={}
A["01"]=[REG(R_IDF)]
unv=lambda r,n:dict(REG(r),unverified=True,note=n)
A["02"]=[unv(R_BRE,"zone 02 = north-west; region assignment from the numbering plan's zones, not a source page"),unv(R_NOR,"zone 02 = north-west"),unv(R_PDL,"zone 02 = north-west"),unv(R_CVL,"zone 02 = north-west")]
A["03"]=[unv(R_HDF,"zone 03 = north-east"),unv(R_GES,"zone 03 = north-east"),unv(R_BFC,"zone 03 = north-east")]
A["04"]=[unv(R_ARA,"zone 04 = south-east"),unv(R_PAC,"zone 04 = south-east"),unv(R_COR,"zone 04 = south-east"),unv(R_OCC,"zone 04 = south-east: only the eastern départements (Gard, Hérault, Lozère, Aude, Pyrénées-Orientales); the rest of Occitanie is zone 05")]
A["05"]=[unv(R_NAQ,"zone 05 = south-west"),unv(R_OCC,"zone 05 = south-west: Toulouse and the western départements; Gard, Hérault, Lozère, Aude, Pyrénées-Orientales are zone 04")]
for k,n in(("0262","La Réunion"),("0263","La Réunion"),("0269","Mayotte"),("0590","Guadeloupe"),("0594","Guyane"),("0596","Martinique")):
    A[k]=[dict(REG(n),note=("also Saint-Barthélemy and Saint-Martin (overseas collectivities, outside this table)" if k=="0590" else "overseas département's own fixed-line prefix"))]
ak=sorted(A,key=lambda k:(-len(k),k))
dump(OUT+"/data/area_codes.json",{"_meta":{"kind":"area-code","normalize":{"drop_prefix":["+33","0033","+262","+590","+594","+596","+508"],"digits_only":True,"ensure_prefix":"0"},
 "key_pattern":"^(?!0508)(?:"+"|".join(ak)+")",
 "usage":"a French landline (01 42 68 53 00, +33 1 42 68 53 00) or its first two digits (01 to 05); overseas fixed lines 0262/0263 Réunion, 0269 Mayotte, 0590 Guadeloupe, 0594 Guyane, 0596 Martinique",
 "note":"Metropolitan numbers have no area code: the first two digits are only a zone (01 Île-de-France, 02 north-west, 03 north-east, 04 south-east, 05 south-west) since the 1996 ten-digit plan. Finer prefixes (the next two digits) once followed exchanges and départements, but number portability and operators' blocks since 2006 make them unreliable, so this table stops at the zone. Zone 04 and 05 both reach into Occitanie. Landline numbers also belong to VoIP boxes (09) that are not geographic. 0508 is Saint-Pierre-et-Miquelon.",
 "miss_note":"06 and 07 mobile, 08 special and 09 non-geographic (VoIP box) numbers say nothing about location; 0508 (Saint-Pierre-et-Miquelon), 0690 to 0697 (overseas mobiles)",
 "source":["https://en.wikipedia.org/wiki/Telephone_numbers_in_France (zones 01 to 05, overseas prefixes 0262/0263, 0269, 0590, 0594, 0596, 0508)"],
 "fetched":"2026-12-12","license":"Derived from Wikipedia, CC BY-SA 4.0; zone-to-région assignments for 02 to 05 marked unverified","count":len(A)},"entries":A})
# ---------------- postal
Z={}
for cc,n,r in DEPS:
    if cc in("2A","2B"): continue
    Z[cc]=[dep_row(cc)]
Z["20"]=[dep_row("2A","all of Corsica shares the old code 20; see the 3-digit keys 200, 201, 202, 206"),dep_row("2B","all of Corsica shares the old code 20; see the 3-digit keys 200, 201, 202, 206")]
Z["200"]=[dep_row("2A","Ajaccio (20000) and the Corse-du-Sud block")]
Z["201"]=[dep_row("2A","Corse-du-Sud: 201xx")]
Z["202"]=[dep_row("2B","Haute-Corse: 202xx")]
Z["206"]=[dep_row("2B","Haute-Corse: 206xx (Furiani 20600, Biguglia 20620)")]
zk=sorted(Z,key=lambda k:(-len(k),k))
dump(OUT+"/data/postal_codes.json",{"_meta":{"kind":"postal-code","normalize":{"strip":" ","drop_prefix":["FR-","F-","FR","F"],"digits_only":True},
 "key_pattern":"^(?:"+"|".join(zk)+")",
 "usage":"a 5-digit code (75008, F-69003, 97110) or its first two digits (75); Corsica needs three (200–201 Corse-du-Sud, 202 and 206 Haute-Corse), overseas départements three (971, 972, 973, 974, 976)",
 "note":"The first two digits are the département of the delivery post office (3 digits overseas); Paris, Lyon and Marseille use the arrondissement as the last two digits (75008, 69003, 13001). The département numbers were assigned alphabetically by name and later renamings, splits and the 1968 Paris-region changes broke the order. Corsica kept the old 20 after the 1976 split. About 23 communes (2022) have the code of a neighbouring département because their mail is routed from there (Laveyrune, Ardèche: 48250 Lozère; Le Fresne-sur-Loire, Loire-Atlantique: 49123 Maine-et-Loire). Monaco is 980xx (not in France), overseas collectivities are 975, 977, 978, 984, 986, 987, 988 (not in the table), 00 is military addresses.",
 "miss_note":"not a French département number: 00 (military), 96, 98x (Monaco 980xx, Wallis-et-Futuna 986, French Polynesia 987, New Caledonia 988), 975/977/978 (collectivities) or a foreign code",
 "source":["https://en.wikipedia.org/wiki/Postal_codes_in_France (structure, Corsica, overseas 3-digit codes, Monaco, CEDEX, exceptions)","https://fr.wikipedia.org/wiki/Code_postal_en_France (Corse 201xx and 202xx, Ajaccio 20000, Furiani 20600, exceptions: 23 communes in 2022)"],
 "fetched":"2026-12-12","license":"Derived from Wikipedia, CC BY-SA 4.0","count":len(Z)},"entries":Z})
print(len(items),len(P),len(A),len(Z))
