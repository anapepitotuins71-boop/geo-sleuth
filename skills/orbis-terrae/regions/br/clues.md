# Brazil clues

Entries use the shared format (`references/clues/README.md`). Clues that tell Brazil apart from other countries (Portuguese, Mercosur plate shape, right-hand traffic) belong in `references/clues/global.md`. Tables for CEP, DDD and plate letters: `clues.py lookup postal-code|area-code|plate <value> --country br`.

## Text and numbers

### CEP (postal code) on signs, vans and ads
- Look for: an 8-digit number written `nnnnn-nnn` (often `CEP 29145-586`) on a shop sign, delivery van, invoice, street plaque or ad, or just its first 5 digits; small towns show a general code ending `-000`
- Points to: the state, exactly, because Correios allocates whole 5-digit ranges to each state (01000–19999 São Paulo, 20000–28999 Rio de Janeiro, 90000–99999 Rio Grande do Sul …) → `clues.py lookup postal-code <value> --country br`; the first digit alone is one of ten macro-areas counted counter-clockwise from São Paulo (0–1 São Paulo, 2 Rio/Espírito Santo, 3 Minas Gerais, 4 Bahia/Sergipe, 5 Pernambuco and neighbours, 6 Ceará to Acre, 7 Distrito Federal/Goiás/Tocantins/Rondônia/Mato Grosso/Mato Grosso do Sul, 8 Paraná/Santa Catarina, 9 Rio Grande do Sul)
- Strength: strong (four sources agree on the state ranges; it names where the business is, not where a car was registered)
- Counterexamples: a chain's van, a poster or an online-shop box can carry its head-office or warehouse CEP; Rondônia has a second range (78900–78999, only one source) and Goiás wraps around the Distrito Federal, so 72800–72999 and 73700–76799 are Goiás while 73000–73699 is the Distrito Federal; Amazonas and Roraima interleave (693xx is Roraima); PO-box and large-user codes use the same ranges but name the postal unit, not a street
- Sources: https://en.wikipedia.org/wiki/C%C3%B3digo_de_Endere%C3%A7amento_Postal (ten postal areas, 8-digit format, lowest code 01001-000); https://rdrr.io/cran/geobr/src/R/cep_to_state.R (range per state); https://www.ruacep.com.br/guias/postais/faixa-de-cep-por-estado/ (same ranges, from Correios data); https://ceps.io/RO/faixas-de-cep/ (Rondônia 78900–78999)

### DDD area code in parentheses on a sign or van
- Look for: a landline or mobile number written `(11) 98765-4321` or `(21) 2345-6789` on an awning, van, wall painting or sign; the two digits in parentheses are the DDD
- Points to: a state or part of one: 11–19 are São Paulo state (11 = Greater São Paulo), 21/22/24 Rio de Janeiro, 27/28 Espírito Santo, 31–38 Minas Gerais, 41–46 Paraná, 47–49 Santa Catarina, 51–55 Rio Grande do Sul, 61 Distrito Federal and its Goiás surroundings, 62/64 Goiás, 63 Tocantins, 65/66 Mato Grosso, 67 Mato Grosso do Sul, 68 Acre, 69 Rondônia, 71–77 Bahia, 79 Sergipe, 81/87 Pernambuco, 82 Alagoas, 83 Paraíba, 84 Rio Grande do Norte, 85/88 Ceará, 86/89 Piauí, 91/93/94 Pará, 92/97 Amazonas, 95 Roraima, 96 Amapá, 98/99 Maranhão → `clues.py lookup area-code <value> --country br`; the table's notes give the sub-area (Vale do Paraíba, Baixada Santista, Triângulo …)
- Strength: medium (one numbering plan source; a business's own number is usually local, but a mobile number shares the DDD of where it was activated)
- Counterexamples: border towns use the neighbouring state's code (Porto União SC uses 42, Rio Negro PR uses 48, Barracão PR uses 49, Barão de Grajaú and Alto Parnaíba MA use 89, two Minas Gerais river villages use 24, Goiás towns around Brasília use 61); people keep their old DDD after moving; 0800, 0300 and 4003/4004 numbers are not geographic; DDDs 23, 25, 26, 29, 36, 39, 52, 56–59, 72, 76 and 78 are reserved, so a number with one of them is a misread
- Sources: https://en.wikipedia.org/wiki/List_of_dialling_codes_in_Brazil (area codes by state, border exceptions); https://en.wikipedia.org/wiki/Telephone_numbers_in_Brazil (mobile numbers have 9 digits, 0 + carrier code + DDD dialing)

### The three letters of an old grey plate (ABC-1234): state of first registration
- Look for: the three letters at the left of a grey (1990–2018) plate, or of a white Mercosur plate (`ABC1D23`, from September 2018): the same letters
- Points to: the state where the car was first registered, because Brazil hands out letter ranges to states (AAA–BEZ Paraná, BFA–GKI São Paulo, GKJ–HOK Minas Gerais, KMF–LVE Rio de Janeiro, IAQ–JDO Rio Grande do Sul …; large states received several ranges over time) → `clues.py lookup plate <letters> --country br`; each note names the range and the month it started being issued
- Strength: medium (one source for the full table, up to date to January 2026; the plate is where a car was registered, which for an old car can be anywhere)
- Counterexamples: cars are sold across states and keep their letters, so a lone plate proves little, while the same state's ranges on most cars in a street prove more; `SAV` is shared (SAV0A01–SAV1A00 São Paulo, from SAV1A01 Ceará); diplomatic, official, collector and manufacturer plates ignore the ranges; vanity plates exist; the unallocated blocks (TQF–TQN, TVE–TVJ, TWL–TWX, UGW–UHI, UIJ–UIU, UKR–ZZZ at January 2026) mean a legible plate there is a misread
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Brazil (sequences by state, Mercosur conversion rule 0→A … 9→J that keeps the three letters)

### Municipality band above the old grey plate
- Look for: on grey 1990–2018 plates, a metal band above the letters with the state initials and the name of a municipality (`SP · CAMPINAS`)
- Points to: the municipality where the car is registered now; the band is changed whenever the car is re-registered in another municipality
- Strength: medium (it names a city outright when legible; the letters below still give the original state, so a mismatch shows an imported used car)
- Counterexamples: Mercosur plates (2018–) carry no municipality; bands are missing, painted over or fake on some cars; a car registered in one city is often driven in another
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Brazil (band with state abbreviation and municipality, Description section)

### Plate generation as a date range (chronolocation)
- Look for: the plate background and format: black on grey `ABC-1234` (1990–2018), white with a blue band and country name `ABC1D23` (Mercosur, from September 2018; every state issuing since January 2020); also the colour of commercial plates (white on red under the old system, red on white under Mercosur)
- Points to: a Mercosur plate puts the photo at September 2018 or later; a grey plate is evidence for 2018 or earlier only if it is the car's first plate, since owners were expected to swap by the end of 2023; the newest letter series in a street gives an earliest date (`clues.py lookup plate` shows when each range started: e.g. UDA–UGV São Paulo issued since 2025-08, UIV–UJL Distrito Federal since 2025-10)
- Strength: medium (single source for the dates; a lower bound only)
- Counterexamples: grey plates were still on the road after 2018; a new car in a quiet region may carry a plate allocated months earlier; cars can be re-plated after an accident or theft with a newer range
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Brazil (colours of both systems, Mercosur start, state allocation dates)

## Language and toponyms

### Regional accents and vocabulary on signs and in speech
- Look for: spoken or written regional vocabulary and spelling of colloquial signs; accents named in the sources as ones that can be recognized in audio: caipira (São Paulo countryside, southern Minas Gerais, northern Paraná, south-east Mato Grosso do Sul), mineiro (Minas Gerais), carioca/fluminense (Rio de Janeiro, Espírito Santo), baiano (Bahia), nordestino and cearense (northeast, especially the sertão), nortista (Amazon basin), sulista and gaúcho (south, with Spanish loanwords in Rio Grande do Sul), florianopolitano (Florianópolis, heavily Portuguese-influenced)
- Points to: a region of Brazil rather than a state; in audio it separates the south, the northeast and the Amazon from the São Paulo–Rio–Minas core
- Strength: weak (a single source classifies the dialects, and accents travel with migrants and television)
- Counterexamples: big cities mix origins (northeasterners in São Paulo, southerners in the cerrado frontier); a speaker may have moved; official signs use standard Portuguese
- Sources: https://en.wikipedia.org/wiki/Brazilian_Portuguese (dialect list by state, loanwords from Tupi, German and others)

### Tupi-derived place names (Ita-, Ipa-, Pira-, -ba, -tuba)
- Look for: municipality, river or district names of Tupi origin on road signs and bus destinations (Caruaru, Guanabara, Ipanema, Itaquaquecetuba, Pindamonhangaba, Paraíba)
- Points to: Brazil, with the names common along the coast and in the old settlement belt; combined with a UF prefix or a DDD it narrows to a region
- Strength: weak (names of Tupi origin occur in every state; only the density helps)
- Counterexamples: Tupi and Guarani words also survive in Paraguay and Argentina (Misiones, Corrientes); saints' names (São, Santo, Santa) and "Nova …" colonization names dominate other regions
- Sources: https://en.wikipedia.org/wiki/Brazilian_Portuguese (Tupi words prevalent in place names)

## Roads and signs

### Federal road numbers BR-nnn: the first digit tells the direction
- Look for: a road shield or kilometre post with `BR-116`, `BR-040`, `BR-262`
- Points to: 000–099 radial roads leaving Brasília (BR-010 to Belém, BR-040 to Rio de Janeiro through Belo Horizonte, BR-050 to Santos), 100–199 north–south (BR-116 is the longest), 200–299 west–east, 300–399 diagonal (odd numbers northeast–southwest, even northwest–southeast), 400–499 connectors between two main roads, 600–699 special short links (BR-600 Itaipu, BR-610 Guarulhos airport) → `osm.py route --kind road --ref BR-116`
- Strength: medium (the ID gives a corridor of up to thousands of km; pair it with a kilometre post or a town sign)
- Counterexamples: sections have been transferred to states and renamed; some roads carry both a BR number and a state number (SP-280 is also Rodovia Castelo Branco); local names (Rodovia Anhanguera) are what people write on signs
- Sources: https://en.wikipedia.org/wiki/Brazilian_Highway_System (nomenclature by hundreds, BR-010/040/050 examples)

### State road prefix (SP-, MG-, PR-, BA- …)
- Look for: a road shield or kilometre post with two letters, a dash and a number (`SP-280`, `MG-010`, `PR-323`)
- Points to: the state that administers the road, one of the 26 UF abbreviations (the same letters as in the CEP and plate tables' admin codes)
- Strength: medium (the prefix names the state outright; one source)
- Counterexamples: the same highway may carry a state name and a BR number at once (Rodovia Castelo Branco is SP-280); state numbering in some states (São Paulo's) is also used elsewhere; a photo at a state border shows the neighbour's prefix just past the line
- Sources: https://en.wikipedia.org/wiki/Brazilian_Highway_System (state highways named YY-XXX; São Paulo example)

## Vehicles and liveries

### Colour-coded city buses (Curitiba)
- Look for: bus colour by service type: bright red biarticulated express on dedicated lanes, orange feeders, green inter-neighbourhood, yellow conventional radials, silver direct lines, small white downtown circulators
- Points to: Curitiba and its metropolitan area (RIT, since 1974)
- Strength: weak (one source; some other Brazilian systems copied the BRT idea but not necessarily the colours)
- Counterexamples: fleets are being renewed and repainted; other cities (Goiânia, São Paulo, Rio de Janeiro) have their own liveries; metropolitan buses from neighbouring towns may have different colours
- Sources: https://en.wikipedia.org/wiki/Rede_Integrada_de_Transporte (service types and colours)

## Architecture and urban form

### Portuguese colonial and baroque centres (Salvador, Ouro Preto, Recife)
- Look for: symmetrical stone-and-plaster buildings with recessed windows and alcoves, multi-coloured façades along narrow hilly streets, ornate baroque churches with rounded corners (Ouro Preto), forts at the harbour (Salvador)
- Points to: the historic cores of the first colonial cities: Salvador (Bahia), Recife, Rio de Janeiro, São Paulo; baroque churches and townhouses of the gold era → Minas Gerais (Ouro Preto)
- Strength: weak (colonial style is also found in Portugal, Angola and Cape Verde; inside Brazil it identifies old centres, not states)
- Counterexamples: restored façades are repainted in tourist colours; many historic centres were rebuilt in neoclassical or art-deco styles
- Sources: https://en.wikipedia.org/wiki/Architecture_of_Brazil (colonial rules, Salvador, Ouro Preto baroque)

### Modernist concrete curves of Brasília and Niemeyer buildings
- Look for: monumental concrete and glass with free-flowing curves, slender columns that seem to barely touch the ground, wide empty plazas and superblock layouts
- Points to: Brasília (Distrito Federal) and, for single buildings by Niemeyer, Belo Horizonte (Pampulha), São Paulo (Copan)
- Strength: weak (modernist architecture in other cities copies the style; a single building proves little)
- Counterexamples: Niemeyer buildings also stand abroad (France); the style is common in Brazilian public buildings built after the 1950s
- Sources: https://en.wikipedia.org/wiki/Architecture_of_Brazil (Brasília, Niemeyer, Palácio da Alvorada, Copan)

### Amazon maloca and neoclassical opera house (Manaus)
- Look for: large communal wooden-and-palm cabins (maloca) in northern villages; neoclassical stone buildings with columns and a dome in a rainforest city
- Points to: the Amazon region: Amazonas and the north; Manaus for the neoclassical rubber-boom buildings
- Strength: weak (single source; indigenous houses also occur across the borders in Colombia)
- Counterexamples: modern malocas are built for tourism elsewhere; neoclassical buildings also stand in southern Brazilian cities
- Sources: https://en.wikipedia.org/wiki/Architecture_of_Brazil (maloca in northern Brazil and southern Colombia, Teatro Amazonas)

## Vegetation, climate and terrain

### Caatinga: grey thorn scrub and bare branches in the dry season
- Look for: small thorny trees without leaves, cacti, rocky stony soil, dry riverbeds, a yellow-grey landscape that turns green within days of the first rains (December–January)
- Points to: the interior of the Brazilian northeast: Piauí, Ceará, Rio Grande do Norte, Paraíba, Pernambuco, Alagoas, Sergipe, Bahia and part of Minas Gerais
- Strength: medium (a biome found nowhere else outside Brazil; two sources for climate and distribution)
- Counterexamples: wet-season photos look green; enclaves of humid forest exist inside it; irrigated valleys (São Francisco river) are fully green
- Sources: https://en.wikipedia.org/wiki/Caatinga (extent, nine states, dry-season look); https://en.wikipedia.org/wiki/Climate_of_Brazil (semiarid northeast, dry season May–November, erratic rain)

### Cerrado: scattered twisted trees on red soil with gallery forest along streams
- Look for: orchard-like savanna with trees 3–9 m tall over grass, gallery forest in the stream valleys, a strong dry season (April–September), huge flat plateau farm fields
- Points to: central Brazil: Goiás, Distrito Federal, Tocantins, Mato Grosso, Mato Grosso do Sul, western Bahia and Minas Gerais, Maranhão, Piauí
- Strength: medium (two sources; the biome covers a fifth of the country)
- Counterexamples: soybean and cattle land has replaced much of it and looks like generic plateau farmland; Pantanal and Atlantic Forest touch it on the edges
- Sources: https://en.wikipedia.org/wiki/Cerrado (states, structure, 22–27 °C, dry season April–September); https://en.wikipedia.org/wiki/Regions_of_Brazil (savanna vegetation in the central-west)

### Pantanal: flooded grassland with high water in the rainy season
- Look for: seasonal floodplain, water-lilies and lagoons, cattle ranches on stilted tracks, wide rivers with low banks; about 80% of the floodplain is under water in the rainy season
- Points to: western Mato Grosso do Sul and southern Mato Grosso
- Strength: medium (one source for the extent; the habitat is unusual)
- Counterexamples: the Pantanal extends into Bolivia and Paraguay; the Iberá wetlands in Argentina look similar; dry-season photos look like open savanna
- Sources: https://en.wikipedia.org/wiki/Pantanal (mostly in Mato Grosso do Sul, 80% flooded, wet and dry months)

### Atlantic Forest and restinga along the coast; araucaria pines in the south
- Look for: moist broadleaf forest and low restinga scrub behind coastal dunes from Rio Grande do Norte to Rio Grande do Sul; candelabra-shaped Paraná pines (Araucaria angustifolia) on the southern plateau
- Points to: the coast and the south-east/south; araucaria points to Paraná, Santa Catarina and Rio Grande do Sul highlands (single source for range detail)
- Strength: weak (most of the original forest has been cleared, so the biome is a hint, not a proof)
- Counterexamples: eucalyptus and pine plantations cover large areas; araucaria is planted as a street tree elsewhere; some Atlantic Forest also lies in Misiones, Argentina
- Sources: https://en.wikipedia.org/wiki/Atlantic_Forest (extent, restinga, deforestation); https://en.wikipedia.org/wiki/Araucaria_angustifolia (Paraná pine, southern Brazil range)

### Frost and snow in the south
- Look for: winter frost on lawns, snow on mountains, houses with chimneys and wood stoves, cool-temperate crops
- Points to: south of the Tropic of Capricorn: Paraná, Santa Catarina, Rio Grande do Sul highlands; snow falls most often in Rio Grande do Sul, Santa Catarina and Paraná mountains (São Joaquim has the most snowy days)
- Strength: weak (needs a month: June–September)
- Counterexamples: snow is very rare outside the south; high plateaus in Minas Gerais and Rio de Janeiro can get frost
- Sources: https://en.wikipedia.org/wiki/Climate_of_Brazil (frost south of the Tropic of Capricorn June–September, snowfall)

### Pampa and coxilhas of Rio Grande do Sul
- Look for: low rolling grass hills (coxilhas) with scattered trees and cattle, pampas grass tufts, wetlands near the coast
- Points to: southern Rio Grande do Sul
- Strength: weak (the same landscape continues into Uruguay and Argentina)
- Counterexamples: border crossings show similar terrain on the other side; Argentine and Uruguayan pampas have the same species
- Sources: https://en.wikipedia.org/wiki/Pampas (coxilhas, Stipa grasses, pampas grass; Rio Grande do Sul)
