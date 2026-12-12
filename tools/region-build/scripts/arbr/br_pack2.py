import json
OUT='/home/user/orbis-terrae/skills/orbis-terrae/regions/br'
def dump(p,o): open(OUT+'/'+p,'w',encoding='utf-8').write(json.dumps(o,ensure_ascii=False,indent=1)+"\n")
region={"code":"BR","name":"Brazil","names":["Brazil","Brasil","República Federativa do Brasil","Federative Republic of Brazil","Brésil","Brasilien","BR"],
"status":"community","maintainers":["Michael"],"docs":["clues.md"],
"admin_levels":{"4":"admin1","8":"admin2"},
"level_names":{"admin1":"estado / Distrito Federal (state, OSM admin_level 4)","admin2":"município (municipality, OSM admin_level 8; this pack lists only the state capitals)"},
"name_suffixes":[],"admin_table":"data/admin.json",
"lookups":{"plate":{"file":"data/plates.json"},"area-code":{"file":"data/area_codes.json"},"postal-code":{"file":"data/postal_codes.json"}},
"services":{"poi":{"sources":"osm","country":"br"},"street_view":"gsv.py",
 "datum":"SIRGAS 2000, official in Brazil since 2005 and within about 1 m of WGS84: report WGS84 only. Older Brazilian maps and cadastres may be in SAD 69 or Córrego Alegre (shifted by tens of metres): never mix the two"},
"tips":{
 "plate/area-code/calling-code":"CEP (shop signs, delivery vans, ads, invoices), DDD in parentheses on a sign or van, or the three letters of a plate (grey ABC-1234 or Mercosur ABC1D23) → `clues.py lookup postal-code|area-code|plate <value> --country br` + `board.py apply`; the CEP names the state exactly, the DDD names a state or part of one, the plate letters name the state of FIRST registration only",
 "terrain":"coast vs plateau vs floodplain: Brazilian state capitals sit on very different terrain (Salvador's two levels, Belo Horizonte's hills, flat Goiânia/Brasília plateau) → `terrain.py view` per candidate before street-level checks",
 "livery":"city buses → `revimg.py --query \"ônibus <cidade>\" --text-engines bingintl` per candidate city: each city's concession has its own livery and many have colour-coded tiers (Curitiba); taxis are white in most cities with a city-specific stripe or roof sign, so check the prefeitura's taxi regulation",
 "municipal":"the old grey plate carries the municipality and state initials in a band above the letters → read it first; then street-name plates (each prefeitura has its own design: Rua/Avenida/Travessa), bus stops and bollards → `gsv.py sheet --points` per candidate built-up area",
 "network":"federal roads are BR-nnn (number tells direction: 0xx radial from Brasília, 1xx north–south, 2xx east–west, 3xx diagonal, 4xx connectors), state roads carry the state's UF prefix (SP-280, MG-010, PR-323) → `osm.py route --ref <ID>`; then compare river bridges at zoom 13 with `tiles.py fetch`",
 "phenology":"biome by region: Amazon forest (north), caatinga thorn scrub (interior northeast), cerrado savanna (centre), pantanal wetland (Mato Grosso do Sul), Atlantic forest (coast), araucaria pine and campos (south) — see clues.md; vegetation with a month is weak evidence alone"}}
dump('region.json',region)
T=[]
def t(k,v,exp): T.append({"kind":k,"value":v,"expect":exp})
def a(s,**kw): return dict(admin1=s,**kw)
t("plate","ABC-1234",[a("Paraná")])
t("plate","BFA 1234",[a("São Paulo")])
t("plate","BRA2E19",[a("São Paulo")] if False else [{"admin1":"São Paulo"}]) if False else None
t("plate","BRA2E19",[a("São Paulo")])
t("plate","PUA-0000",[a("Minas Gerais")])
t("plate","RIO2A18",[a("Rio de Janeiro")])
t("plate","QKM",[a("Tocantins")])
t("plate","SAV 0A01",[a("São Paulo"),a("Ceará")])
t("plate","MOX-1234",[a("Espírito Santo")])
t("plate","NEI1234",[a("Amapá")])
t("plate","UKR1234",[])
t("plate","TQG1234",[])
t("plate","1234",[])
t("plate","CD 1234",[])
t("area-code","(11) 98765-4321",[a("São Paulo")])
t("area-code","+55 21 2345-6789",[a("Rio de Janeiro")])
t("area-code","0xx 51 3333-1234".replace("0xx ","0"),[a("Rio Grande do Sul")])
t("area-code","61",[a("Distrito Federal"),a("Goiás")])
t("area-code","42 3522-0000",[a("Paraná"),a("Santa Catarina")])
t("area-code","24 2222-3333",[a("Rio de Janeiro"),a("Minas Gerais")])
t("area-code","89",[a("Piauí"),a("Maranhão")])
t("area-code","55",[a("Rio Grande do Sul")])
t("area-code","0800 123 4567",[])
t("area-code","+55 36 3333-4444",[])
t("area-code","10",[])
t("postal-code","29145-586",[a("Espírito Santo")])
t("postal-code","CEP 01310-100",[a("São Paulo")])
t("postal-code","20040-020",[a("Rio de Janeiro")])
t("postal-code","70040-010",[a("Distrito Federal")])
t("postal-code","72900-000",[a("Goiás")])
t("postal-code","76801-000",[a("Rondônia")])
t("postal-code","78910000",[a("Rondônia")])
t("postal-code","69310-000",[a("Roraima")])
t("postal-code","69010-000",[a("Amazonas")])
t("postal-code","90010",[a("Rio Grande do Sul")])
t("postal-code","80",[a("Paraná")])
t("postal-code","00100-000",[])
t("postal-code","1234",[])
json.dump(T,open(OUT+'/tests.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
