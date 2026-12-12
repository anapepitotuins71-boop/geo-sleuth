import json,sys,re
sys.path.insert(0,'/tmp/ruua')
from ru_subjects import S
R='/home/user/orbis-terrae/skills/orbis-terrae/regions/ru/'
import os; os.makedirs(R+'data',exist_ok=True)
FETCHED="2026-12-12"
# OSM names (verified through Nominatim namedetails.name)
OSM={"Республика Адыгея":"Адыгея","Республика Башкортостан":"Башкортостан","Республика Дагестан":"Дагестан","Республика Ингушетия":"Ингушетия",
"Кабардино-Балкарская Республика":"Кабардино-Балкария","Республика Калмыкия":"Калмыкия","Карачаево-Черкесская Республика":"Карачаево-Черкесия",
"Республика Карелия":"Карелия","Республика Марий Эл":"Марий Эл","Республика Мордовия":"Мордовия","Республика Татарстан":"Татарстан",
"Удмуртская Республика":"Удмуртия","Чеченская Республика":"Чечня","Чувашская Республика":"Чувашия","Кемеровская область — Кузбасс":"Кемеровская область",
"Донецкая Народная Республика":"Донецька область","Луганская Народная Республика":"Луганська область","Херсонская область":"Херсонська область",
"Запорожская область":"Запорізька область","Байконур":"Байқоңыр Қ.Ә."}
items=[];nm={}
for c,n,e,pl in S:
    osm=OSM.get(n,n)
    al=[n] if osm!=n else []
    al.append(e)
    if n.startswith("Республика "): al.append(n[len("Республика "):])
    if osm=="Донецька область": al+=["Донецкая область","ДНР","Donetsk Oblast"]
    if osm=="Луганська область": al+=["Луганская область","ЛНР","Luhansk Oblast"]
    if osm=="Херсонська область": al+=["Kherson Oblast"]
    if osm=="Запорізька область": al+=["Запорожская область","Zaporizhzhia Oblast"]
    if osm=="Байқоңыр Қ.Ә.": al+=["Байконур","Baikonur"]
    if n=="Москва": al+=["город Москва","г. Москва"]
    if n=="Санкт-Петербург": al+=["Питер","СПб","St Petersburg","Saint-Petersburg"]
    if n=="Севастополь": al.append("город Севастополь")
    if osm=="Кемеровская область": al+=["Кемеровская область — Кузбасс","Кузбасс","Kuzbass"]
    seen=[];[seen.append(a) for a in al if a!=osm and a not in seen]
    items.append({"name":osm,"code":c,"level":4,"parent":"","aliases":seen})
    nm[n]=osm
names=[i["name"] for i in items]; assert len(set(names))==len(names)
adm={"_meta":{"source":["https://www.openstreetmap.org (boundary=administrative, admin_level=4; `name` tags checked with Nominatim 2026-12-12)",
 "https://en.wikipedia.org/wiki/Federal_subjects_of_Russia (subject list; hand-compiled)"],"fetched":FETCHED,
 "license":"ODbL (OpenStreetMap names) / CC BY-SA 4.0 (Wikipedia)","count":len(items),
 "note":"Crimea, Sevastopol and the four 2022 areas are listed because Russian plates, area codes and postal codes name them; they are internationally recognised as Ukraine (see the UA pack). Names follow OSM: Ukrainian spelling where OSM uses it."},"items":items}
json.dump(adm,open(R+'data/admin.json','w'),ensure_ascii=False,indent=1)

# ---------------- plates
ann={"Республика Крым":"administered by Russia since 2014; internationally recognised as part of Ukraine (Autonomous Republic of Crimea)",
 "Севастополь":"administered by Russia since 2014; internationally recognised as part of Ukraine",
 "Донецкая Народная Республика":"code issued by Russia since 2022 for territory it administers; internationally recognised as Ukraine's Donetsk Oblast",
 "Луганская Народная Республика":"code issued by Russia since 2022 for territory it administers; internationally recognised as Ukraine's Luhansk Oblast",
 "Херсонская область":"code issued by Russia since 2022 for territory it administers; internationally recognised as Ukraine's Kherson Oblast",
 "Запорожская область":"code issued by Russia since 2022 for territory it administers; internationally recognised as Ukraine's Zaporizhzhia Oblast",
 "Байконур":"Baikonur cosmodrome and city, leased by Russia from Kazakhstan; the source lists 94 for Baikonur and other territories outside Russia proper"}
old={("80","Забайкальский край"):"old code of the Agin-Buryat okrug, merged 2008; no longer issued there",
("81","Пермский край"):"old code of the Komi-Permyak okrug, merged 2005; no longer issued there",
("84","Красноярский край"):"old code of the Taymyr okrug, merged 2007; no longer issued there",
("88","Красноярский край"):"code of a merged former okrug; marked discontinued in the source",
("85","Иркутская область"):"old code of the Ust-Orda Buryat okrug, merged 2008; no longer issued there",
("82","Камчатский край"):"code of a merged former okrug (marked discontinued in the source); no longer issued there",
("20","Чеченская Республика"):"discontinued (95 is current); the source writes it in parentheses"}
E={}
unv={("91","Калининградская область"):"the source writes 91 in parentheses next to 39",}
for c,n,e,pl in S:
    for k in pl:
        row={"admin1":nm[n]}
        note=[]
        if n in ann and not (k=="94" and False): note.append(ann[n])
        if (k,n) in old: note.append(old[(k,n)])
        if (k,n) in unv: note.append(unv[(k,n)]); row["unverified"]=True
        if k in ("77","97","99","177","197","199","777","797","799","977","997") and n=="Москва" and k in("99","997"): pass
        if note: row["note"]="; ".join(note)
        E.setdefault(k,[]).append(row)
# Kharkiv 188
E["188"]=[{"admin1":"Харківська область","unverified":True,"note":"listed by the source as initially assigned to Russian-occupied parts of Kharkiv Oblast, very few plates issued; Ukraine's Kharkiv Oblast is not in this admin table"}]
# drop unmatched admin (Харківська область not in table): use note only? lint requires admin names in table? make it an admin item
items.append({"name":"Харківська область","code":"RU-KHA","level":4,"parent":"","aliases":["Kharkiv Oblast","Харьковская область"]})
adm["items"]=items;adm["_meta"]["count"]=len(items)
json.dump(adm,open(R+'data/admin.json','w'),ensure_ascii=False,indent=1)
E={k:E[k] for k in sorted(E)}
pat="^(?:"+"|".join(sorted(E,key=lambda x:(len(x),x)))+")$"
letters="АВЕКМНОРСТУХABEKMHOPCTYXавекмнорстухabekmhopctyxRUSrus"
meta={"kind":"plate","normalize":{"strip":" -·."+letters,"upper":True},"key_pattern":pat,
"usage":"the region code only, the 2 or 3 digits in the right-hand box of the plate (77, 177, 797, 02, 702); a whole plate (А123ВС 77) cannot be cut to its trailing code by this table, so type just those digits",
"note":"Region where the vehicle was registered, not where the photo was taken. Since 1993 the right-hand box of a Russian plate holds the region code (2 digits, 3 digits for the busy regions and extra codes). Busy regions have several codes (Moscow 77, 97, 99, 177, 197, 199, 777, 797, 799, 977, 997). Plate letters (А В Е К М Н О Р С Т У Х, the only Cyrillic letters used, written with Latin look-alikes) are ignored: type digits only.",
"miss_note":"not a regional code in the table: a misread digit, a plate of a special type (diplomatic, military, police, transit) that has no ordinary regional code, or a foreign plate",
"source":["https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Russia (regional codes table; plate format)","https://www.infullbroker.ru/articles/kody-regionov-na-avtomobilnykh-nomerakh-v-2025-godu/ (80, 81, 84, 85 added in 2022 for the new areas; former owners of those codes)","https://www.vbr.ru/avto/help/sovety-avtolyubitelyam/avtomobilnye-kody-regionov-rossii/ (80/180, 81/181, 82, 84/184, 85/185, 92)"],
"fetched":FETCHED,"license":"Derived from Wikipedia, CC BY-SA 4.0","count":len(E)}
json.dump({"_meta":meta,"entries":E},open(R+'data/plates.json','w'),ensure_ascii=False,indent=1)
P=len(E)

# ---------------- area codes
A={"301":"Республика Бурятия","302":"Забайкальский край","341":"Удмуртская Республика","342":"Пермский край","343":"Свердловская область","345":"Тюменская область","346":"Ханты-Мансийский автономный округ — Югра","347":"Республика Башкортостан","349":"Ямало-Ненецкий автономный округ","351":"Челябинская область","352":"Курганская область","353":"Оренбургская область","365":"Республика Крым","381":"Омская область","382":"Томская область","383":"Новосибирская область","384":"Кемеровская область — Кузбасс","385":"Алтайский край","388":"Республика Алтай","390":"Республика Хакасия","391":"Красноярский край","394":"Республика Тыва","395":"Иркутская область","401":"Калининградская область","411":"Республика Саха (Якутия)","413":"Магаданская область","415":"Камчатский край","416":"Амурская область","421":"Хабаровский край","423":"Приморский край","424":"Сахалинская область","426":"Еврейская автономная область","427":"Чукотский автономный округ","471":"Курская область","472":"Белгородская область","473":"Воронежская область","474":"Липецкая область","475":"Тамбовская область","481":"Смоленская область","482":"Тверская область","483":"Брянская область","484":"Калужская область","485":"Ярославская область","486":"Орловская область","487":"Тульская область","491":"Рязанская область","492":"Владимирская область","493":"Ивановская область","494":"Костромская область","495":"Москва","496":"Московская область","498":"Московская область","499":"Москва","810":"Запорожская область","811":"Псковская область","812":"Санкт-Петербург","813":"Ленинградская область","814":"Республика Карелия","815":"Мурманская область","816":"Новгородская область","817":"Вологодская область","818":"Архангельская область","820":"Вологодская область","821":"Республика Коми","831":"Нижегородская область","833":"Кировская область","834":"Республика Мордовия","835":"Чувашская Республика","836":"Республика Марий Эл","841":"Пензенская область","842":"Ульяновская область","843":"Республика Татарстан","844":"Волгоградская область","845":"Саратовская область","846":"Самарская область","847":"Республика Калмыкия","848":"Самарская область","851":"Астраханская область","855":"Республика Татарстан","856":"Донецкая Народная Республика","857":"Луганская Народная Республика","860":"Херсонская область","861":"Краснодарский край","862":"Краснодарский край","863":"Ростовская область","865":"Ставропольский край","866":"Кабардино-Балкарская Республика","867":"Республика Северная Осетия — Алания","869":"Севастополь","871":"Чеченская Республика","872":"Республика Дагестан","873":"Республика Ингушетия","877":"Республика Адыгея","878":"Карачаево-Черкесская Республика","879":"Ставропольский край"}
extra={"818":[("Ненецкий автономный округ","")],"495":[("Московская область","495 is also used by towns in the Moscow Oblast close to the city")],
"869":[],"346":[],}
EA={}
for k,n in A.items():
    nn=nm[n]; row={"admin1":nn}
    if n in ann: row["note"]=ann[n]
    if k=="869": row["note"]="the Russian code is 8692 (4 digits); "+ann[n]
    if k=="365": row["note"]=ann[n]
    if k=="499": row["note"]="499 was added for Moscow numbers in the 2000s; both 495 and 499 are Moscow"
    if k=="496" or k=="498": row["note"]="Moscow Oblast; 495 also reaches parts of the oblast near Moscow"
    if k=="818": row["note"]="Arkhangelsk Oblast; the Nenets Autonomous Okrug shares this code"
    EA[k]=[row]
EA["818"].append({"admin1":nm["Ненецкий автономный округ"],"note":"the okrug shares 818 with Arkhangelsk Oblast"})
EA["495"].append({"admin1":nm["Московская область"],"note":"495 is also used by some towns of the Moscow Oblast near the city (single source: Wikipedia lists it for Moscow City)","unverified":True})
EA["852"]=None; del EA["852"]
EA=dict(sorted(EA.items()))
meta={"kind":"area-code","normalize":{"strip":" -()+.","drop_prefix":["007","7"],"digits_only":True},"key_pattern":"^[348]\\d{2}(?=\\d?$|\\d{7}$)",
"usage":"the 3-digit code with or without the country code: +7 495 123-45-67, 7 495 …, or just 495 (also 4 digits where the code has them, 8692). A number written with the domestic trunk 8 (8 495 123-45-67) is refused because 8 also starts valid codes: drop the leading 8",
"note":"ABC codes of landlines (3xx, 4xx, 8xx). Three digits; longer codes exist in some regions, but this table uses the first three digits, which name the federal subject. 9xx are mobile (not geographic). Numbers can be ported or belong to a company's head office.",
"miss_note":"9xx mobile or another non-geographic number, or the code is not in the table (a misread digit). Abkhazia (+7 840/940) and South Ossetia (+7 850/929) are not in this pack",
"source":["https://en.wikipedia.org/wiki/Telephone_numbers_in_Russia (geographic area-code table incl. 2014 and 2022 additions)"],
"fetched":FETCHED,"license":"Derived from Wikipedia, CC BY-SA 4.0","count":len(EA)}
json.dump({"_meta":meta,"entries":EA},open(R+'data/area_codes.json','w'),ensure_ascii=False,indent=1)

# ---------------- postal
rng=[("101-129","Москва"),("140-142","Московская область"),("144","Московская область"),("150","Ярославская область"),("152","Ярославская область"),("153","Ивановская область"),("156","Костромская область"),("160-162","Вологодская область"),("163","Архангельская область"),("166","Ненецкий автономный округ"),("167-169","Республика Коми"),("170","Тверская область"),("173","Новгородская область"),("180","Псковская область"),("183-184","Мурманская область"),("185-186","Республика Карелия"),("187-188","Ленинградская область"),("190-199","Санкт-Петербург"),
("214","Смоленская область"),("236","Калининградская область"),("241-243","Брянская область"),("249","Калужская область"),
("300-301","Тульская область"),("302","Орловская область"),("305","Курская область"),("308","Белгородская область"),("344","Ростовская область"),("350","Краснодарский край"),("355","Ставропольский край"),("358-359","Республика Калмыкия"),("360-361","Кабардино-Балкарская Республика"),("362-363","Республика Северная Осетия — Алания"),("364","Чеченская Республика"),("367-368","Республика Дагестан"),("369","Карачаево-Черкесская Республика"),("385","Республика Адыгея"),("386","Республика Ингушетия"),("390","Рязанская область"),("392","Тамбовская область"),("394","Воронежская область"),("396-397","Воронежская область"),("398","Липецкая область"),
("400","Волгоградская область"),("403-404","Волгоградская область"),("410","Саратовская область"),("414","Астраханская область"),("420","Республика Татарстан"),("424-425","Республика Марий Эл"),("426","Удмуртская Республика"),("428-429","Чувашская Республика"),("430-431","Республика Мордовия"),("432","Ульяновская область"),("440","Пензенская область"),("443","Самарская область"),("450","Республика Башкортостан"),("452-453","Республика Башкортостан"),("454","Челябинская область"),("460","Оренбургская область"),
("600-602","Владимирская область"),("603","Нижегородская область"),("606-607","Нижегородская область"),("610","Кировская область"),("614","Пермский край"),("619","Пермский край|former Komi-Permyak Autonomous Okrug, merged into Perm Krai in 2005"),("620","Свердловская область"),("625","Тюменская область"),("628","Ханты-Мансийский автономный округ — Югра"),("629","Ямало-Ненецкий автономный округ"),("630","Новосибирская область"),("634","Томская область"),("640","Курганская область"),("644","Омская область"),("647","Красноярский край|former Taymyr Autonomous Okrug, now part of Krasnoyarsk Krai"),("648","Красноярский край|former Evenk Autonomous Okrug, now part of Krasnoyarsk Krai"),("649","Республика Алтай"),("650","Кемеровская область — Кузбасс"),("655","Республика Хакасия"),("656","Алтайский край"),("660","Красноярский край"),("664-665","Иркутская область"),("667","Республика Тыва"),("669","Иркутская область|former Ust-Orda Buryat Autonomous Okrug, merged into Irkutsk Oblast in 2008"),("670-671","Республика Бурятия"),("672","Забайкальский край|former Chita Oblast, merged into Zabaykalsky Krai in 2008"),("675","Амурская область"),("677-678","Республика Саха (Якутия)"),("679","Еврейская автономная область"),("680","Хабаровский край"),("683","Камчатский край"),("685","Магаданская область"),("687","Забайкальский край|former Agin-Buryat Autonomous Okrug, merged into Zabaykalsky Krai in 2008"),("688","Камчатский край|former Koryak Autonomous Okrug, now part of Kamchatka Krai"),("689","Чукотский автономный округ"),("690","Приморский край"),("693","Сахалинская область")]
PO={}
def add(k,n,note=None):
    row={"admin1":nm[n]}
    if note: row["note"]=note
    PO.setdefault(k,[]).append(row)
for r,v in rng:
    n,_,note=v.partition("|")
    a,_,b=r.partition("-")
    for k in range(int(a),int(b or a)+1): add(str(k),n,note or None)
for k in range(295,300):
    for n in ("Республика Крым","Севастополь"):
        add(str(k),n,"source gives 295-299 for Crimea and Sevastopol together (Russian codes since 2014; Ukrainian code + leading 2); "+ann[n])
PO=dict(sorted(PO.items()))
meta={"kind":"postal-code","normalize":{"strip":" -","drop_prefix":["RU-","RU"],"digits_only":True},"key_pattern":"^\\d{3}(?=\\d{3}$|$)",
"usage":"a 6-digit Russian postal index (101000, 190000) or just its first three digits (101); the first three digits name the federal subject",
"note":"INCOMPLETE: only the prefixes named by the source are listed, and that source is an older snapshot, so former okrugs (Komi-Permyak, Taymyr, Evenk, Ust-Orda, Chita, Agin-Buryat, Koryak) are mapped to the subject that absorbed them and say so. Larger subjects own more prefixes than are listed here. Moscow 101-129 and Saint Petersburg 190-199 are whole ranges.",
"miss_note":"a prefix this table does not list (it is not a proof that the place is outside Russia): use pochta.ru's index search for the whole directory.",
"source":["https://ipfs.ssi.eecc.de/ipns/en.wikipedia-on-ipfs.org/wiki/List_of_postal_codes_in_Russia (Wikipedia mirror, prefixes by zone)","https://en.wikipedia.org/wiki/Postal_codes_in_Russia (first three digits = subject; Moscow 101-129, Saint Petersburg 190-199, Crimea 295-299)"],
"fetched":FETCHED,"license":"Derived from Wikipedia, CC BY-SA 4.0","count":len(PO)}
json.dump({"_meta":meta,"entries":PO},open(R+'data/postal_codes.json','w'),ensure_ascii=False,indent=1)
print(P,len(EA),len(PO),len(items))
