import json
OUT='/home/user/orbis-terrae/skills/orbis-terrae/regions/au/'
F='2026-12-12'
def dump(p,o,compact=False):
    with open(OUT+p,'w',encoding='utf-8') as f:
        if compact:
            f.write('{\n "_meta": '+json.dumps(o['_meta'],ensure_ascii=False,indent=1).replace('\n','\n ')+',\n "entries": {\n')
            it=list(o['entries'].items())
            for i,(k,v) in enumerate(it): f.write('  '+json.dumps(k)+': '+json.dumps(v,ensure_ascii=False)+(',' if i<len(it)-1 else '')+'\n')
            f.write(' }\n}\n')
        else: json.dump(o,f,ensure_ascii=False,indent=1); f.write('\n')
adm=[
 {"name":"New South Wales","code":"NSW","level":4,"parent":"","aliases":["NSW"]},
 {"name":"Victoria","code":"VIC","level":4,"parent":"","aliases":["Vic"]},
 {"name":"Queensland","code":"QLD","level":4,"parent":"","aliases":["Qld"]},
 {"name":"South Australia","code":"SA","level":4,"parent":"","aliases":["SA"]},
 {"name":"Western Australia","code":"WA","level":4,"parent":"","aliases":["WA"]},
 {"name":"Tasmania","code":"TAS","level":4,"parent":"","aliases":["Tas","lutruwita"]},
 {"name":"Northern Territory","code":"NT","level":4,"parent":"","aliases":["NT"]},
 {"name":"Australian Capital Territory","code":"ACT","level":4,"parent":"","aliases":["ACT","Canberra"]},
 {"name":"Jervis Bay Territory","code":"JBT","level":4,"parent":"","aliases":["Jervis Bay"]},
 {"name":"Norfolk Island","code":"NF","level":4,"parent":"","aliases":[]},
 {"name":"Christmas Island","code":"CX","level":4,"parent":"","aliases":[]},
 {"name":"Cocos (Keeling) Islands","code":"CC","level":4,"parent":"","aliases":["Cocos Islands","Keeling Islands"]},
]
dump('data/admin.json',{"_meta":{"source":["https://en.wikipedia.org/wiki/States_and_territories_of_Australia","https://en.wikipedia.org/wiki/Postcodes_in_Australia (external territories and Jervis Bay)","OpenStreetMap boundary=administrative admin_level=4 (states and territories; the external territories are listed because the lookup tables name them; their OSM level was not checked)"],"fetched":F,"license":"CC BY-SA 4.0 (Wikipedia) / ODbL (OpenStreetMap names)","count":len(adm)},"items":adm})
N,V,Q,SA,WA,T,NT,ACT='New South Wales','Victoria','Queensland','South Australia','Western Australia','Tasmania','Northern Territory','Australian Capital Territory'
e={}
def put(k,*rows): e[k]=[dict(r) for r in rows]
put('02',{"admin1":ACT,"note":"0200–0299: large volume receivers and PO boxes only (e.g. ANU)"})
put('08',{"admin1":NT,"note":"0800–0899 (Darwin 0800, Alice Springs 0870)"})
put('09',{"admin1":NT,"note":"0900–0999: large volume receivers and PO boxes only"})
put('0872',{"admin1":NT,"note":"postcode range NT"},{"admin1":SA,"note":"Ernabella, Fregon, Indulkana, Mimili are in South Australia"},{"admin1":WA,"note":"Ngaanyatjarra-Giles, Gibson Desert North and South are in Western Australia"})
put('1',{"admin1":N,"note":"1000–1999: large volume receivers and PO boxes only"})
put('2',{"admin1":N,"note":"2000–2599, 2619–2899, 2921–2999 (Sydney 2000)"})
put('2406',{"admin1":N,"note":"Mungindi straddles the NSW-Queensland border"},{"admin1":Q,"note":"Mungindi straddles the NSW-Queensland border"})
put('2540',{"admin1":N,"note":"Vincentia, Huskisson"},{"admin1":"Jervis Bay Territory","note":"Jervis Bay and HMAS Creswell share this postcode"})
for k in ['2600','2601','2602','2603','2604','2605','2606','2607','2608','2609','2610','2612','2613','2614','2615','2616','2617','2618','2900','2901','2902','2903','2904','2905','2906','2907','2908','2909','2910','2911','2912','2913','2914','2915','2916','2917','2918','2919','2920']:
    pass
put('260',{"admin1":ACT,"note":"2600–2609 (Canberra 2600)"})
for k in ['2610','2612','2613','2614','2615','2616','2617','2618']:
    put(k,{"admin1":ACT,"note":"2600–2618 (Canberra and surrounds)"})
put('2611',{"admin1":ACT,"note":"2600–2618"},{"admin1":N,"note":"Coleman, Bimberi, Brindabella and Uriarra (NSW localities) use 2611"})
put('2620',{"admin1":N,"note":"Gundaroo and NSW localities (Queanbeyan area)"},{"admin1":ACT,"note":"Hume, Kowen, Oaks Estate, Tharwa and Top Naas are in the ACT"})
put('2899',{"admin1":"Norfolk Island","note":"postal state NSW"})
for k in ['290','291']: put(k,{"admin1":ACT,"note":"2900–2919 (Tuggeranong and the south)"})
put('2920',{"admin1":ACT,"note":"2900–2920"})
put('3',{"admin1":V,"note":"3000–3996 (Melbourne 3000)"})
put('3644',{"admin1":V,"note":"Barooga and Lalalty use this Victorian postcode"},{"admin1":N,"note":"Barooga and Lalalty are in New South Wales"})
put('3691',{"admin1":V,"note":"postcode range Victoria"},{"admin1":N,"note":"Lake Hume Village is in New South Wales"})
put('3707',{"admin1":V,"note":"postcode range Victoria"},{"admin1":N,"note":"Bringenbrong is in New South Wales"})
put('4',{"admin1":Q,"note":"4000–4999 (Brisbane 4000)"})
put('4375',{"admin1":Q,"note":"postcode range Queensland"},{"admin1":N,"note":"Cottonvale is listed by Wikipedia as lying in NSW","unverified":True})
put('4377',{"admin1":Q,"note":"postcode range Queensland"},{"admin1":N,"note":"Maryland is listed by Wikipedia as lying in NSW","unverified":True})
put('4380',{"admin1":Q,"note":"postcode range Queensland"},{"admin1":N,"note":"Mingoola is listed by Wikipedia as lying in NSW","unverified":True})
put('4383',{"admin1":Q,"note":"postcode range Queensland"},{"admin1":N,"note":"Jennings is listed by Wikipedia as lying in NSW","unverified":True})
put('4385',{"admin1":Q,"note":"Texas"},{"admin1":N,"note":"Wikipedia lists Texas as NSW and QLD","unverified":True})
put('4825',{"admin1":Q,"note":"postcode range Queensland"},{"admin1":NT,"note":"Alpurrurulam is in the Northern Territory"})
put('5',{"admin1":SA,"note":"5000–5799 (Adelaide 5000); 5800–5999 PO boxes and large volume receivers"})
put('6',{"admin1":WA,"note":"6000–6797 (Perth 6000); 6800–6999 PO boxes and large volume receivers"})
put('6798',{"admin1":"Christmas Island","note":"postal state WA"})
put('6799',{"admin1":"Cocos (Keeling) Islands","note":"postal state WA"})
put('7',{"admin1":T,"note":"7000–7799 (Hobart 7000); 7800–7999 PO boxes and large volume receivers"})
put('7151',{"admin1":T,"note":"Macquarie Island, and the Australian Antarctic bases Casey, Davis and Mawson; also Heard and McDonald Islands"})
put('8',{"admin1":V,"note":"8000–8999: large volume receivers and PO boxes only (Melbourne)"})
put('9',{"admin1":Q,"note":"9000–9999: large volume receivers and PO boxes only (Brisbane)"})
e=dict(sorted(e.items()))
meta={"kind":"postal-code","normalize":{"strip":" ","drop_prefix":["AUS-","AU-","AUS","AU"],"upper":True},
 "key_pattern":"^\\d{4}$",
 "usage":"a four-digit Australian postcode (2000, 3000, 6000, 0800), with or without a leading AU-",
 "note":"The first digit gives the state or territory (1–2 NSW, 3 VIC, 4 QLD, 5 SA, 6 WA, 7 TAS, 0 NT) with exceptions: ACT uses 02xx and 2600–2618, 2900–2920 inside NSW's 2xxx range; 8xxx are Victorian and 9xxx Queensland PO box and large-volume codes; NT is 08xx–09xx. Postcodes are sorting information, not boundaries: a few border places use a neighbouring state's code (3644 Barooga NSW, 2620 split between NSW and ACT, 0872 across NT, SA and WA).",
 "miss_note":"not four digits (a UK, US or Canadian code), or a leading 0 outside 02, 08 and 09 which no Australian postcode uses; four digits also fit other countries, so confirm with the state abbreviation (NSW, VIC, QLD, SA, WA, TAS, NT, ACT) that usually accompanies it",
 "source":["https://en.wikipedia.org/wiki/Postcodes_in_Australia (state ranges, border and external-territory exceptions; Australia Post is the authority)","https://auspost.com.au/postcode (Australia Post postcode finder, referenced by the article)"],
 "fetched":F,"license":"Derived from Wikipedia, CC BY-SA 4.0","count":len(e)}
dump('data/postal_codes.json',{"_meta":meta,"entries":e},True)
print(len(e))
