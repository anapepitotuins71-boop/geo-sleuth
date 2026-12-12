import csv,json,re,os,sys,collections
sys.path.insert(0,'/tmp/w')
from pl_spec import UNITS,D
import pl_post as P
OUT='/home/user/orbis-terrae/skills/orbis-terrae/regions/pl'
os.makedirs(OUT+'/data',exist_ok=True)
FETCHED="2026-12-12"
V=json.load(open('pl_verify.json'))
def woj_name(w): return 'województwo '+w
def unit_osm(w,name,typ):
    v=V[f"{w}|{name}"]['osm']
    if not v: raise KeyError((w,name))
    return v
UD={ (u[0],u[1]):u for u in UNITS}
# ---- plates
UNVER={'CCE','CCM','STR','STN','ITR','ITN'}
entries={}
for (w,n),u in UD.items():
    woj,name,typ,codes,wl,pl=u
    for c in codes:
        e={"admin1":woj_name(w),"admin2":unit_osm(w,name,typ)}
        notes=[]
        main=wl[0]
        if c[0]!=main:
            notes.append(f"second voivodeship letter '{c[0]}' (voivodeship's main letter is '{main}'); introduced from 2022 once the first pool of a busy voivodeship runs out, so a plate with it is recent")
            if c[0]=='M': notes.append("letter M for Greater Poland was reserved and reported as not yet issued")
        if name=='m.st. Warszawa': notes.append('the second letter names a Warsaw district; several districts share some letters')
        if name=='wołomiński' and c.endswith('V') and len(c)==2: pass
        if c[1:] in('CE','CM') and w=='kujawsko-pomorskie' or (c[1:] in('TR','TN') and w=='śląskie'):
            e['unverified']=True; notes.append('extra code for an exhausted pool reported in a 2026 transcription of the regulation; not confirmed in an official text')
        if notes: e['note']='; '.join(notes)
        entries.setdefault(c,[]).append(e)
codes=sorted(entries,key=lambda c:(-len(c),c))
plate_meta={
 "kind":"plate",
 "normalize":{"strip":" -·.","upper":True},
 "key_pattern":"^(?:"+"|".join(re.escape(c) for c in codes)+")(?=\\d|$)",
 "usage":"the district letters of a current Polish plate with or without the number (WA 12345, KR 1AB23, DBL 4567) or only the letters (WA, DBL); plates 2000+ have 2–3 letters, the first is the voivodeship",
 "note":"Plates issued since 2000 start with a code of 2–3 letters: the first letter names the voivodeship, the next one (cities with powiat rights) or two (land powiats) the powiat. It names where the car was registered, not where the photo was taken. Since 2022 seven busy voivodeships get a second leading letter (V Lower Silesia, J Lesser Poland, A Masovia, Y Subcarpathia, X Pomerania, I Silesia, M Greater Poland) once the first pool is full, so those codes are recent. Plates before 2000 (white on black, three letters coding the 49 old voivodeships, Warsaw for example WA, WS or WI followed by more) are not in this table and remain valid until the car is resold. Warsaw uses a W/A plus district letter (WA…WY, AA…).",
 "miss_note":"a plate that starts with a digit or has a single letter first (diplomatic W+digits, police HP, border guard HW, military U?, dealer, research ...B, individual plates with a P in the middle), a pre-2000 code, or a misread letter; two-letter codes that look right but are missing may be a code issued after this table's date",
 "source":["https://github.com/gdr-aislop/polskie-tablice-rejestracyjne (app/src/main/assets/plates.json, a transcription of the Ministry of Infrastructure regulation annex via https://samorzad.pap.pl/sites/default/files/2024-01/wyr%C3%B3%C5%BCniki-powiaty.pdf; the file's 2026 additions are flagged unverified here)",
           "https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Poland (format, old formats, the 2022 extra leading letters V J A Y X I M)",
           "https://www.autocentrum.pl/newsy/nowe-tablice-rejestracyjne-w-polsce-sprawdz-co-zmienilo-sie-w-twoim-wojewodztwie/ (2026 report that the new first letters A M X V J Y I are being introduced gradually)"],
 "fetched":FETCHED,
 "license":"Facts from a Polish regulation (official legal texts are not protected by copyright, art. 4 of the Polish copyright act); transcription file has no license; Wikipedia CC BY-SA 4.0",
}
plate_meta['count']=len(entries)
json.dump({"_meta":plate_meta,"entries":dict(sorted(entries.items()))},open(OUT+'/data/plates.json','w'),ensure_ascii=False,indent=1)
print('plates',len(entries))
# ---- admin
WOJ_ENG={'dolnośląskie':['Lower Silesian Voivodeship','Lower Silesia','Dolnośląskie'],'kujawsko-pomorskie':['Kuyavian-Pomeranian Voivodeship','Kuyavia-Pomerania'],'lubelskie':['Lublin Voivodeship'],'lubuskie':['Lubusz Voivodeship'],'łódzkie':['Łódź Voivodeship'],'małopolskie':['Lesser Poland Voivodeship','Lesser Poland','Małopolska'],'mazowieckie':['Masovian Voivodeship','Masovia','Mazowsze'],'opolskie':['Opole Voivodeship'],'podkarpackie':['Subcarpathian Voivodeship','Subcarpathia','Podkarpacie'],'podlaskie':['Podlaskie Voivodeship','Podlasie'],'pomorskie':['Pomeranian Voivodeship','Pomerania','Pomorze'],'śląskie':['Silesian Voivodeship','Silesia','Śląsk'],'świętokrzyskie':['Świętokrzyskie Voivodeship','Holy Cross Voivodeship'],'warmińsko-mazurskie':['Warmian-Masurian Voivodeship','Warmia-Masuria','Warmia and Masuria'],'wielkopolskie':['Greater Poland Voivodeship','Greater Poland','Wielkopolska'],'zachodniopomorskie':['West Pomeranian Voivodeship','West Pomerania']}
WOJ_CODE={'dolnośląskie':'02','kujawsko-pomorskie':'04','lubelskie':'06','lubuskie':'08','łódzkie':'10','małopolskie':'12','mazowieckie':'14','opolskie':'16','podkarpackie':'18','podlaskie':'20','pomorskie':'22','śląskie':'24','świętokrzyskie':'26','warmińsko-mazurskie':'28','wielkopolskie':'30','zachodniopomorskie':'32'}
MAN={('dolnośląskie','0204'):'górowski',('dolnośląskie','0206'):'karkonoski',('dolnośląskie','0212'):'lwówecki',('dolnośląskie','0218'):'średzki',('mazowieckie','1432'):'warszawski zachodni',('mazowieckie','1465'):'m.st. Warszawa'}
umap,bad=P.build_map()
for k,adj in MAN.items():
    cand=[u for u in UNITS if u[0]==k[0] and u[1]==adj]
    assert len(cand)==1,(k,adj)
    umap[k]=cand[0]
code_of={ (u[0],u[1]):c for (w,c),u in umap.items() for _ in [0] for u in [u] }
items=[]
for w in sorted(WOJ_CODE,key=lambda x:WOJ_CODE[x]):
    items.append({"name":V['WOJ|'+w][0],"code":WOJ_CODE[w],"level":4,"parent":"","aliases":[w]+WOJ_ENG[w]})
for (w,n),u in UD.items():
    name=unit_osm(w,n,u[2])
    al=[]
    if u[2]=='powiat':
        al=[n,'powiat '+n.title() if False else 'Powiat '+n]
    else:
        al=['powiat '+n,'Powiat '+n,'miasto '+n]
        if n=='m.st. Warszawa': al+=['Warszawa','Warsaw','miasto stołeczne Warszawa']
    al=[a for a in dict.fromkeys(al) if a!=name]
    it={"name":name,"code":code_of.get((w,n),""),"level":6,"parent":V['WOJ|'+w][0]}
    if al: it["aliases"]=al
    items.append(it)
admin_meta={"source":["https://github.com/gdr-aislop/polskie-tablice-rejestracyjne (list of the 380 powiats: 314 land, 66 cities with powiat rights)","https://nominatim.openstreetmap.org (OSM boundary=administrative place_rank 8 and 12; `name` spelling checked 2026-12-12)","https://github.com/zauberware/postal-codes-json-xml-csv (GeoNames data/PL.zip; TERYT codes used as `code`)"],"fetched":FETCHED,"license":"ODbL (OpenStreetMap names) / CC BY 4.0 (GeoNames codes)","count":len(items)}
json.dump({"_meta":admin_meta,"items":items},open(OUT+'/data/admin.json','w'),ensure_ascii=False,indent=1)
print('admin',len(items))
# ---- postal
rows=P.load()
by2=collections.defaultdict(lambda: collections.defaultdict(set)); by3=collections.defaultdict(lambda: collections.defaultdict(set))
for x in rows:
    z=x['zipcode'].replace('-','')
    if len(z)!=5: continue
    w=P.WOJ_EN.get(x['state'])
    if not w: continue
    u=umap.get((w,x['province_code']))
    by2[z[:2]][w].add(z)
    if u: by3[z[:3]][(w,u[1],u[2])].add(z)
    else: by3[z[:3]][(w,None,None)].add(z)
pe={}
for p2,d in sorted(by2.items()):
    ws=[w for w,s in sorted(d.items(),key=lambda t:-len(t[1])) if len(s)>=4 or len(d)==1]
    pe[p2]=[{"admin1":V['WOJ|'+w][0],**({"note":f"{len(d[w])} postcodes in this voivodeship"} if len(ws)>1 else {})} for w in ws]
for p3,d in sorted(by3.items()):
    items3=sorted(d.items(),key=lambda t:-len(t[1]))
    top=len(items3[0][1])
    keep=[k for k,s in items3 if (len(s)>=max(2,0.15*top) or len(items3)==1) and k[1]]
    if not keep: continue
    if len(keep)>5:
        ws=[]
        for k in keep:
            if k[0] not in ws: ws.append(k[0])
        pe[p3]=[{"admin1":V['WOJ|'+w][0]} for w in ws]
    else:
        pe[p3]=[{"admin1":V['WOJ|'+w][0],"admin2":unit_osm(w,n,typ)} for w,n,typ in keep]
post_meta={"kind":"postal-code","normalize":{"strip":" -","drop_prefix":["PL","PL-"],"digits_only":True},"key_pattern":"^(?:\\d{5}|\\d{2,3})$",
 "usage":"a Polish kod pocztowy (00-950, 30-001, PL-31-123) or its first 2–3 digits",
 "note":"Format XX-XXX. The first digit is a big region, the first two digits already name the voivodeship or two to three of them (e.g. 26 covers Mazovia, Świętokrzyskie and Łódź); the three-digit prefixes also name the powiats where at least two postcodes fall (up to five). Derived from GeoNames postcode places (place → powiat); the voivodeship list for a two-digit key drops voivodeships with fewer than four postcodes.",
 "miss_note":"not 5 digits (or 2–3 for a prefix): a foreign code, a phone number, or a plate",
 "source":["https://github.com/zauberware/postal-codes-json-xml-csv (data/PL.zip, GeoNames postal codes, last update 2026-11-10)","https://download.geonames.org/export/zip/ (original data)"],
 "fetched":FETCHED,"license":"CC BY 4.0 (GeoNames); powiat names mapped by hand"}
post_meta['count']=len(pe)
json.dump({"_meta":post_meta,"entries":pe},open(OUT+'/data/postal_codes.json','w'),ensure_ascii=False,indent=1)
print('postal',len(pe))
# ---- area codes (Wikipedia: Telephone numbers in Poland)
AREA={'12':('małopolskie','Kraków'),'13':('podkarpackie','Krosno'),'14':('małopolskie','Tarnów'),'15':('podkarpackie','Tarnobrzeg'),'16':('podkarpackie','Przemyśl'),'17':('podkarpackie','Rzeszów'),'18':('małopolskie','Nowy Sącz'),
'22':('mazowieckie','m.st. Warszawa'),'23':('mazowieckie','ciechanowski'),'24':('mazowieckie','Płock'),'25':('mazowieckie','Siedlce'),'29':('mazowieckie','Ostrołęka'),
'32':('śląskie','Katowice'),'33':('śląskie','Bielsko-Biała'),'34':('śląskie','Częstochowa'),'41':('świętokrzyskie','Kielce'),'42':('łódzkie','Łódź'),'43':('łódzkie','sieradzki'),'44':('łódzkie','Piotrków Trybunalski'),'46':('łódzkie','Skierniewice'),'48':('mazowieckie','Radom'),
'52':('kujawsko-pomorskie','Bydgoszcz'),'54':('kujawsko-pomorskie','Włocławek'),'55':('warmińsko-mazurskie','Elbląg'),'56':('kujawsko-pomorskie','Toruń'),'58':('pomorskie','Gdańsk'),'59':('pomorskie','Słupsk'),
'61':('wielkopolskie','Poznań'),'62':('wielkopolskie','Kalisz'),'63':('wielkopolskie','Konin'),'65':('wielkopolskie','Leszno'),'67':('wielkopolskie','pilski'),'68':('lubuskie','Zielona Góra'),
'71':('dolnośląskie','Wrocław'),'74':('dolnośląskie','Wałbrzych'),'75':('dolnośląskie','Jelenia Góra'),'76':('dolnośląskie','Legnica'),'77':('opolskie','Opole'),
'81':('lubelskie','Lublin'),'82':('lubelskie','Chełm'),'83':('lubelskie','Biała Podlaska'),'84':('lubelskie','Zamość'),'85':('podlaskie','Białystok'),'86':('podlaskie','Łomża'),'87':('podlaskie','Suwałki'),'89':('warmińsko-mazurskie','Olsztyn'),
'91':('zachodniopomorskie','Szczecin'),'94':('zachodniopomorskie','Koszalin'),'95':('lubuskie','Gorzów Wielkopolski')}
# the seats of 23, 43, 67: Ciechanów, Sieradz, Piła are seats of land powiats, mapped to the powiat of the seat
ae={}
for k,(w,n) in AREA.items():
    cand=[u for u in UNITS if u[0]==w and u[1]==n]
    assert len(cand)==1,(k,w,n)
    ae[k]=[{"admin1":V['WOJ|'+w][0],"admin2":unit_osm(w,n,cand[0][2]),"note":"zone named after the old voivodeship seat; it also covers surrounding powiats and, at old voivodeship borders, parts of neighbouring voivodeships"}]
area_meta={"kind":"area-code","normalize":{"drop_prefix":["+48","0048"],"digits_only":True},"key_pattern":"^(?:"+"|".join(sorted(AREA))+")\\d*$",
 "usage":"a Polish landline (22 123 45 67, +48 12 345 67 89, (58) 123-45-67) or only its two-digit prefix (22, 12)",
 "note":"Poland has 9-digit numbers with the 2-digit strefa numeracyjna as their first digits (closed numbering since 30 Sept 2009, per Wikipedia); the zones follow the 49 voivodeships of 1975–1998 and are named after their seat, so a zone covers more than the seat's powiat and does not follow today's 16 voivodeships exactly. Number portability and VoIP blur it. 26 (Ministry of Defence) and 47 (Ministry of the Interior) are not geographic and left out.",
 "miss_note":"mobile numbers start with 45x, 50x, 51x, 53x, 57x, 60x, 66x, 69x, 72x, 73x, 78x, 79x, 88x; 80x, 70x and 30x lines are non-geographic",
 "source":["https://en.wikipedia.org/wiki/Telephone_numbers_in_Poland (the 50 two-digit zones and their seats, mobile prefixes)"],
 "fetched":FETCHED,"license":"CC BY-SA 4.0 (Wikipedia); powiat assignment hand-made","count":len(ae)}
json.dump({"_meta":area_meta,"entries":ae},open(OUT+'/data/area_codes.json','w'),ensure_ascii=False,indent=1)
print('area',len(ae))
