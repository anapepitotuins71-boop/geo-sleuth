import json,re
R='/home/user/orbis-terrae/skills/orbis-terrae/regions/id/data/'
Pv=[("Aceh","11",["Nanggroe Aceh Darussalam","Daerah Istimewa Aceh"]),("Sumatera Utara","12",["North Sumatra"]),("Sumatera Barat","13",["West Sumatra"]),("Riau","14",[]),("Kepulauan Riau","21",["Riau Islands"]),
("Jambi","15",[]),("Sumatera Selatan","16",["South Sumatra"]),("Kepulauan Bangka Belitung","19",["Bangka Belitung Islands","Bangka-Belitung"]),("Bengkulu","17",[]),("Lampung","18",[]),
("Daerah Khusus Ibukota Jakarta","31",["Jakarta","DKI Jakarta","Daerah Khusus Jakarta","Special Capital Region of Jakarta"]),("Banten","36",[]),("Jawa Barat","32",["West Java"]),("Jawa Tengah","33",["Central Java"]),
("Daerah Istimewa Yogyakarta","34",["Yogyakarta","DI Yogyakarta","Special Region of Yogyakarta","DIY"]),("Jawa Timur","35",["East Java"]),("Bali","51",[]),("Nusa Tenggara Barat","52",["West Nusa Tenggara","NTB"]),("Nusa Tenggara Timur","53",["East Nusa Tenggara","NTT"]),
("Kalimantan Barat","61",["West Kalimantan"]),("Kalimantan Tengah","62",["Central Kalimantan"]),("Kalimantan Selatan","63",["South Kalimantan"]),("Kalimantan Timur","64",["East Kalimantan"]),("Kalimantan Utara","65",["North Kalimantan"]),
("Sulawesi Utara","71",["North Sulawesi"]),("Gorontalo","75",[]),("Sulawesi Tengah","72",["Central Sulawesi"]),("Sulawesi Barat","76",["West Sulawesi"]),("Sulawesi Selatan","73",["South Sulawesi"]),("Sulawesi Tenggara","74",["Southeast Sulawesi","South East Sulawesi"]),
("Maluku","81",[]),("Maluku Utara","82",["North Maluku"]),("Papua","91",[]),("Papua Barat","92",["West Papua"]),("Papua Barat Daya","96",["Southwest Papua","South West Papua"]),("Papua Selatan","93",["South Papua"]),("Papua Tengah","94",["Central Papua"]),("Papua Pegunungan","95",["Highland Papua","Papua Highlands"])]
N={n for n,_,_ in Pv}
E={"Aceh":"Aceh","North Sumatra":"Sumatera Utara","West Sumatra":"Sumatera Barat","Riau":"Riau","Riau Islands":"Kepulauan Riau","Jambi":"Jambi","South Sumatra":"Sumatera Selatan","Bangka Belitung Islands":"Kepulauan Bangka Belitung","Bangka-Belitung":"Kepulauan Bangka Belitung","Bengkulu":"Bengkulu","Lampung":"Lampung","Jakarta":"Daerah Khusus Ibukota Jakarta","Banten":"Banten","West Java":"Jawa Barat","Central Java":"Jawa Tengah","Yogyakarta":"Daerah Istimewa Yogyakarta","East Java":"Jawa Timur","Bali":"Bali","West Nusa Tenggara":"Nusa Tenggara Barat","East Nusa Tenggara":"Nusa Tenggara Timur","West Kalimantan":"Kalimantan Barat","Central Kalimantan":"Kalimantan Tengah","South Kalimantan":"Kalimantan Selatan","East Kalimantan":"Kalimantan Timur","North Kalimantan":"Kalimantan Utara","North Sulawesi":"Sulawesi Utara","Gorontalo":"Gorontalo","Central Sulawesi":"Sulawesi Tengah","West Sulawesi":"Sulawesi Barat","South Sulawesi":"Sulawesi Selatan","South East Sulawesi":"Sulawesi Tenggara","Maluku":"Maluku","North Maluku":"Maluku Utara","West Papua":"Papua Barat","Southwest Papua":"Papua Barat Daya","Papua":"Papua","Highland Papua":"Papua Pegunungan","Central Papua":"Papua Tengah","South Papua":"Papua Selatan"}
items=[{"name":n,"code":c,"level":4,"parent":"","aliases":a} if a else {"name":n,"code":c,"level":4,"parent":""} for n,c,a in Pv]
json.dump({"_meta":{"source":["https://en.wikipedia.org/wiki/Provinces_of_Indonesia (38 provinces; Papua split into four in 2022, plus Southwest Papua; codes are BPS/Kemendagri region codes)","https://www.openstreetmap.org (boundary=administrative, admin_level=4; local names as OSM's name tag)"],"fetched":"2026-12-12","license":"CC BY-SA 4.0 (Wikipedia) / ODbL (OpenStreetMap names)","count":len(items)},"items":items},open(R+'admin.json','w'),ensure_ascii=False,indent=1)
P=lambda n,note=None:{"admin1":E.get(n,n),**({"note":note} if note else {})}
pl={
"BL":[P("Aceh")],"BB":[P("Sumatera Utara","western region: Dairi, Samosir, Toba, Tapanuli, Sibolga, Nias, Mandailing Natal and others")],
"BK":[P("Sumatera Utara","eastern region: Medan, Binjai, Deli Serdang, Langkat, Karo, Simalungun, Asahan, Labuhanbatu")],
"BA":[P("West Sumatra")],"BM":[P("Riau")],"BP":[P("Riau Islands")],"BH":[P("Jambi")],"BD":[P("Bengkulu")],"BG":[P("South Sumatra")],"BN":[P("Bangka Belitung Islands")],"BE":[P("Lampung")],
"A":[P("Banten","Banten except the Tangerang areas")],
"B":[P("Jakarta","Greater Jakarta (ex Jakarta residency): all of Jakarta"),P("West Java","Depok and the Bekasi areas (city and regency)"),P("Banten","Tangerang city, Tangerang regency and South Tangerang")],
"F":[P("West Java","Bogor (city and regency), Cianjur, Sukabumi (city and regency)")],"T":[P("West Java","Purwakarta, Karawang, Subang")],"E":[P("West Java","Cirebon (city and regency), Indramayu, Majalengka, Kuningan")],
"D":[P("West Java","Bandung (city and regency), Cimahi, West Bandung")],"Z":[P("West Java","Garut, Tasikmalaya, Sumedang, Ciamis, Pangandaran, Banjar")],
"R":[P("Central Java","ex Banyumas residency: Banyumas, Cilacap, Purbalingga, Banjarnegara")],"G":[P("Central Java","ex Pekalongan residency: Pekalongan, Tegal, Brebes, Batang, Pemalang")],
"H":[P("Central Java","ex Semarang residency: Semarang, Salatiga, Kendal, Demak")],"K":[P("Central Java","ex Pati residency: Pati, Kudus, Jepara, Rembang, Blora, Grobogan")],
"AA":[P("Central Java","ex Kedu residency: Magelang, Purworejo, Kebumen, Temanggung, Wonosobo")],"AD":[P("Central Java","ex Surakarta: Surakarta (Solo), Sukoharjo, Boyolali, Sragen, Karanganyar, Wonogiri, Klaten")],
"AB":[P("Yogyakarta")],
"AE":[P("East Java","ex Madiun residency: Madiun, Ngawi, Magetan, Ponorogo, Pacitan")],"AG":[P("East Java","ex Kediri residency: Kediri, Blitar, Tulungagung, Nganjuk, Trenggalek")],
"S":[P("East Java","ex Bojonegoro residency: Bojonegoro, Mojokerto, Tuban, Lamongan, Jombang")],"W":[P("East Java","Sidoarjo, Gresik")],"L":[P("East Java","Surabaya")],"M":[P("East Java","Madura Island")],
"N":[P("East Java","ex Malang residency: Malang, Probolinggo, Pasuruan, Lumajang, Batu")],"P":[P("East Java","ex Besuki residency: Bondowoso, Situbondo, Jember, Banyuwangi")],
"KB":[P("West Kalimantan")],"KH":[P("Central Kalimantan")],"DA":[P("South Kalimantan")],"KT":[P("East Kalimantan")],"KU":[P("North Kalimantan")],
"DL":[P("North Sulawesi","island regencies: Sangihe, Talaud, Sitaro")],"DB":[P("North Sulawesi","mainland: Manado, Bitung, Tomohon, Kotamobagu, Minahasa, Bolaang Mongondow")],
"DM":[P("Gorontalo")],"DN":[P("Central Sulawesi")],"DC":[P("West Sulawesi")],
"DP":[P("South Sulawesi","northern region: Barru, Parepare, Pinrang, Sidenreng Rappang, Enrekang, Toraja, Palopo, Luwu")],"DW":[P("South Sulawesi","central region: Bone, Soppeng, Wajo, Sinjai")],
"DD":[P("South Sulawesi","southern region: Makassar, Gowa, Maros, Pangkajene, Takalar, Jeneponto, Bulukumba, Bantaeng, Selayar")],"DT":[P("South East Sulawesi")],
"DK":[P("Bali")],"DR":[P("West Nusa Tenggara","Lombok")],"EA":[P("West Nusa Tenggara","Sumbawa")],"ED":[P("East Nusa Tenggara","Sumba")],"EB":[P("East Nusa Tenggara","Flores, Alor, Lembata")],"DH":[P("East Nusa Tenggara","Timor")],
"DE":[P("Maluku")],"DG":[P("North Maluku")],"PA":[P("Papua")],"PB":[P("West Papua")],"PG":[P("Highland Papua","code introduced 2024")],"PS":[P("South Papua","code introduced 2024")],"PT":[P("Central Papua","code introduced 2024")],"PY":[P("Southwest Papua","code introduced 2024")]}
for k in pl:
    for e in pl[k]:
        assert e["admin1"] in N,(k,e)
codes=sorted(pl,key=lambda x:(-len(x),x))
pm={"_meta":{"kind":"plate","normalize":{"strip":" -·.","upper":True},"key_pattern":"^(?:"+"|".join(codes)+r")(?=\d{1,4}[A-Z]{0,3}$|$)",
"usage":"an Indonesian plate (B 1234 ABC, AB 1234 CD, DK 1 A) or just its leading letters (B, AB, DK); the 1-2 letters before the digits name the police registration area",
"note":"Prefix = the area where the vehicle was first registered, which follows the Dutch colonial residency borders, not today's provinces: one province has several prefixes (West Java: F, T, E, D, Z; East Java: AE, AG, S, W, L, M, N, P; South Sulawesi: DP, DW, DD), and B covers Jakarta plus Depok, Bekasi and Tangerang. Notes name the area each prefix covers. The suffix letters (1-3) are a registration series within the prefix (they do not carry place). Since the 2022 Papua splits the four new provinces got PG, PS, PT and PY (2024); older Papua cars keep PA/PB. Plate colour: black on white private since mid-2022 (earlier white on black), black on yellow public transport, white on red government, black on green free-trade zone Batam.",
"miss_note":"CD/CC (diplomatic/consular), police (POLRI), military (TNI) and government plates (red, numeric ministries) carry no location; non-motorised vehicle plates (SB, YB, YK, KS) are a different system; a prefix not in the table is a misread or a foreign plate (Malaysia, Timor-Leste)",
"source":["https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Indonesia","https://www.samsatkeliling.info/kode-plat-nomor-kendaraan-yang-berlaku-di-indonesia.html (cited by the Wikipedia article)"],"fetched":"2026-12-12","license":"Derived from Wikipedia, CC BY-SA 4.0","count":len(pl)},"entries":dict(sorted(pl.items()))}
json.dump(pm,open(R+'plates.json','w'),ensure_ascii=False,indent=1)
# area codes
T=open('/tmp/Telephone_numbers_in_Indonesia.w',encoding='utf-8').read().split('\n')
hdr={"Jakarta":"Jakarta","Banten":"Banten","West Java":"West Java","Central Java":"Central Java","Yogyakarta":"Yogyakarta","East Java":"East Java","Bali":"Bali","West Nusa Tenggara":"West Nusa Tenggara","East Nusa Tenggara":"East Nusa Tenggara","South East Sulawesi":"South East Sulawesi","South Sulawesi":"South Sulawesi","West Sulawesi":"West Sulawesi","Central Sulawesi":"Central Sulawesi","North Sulawesi":"North Sulawesi","Gorontalo":"Gorontalo","West Kalimantan":"West Kalimantan","Central Kalimantan":"Central Kalimantan","South Kalimantan":"South Kalimantan","East Kalimantan":"East Kalimantan","North Kalimantan":"North Kalimantan","Aceh":"Aceh","North Sumatra":"North Sumatra","West Sumatra":"West Sumatra","Riau":"Riau","Riau Islands":"Riau Islands","Jambi":"Jambi","South Sumatra":"South Sumatra","Bangka-Belitung":"Bangka-Belitung","Bengkulu":"Bengkulu","Lampung":"Lampung","Maluku":"Maluku","North Maluku":"North Maluku","West Papua":"West Papua","Southwest Papua":"Southwest Papua","Papua":"Papua","Highland Papua":"Highland Papua","Central Papua":"Central Papua","South Papua":"South Papua"}
A={};cur=None;started=False
def cl(s): return re.sub(r'\s+',' ',re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]',r'\1',s)).strip()
for l in T:
    if l.startswith('==Area 2'): started=True
    if l.startswith('==See also'): break
    if not started: continue
    m=re.match(r'===\s*(.+?)\s*===',l)
    if m: cur=hdr.get(m.group(1).strip()); continue
    m=re.match(r'\*(.+?)(?:—|\s--\s)\s*(0\d{2,3})\s*$',l)
    if m and cur:
        place=cl(m.group(1)); code=m.group(2)
        A.setdefault(code,[])
        A[code].append({"admin1":E[cur],"note":place})
bad=[k for k in A if k=='084']
ac={k:v for k,v in A.items()}
# collapse duplicates with same admin1 by joining notes
out={}
for k,v in ac.items():
    d={}
    for e in v: d.setdefault(e["admin1"],[]).append(e["note"])
    out[k]=[{"admin1":a,"note":"; ".join(n)} for a,n in d.items()]
am={"_meta":{"kind":"area-code","normalize":{"drop_prefix":["+62","0062"],"digits_only":True,"ensure_prefix":"0"},"key_pattern":r"^0[2-9]\d{1,2}","usage":"a landline with its area code (021 1234 5678, +62 274 123456, (0361) 123456) or just the code (021, 0274, 0361); 2-digit codes (021, 022, 024, 031) are the big cities",
"note":"Area codes start with 02-09 after the trunk 0; 2 digits (21 Jakarta, 22 Bandung, 24 Semarang, 31 Surabaya) and 3 digits elsewhere. The code names the town or regency where the line is issued; where a code lists several places they are in the note. Jakarta's 021 also covers Tangerang, Bekasi, Depok and parts of Bogor Regency (those are in Banten and Jawa Barat), so 021 appears under three provinces.",
"miss_note":"mobile numbers (08xx xxxx xxxx) have no area code; 0800 toll-free, 0804, 0807 and 0809 are non-geographic; a code not in the table is a misread or a very recent split",
"source":["https://en.wikipedia.org/wiki/Telephone_numbers_in_Indonesia"],"fetched":"2026-12-12","license":"Derived from Wikipedia, CC BY-SA 4.0","count":len(out)},"entries":dict(sorted(out.items()))}
json.dump(am,open(R+'area_codes.json','w'),ensure_ascii=False,indent=1)
print(len(out),len(pl))
