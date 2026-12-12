import json,sys,os
sys.path.insert(0,'/tmp/ruua')
from ua_subjects import U
R='/home/user/orbis-terrae/skills/orbis-terrae/regions/ua/'
os.makedirs(R+'data',exist_ok=True)
F="2026-12-12"
items=[]
for n,e,pl,num,pc in U:
    al=[]
    if n=="Київ": al+=["Kiev","Kyiv city","м. Київ","Киев"]
    if n=="Автономна Республіка Крим": al+=["Крим","Crimea","Республика Крым","Krym"]
    if n=="Севастополь": al+=["Sevastopol city","м. Севастополь"]
    al.append(e)
    if e.endswith(" Oblast"): al.append(e[:-7])
    items.append({"name":n,"code":"UA-"+num,"level":4,"parent":"","aliases":al})
adm={"_meta":{"source":["https://www.openstreetmap.org (boundary=administrative, admin_level=4; `name` tags checked with Nominatim 2026-12-12)","https://en.wikipedia.org/wiki/Oblasts_of_Ukraine (list; hand-compiled)"],"fetched":F,"license":"ODbL (OpenStreetMap names) / CC BY-SA 4.0 (Wikipedia)","count":len(items),
 "note":"24 oblasts, the Autonomous Republic of Crimea and the cities of Kyiv and Sevastopol (admin_level 4 in OSM). `code` is the numeric code of the 1995-series non-regular plates (01-27). Crimea, Sevastopol and parts of Donetsk, Luhansk, Kherson and Zaporizhzhia oblasts are occupied by Russia."},"items":items}
json.dump(adm,open(R+'data/admin.json','w'),ensure_ascii=False,indent=1)
CY=dict(zip("ABCEHIKMOPTX","АВСЕНІКМОРТХ"))
E={}
for n,e,pl,num,pc in U:
    for i,code in enumerate(pl):
        s=["2004","2013","2021","2021"][i]
        note={"2004":"2004 series (first generation of the current format)","2013":"2013 series (second code, added when the 2004 codes ran out)","2021":"2021 series (added since 2021, when plates became issued by the service centre where the car is registered)"}[s]
        row={"admin1":n,"note":note+("; single source (Wikipedia)" if s=="2021" else "")}
        for k in {code,"".join(CY.get(c,c) for c in code)}:
            E.setdefault(k,[]).append(dict(row))
print("dups",[k for k,v in E.items() if len(v)>1])
E=dict(sorted(E.items()))
pat="^(?:"+"|".join(sorted(E,key=lambda x:(-len(x),x)))+")(?=\\d{4}[A-ZА-ЯІ]{2}$|$)"
meta={"kind":"plate","normalize":{"strip":" -·.","upper":True},"key_pattern":pat,
"usage":"the two region letters (KA, AX, ТТ) or a whole plate in the current format (AA 1234 BB, КА1234ВВ); Latin and Cyrillic look-alike letters both work",
"note":"Region where the vehicle was registered, not where the photo was taken. Current format since 2004: 2 letters (region) + 4 digits + 2 letters. The first pair was the oblast's own (AA Kyiv, AX Kharkiv); when it ran out a second pair was issued (2013: KA Kyiv, KX Kharkiv, HA Kirovohrad) and from 2021 a third and fourth (KK, TT Kyiv; EX, XX Kharkiv). Since 2021 plates are issued by the service centre where the car is registered, so the letters weaken as a location clue. A key can belong to two regions in different series (KK: Crimea in 2013, Kyiv in 2021). Plates of the 1995 format and the 1977-1993 Soviet format are not in this table.",
"miss_note":"not a regional pair: nationwide or special series (the source lists DI, DC, ED, PD as nationwide), temporary, diplomatic, police or military plates, a pre-2004 plate, a misread letter, or a foreign plate",
"source":["https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Ukraine (regional code table: 2004, 2013 and 2021 series; formats and dates)","https://news.dtkt.ua/society/auto/27092-v-ukrayini-vveli-novi-nomerni-znaki-dlia-avtomobiliv (2013 second codes: KA for Kyiv, KK for Crimea)","https://biz.nv.ua/markets/v-ukraine-pojavilis-novye-avtonomera-2485733.html (2013 amendments to DSTU 4278:2004: intervals НА-НХ, ІА-ІН, КА-КХ)"],
"fetched":F,"license":"Derived from Wikipedia, CC BY-SA 4.0","count":len(E)}
json.dump({"_meta":meta,"entries":E},open(R+'data/plates.json','w'),ensure_ascii=False,indent=1)
print("plates",len(E))
AC={"31":"Закарпатська область","32":"Львівська область","33":"Волинська область","34":"Івано-Франківська область","35":"Тернопільська область","36":"Рівненська область","37":"Чернівецька область","38":"Хмельницька область","41":"Житомирська область","43":"Вінницька область","44":"Київ","45":"Київська область","46":"Чернігівська область","47":"Черкаська область","48":"Одеська область","51":"Миколаївська область","52":"Кіровоградська область","53":"Полтавська область","54":"Сумська область","55":"Херсонська область","56":"Дніпропетровська область","57":"Харківська область","61":"Запорізька область","62":"Донецька область","64":"Луганська область","65":"Автономна Республіка Крим","692":"Севастополь"}
notes={"Донецька область":"Ukrainian numbering plan; Russia assigned its own code (856) to occupied parts from 2022","Луганська область":"Ukrainian numbering plan; Russia assigned its own code (857) to occupied parts from 2022","Автономна Республіка Крим":"Ukrainian code 0652 (Simferopol); Russia uses 365 for Crimea since 2014","Севастополь":"Ukrainian code 0692; Russia uses 8692 for Sevastopol since 2014","Київ":"Kyiv city","Київська область":"Kyiv Oblast; towns such as Bila Tserkva use 045"}
AE={}
for k,n in AC.items():
    r={"admin1":n}
    if n in notes: r["note"]=notes[n]
    AE[k]=[r]
meta={"kind":"area-code","normalize":{"strip":" -()+.","drop_prefix":["+380","00380","380","0"],"digits_only":True},"key_pattern":"^[3-6]\\d{1,2}(?=\\d*$)",
"usage":"a Ukrainian landline with or without the trunk 0 or +380: +380 44 123 45 67, 044 123-45-67, 032 2 45 67 89, or just the code (44, 32, 0692)",
"note":"The two digits after the trunk 0 name the oblast; later digits narrow it to a city. Sevastopol is keyed 692 (its own code, not part of 65). Kyiv city is 44 and Kyiv Oblast 45. Hand-derived from the per-oblast lists of city codes: every listed city code of an oblast begins with its two digits. Mobile prefixes (050, 063, 066, 067, 068, 073, 09x) are not geographic.",
"miss_note":"mobile or other non-geographic number (the 05x and 06x mobile prefixes such as 050, 063, 066, 067 and 068 do not name a place), or a misread digit. Russian codes used in occupied areas (+7 365, +7 8692, +7 856, +7 857) belong to the RU pack",
"source":["https://index.minfin.com.ua/ua/telecom/city-dialing-codes-for-ukraine/ (city codes per oblast)","https://en.wikipedia.org/wiki/Telephone_numbers_in_Ukraine (Kyiv 44, trunk 0, country code 380, Russian codes in occupied areas)"],
"fetched":F,"license":"Factual data hand-compiled from the minfin directory and Wikipedia (CC BY-SA 4.0)","count":len(AE)}
json.dump({"_meta":meta,"entries":AE},open(R+'data/area_codes.json','w'),ensure_ascii=False,indent=1)
rn=[("01-06","Київ"),("07-09","Київська область"),("10-13","Житомирська область"),("14-17","Чернігівська область"),("18-20","Черкаська область"),("21-24","Вінницька область"),("25-28","Кіровоградська область"),("29-32","Хмельницька область"),("33-35","Рівненська область"),("36-39","Полтавська область"),("40-42","Сумська область"),("43-45","Волинська область"),("46-49","Тернопільська область"),("49-53","Дніпропетровська область"),("54-57","Миколаївська область"),("58-60","Чернівецька область"),("61-64","Харківська область"),("65-69","Одеська область"),("69-72","Запорізька область"),("73-75","Херсонська область"),("76-78","Івано-Франківська область"),("79-82","Львівська область"),("83-87","Донецька область"),("88-90","Закарпатська область"),("91-94","Луганська область"),("95-98","Автономна Республіка Крим"),("99","Севастополь")]
PO={}
for r,n in rn:
    a,_,b=r.partition("-")
    for k in range(int(a),int(b or a)+1):
        row={"admin1":n}
        if k in (49,69): row["note"]="the source lists this prefix under two oblasts (46-49 Ternopil and 49-53 Dnipropetrovsk; 65-69 Odesa and 69-72 Zaporizhzhia); check the 5-digit code"
        PO.setdefault("%02d"%k,[]).append(row)
meta={"kind":"postal-code","normalize":{"strip":" -","drop_prefix":["UA-","UA"],"digits_only":True},"key_pattern":"^\\d{2}(?=\\d{3}$|$)",
"usage":"a 5-digit Ukrainian postal index (01001, 79000) or its first two digits",
"note":"First two digits = oblast. Ranges follow the Wikipedia table; two prefixes (49, 69) appear under two oblasts there, so they list both. Crimea and occupied parts of Donetsk and Luhansk remain in the Ukrainian index as offices temporarily out of service; Russia uses 6-digit codes 295-299 for Crimea and Sevastopol (see the RU pack).",
"miss_note":"not 01-99 or not 5 digits: a 6-digit code (Russia, Belarus), a misread digit, or an internal reference",
"source":["https://en.wikipedia.org/wiki/Postal_codes_in_Ukraine (table of 2-digit ranges per oblast)"],
"fetched":F,"license":"Derived from Wikipedia, CC BY-SA 4.0","count":len(PO)}
json.dump({"_meta":meta,"entries":PO},open(R+'data/postal_codes.json','w'),ensure_ascii=False,indent=1)
print("area",len(AE),"postal",len(PO),"admin",len(items))
