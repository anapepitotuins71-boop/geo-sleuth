import json,os,re
OUT='/home/user/orbis-terrae/skills/orbis-terrae/regions/ar'
os.makedirs(OUT+'/data',exist_ok=True)
FETCHED="2026-12-12"
def dump(p,o): open(OUT+'/'+p,'w',encoding='utf-8').write(json.dumps(o,ensure_ascii=False,indent=1)+"\n")
# name, ISO/plate letter, aliases
P=[("Buenos Aires","B",["Provincia de Buenos Aires","Buenos Aires Province","PBA"]),
("Catamarca","K",["Catamarca Province"]),("Chaco","H",["Provincia del Chaco"]),("Chubut","U",["Chubut Province"]),
("Ciudad Autónoma de Buenos Aires","C",["CABA","Capital Federal","Ciudad de Buenos Aires","Autonomous City of Buenos Aires","Buenos Aires City","Federal Capital"]),
("Córdoba","X",["Cordoba","Córdoba Province"]),("Corrientes","W",["Corrientes Province"]),("Entre Ríos","E",["Entre Rios"]),
("Formosa","P",["Formosa Province"]),("Jujuy","Y",["Jujuy Province"]),("La Pampa","L",["La Pampa Province"]),("La Rioja","F",["La Rioja Province"]),
("Mendoza","M",["Mendoza Province"]),("Misiones","N",["Misiones Province"]),("Neuquén","Q",["Neuquen"]),("Río Negro","R",["Rio Negro"]),
("Salta","A",["Salta Province"]),("San Juan","J",["San Juan Province"]),("San Luis","D",["San Luis Province"]),("Santa Cruz","Z",["Santa Cruz Province"]),
("Santa Fe","S",["Santa Fe Province"]),("Santiago del Estero","G",["Santiago del Estero Province"]),
("Tierra del Fuego","V",["Tierra del Fuego, Antártida e Islas del Atlántico Sur","Tierra del Fuego Province","Tierra del Fuego Antártida e Islas del Atlántico Sur"]),
("Tucumán","T",["Tucuman","Tucumán Province"])]
byl={l:n for n,l,_ in P}; byn={n:l for n,l,_ in P}
items=[{"name":n,"code":l,"level":4,"parent":"","aliases":a} for n,l,a in P]
dump('data/admin.json',{"_meta":{"source":["https://en.wikipedia.org/wiki/ISO_3166-2:AR (23 provinces + Ciudad Autónoma de Buenos Aires; codes are the one-letter plate/CPA letters)","https://en.wikipedia.org/wiki/Provinces_of_Argentina (24 first-level divisions; Buenos Aires Province has 135 partidos, other provinces 378 departments, Buenos Aires City 15 communes)","https://nominatim.openstreetmap.org (OSM boundaries: Ciudad Autónoma de Buenos Aires admin_level 4, Partido de La Plata admin_level 5, Departamento Capital (Córdoba) admin_level 5, Entre Ríos 4)"],
 "fetched":FETCHED,"license":"CC BY-SA 4.0 (Wikipedia) / ODbL (OpenStreetMap names)","count":len(items),
 "note":"Only the 24 first-level divisions are listed. Level 5 (partido / departamento) exists in OSM but is not tabulated here: no source for the ~513 names was read. OSM names the Tierra del Fuego province 'Tierra del Fuego' (longer official name kept as an alias)."},"items":items})

# -------- plates (1964/1972-1994): one letter
plate={}
for n,l,_ in P:
    plate[l]=[{"admin1":n}]
plate["C"][0]["note"]="Capital Federal: the city, not the province"
plate["B"][0]["note"]="Buenos Aires province, which did not include the capital (that was C)"
dump('data/plates.json',{"_meta":{"kind":"plate",
 "normalize":{"strip":" -·.","upper":True},
 "key_pattern":"^[A-Z](?=\\d{6,7}$|$)",
 "usage":"the first letter of a plate of the 1964/1972–1994 format (a letter then six digits, e.g. C 123456, B1234567) or just that letter (X)",
 "note":"Province where the vehicle was first registered, not where the photo was taken. Black plates with embossed white characters, one letter + six digits (a seventh digit appears above the letter for the million-plus series in Buenos Aires province and the capital). The letter is the same as the first letter of the CPA postal code and the ISO 3166-2:AR code. Plates were introduced from 1 June 1964 in the capital, 1965 in Greater Buenos Aires, 1967 in Mendoza, Neuquén and Salta, 1969 elsewhere, and this scheme was valid until 31 December 1994 (Mendoza switched on 1 December 1994).",
 "miss_note":"the 1995–2016 plates (AAA 000, three letters then three digits) and the Mercosur plates since 2016 (AB 123 CD) carry no province: miss. Letters R–X followed by two letters and three digits (e.g. RAA 000) were 1995 plates for older cars, not provinces; a plate with one letter and six digits whose letter is I or O is a misread",
 "source":["https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Argentina (1964–1994 provincial letters table, dates of the rollout, 1995 format)","https://en.wikipedia.org/wiki/ISO_3166-2:AR (the same letters as province codes)"],
 "fetched":FETCHED,"license":"Derived from Wikipedia, CC BY-SA 4.0","count":len(plate)},"entries":plate})

# -------- CPA
cpa={l:[{"admin1":n}] for n,l,_ in P}
dump('data/postal_codes.json',{"_meta":{"kind":"postal-code",
 "normalize":{"strip":" -","drop_prefix":["CPA","cpa"],"upper":True},
 "key_pattern":"^[A-Z](?=\\d{4}(?:[A-Z]{3})?$|$)",
 "usage":"a CPA (Código Postal Argentino: letter + 4 digits, optionally + 3 letters: C1425ABC, B1900, X5000) or just its first letter",
 "note":"The CPA's first letter is the province (the same letters as the pre-1995 plates and ISO 3166-2:AR); the four digits are the old postal code and show the town; the last three letters name a block side. Digit zones: 1 Buenos Aires city and northern Buenos Aires province; 2 Santa Fe; 3 north-east (Santa Fe, Entre Ríos, Chaco, Corrientes, Formosa, Misiones); 4 north-west (Jujuy, Salta, Tucumán, Catamarca, Santiago del Estero); 5 centre-west (Córdoba, La Rioja, San Juan, San Luis, Mendoza); 6 western Buenos Aires and La Pampa; 7 eastern, central and southern Buenos Aires; 8 southern Buenos Aires, Río Negro, Neuquén; 9 Chubut, Santa Cruz, Tierra del Fuego. The CPA is not mandatory and many signs and vans still print the old 4-digit code alone.",
 "miss_note":"a bare 4-digit code (the old postal code, 1958 system) carries no letter and does not map to a province in this table; the first digit still gives the zone above. Only the 24 letters listed are valid (I and O are not used): a letter outside them is a misread or a foreign code",
 "source":["https://en.wikipedia.org/wiki/Postal_codes_in_Argentina (CPA structure, first-letter rule, digit zones)","https://en.wikipedia.org/wiki/ISO_3166-2:AR (letters per province)"],
 "fetched":FETCHED,"license":"Derived from Wikipedia, CC BY-SA 4.0","count":len(cpa)},"entries":cpa})

# -------- area codes
A="""BA|220 Merlo;2202 González Catán;221 La Plata;2221 Magdalena;2223 Coronel Brandsen;2224 Glew;2225 Alejandro Korn;2226 Cañuelas;2227 Lobos;2229 Juan María Gutiérrez;223 Mar del Plata;2241 Chascomús;2242 Lezama;2243 General Belgrano;2244 Las Flores;2245 Dolores;2246 Santa Teresita;2252 San Clemente del Tuyú;2254 Pinamar;2255 Villa Gesell;2257 Mar de Ajó;2261 Lobería;2262 Necochea;2264 La Dulce;2265 Coronel Vidal;2266 Balcarce;2267 General Madariaga;2268 Maipú;2271 Monte;2272 Navarro;2273 Carmen de Areco;2274 Carlos Spegazzini;2281 Azul;2283 Tapalqué;2284 Olavarría;2285 Laprida;2286 General Lamadrid;2291 Miramar;2292 Benito Juárez;249 Tandil;2296 Ayacucho;2297 Rauch;2314 Bolívar;2316 Daireaux;2317 9 de Julio;2320 José C. Paz;230 Pilar;2323 Luján;2324 Mercedes;2325 San Andrés de Giles;2326 San Antonio de Areco;2337 América;2342 Bragado;2343 Norberto de la Riestra;2344 Saladillo;2345 25 de Mayo;2346 Chivilcoy;2352 Chacabuco;2353 General Arenales;2354 Juan B. Alberdi;2355 Lincoln;2356 General Pinto;2357 Carlos Tejedor;2358 Los Toldos;236 Junín;237 Moreno;2392 Trenque Lauquen;2393 Salazar;2394 Tres Lomas;2395 Carlos Casares;2396 Pehuajó;2473 Colón;2474 Salto;2475 Rojas;2477 Pergamino;2478 Arrecifes;291 Bahía Blanca;2921 Coronel Dorrego;2922 Coronel Pringles;2923 Pigüé;2924 Darregueira;2925 Villa Iris;2926 Coronel Suárez;2927 Médanos;2928 Pedro Luro;2929 Guaminí;2932 Punta Alta;2933 Huanguelén Sur;2935 Rivera;2936 Carhué;2982 Claromecó;2983 Tres Arroyos;3329 San Pedro;3388 General Villegas;3407 Ramallo;336 San Nicolás;3487 Zárate;348 Escobar;3489 Campana
MZ|261 Mendoza;2622 Tunuyán;263 San Martín;2624 Uspallata;2625 General Alvear;2626 La Paz;260 San Rafael
SJ|264 San Juan;2646 San Agustín del Valle Fértil;2647 Jáchal;2648 Barreal
SL|2651 Quines;266 San Luis;2655 La Toma;2656 Merlo;2657 Mercedes;2658 Buena Esperanza
TF|2901 Ushuaia;2964 Río Grande
SC|2902 28 de Noviembre;2962 San Julián;2963 Perito Moreno;2966 Río Gallegos
CH|2903 Río Mayo;280 Trelew;2945 Esquel;297 Comodoro Rivadavia
RN|2920 Viedma;2931 Río Colorado;2934 San Antonio Oeste;2940 Ingeniero Jacobacci;298 General Roca;294 San Carlos de Bariloche;2946 Choele Choel
NQ|2942 Zapala;2948 Chos Malal;2972 San Martín de los Andes;299 Neuquén
LP|2302 General Pico;2331 Realicó;2333 Winifreda;2334 Eduardo Castex;2335 Caleufú;2338 Victorica;2952 General Acha;2953 Macachín;2954 Santa Rosa
SF|3400 Villa Constitución;3401 El Trébol;3402 Arroyo Seco;3404 Gálvez;3405 San Javier;3406 San Jorge;3408 San Cristóbal;3409 Moisés Ville;341 Rosario;342 Santa Fe;3460 Santa Teresa;3462 Venado Tuerto;3464 Casilda;3465 Firmat;3466 Barrancas;3469 Acebal;3471 Cañada de Gómez;3476 San Lorenzo;3382 Rufino;3482 Reconquista;3483 Vera;3491 Ceres;3492 Rafaela;3493 Sunchales;3496 Esperanza;3497 Llambi Campbell;3498 Gobernador Crespo
ER|343 Paraná;3435 Nogoyá;3436 Victoria;3437 La Paz;3438 Alcaraz;3442 Concepción del Uruguay;3444 Gualeguay;3445 Rosario del Tala;3446 Gualeguaychú;3447 Colón;345 Concordia;3454 Federal;3455 Villaguay;3456 Chajarí;3458 San José de Feliciano
CB|351 Córdoba;3521 Deán Funes;3522 San Francisco del Chañar;3524 Villa del Totoral;3525 Jesús María;353 Villa María;3532 Oliva;3533 Las Varillas;3537 Bell Ville;3541 Villa Carlos Paz;3542 Salsacate;3543 Argüello;3544 Villa Dolores;3546 Santa Rosa de Calamuchita;3547 Alta Gracia;3548 La Falda;3549 Cruz del Eje;3562 Morteros;3563 Balnearia;3564 San Francisco;3571 Río Tercero;3572 Río Segundo;3573 Villa del Rosario;3574 Río Primero;3575 La Puerta;3576 Arroyito;358 Río Cuarto;3582 Coronel Moldes;3583 Vicuña Mackenna;3584 La Carlota;3585 Adelia María;2336 Huinca Renancó;3385 Laboulaye;3463 Canals;3467 Inriville;3468 Corral de Bustos;3472 Marcos Juárez
FO|3711 General Mosconi;3715 Las Lomitas;3716 Comandante Fontana;370 Formosa;3718 Clorinda
CC|3721 Charadai;362 Resistencia;3725 General José de San Martín;3731 Charata;364 Presidencia Roque Sáenz Peña;3734 Machagai;3735 Villa Ángela
MI|3741 Bernardo de Irigoyen;3743 Puerto Rico;3751 Eldorado;376 Posadas;3754 San Javier;3755 Oberá;3757 Puerto Iguazú;3758 Apóstoles
CR|3756 Santo Tomé;3772 Paso de los Libres;3773 Mercedes;3774 Curuzú Cuatiá;3775 Monte Caseros;3777 Goya;3781 Caá Catí;3782 Saladas;379 Corrientes;3786 Ituzaingó
TU|381 San Miguel de Tucumán;3861 Rapelli;3862 Trancas;3863 Monteros;3865 Concepción;3867 Tafí del Valle;3869 Ranchillos;3891 Monteagudo;3892 Amaicha del Valle;3894 Burruyacu
CA|3832 Recreo;383 San Fernando del Valle de Catamarca;3835 Andalgalá;3837 Tinogasta;3838 Santa María
LR|3821 Chepes;380 La Rioja;3825 Chilecito;3826 Chamical;3827 Aimogasta
SE|3841 Monte Quemado;3843 Quimilí;3844 Añatuya;3845 Villa San Martín;3846 Campo Gallo;385 Santiago del Estero;3854 Frías;3855 Suncho Corral;3856 Sumampa;3857 Bandera;3858 Termas de Río Hondo
SA|387 Salta;3868 Cafayate;3873 Tartagal;3876 Metán;3877 Las Lajitas;3878 Orán
JY|388 San Salvador de Jujuy;3888 San Pedro;3885 La Quiaca;3886 Libertador General San Martín;3887 Humahuaca"""
pm={"BA":"Buenos Aires","MZ":"Mendoza","SJ":"San Juan","SL":"San Luis","TF":"Tierra del Fuego","SC":"Santa Cruz","CH":"Chubut","RN":"Río Negro","NQ":"Neuquén","LP":"La Pampa","SF":"Santa Fe","ER":"Entre Ríos","CB":"Córdoba","FO":"Formosa","CC":"Chaco","MI":"Misiones","CR":"Corrientes","TU":"Tucumán","CA":"Catamarca","LR":"La Rioja","SE":"Santiago del Estero","SA":"Salta","JY":"Jujuy"}
ac={}
for line in A.split("\n"):
    ab,rest=line.split("|")
    for it in rest.split(";"):
        code,loc=it.split(" ",1)
        assert code not in ac,code
        row={"admin1":pm[ab],"note":loc}
        if loc in ("Rapelli","Ranchillos","Barrancas","Llambi Campbell","Alcaraz","Salazar","Lezama","Carlos Spegazzini","Santo Tomé","Caleufú","Charadai","América","La Dulce","Coronel Vidal","Santa Teresa","Moisés Ville"): row["unverified"]=True
        ac[code]=[row]
ac["11"]=[{"admin1":"Ciudad Autónoma de Buenos Aires","note":"AMBA (Área Metropolitana de Buenos Aires): the city and the surrounding conurbation"},
          {"admin1":"Buenos Aires","note":"AMBA: the partidos of Greater Buenos Aires around the capital"}]
assert all(k[0] in "123" for k in ac)
dump('data/area_codes.json',{"_meta":{"kind":"area-code",
 "normalize":{"strip":" ()-.","drop_prefix":["+549","00549","+54","0054","0"],"digits_only":True},
 "key_pattern":"^(?:11|[23]\\d{2,3})(?=\\d{6,8}$|\\d{0,8}$)",
 "usage":"an Argentine number with its area code (011 4321-0987, (0221) 456-7890, +54 9 351 …, 0261 15 …) or just the code (11, 221, 3834): 2 digits for Buenos Aires, 3 or 4 for the rest",
 "note":"Código de área (indicativo interurbano): 11 is the Buenos Aires metropolitan area (AMBA); everything else has 3 or 4 digits starting 2 or 3 (a 3-digit code means a larger city, a 4-digit code a town in that region). Landline subscribers write 0 + area code + number; mobile numbers add 15 after the code (0261 15 456-7890) and are written 9 + code + number in international form. Codes shown here were updated for the 21 cities whose codes changed in 2011–2012 (e.g. Posadas 3752→376, Bariloche 2944→294, Tandil 2293→249, Junín 2362→236, Pilar 2322→230, Escobar 3488→348, San Nicolás 3461→336, Corrientes 3783→379, Resistencia 3722→362, Formosa 3717→370, Catamarca 3833→383, La Rioja 3822→380, San Luis 2652→266, San Rafael 2627→260, San Martín MZ 2623→263, General Roca 2941→298, Trelew 2965→280, Bell Ville 3534→3537, Tartagal 3875→3873, San Pedro JY 3884→3888, Sáenz Peña 3732→364): old signs may still show the old code. The table holds the 298 codes found in the sources, not every ENACOM area, so a miss on a small-town code is possible. Province names were assigned by hand from the locality names; rows I was less sure of carry unverified: true.",
 "miss_note":"a code not in this selection (small localities are missing), a pre-1997 or pre-2011 code, 0800/0810 non-geographic numbers, or a misread. An area code covering a town near a provincial border may belong to the neighbouring province: check the town name",
 "source":["https://github.com/C2Call/C2Call-SDK (Pod/Assets/np-54.xml: Argentina numbering plan with area codes and localities, seen as a GitHub code-search result; license of that file unknown, only the numbering facts are used; provinces were assigned by hand from the locality names)","https://www.enacom.gob.ar/indicativos-interurbanos_p143 (ENACOM official list; only the first ten rows were readable: 11, 220, 2202, 221, 2221, 2223–2227, which match the table)","https://www.itu.int/dms_pub/itu-t/oth/02/02/T02020000090001PDFS.pdf (CNC notice listing the 21 area code changes of 2011–2012)","https://en.wikipedia.org/wiki/Telephone_numbers_in_Argentina (2-, 3- and 4-digit area codes, trunk code 0, mobile prefix 15)"],
 "fetched":FETCHED,"license":"Facts from the ENACOM numbering plan (Argentine regulator); the compiled table is derived data","count":len(ac)},"entries":ac})
print(len(ac))

region={"code":"AR","name":"Argentina","names":["Argentina","República Argentina","Argentine Republic","Argentinien","Argentine","AR"],
"status":"community","maintainers":["Michael"],"docs":["clues.md"],
"admin_levels":{"4":"admin1"},
"level_names":{"admin1":"provincia / Ciudad Autónoma de Buenos Aires (province, OSM admin_level 4; level 5 = departamento / partido exists in OSM but is not tabulated in this pack)"},
"name_suffixes":[],"admin_table":"data/admin.json",
"lookups":{"plate":{"file":"data/plates.json"},"area-code":{"file":"data/area_codes.json"},"postal-code":{"file":"data/postal_codes.json"}},
"services":{"poi":{"sources":"osm","country":"ar"},"street_view":"gsv.py",
 "datum":"POSGAR (Argentina's national frame, tied to WGS84 within about a metre): report WGS84 only. Older Argentine maps and cadastres may use Campo Inchauspe (shifted by tens to a couple of hundred metres): never mix the two"},
"tips":{
 "plate/area-code/calling-code":"the letter-prefixed CPA postal code (C1425ABC) names the province by its first letter; an old black plate with one letter and six digits (pre-1995) names the province of first registration; the area code (011, 0221, 0351 …) names the region → `clues.py lookup postal-code|plate|area-code <value> --country ar` + `board.py apply`; plates 1995–2016 (ABC 123) and Mercosur (AB 123 CD) carry no province",
 "terrain":"Argentina is mostly flat in the east and centre (pampas, Chaco, Mesopotamia) and mountainous only along the Andes: a flat horizon with a wide sky excludes Cuyo and the north-west; `terrain.py view` per candidate before street-level checks",
 "livery":"city buses → `revimg.py --query \"colectivo línea <ciudad>\" --text-engines bingintl`: in Buenos Aires every line has its own number and company colours (colectivos); in other cities the operator and livery differ by municipality; the black-and-yellow taxi is the capital's, so check the city before assuming",
 "municipal":"street-name signs (blue-and-white or green panels with the street name and the block number: Argentine addresses run in hundreds per block), bus-stop signs, ochavas (cut corners) and the plaza at the town centre → `gsv.py sheet --points` per candidate built-up area; one contact sheet per candidate",
 "network":"national routes are RN nn (Ruta Nacional; radials 1–9 leave Buenos Aires, RN 3 runs along the Atlantic coast, RN 40 along the Andes), provincial routes carry the province's own prefix; kilometre posts count from Buenos Aires for the radials → `osm.py route --ref <ID>`; then compare rivers and bridges at zoom 13 with `tiles.py fetch`",
 "phenology":"biome by region: humid pampas (Buenos Aires, Santa Fe, Córdoba east, Entre Ríos), Patagonian steppe (south), Andean Cuyo vineyards, Chaco forest (north), Yungas (north-west), Misiones jungle — see clues.md; vegetation with a month is weak evidence alone"}}
dump('region.json',region)
T=[]
def t(k,v,exp): T.append({"kind":k,"value":v,"expect":exp})
a=lambda s:{"admin1":s}
t("plate","C 123456",[a("Ciudad Autónoma de Buenos Aires")])
t("plate","B1234567",[a("Buenos Aires")])
t("plate","X-123456",[a("Córdoba")])
t("plate","A 000123",[a("Salta")])
t("plate","Q",[a("Neuquén")])
t("plate","V 98765",[a("Tierra del Fuego")]) if False else t("plate","V 098765",[a("Tierra del Fuego")])
t("plate","AB 123 CD",[])
t("plate","AAA 123",[])
t("plate","RAA 123",[])
t("plate","I 123456",[])
t("area-code","011 4321-0987",[a("Ciudad Autónoma de Buenos Aires"),a("Buenos Aires")])
t("area-code","(0221) 456-7890",[a("Buenos Aires")])
t("area-code","+54 9 351 456 7890",[a("Córdoba")])
t("area-code","0261 15 456-7890",[a("Mendoza")])
t("area-code","3834",[a("Catamarca")])
t("area-code","2944 41 2345",[a("Río Negro")])
t("area-code","0054 2302 123456",[a("La Pampa")])
t("area-code","2336",[a("Córdoba")])
t("area-code","0800 123 4567",[])
t("area-code","4321 0987",[])
t("postal-code","C1425ABC",[a("Ciudad Autónoma de Buenos Aires")])
t("postal-code","B1900",[a("Buenos Aires")])
t("postal-code","X5000",[a("Córdoba")])
t("postal-code","CPA Z9400",[a("Santa Cruz")])
t("postal-code","V 9410",[a("Tierra del Fuego")])
t("postal-code","S",[a("Santa Fe")])
t("postal-code","1425",[])
t("postal-code","I1234",[])
json.dump(T,open(OUT+'/tests.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
