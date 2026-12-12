# Russia clues

Entries use the shared format (`references/clues/README.md`). Clues that tell Russia apart from other countries belong in `references/clues/global.md`. Lookups: `clues.py lookup plate|area-code|postal-code <value> --country ru`. Crimea, Sevastopol and four oblasts of Ukraine appear here only because Russian plates, phone codes and postal codes name them; they are internationally recognised as Ukraine (see the UA pack).

## Text and numbers

### Region code in the right-hand box of a plate
- Look for: the 2 or 3 digits in the box at the right edge of a standard plate (`А123ВС 77`, `К456МН 197`, `Х001ХХ 716`), with `RUS` under them
- Points to: the federal subject where the car was registered → `clues.py lookup plate <digits> --country ru` (type only the 2 or 3 digits). Busy regions have several codes (Moscow 77, 97, 99, 177, 197, 199, 777, 797, 799, 977, 997; Saint Petersburg 78, 98, 178, 198, 778; Bashkortostan 02, 102, 702)
- Strength: medium (registration region, not photo location; useful when one code dominates a quiet street)
- Counterexamples: cars move and are sold across regions, and Moscow and Saint Petersburg codes appear all over the country; trucks and taxis registered in a hub region work elsewhere; a few codes were reused after mergers (80, 81, 84, 85 were old okrug codes before 2022); special plates (diplomatic, police, military, transit) have no ordinary region box
- Sources: en.wikipedia "Vehicle registration plates of Russia" (regional codes table, A123BC plate format, RUS and flag), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Russia; infullbroker.ru (80, 81, 84, 85 and their former owners), https://www.infullbroker.ru/articles/kody-regionov-na-avtomobilnykh-nomerakh-v-2025-godu/ (single source for the former owners)

### New region codes as a date bound (chronolocation)
- Look for: a plate whose region box reads 80, 81, 84, 85 (also 180, 181, 184, 185), 82 or 92 on a car that looks ordinary and Russian-registered
- Points to: a lower bound on the date. 82 (Crimea) and 92 (Sevastopol) were added in June 2014; 80, 81, 84 and 85 were reassigned in 2022 to areas of Ukraine that Russia administers. A plate with these codes means the photo was taken after those dates, in or near that territory or anywhere a car travelled
- Strength: medium (lower bound only; plates are issued to cars that then drive anywhere)
- Counterexamples: before 2022 the same digits meant Zabaykalsky Krai (80), Perm Krai (81), Krasnoyarsk Krai (84) and Irkutsk Oblast (85) for old okrug plates, and some still circulate; the flag stripe on the plate was optional from 2013, so its absence dates only weakly
- Sources: en.wikipedia "Vehicle registration plates of Russia" (82 restored in June 2014, 92 added June 2014, 80/180–85/185 for new areas), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Russia; infullbroker.ru (80, 81, 84, 85 assigned 2022, former owners), https://www.infullbroker.ru/articles/kody-regionov-na-avtomobilnykh-nomerakh-v-2025-godu/; vbr.ru (80/180, 81/181, 82, 84/184, 85/185, 92), https://www.vbr.ru/avto/help/sovety-avtolyubitelyam/avtomobilnye-kody-regionov-rossii/

### Landline code after +7 or 8
- Look for: a number on a sign, van or banner that begins `+7` or `8` and then a 3-digit code (`+7 495 …`, `8 (812) …`, `8 343 …`)
- Points to: the federal subject → `clues.py lookup area-code <code> --country ru`. 495 and 499 are Moscow, 812 Saint Petersburg, 3xx the Urals and Siberia, 4xx the Centre and Far East, 8xx the Northwest, Volga and the south; Crimea 365, Sevastopol 8692, Donetsk 856, Luhansk 857, Zaporozhye 810, Kherson 860
- Strength: medium (names where the number was issued; a business landline is usually local)
- Counterexamples: 9xx numbers are mobile and say nothing; 800 numbers are free-call; numbers can be ported and a chain's head-office number appears on branches; 495 was once also used by towns of the Moscow Oblast near the city (2006 press; no current source, kept out of the table); when typing a number written with the trunk 8, drop that 8 first
- Sources: en.wikipedia "Telephone numbers in Russia" (geographic area-code table, 2014 and 2022 additions), https://en.wikipedia.org/wiki/Telephone_numbers_in_Russia

### Six-digit postal index
- Look for: six digits next to a city on an envelope, parcel label, shop receipt, delivery van or sign (`190000 Санкт-Петербург`)
- Points to: the first three digits name the federal subject. Moscow is 101–129, Saint Petersburg 190–199 → `clues.py lookup postal-code <digits> --country ru`; the table lists only the prefixes a Wikipedia mirror names, so a miss is not proof against Russia
- Strength: medium (an address names where the business is; many chains print head-office addresses)
- Counterexamples: larger subjects own several prefixes and the table is incomplete; Crimea and Sevastopol use 295–299 (Ukrainian code with a leading 2); other post-Soviet countries also use six-digit codes; index 555 is reserved for international mail
- Sources: en.wikipedia "Postal codes in Russia" (first three digits = subject; Moscow, Saint Petersburg, Crimea ranges), https://en.wikipedia.org/wiki/Postal_codes_in_Russia; en.wikipedia "List of postal codes in Russia" (prefixes by zone, ipfs mirror), https://ipfs.ssi.eecc.de/ipns/en.wikipedia-on-ipfs.org/wiki/List_of_postal_codes_in_Russia

## Language, script and toponyms

### Co-official language beside Russian on signs
- Look for: a second language on street, station or road signs: Tatar (extra Cyrillic letters such as ә, ө, ү), Bashkir, Chuvash, Sakha (Yakut), Tuvan, Buryat, Kalmyk, Chechen and others, usually below or beside the Russian line
- Points to: the republic whose language it is: Tatarstan (Tatar), Bashkortostan (Bashkir), Chuvashia (Chuvash), Sakha (Yakut), Tuva (Tuvan), Buryatia (Buryat), Kalmykia (Kalmyk), Chechnya (Chechen), Mari El, Udmurtia, Komi, Mordovia, Adygea and the other republics with their own state language
- Strength: medium (very specific when present, but most signs in most republics are Russian only)
- Counterexamples: Bashkortostan's law allows minority languages on place-name and road signs only where those groups are concentrated; Tatar, Bashkir and Chuvash look alike to a non-reader; Ukrainian and Crimean Tatar are co-official in Crimea under Russian law (Crimea is internationally Ukraine); Karelia has only Russian as official language
- Sources: en.wikipedia "Languages of Russia" (republics and their state languages; Bashkortostan signage law), https://en.wikipedia.org/wiki/Languages_of_Russia

### Cyrillic-only text and the Russian road-sign typeface
- Look for: signs, shop fronts and road signs in Cyrillic with no Latin transliteration, set in an Arial-like face
- Points to: Russia (or another Cyrillic country): the national standard typeface exists (GOST R 52290-2004) but Arial is often used in practice. Cyrillic alone separates the post-Soviet area from the rest of Europe; it does not separate Russia from Belarus, Ukraine, Kazakhstan and others
- Strength: weak (it narrows by script, not by place inside Russia)
- Counterexamples: Latin transliteration is common in big cities and on some federal roads; Ukrainian and Belarusian use extra letters (і, ї, є, ґ, ў); Mongolian and Kyrgyz signs are also Cyrillic
- Sources: en.wikipedia "Road signs in Russia" (GOST R 52290-2004; Arial often used; Vienna Convention), https://en.wikipedia.org/wiki/Road_signs_in_Russia

## Roads and road numbering

### Federal road prefix: M, R, A
- Look for: a route number on a direction sign or kilometre post: `М-4`, `Р-22`, `А-290` (Cyrillic letters on signs; the R prefix is the Cyrillic Р)
- Points to: the road class and, with `osm.py route --ref <ID>`, a corridor: M roads link Moscow with neighbouring capitals and regional centres (M4 Moscow–Novorossiysk, M11 Moscow–Saint Petersburg); R roads link regional centres (R21 Saint Petersburg–Norwegian border); A roads are access and bridging roads (A147 Dzhubga–Sochi). Many numbers changed in 2018 (R-37 became A215, A-154 became R216)
- Strength: medium (an ID is a corridor of hundreds of km; add a kilometre post or a town name)
- Counterexamples: older maps and signs may still show pre-2018 numbers; the same road can change number or class along its length; A290 (Novorossiysk–Kerch) ends in Crimea, internationally Ukraine
- Sources: en.wikipedia "Russian federal highways" (M, R, A classes; 2018 renumbering examples), https://en.wikipedia.org/wiki/Russian_federal_highways

### Regional road code with an OKATO region number
- Look for: a code like `03К-579` or `41К-008` on a regional or municipal road sign or km post (two digits, a Cyrillic letter К, Н, Р or А, then a number)
- Points to: the two leading digits are the region's OKATO code, which is not the plate code (do not compare it with the plate table); the letter shows the class (K other regional, N intermunicipal)
- Strength: medium (names the region once decoded; the OKATO list must be checked)
- Counterexamples: many roads carry no visible ID; the digits can be mistaken for a plate code
- Sources: en.wikipedia "Russian federal highways" (03K-579 and 41K-008 as examples of local codes with the region's OKATO code; letters P, A, K, N), https://en.wikipedia.org/wiki/Russian_federal_highways (single source)

## Vehicles and urban transport

### Marshrutka minibuses and the Moscow / Saint Petersburg ban
- Look for: a white or coloured van or minibus (GAZelle, Mercedes Sprinter, Fiat Ducato, Ford Transit) with a route number on the windscreen and no operator livery of a city bus company
- Points to: a Russian city other than Moscow or Saint Petersburg: shared route taxis (marshrutky) are banned from operating within those two cities, though routes to or from Moscow Oblast may enter and are common in districts bordering the oblast
- Strength: weak (a regional city or an oblast town is likely, but many cities are left)
- Counterexamples: oblast routes that enter Moscow; Ukrainian and other post-Soviet cities have similar vans; the ban may change
- Sources: en.wikipedia "Marshrutka" (typical vehicles in Russia; ban in Moscow and Saint Petersburg), https://en.wikipedia.org/wiki/Marshrutka (single source)

## Architecture and urban form

### Khrushchyovka and later panel housing
- Look for: rows of 4–5 storey rectangular blocks in large-panel concrete or brick with a repetitive grid of panel seams, balconies and few protrusions (series 1-335, 1-447 and others), typical of cities built or extended between 1956 and the late 1970s
- Points to: a Russian city (or another post-Soviet country) from the Khrushchev-era building boom; Moscow stopped around 1972, regional cities continued into the late 1970s; taller panel blocks (9, 12, 16 storeys) follow
- Strength: weak (the type exists across the former Soviet Union and does not separate Russia from Ukraine or Belarus)
- Counterexamples: identical blocks exist in Ukraine, Belarus, the Baltics, Central Asia and Moldova; Soviet series were also exported to Vietnam, China and Cuba; many have been renovated, insulated and repainted
- Sources: en.wikipedia "Khrushchevka" (years, storeys, materials, series, spread across the former USSR), https://en.wikipedia.org/wiki/Khrushchevka

## Vegetation, climate and terrain

### Natural zones north to south
- Look for: tundra (treeless, marshy), taiga (spruce, pine, larch, birch), mixed and deciduous forest (oak, maple, spruce, birch), treeless steppe, and semi-arid vegetation on the lower Volga and Caspian coast; mountains in the Urals, Caucasus, Altai, Sayan and Kamchatka
- Points to: a latitude band and a part of the country. Tundra, taiga and permafrost point north and east; steppe, the south and the Volga–Don basin; subtropical vegetation, the Black Sea coast near Sochi; volcanic cones, Kamchatka
- Strength: weak (zones are wide and months change the look; needs a month and a second clue)
- Counterexamples: the same zones continue into Ukraine, Kazakhstan, Belarus and Finland; taiga also covers Canada; northern European Russia has far fewer of the dramatic features of the Far East
- Sources: en.wikipedia "Geography of Russia" (natural zones, mountains, Sochi subtropical, lower Volga semi-arid), https://en.wikipedia.org/wiki/Geography_of_Russia
