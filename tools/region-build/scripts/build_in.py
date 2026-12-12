import json,re,collections
R='/home/user/orbis-terrae/skills/orbis-terrae/regions/in/data/'
# name, plate code(s), aliases, kind
S=[("Andaman and Nicobar Islands","AN",["Andaman & Nicobar","अंडमान और निकोबार द्वीपसमूह"]),
("Andhra Pradesh","AP",["आन्ध्र प्रदेश"]),("Arunachal Pradesh","AR",["अरुणाचल प्रदेश"]),("Assam","AS",["অসম"]),("Bihar","BR",["बिहार"]),
("Chandigarh","CH",["चंडीगढ़"]),("Chhattisgarh","CG",["छत्तीसगढ़"]),
("Dadra and Nagar Haveli and Daman and Diu","DD",["Dadra and Nagar Haveli","Daman and Diu","Dadra & Nagar Haveli and Daman & Diu"]),
("Delhi","DL",["NCT of Delhi","National Capital Territory of Delhi","दिल्ली"]),("Goa","GA",["गोवा"]),("Gujarat","GJ",["ગુજરાત"]),
("Haryana","HR",["हरियाणा"]),("Himachal Pradesh","HP",["हिमाचल प्रदेश"]),("Jammu and Kashmir","JK",["Jammu & Kashmir","जम्मू और कश्मीर"]),
("Jharkhand","JH",["झारखण्ड"]),("Karnataka","KA",["ಕರ್ನಾಟಕ"]),("Kerala","KL",["കേരളം","Keralam"]),("Ladakh","LA",["लद्दाख"]),
("Lakshadweep","LD",["ലക്ഷദ്വീപ്"]),("Madhya Pradesh","MP",["मध्य प्रदेश"]),("Maharashtra","MH",["महाराष्ट्र"]),("Manipur","MN",["মণিপুর"]),
("Meghalaya","ML",[]),("Mizoram","MZ",[]),("Nagaland","NL",[]),("Odisha","OD",["Orissa","ଓଡ଼ିଶା"]),("Puducherry","PY",["Pondicherry","புதுச்சேரி"]),
("Punjab","PB",["ਪੰਜਾਬ"]),("Rajasthan","RJ",["राजस्थान"]),("Sikkim","SK",[]),("Tamil Nadu","TN",["தமிழ்நாடு"]),("Telangana","TG",["TS","తెలంగాణ"]),
("Tripura","TR",["ত্রিপুরা"]),("Uttar Pradesh","UP",["उत्तर प्रदेश"]),("Uttarakhand","UK",["Uttaranchal","उत्तराखण्ड"]),("West Bengal","WB",["Paschimbanga","পশ্চিমবঙ্গ"])]
st={c:n for n,c,_ in S}
items=[{"name":n,"code":c,"level":4,"parent":"","aliases":a} if a else {"name":n,"code":c,"level":4,"parent":""} for n,c,a in S]
adm={"_meta":{"source":["https://en.wikipedia.org/wiki/States_and_union_territories_of_India (28 states, 8 union territories since 2020 merger)","https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_India (state codes)","https://www.openstreetmap.org (boundary=administrative, admin_level=4: names as OSM's name tag spells them, English)"],"fetched":"2026-12-12","license":"CC BY-SA 4.0 (Wikipedia) / ODbL (OpenStreetMap names)","count":len(items)},"items":items}
json.dump(adm,open(R+'admin.json','w'),ensure_ascii=False,indent=1)
# plates
rto=json.load(open('/tmp/rto.json'))
ent={}
old={"UA":("Uttarakhand","obsolete code (Uttaranchal), replaced by UK; still on old vehicles"),"OR":("Odisha","obsolete code (Orissa), replaced by OD; still on old vehicles"),
"DN":("Dadra and Nagar Haveli and Daman and Diu","old Dadra and Nagar Haveli code; merged into DD in January 2020"),"TS":("Telangana","Telangana used TS 2014-2024, now TG; both occur"),
}
for c,n in st.items(): ent[c]=[{"admin1":n}]
ent["AN"]=[{"admin1":"Andaman and Nicobar Islands"}]
for c,(n,no) in old.items(): ent[c]=[{"admin1":n,"note":no}]
bad=re.compile(r'^(entire|N/A|Government|Defunct)',re.I)
cnt=0
for s,d in rto.items():
    for code,place in d.items():
        if s not in st: continue
        e={"admin1":st[s]}
        p=place.strip()
        if p and not bad.match(p) and len(p)<90: e["note"]="RTO "+p
        ent[code]=[e]
        if s=="DL": ent["DL"+code[2:].zfill(2)]=[e]
# CH 01-04
for i in range(1,5): ent["CH0%d"%i]=[{"admin1":"Chandigarh","note":"RTO Chandigarh"}]
ent["DD01"]=[{"admin1":st["DD"],"note":"RTO Silvassa (former Dadra and Nagar Haveli)"}]
pl={"_meta":{"kind":"plate","normalize":{"strip":" -·.","upper":True},
"key_pattern":"^(?:"+"|".join(sorted(set(list(st)+list(old)),key=lambda x:(-len(x),x)))+r")(?=\d{1,2}(?:[A-Z]{0,3}\d{0,4})?$|$)",
"usage":"a plate (MH 12 AB 1234, DL 1C AB 1234, KA-01-AB-1234) or just state code / state+RTO (MH, MH12); the RTO number is the two digits after the state code (Delhi 1-13 without a leading zero)",
"note":"State where the vehicle was registered, not where the photo was taken. Current four-part format (state, RTO, series, number) since 1 July 1989; before that 3-letter formats. Coverage of RTO keys: every state and UT has its state code, and RTO keys are included where the Wikipedia RTO list gives them (the source list is incomplete for some states; UP-01 to UP-10 are defunct codes of districts that went to Uttarakhand and are not keyed). A state code alone is the safest evidence; RTO notes name the office town, which can be a district or a part of a city. Several RTOs in one state can share a city (Mumbai MH01-03, MH47, MH43; Bengaluru KA01-05, KA41, KA50-53, KA57, KA59; Pune MH12/MH14); some numbers are reserved for categories or vehicle types (e.g. HR12 private and HR46 commercial in Rohtak).",
"miss_note":"BH (Bharat) series plates (e.g. 21 BH 1234 AA, since 2021) carry no state; military (arrow ↑ plates), diplomatic (CD/UN), temporary (T), VA vintage and trade plates carry no usable state code; a code not in the table is a misread or a foreign plate (Nepal, Bangladesh)",
"source":["https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_India","https://en.wikipedia.org/wiki/List_of_Regional_Transport_Office_districts_in_India"],
"fetched":"2026-12-12","license":"Derived from Wikipedia, CC BY-SA 4.0","count":len(ent)},"entries":dict(sorted(ent.items()))}
json.dump(pl,open(R+'plates.json','w'),ensure_ascii=False,indent=1)
print("plates",len(ent))
# postal
def L(*cs): return [{"admin1":st[c]} for c in cs]
P={}
def rng(a,b,cs,note=None):
    for i in range(a,b+1):
        e=L(*cs)
        P[str(i)]=e
P["11"]=L("DL")
rng(12,13,["HR"]);rng(14,15,["PB"]);P["16"]=L("CH")+[{"admin1":"Punjab","note":"Mohali area (160xxx)","unverified":True}]
P["17"]=L("HP");rng(18,19,["JK","LA"]);rng(20,28,["UP","UK"])
rng(30,34,["RJ"]);rng(36,39,["GJ"]);P["396"]=L("DD");rng(40,44,["MH"]);P["403"]=L("GA");rng(45,48,["MP"]);P["49"]=L("CG")
P["50"]=L("TG");rng(51,53,["AP"]);rng(56,59,["KA"]);rng(60,66,["TN"]);P["605"]=L("PY");rng(67,69,["KL"]);P["682"]=L("LD")
rng(70,74,["WB"]);P["737"]=L("SK");P["744"]=L("AN");rng(75,77,["OD"]);P["78"]=L("AS")
P["79"]=L("AR","ML","MN","MZ","NL","TR")
for k in (790,791,792): P[str(k)]=L("AR")
for k in (793,794): P[str(k)]=L("ML")
P["795"]=L("MN");P["796"]=L("MZ");P["797"]=L("NL");P["798"]=L("NL");P["799"]=L("TR")
rng(80,85,["BR","JH"])
pc={"_meta":{"kind":"postal-code","normalize":{"strip":" -","drop_prefix":["IN-","IN"],"digits_only":True},"key_pattern":r"^[1-9]\d(?:\d(?:\d{3})?)?$",
"usage":"a 6-digit PIN (411001, 560 001) or its first 2 or 3 digits (41, 396); the first digit is the zone, the first two the sorting-district group = state(s)",
"note":"First two digits of the PIN select a state or group of states (a postal circle, not always a state boundary); 3-digit keys are exceptions inside a circle (396 Dadra and Nagar Haveli and Daman and Diu, 403 Goa, 605 Puducherry, 682 Lakshadweep, 737 Sikkim, 744 Andaman and Nicobar Islands, 790-799 North-east states). Shared prefixes list every state (18-19 Jammu and Kashmir/Ladakh, 20-28 Uttar Pradesh/Uttarakhand, 80-85 Bihar/Jharkhand). Enclaves exist: Puducherry's Mahe, Yanam and Karaikal enclaves use the PIN of the neighbouring circle (e.g. Karaikal 609xxx, Mahe 673xxx, Yanam 533xxx).",
"miss_note":"first digit 9 (90-99) is the Army Postal Service / field post offices, not a place; 10, 29, 35, 54, 55 and 86-89 are unused; not 6 digits: a foreign or fake code",
"source":["https://en.wikipedia.org/wiki/Postal_Index_Number"],"fetched":"2026-12-12","license":"Derived from Wikipedia, CC BY-SA 4.0","count":len(P)},"entries":dict(sorted(P.items()))}
json.dump(pc,open(R+'postal_codes.json','w'),ensure_ascii=False,indent=1)
# area codes
T=open('/tmp/Telephone_numbers_in_India.w',encoding='utf-8').read()
alias={"Jammu & Kashmir":"Jammu and Kashmir","Jammu and Kashmir (union territory)":"Jammu and Kashmir"}
names={n for n,_,_ in S}
A={}
for line in T.split('\n'):
    m=re.match(r"\*'''(\d{2,4})'''\s*:?\s*-\s*(.*)",line)
    if not m: continue
    code,rest=m.groups()
    rest=re.sub(r'\{\{ref\|[^}]*\}\}','',rest)
    links=[(re.sub(r'\|.*','',x),x.split('|')[-1]) for x in re.findall(r'\[\[([^\]]+)\]\]',rest)]
    plain=re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]',r'\1',rest).strip()
    found=[]
    for tgt,shown in links:
        s=alias.get(shown,shown); s=alias.get(tgt,s)
        if s in names and s not in found: found.append(s)
    for nm in names:
        if nm in plain and nm not in found: found.append(nm)
    if "Punjab" in plain and "Punjab" not in found: found.append("Punjab")
    if "Haryana" in plain and "Haryana" not in found: found.append("Haryana")
    # place: text with state names removed
    place=plain
    for s in sorted(found+list(alias),key=len,reverse=True): place=place.replace(s,'')
    place=re.sub(r'\s*,\s*,',',',place).strip(' ,')
    place=re.sub(r'\s+',' ',place)
    if not found: print("NOSTATE",code,plain); continue
    A["0"+code]=[{"admin1":s,"note":place} if place else {"admin1":s} for s in found]
A['0413']=[{'admin1':'Puducherry','note':'Puducherry (city)'}]
A['011']=[{'admin1':'Delhi','note':'New Delhi'}]
# 172 shared: note
A["0172"]=[{"admin1":s,"note":"Chandigarh Capital Region"} for s in ["Chandigarh","Punjab","Haryana"]]
for k,v in A.items():
    if len(v)>1 and k!="0172": print("MULTI",k,v)
ac={"_meta":{"kind":"area-code","normalize":{"drop_prefix":["+91","0091"],"digits_only":True,"ensure_prefix":"0"},"key_pattern":r"^0[1-8]\d{1,3}",
"usage":"a landline with its STD code (011 2345 6789, 080-2345678, +91 20 2567 1234) or just the code (011, 022, 0471); 2-digit codes = the 8 biggest metros",
"note":"STD codes are 2 digits for the biggest metros (11 Delhi, 20 Pune, 22 Mumbai, 33 Kolkata, 40 Hyderabad, 44 Chennai, 79 Ahmedabad, 80 Bengaluru), 3 digits for second-tier cities, 4 or more for smaller towns. This table lists the codes the source names (about 80, mainly 2- and 3-digit); a code not listed is not proof of anything. Mobile numbers have no area code; they start with 6-9 and have 10 digits, so a number like 9xxxxxxxxx should not be fed to this lookup. The code shows where the line was issued, usually the business's town.",
"miss_note":"not in the short list of codes this table carries (most 4-digit and smaller-town codes are not covered), a mobile number (10 digits starting 6-9), or toll-free 1800/1860 numbers",
"source":["https://en.wikipedia.org/wiki/Telephone_numbers_in_India (STD code list; National Numbering Plan 2003, DoT)"],"fetched":"2026-12-12","license":"Derived from Wikipedia, CC BY-SA 4.0","count":len(A)},"entries":dict(sorted(A.items()))}
json.dump(ac,open(R+'area_codes.json','w'),ensure_ascii=False,indent=1)
print("area",len(A),"postal",len(P))
