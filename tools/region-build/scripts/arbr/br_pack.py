import json,os,re
exec(open('br_build.py').read().split("entries={}")[0])   # reuse parsing + helpers (rows, cover, n3)
OUT='/home/user/orbis-terrae/skills/orbis-terrae/regions/br'
os.makedirs(OUT+'/data',exist_ok=True)
FETCHED="2026-12-12"
def dump(p,o): open(OUT+'/'+p,'w',encoding='utf-8').write(json.dumps(o,ensure_ascii=False,indent=1)+"\n")

# ---------------- admin
states=[("Acre","AC",["Estado do Acre"]),("Alagoas","AL",[]),("Amapá","AP",["Amapa"]),("Amazonas","AM",[]),("Bahia","BA",[]),
("Ceará","CE",["Ceara"]),("Distrito Federal","DF",["Federal District","Brasília","Brasilia"]),("Espírito Santo","ES",["Espirito Santo"]),
("Goiás","GO",["Goias"]),("Maranhão","MA",["Maranhao"]),("Mato Grosso","MT",[]),("Mato Grosso do Sul","MS",[]),("Minas Gerais","MG",[]),
("Pará","PA",["Para"]),("Paraíba","PB",["Paraiba"]),("Paraná","PR",["Parana"]),("Pernambuco","PE",[]),("Piauí","PI",["Piaui"]),
("Rio de Janeiro","RJ",["Rio de Janeiro (state)"]),("Rio Grande do Norte","RN",[]),("Rio Grande do Sul","RS",[]),("Rondônia","RO",["Rondonia"]),
("Roraima","RR",[]),("Santa Catarina","SC",[]),("São Paulo","SP",["Sao Paulo","São Paulo (state)"]),("Sergipe","SE",[]),("Tocantins","TO",[])]
caps={"AC":"Rio Branco","AL":"Maceió","AP":"Macapá","AM":"Manaus","BA":"Salvador","CE":"Fortaleza","ES":"Vitória","GO":"Goiânia","MA":"São Luís",
"MT":"Cuiabá","MS":"Campo Grande","MG":"Belo Horizonte","PA":"Belém","PB":"João Pessoa","PR":"Curitiba","PE":"Recife","PI":"Teresina","RJ":"Rio de Janeiro",
"RN":"Natal","RS":"Porto Alegre","RO":"Porto Velho","RR":"Boa Vista","SC":"Florianópolis","SP":"São Paulo","SE":"Aracaju","TO":"Palmas"}
sname={u:n for n,u,_ in states}
items=[]
for n,u,al in states:
    it={"name":n,"code":u,"level":4,"parent":""}
    if al: it["aliases"]=al
    items.append(it)
for u,c in caps.items():
    items.append({"name":c,"code":"cap-"+u,"level":8,"parent":sname[u],"aliases":[]} )
for it in items:
    if not it.get("aliases"): it.pop("aliases",None)
dump('data/admin.json',{"_meta":{"source":["https://en.wikipedia.org/wiki/Federative_units_of_Brazil (26 states + Federal District; codes are the two-letter UF abbreviations, the same as ISO 3166-2:BR)","https://www.openstreetmap.org (boundary=administrative: admin_level=4 federative units, admin_level=8 municipalities; the OSM wiki lists level 4 as 'Unidades Federativas'; names spelled as OSM's name tag, checked against Nominatim for the Federal District)"],
 "fetched":FETCHED,"license":"CC BY-SA 4.0 (Wikipedia) / ODbL (OpenStreetMap names)","count":len(items),
 "note":"Level 8 holds only the 26 state capitals (Brasília is part of the Distrito Federal, which has no municipalities); the other ~5,500 municipalities are left to OSM."},"items":items})

# ---------------- plates
entries={}
mm=lambda s:f"{s[:4]}-{s[4:]}"
for rng,state,seq,since in rows:
    parts=re.split(r' (?:to|a) ',rng)
    if parts[0].startswith('SAV'): continue
    lo=n3(parts[0]); hi=n3(parts[1]) if len(parts)>1 else lo
    label=f"{parts[0]}–{parts[1]}" if len(parts)>1 else parts[0]
    for k in cover(lo,hi):
        entries.setdefault(k,[]).append({"admin1":state,"note":f"{label}, allocation no. {seq.replace('.ª','')}, issued since {mm(since)}"})
entries['SAV']=[{"admin1":"São Paulo","note":"SAV0A01–SAV1A00 only (Mercosur-format numbers; issued since 2009-09)"},
                {"admin1":"Ceará","note":"SAV1A01–SAV9J99 (SAV1A01–SBV allocated 2021-12)"}]
entries=dict(sorted(entries.items()))
dump('data/plates.json',{"_meta":{"kind":"plate",
 "normalize":{"strip":" -·.","upper":True},
 "key_pattern":"^(?:[A-Z]{3}(?=\\d[A-Z0-9]\\d{2}$)|[A-Z]{1,3}$)",
 "usage":"the letters of a Brazilian plate (ABC-1234 grey 1990–2018 or ABC1D23 Mercosur, both give the same three letters): type the whole plate or only its first three letters",
 "note":"The three letters name the state where the vehicle was FIRST registered: Brazil's sequences are allocated to states in ranges (e.g. AAA–BEZ Paraná, BFA–GKI São Paulo) and each range is listed here by the shortest prefixes that cover it exactly. Mercosur plates (ABC1D23, since September 2018, all states by January 2020) keep the same three-letter state ranges for new cars and replace the 5th character of an old plate by a letter (0→A … 9→J), so the letters still show the original state. The municipality printed in the band above the old grey plate (and no municipality on Mercosur plates) is where the car is registered NOW, which can differ. Notes give the range, its allocation number for that state and the month it started being issued (a lower bound for the car's first registration date). The lookup may add 'only X matched' when the key is shorter than three letters: ignore it, the shorter key covers the whole block.",
 "miss_note":"letters in an unallocated range (TQF–TQN, TVE–TVJ, TWL–TWX, UGW–UHI, UIJ–UIU and UKR–ZZZ were still unallocated in January 2026), a misread plate, or a special plate: diplomatic CD/CC, official, collector or manufacturer plates do not follow the state ranges; pre-1990 plates (yellow, state-prefixed) and vanity combinations are not covered",
 "source":["https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Brazil (table 'Vertical distribution of sequences in alphabetical order', up to date as of January 2026; Mercosur conversion rule; colours)","https://g1.globo.com/carros/noticia/placas-de-veiculos-no-padrao-mercosul-comecam-a-valer-em-1-de-setembro-de-2018.ghtml (Mercosur start date, cited by the Wikipedia article; not opened)"],
 "fetched":FETCHED,"license":"Derived from Wikipedia, CC BY-SA 4.0","count":len(entries)},"entries":entries})

# ---------------- area codes (DDD)
S=sname
def e(st,note=None):
    d={"admin1":S[st]}
    if note: d["admin2"]=None
    return d
def r(st,note=None):
    d={"admin1":S[st]}
    if note: d["note"]=note
    return d
ddd={
"11":[r("SP","Greater São Paulo (metropolitan area)")],
"12":[r("SP","Vale do Paraíba and northern coast (São José dos Campos, Taubaté, Ubatuba)")],
"13":[r("SP","Baixada Santista and southern coast (Santos, Registro, Itanhaém)")],
"14":[r("SP","Central (Bauru, Marília, Botucatu)")],
"15":[r("SP","Southwest (Sorocaba, Itapetininga)")],
"16":[r("SP","Northeast (Ribeirão Preto, Franca, São Carlos)")],
"17":[r("SP","Northwest (São José do Rio Preto, Catanduva, Barretos)")],
"18":[r("SP","West (Presidente Prudente, Araçatuba)")],
"19":[r("SP","Central-south (Campinas, Piracicaba, Limeira)")],
"21":[r("RJ","Greater Rio de Janeiro and Teresópolis")],
"22":[r("RJ","East and north (Campos dos Goytacazes, Cabo Frio, Nova Friburgo)")],
"24":[r("RJ","West (Petrópolis, Volta Redonda, Angra dos Reis)"),r("MG","only the border villages of Maringá (Bocaina de Minas) and Porto das Flores (Belmiro Braga), which use the Rio de Janeiro code")],
"27":[r("ES","Central and north (Vitória, Linhares, Colatina)")],
"28":[r("ES","South (Cachoeiro de Itapemirim, Castelo)")],
"31":[r("MG","Central (Greater Belo Horizonte, Sete Lagoas, Ipatinga)")],
"32":[r("MG","Southeast (Juiz de Fora, Muriaé, Barbacena)")],
"33":[r("MG","East and northeast (Governador Valadares, Teófilo Otoni)")],
"34":[r("MG","West (Uberlândia, Uberaba, Patos de Minas)")],
"35":[r("MG","Southwest (Poços de Caldas, Varginha, Pouso Alegre)")],
"37":[r("MG","Central-west (Divinópolis)")],
"38":[r("MG","North (Montes Claros, Diamantina; since a split from 61 also Unaí and Paracatu)")],
"41":[r("PR","Greater Curitiba and coast (Paranaguá)")],
"42":[r("PR","Central-south (Ponta Grossa, Guarapuava)"),r("SC","only Porto União, which shares the code with União da Vitória (PR)")],
"43":[r("PR","Northeast (Londrina, Apucarana)")],
"44":[r("PR","Northwest (Maringá, Umuarama)")],
"45":[r("PR","West (Foz do Iguaçu, Cascavel)")],
"46":[r("PR","Southwest (Francisco Beltrão, Pato Branco)")],
"47":[r("SC","Northeast (Joinville, Blumenau, Itajaí)")],
"48":[r("SC","Greater Florianópolis and south (Criciúma, Tubarão)"),r("PR","only Rio Negro, which shares the code with Mafra (SC)")],
"49":[r("SC","Central and west (Lages, Chapecó)"),r("PR","only Barracão, which shares the code with Dionísio Cerqueira (SC)")],
"51":[r("RS","Greater Porto Alegre, central-south (Santa Cruz do Sul) and north coast (Torres)")],
"53":[r("RS","South (Pelotas, Rio Grande, Bagé)")],
"54":[r("RS","North (Caxias do Sul, Passo Fundo)")],
"55":[r("RS","Central, west and northwest (Santa Maria, Uruguaiana, Ijuí)")],
"61":[r("DF","entire Distrito Federal (Brasília)"),r("GO","the area around Brasília: Formosa, Valparaíso de Goiás, Luziânia and neighbours")],
"62":[r("GO","Central and north (Greater Goiânia, Anápolis)")],
"63":[r("TO","entire state (Palmas)")],
"64":[r("GO","South and west (Rio Verde, Itumbiara, Catalão)")],
"65":[r("MT","Southwest (Cuiabá, Cáceres)")],
"66":[r("MT","East and north (Rondonópolis, Sinop)")],
"67":[r("MS","entire state (Campo Grande)")],
"68":[r("AC","entire state (Rio Branco)")],
"69":[r("RO","entire state (Porto Velho)")],
"71":[r("BA","Greater Salvador")],
"73":[r("BA","South (Ilhéus, Itabuna, Porto Seguro, Jequié)")],
"74":[r("BA","Northwest (Juazeiro)")],
"75":[r("BA","Northeast (Feira de Santana)")],
"77":[r("BA","Southwest and west (Vitória da Conquista, Barreiras)")],
"79":[r("SE","entire state (Aracaju)")],
"81":[r("PE","East (Greater Recife, Caruaru, Fernando de Noronha)")],
"82":[r("AL","entire state (Maceió)")],
"83":[r("PB","entire state (João Pessoa)")],
"84":[r("RN","entire state (Natal)")],
"85":[r("CE","Greater Fortaleza")],
"86":[r("PI","North (Teresina, Parnaíba)"),r("MA","Timon only for older landlines; it now uses 99")],
"87":[r("PE","Central and west (Petrolina, Garanhuns)")],
"88":[r("CE","Central, west and south (Juazeiro do Norte, Sobral)")],
"89":[r("PI","Central and south (Picos, Floriano)"),r("MA","only Barão de Grajaú and Alto Parnaíba (landlines), which share the code with Floriano and Santa Filomena (PI)")],
"91":[r("PA","Northeast (Greater Belém, Capanema)")],
"92":[r("AM","Northeast (Greater Manaus, Itacoatiara, Parintins)")],
"93":[r("PA","Central and west (Santarém, Altamira)")],
"94":[r("PA","Southeast (Marabá, Carajás)")],
"95":[r("RR","entire state (Boa Vista)")],
"96":[r("AP","entire state (Macapá)")],
"97":[r("AM","Central, south and west (Coari, Tabatinga, Humaitá)")],
"98":[r("MA","North (Greater São Luís, Pinheiro)")],
"99":[r("MA","Central and south (Imperatriz, Caxias); also Timon")],
}
# fix: 86 Timon note is historical -> keep PI only (Timon now 99)
ddd["86"]=[r("PI","North (Teresina, Parnaíba)")]
dump('data/area_codes.json',{"_meta":{"kind":"area-code",
 "normalize":{"strip":" ()-.","drop_prefix":["+55","0055","0"],"digits_only":True},
 "key_pattern":"^[1-9][1-9](?=\\d{8,9}$|$)",
 "usage":"a Brazilian phone number with its DDD (11 98765-4321, (21) 2345-6789, +55 51 …, 0xx format) or just the two-digit DDD (11–99)",
 "note":"The two-digit DDD names a state or a part of one (São Paulo state has nine codes 11–19, Rio de Janeiro 21/22/24, Paraná 41–46, Santa Catarina 47–49 …). Mobile numbers (9 digits starting with 9) share the DDD of the area where they were activated, so a mobile number is weaker evidence than a landline. A few border towns use the neighbouring state's code: those states are listed as a second place with the exact towns in the note. Brazilian carriers print the DDD in parentheses: (aa) nnnn-nnnn. A bare '55 …' stays DDD 55 (Rio Grande do Sul); only '+55' or '0055' is read as the country code.",
 "miss_note":"DDDs 23, 25, 26, 29, 36, 39, 52, 56–59, 72, 76 and 78 are reserved/unused; 0800/0300/0500 and 4003/4004 numbers are non-geographic; a 3-digit prefix such as 0xx-176 is a pre-1997 code; otherwise a misread or a foreign number",
 "source":["https://en.wikipedia.org/wiki/List_of_dialling_codes_in_Brazil (codes by state, area descriptions and the border exceptions)","https://en.wikipedia.org/wiki/Telephone_numbers_in_Brazil (number format, 9-digit mobiles, 0 + carrier code + DDD)"],
 "fetched":FETCHED,"license":"Derived from Wikipedia, CC BY-SA 4.0","count":len(ddd)},"entries":ddd})

# ---------------- CEP
ranges=[("SP",1000,19999),("RJ",20000,28999),("ES",29000,29999),("MG",30000,39999),("BA",40000,48999),("SE",49000,49999),("PE",50000,56999),
("AL",57000,57999),("PB",58000,58999),("RN",59000,59999),("CE",60000,63999),("PI",64000,64999),("MA",65000,65999),("PA",66000,68899),("AP",68900,68999),
("AM",69000,69299),("RR",69300,69399),("AM",69400,69899),("AC",69900,69999),("DF",70000,72799),("GO",72800,72999),("DF",73000,73699),("GO",73700,76799),
("RO",76800,76999),("TO",77000,77999),("MT",78000,78899),("RO",78900,78999),("MS",79000,79999),("PR",80000,87999),("SC",88000,89999),("RS",90000,99999)]
# 5-digit ranges -> 2-digit blocks where a whole block is one state, else 3-digit
def cover_digits(lo,hi):
    out=[]
    for blk in range(0,100):
        a,b=blk*1000,blk*1000+999
        if lo<=a and b<=hi: out.append("%02d"%blk)
    return out
cep={}
for st,lo,hi in ranges:
    # work on the 3-digit level (first three digits of the 5-digit CEP prefix): 100-unit blocks
    for t in range(lo//100,hi//100+1):
        if t*100>=lo and t*100+99<=hi: cep.setdefault(st,[]).append("%03d"%t)
entries={}
# merge to 2-digit keys when all ten 3-digit children belong to the same state
owner={}
for st,ts in cep.items():
    for t in ts: owner[t]=st
owner["010"]="SP"
for t in range(10,100): owner["%03d"%t]=owner.get("%03d"%t)
owner={("%03d"%int(k)):v for k,v in owner.items()}
keys={}
for d1 in range(0,100):
    pre="%02d"%d1
    kids=[pre+str(x) for x in range(10)]
    sts={owner.get(k) for k in kids}
    if len(sts)==1 and None not in sts:
        keys[pre]=owner[kids[0]]
    else:
        for k in kids:
            if owner.get(k): keys[k]=owner[k]
# whole first digit blocks: keep 2-digit keys, but also fold 0 and 1 (SP) to one-digit keys
final={}
for k,st in keys.items():
    final[k]=st
fold={}
for d in "1":
    ks=[k for k in final if k.startswith(d)]
    if all(final[k]=="SP" for k in ks) and len(ks)>=9: 
        for k in ks: del final[k]
        final[d]="SP"
# first digit 0: CEPs start at 01000 so key '0' = SP (0xxxx metropolitan area); '1' = rest of the state
mnote={}
notes={"SP":{"1":"São Paulo state outside the metropolitan area (1xxxx)",**{"0%d"%i:"São Paulo metropolitan area (0xxxx)" for i in range(1,10)}},
 "RO":{"789":"78900–78999 (Porto Velho area, second Rondônia range)"},
 "DF":{},"GO":{"728":"72800–72999 Entorno do Distrito Federal (Goiás)","729":"72800–72999 Entorno do Distrito Federal (Goiás)"},
 "AM":{},"RR":{}}
cepentries={}
for k,st in sorted(final.items()):
    n=notes.get(st,{}).get(k)
    row={"admin1":S[st]}
    if n: row["note"]=n
    cepentries[k]=[row]
# sanity: every 5-digit prefix 01000..99999 resolves to the table's state
def lookup(c):
    c=int(c)
    for st,lo,hi in ranges:
        if lo<=c<=hi: return st
for c in range(1000,100000,1):
    s="%05d"%c
    k=next((s[:n] for n in (3,2,1) if s[:n] in cepentries),None)
    got=sname_rev=None
    st=lookup(c)
    assert k and cepentries[k][0]["admin1"]==S[st],(s,k,st)
print('cep keys',len(cepentries))
dump('data/postal_codes.json',{"_meta":{"kind":"postal-code",
 "normalize":{"strip":" -.","drop_prefix":["CEP","Cep","cep"],"digits_only":True},
 "key_pattern":"^(?=\\d{2,3}$|\\d{5}$|\\d{8}$)\\d{1,3}",
 "usage":"a Brazilian CEP (29145-586, CEP 01310-100, 29145) or just its first two or three digits",
 "note":"CEP = Código de Endereçamento Postal (8 digits, nnnnn-nnn, since 1992; 5 digits from 1972). The first digit is one of ten postal areas counted counter-clockwise from São Paulo (0 and 1 São Paulo, 2 Rio de Janeiro/Espírito Santo, 3 Minas Gerais, 4 Bahia/Sergipe, 5 Pernambuco/Alagoas/Paraíba/Rio Grande do Norte, 6 Ceará/Piauí/Maranhão/Pará/Amapá/Amazonas/Roraima/Acre, 7 Distrito Federal/Goiás/Tocantins/Rondônia/Mato Grosso/Mato Grosso do Sul, 8 Paraná/Santa Catarina, 9 Rio Grande do Sul); the 5-digit state ranges below this are the Correios allocation. Small towns have a general code ending in -000. Keys 01–09 (01000–09999) are the São Paulo metropolitan area, '1' the rest of the state.",
 "miss_note":"CEPs start at 01000-000; a value that fits 5 or 8 digits but misses is a misread. Rondônia has two ranges (76800–76999 and 78900–78999), Goiás wraps around the Distrito Federal (72800–72999 and 73700–76799), Amazonas and Roraima interleave (693xx is Roraima); PO-box and large-user CEPs follow the same ranges",
 "source":["https://en.wikipedia.org/wiki/C%C3%B3digo_de_Endere%C3%A7amento_Postal (ten postal areas, 8-digit format)","https://rdrr.io/cran/geobr/src/R/cep_to_state.R (IPEA geobr package: CEP range per state, the one used here)","https://www.ruacep.com.br/guias/postais/faixa-de-cep-por-estado/ (same ranges, from Correios data; omits the second Rondônia range)","https://ceps.io/RO/faixas-de-cep/ (Rondônia 78900–78999, Porto Velho; the only source for this second range)"],
 "fetched":FETCHED,"license":"Derived from Wikipedia (CC BY-SA 4.0) and from the geobr package ranges (facts: Correios allocation); ranges are factual data","count":len(cepentries)},"entries":cepentries})
