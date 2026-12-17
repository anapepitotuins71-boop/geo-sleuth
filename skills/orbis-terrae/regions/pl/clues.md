# Poland clues

Entries use the shared format (`references/clues/README.md`). Clues that tell Poland apart from other countries belong in `references/clues/global.md`. Lookups: `clues.py lookup plate|area-code|postal-code <value> --country pl`.

## Text and numbers

### District code on a current number plate
- Look for: the 2–3 letters at the left of a plate that starts after the blue EU strip with `PL` (`WA 12345`, `KR 1AB23`, `DBL 4567`)
- Points to: the first letter is the voivodeship and the next one letter (a city with powiat rights) or two letters (a land powiat) name the powiat where the car was registered → `clues.py lookup plate <letters> --country pl` or `board.py apply --kind plate --value <letters>`; Warsaw has a district letter after the `W`
- Strength: weak for where the photo was taken; medium when a quiet street's parked cars share a code (cars stay registered near their owners)
- Counterexamples: used cars are sold across the country, so the code shows where a car was registered, not where it is driven now; leasing and company cars are registered at the head office; individual plates, dealer plates and plates of services (`HP` police, `HW` border guard, `U` military, `W`+digits diplomatic) carry no powiat
- Sources: en.wikipedia "Vehicle registration plates of Poland" (first letter voivodeship, one or two further letters for the powiat, 2000 format), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Poland; transcription of the official regulation annex (380 powiats, 683 codes), https://github.com/gdr-aislop/polskie-tablice-rejestracyjne

### A second leading letter (V, J, A, Y, X, I, M) means a recent plate
- Look for: a code that starts with a letter that is not the usual voivodeship letter of that region: `V…` (Lower Silesia, usually `D`), `J…` (Lesser Poland, usually `K`), `A…` (Masovia, usually `W`), `Y…` (Subcarpathia, usually `R`), `X…` (Pomerania, usually `G`), `I…` (Silesia, usually `S`), `M…` (Greater Poland, usually `P`)
- Points to: a plate issued after the extra letters were introduced (2022 per Wikipedia; news of July 2026 says they are introduced gradually as the pools of the busiest voivodeships run out), so the photo is not older than that; the region is the same as with the usual letter (`AE` is Warsaw's Mokotów, `VW` Wrocław) → the plate table lists the second-letter codes with a note
- Strength: medium (lower bound on the date; two sources, but no official text was opened)
- Counterexamples: the letter `M` for Greater Poland was reported as unused; the new letters were first given to individual and reduced-size plates, so a rare plate does not date the whole street scene; a misread `V` for `Y` or `I` for `1` is common
- Sources: en.wikipedia "Vehicle registration plates of Poland" (since 2022 extra leading letters V, J, A, Y, X, I, M; Mokotów AE first), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Poland; autocentrum.pl "Nowe tablice rejestracyjne w Polsce" (7 voivodeships, new letters appear gradually, article of 17 July 2026), https://www.autocentrum.pl/newsy/nowe-tablice-rejestracyjne-w-polsce-sprawdz-co-zmienilo-sie-w-twoim-wojewodztwie/

### Old plates: white-on-black (1976–2000) and the flag or the stars (2000–)
- Look for: white letters on a black plate (`XYZ 1234`, three letters of the 49 old voivodeships) against black on white plates with an EU strip; on white plates a Polish flag in the strip (until 1 May 2006) against 12 stars
- Points to: a date band: black plates are from before 2000, flag plates from 2000 to spring 2006, star plates later; old black plates stay valid until the car is sold; the old codes name the old voivodeship (Warsaw `WA`, `WS`, `WI`) and are not in the plate table
- Strength: medium (date band only; single source)
- Counterexamples: pre-2001 plates must be replaced when the car changes owner, so they vanish gradually; historic plates (black on yellow) are another series; film and exhibition vehicles
- Sources: en.wikipedia "Vehicle registration plates of Poland" (1976–2000 white on black, 49 old voivodeships, flag until 1 May 2006, then stars), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Poland

### Special plates: green (electric), yellow (historic), dealer and test plates
- Look for: a light-green plate (electric car, since 1 January 2020), a black-on-yellow plate with a vintage-car picture on the right (historic car, at least 30 years old), green letters on white (dealer, since July 2019), red letters on white ending in `B` (research), a dark-blue plate with white letters starting with `W` (diplomatic), `H`+letter (police, border guard), `U` (military)
- Points to: type of vehicle and a date: a green plate means a photo from 2020 or later; diplomatic plates are common in Warsaw but not exclusive → no district lookup for these
- Strength: medium for the date (single source)
- Counterexamples: plate colours are set by regulation and change; electric cars may be registered before 2020 with normal plates; the diplomatic `W` starts with a digit group and is not Warsaw
- Sources: en.wikipedia "Vehicle registration plates of Poland" (electric light green from 1 Jan 2020, historic yellow, dealer green from July 2019, research red, diplomatic dark blue starting with W, H and U), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Poland

### Landline number (strefa numeracyjna)
- Look for: a 9-digit number whose first two digits are the zone (`22 123 45 67`, `12 345 67 89`, `+48 58 …`) on a shop sign, a van or an ad
- Points to: the old voivodeship seat: 12 Kraków, 22 Warsaw, 32 Katowice, 42 Łódź, 52 Bydgoszcz, 58 Gdańsk, 61 Poznań, 71 Wrocław, 81 Lublin, 85 Białystok, 91 Szczecin and so on → `clues.py lookup area-code <number> --country pl`
- Strength: medium (the zone follows the 49 voivodeships of 1975–1998, so it is a region of 5–10 powiats and not today's voivodeship; single source)
- Counterexamples: mobile numbers start with 45x, 50x, 51x, 53x, 57x, 60x, 66x, 69x, 72x, 73x, 78x, 79x, 88x; VoIP and ported numbers; 26 and 47 are ministries; zones cross today's voivodeship borders
- Sources: en.wikipedia "Telephone numbers in Poland" (all 2-digit zones with their seats, 9-digit numbers since 30 Sept 2009, mobile prefixes), https://en.wikipedia.org/wiki/Telephone_numbers_in_Poland

### Postcode (kod pocztowy) XX-XXX
- Look for: a postcode of the form `30-001`, `00-950` next to a town name on a sign, letterhead or a parcel
- Points to: the first two digits already name a voivodeship or two to three of them (26 Masovia–Świętokrzyskie–Łódź, 89 Kuyavian-Pomeranian–Pomerania–Greater Poland); a three-digit prefix names the powiat → `clues.py lookup postal-code <code> --country pl`
- Strength: medium (names where the business is; GeoNames-based, single source)
- Counterexamples: a village can have a different code from its post-office town; three-digit prefixes are less certain near voivodeship borders
- Sources: GeoNames postal codes via https://github.com/zauberware/postal-codes-json-xml-csv (PL.zip, 72,899 place rows)

### Windshield registration sticker (until 2022) and hologram stickers
- Look for: a small plaque in the corner of the windshield repeating the plate number, plus two adhesive holograms on the plates
- Points to: a date: before 2022 the windshield plaque with the same number was required, so a car without it (and with holograms only) is likely photographed in 2022 or later, a car with it earlier; plates are invalid without the two holograms
- Strength: weak (single source; cars kept their plaques after the rule changed, and the plaque is hard to see)
- Counterexamples: old cars still carry the plaque after 2022 and some owners removed it earlier; foreign cars show different stickers
- Sources: en.wikipedia "Vehicle registration plates of Poland" (two hologram stickers, windshield plaque required before 2022), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Poland

## Language and toponyms

### Kashubian place names on bilingual signs
- Look for: a second place name on road and station signs in a Kashubian spelling (`Gduńsk` beside `Gdańsk`, `Wejrowò` beside `Wejherowo`, `Bëtowò` beside `Bytów`, `Kartuzë` beside `Kartuzy`)
- Points to: Kashubia, west and southwest of the Gdańsk Bay in the Pomeranian Voivodeship; Kashubian is the only regional language of Poland (law of 6 January 2005), spoken in some towns and villages as the second language after Polish
- Strength: medium (single source for the forms and the legal status; the names are Kashubian, the sign layout varies)
- Counterexamples: other minority languages also appear on signs (German in parts of the Opole region, Lithuanian and Belarusian in the north-east, Lemko in the south); a tourist board may add a Kashubian name on a sign without a bilingual status
- Sources: en.wikipedia "Kashubians" (regional language status 6 January 2005, second language in some towns, Kashubian forms of Gdańsk, Wejherowo, Bytów, Kartuzy), https://en.wikipedia.org/wiki/Kashubians

### German-language shop signs and minority offices in the Opole region
- Look for: German words on shop signs, bakery and pub boards, notice boards and association houses of the German minority in small towns of Upper Silesia
- Points to: the Opole Voivodeship, where the German minority is concentrated (59,911 people, 6.57% of the local population in the census cited), with Strzelce Opolskie, Dobrodzień, Prudnik, Głogówek and Gogolin named as towns with high concentrations; German is also taught as a minority language in elementary schools of Upper Silesia
- Strength: weak (single source for the numbers; the page does not describe the sign rules, so treat German text as a pointer and not a rule)
- Counterexamples: German text in tourist places (Lower Silesia, Masuria, the Baltic coast) is aimed at visitors and not at residents; German and Czech names are also used across the Czech and Slovak borders
- Sources: en.wikipedia "Germans in Poland" (144,177 Germans in 2021, 59,911 in Opole Voivodeship, towns with high concentrations, German taught in 387 elementary schools in Upper Silesia in 2014/15), https://en.wikipedia.org/wiki/Germans_in_Poland

## Roads

### National road numbers: DK 1 to DK 97
- Look for: a route number between 1 and 97 (`7`, `8`, `94`) on a direction sign or a kilometre post, and `A` or `S` for motorways and expressways
- Points to: national roads have 1–2 digit numbers; DK 1 goes from the Gdańsk area through Toruń, Łódź and Częstochowa to Zwardoń on the Slovak border, DK 7 from Gdynia through Warsaw, Kielce and Kraków to Chyżne, DK 8 from Kudowa-Zdrój through Wrocław and Warsaw to Raczki → `osm.py route --kind road --ref 7`
- Strength: weak (a number is a long corridor; page gives no sign colours, so combine with a town name)
- Counterexamples: 99 is unused and 98 was downgraded; all motorways (A) and expressways (S) count as part of the national network, so a route number can be a short expressway ring; voivodeship roads are three-digit
- Sources: en.wikipedia "National roads in Poland" (96 national roads 1–68 and 70–97, 99 unused, DK 1, DK 7, DK 8 routes), https://en.wikipedia.org/wiki/National_roads_in_Poland; en.wikipedia "Roads in Poland" (categories of roads by administrative level, motorway and expressway lengths), https://en.wikipedia.org/wiki/Roads_in_Poland

## Terrain, climate and vegetation

### Baltic coast: dunes, low sandy shore, Słowiński
- Look for: moving sand dunes and low sandy shores with pine forest behind, a flat horizon, a cooler summer sea breeze
- Points to: the Baltic coast of Pomerania, with the Słowiński National Park dunes (moving 3 to 10 m a year) as the best-known site → `terrain.py view` and the coastline in satellite imagery
- Strength: medium (single source; dunes and pine forest also line the German and Lithuanian coast)
- Counterexamples: the coast continues in Germany and Russia (Kaliningrad) and Lithuania; the Vistula lagoon and Hel peninsula look similar
- Sources: en.wikipedia "Geography of Poland" (Baltic coast plains, Słowiński National Park dunes 3 to 10 m per year), https://en.wikipedia.org/wiki/Geography_of_Poland

### Masurian Lake District and Pomeranian lakes
- Look for: many lakes of glacial origin in low wooded hills, sparse villages and farms, clear sandy shores
- Points to: Pomerania and Masuria in the north and north-east; the Masurian Lake District has 1,300 lakes and is densely wooded and sparsely populated
- Strength: medium (single source)
- Counterexamples: the lake belt continues into Lithuania, Kaliningrad and eastern Germany (Mecklenburg); smaller lake areas exist in Greater Poland and Lubusz
- Sources: en.wikipedia "Geography of Poland" (glacial lakes in Pomerania and Masuria, 1,300 lakes), https://en.wikipedia.org/wiki/Geography_of_Poland

### Central plain, then uplands, Sudetes and Carpathians
- Look for: flat farmland in the middle with long straight views; a belt of hills 90–200 km wide with coal-mining and industry in the south (Silesia–Kraków); mountains in the far south-west (Sudetes, Śnieżka 1,602 m, Karkonosze) and south (Tatras, Rysy 2,500 m; Bieszczady, Tarnica 1,346 m)
- Points to: the central lowlands (Oder and Vistula valleys), the Silesian–Kraków uplands with coal, the Sudetes near the Czech border and the Carpathians along the Slovak border → `terrain.py view` per candidate
- Strength: medium (separates north, centre and south; single source)
- Counterexamples: the Sudetes and Carpathians continue in the Czech Republic, Slovakia and Ukraine; mountains in the background can be foreign
- Sources: en.wikipedia "Geography of Poland" (central lowlands flat, uplands belt, Silesia–Kraków coal, Sudetes, Tatras, Bieszczady), https://en.wikipedia.org/wiki/Geography_of_Poland

### Białowieża primeval forest in the east
- Look for: old mixed forest with tall trees and fallen trunks, little farmland around, in the east
- Points to: the Białowieża Forest in Podlasie on the Belarusian border; forests cover about 29.6% of Poland
- Strength: weak (single source; managed forests look the same all over the country)
- Counterexamples: Białowieża extends into Belarus; the Bieszczady and the Tuchola forests are large, too
- Sources: en.wikipedia "Geography of Poland" (Białowieża primeval forest, forest cover 29.6% in 2021), https://en.wikipedia.org/wiki/Geography_of_Poland

### Climate gradient: maritime north-west to continental south-east
- Look for: leaf state, snow cover and crop stage for a known month: milder winters at the coast and in the west, colder winters in the east and south-east
- Points to: the Baltic coast has cooler summers and warmer winters; mean temperatures go from 6 °C in the north-east to 10 °C in the south-west; winters in the south-east average 4.5 °C below those in the west
- Strength: weak (single source; one photo cannot tell a climate from a weather day)
- Counterexamples: altitude outweighs latitude (the Tatras and Sudetes are cold), and one cold or warm year says nothing
- Sources: en.wikipedia "Geography of Poland" (maritime north, mean 6 to 10 °C, south-east winters 4.5 °C below the west), https://en.wikipedia.org/wiki/Geography_of_Poland

## Architecture and urban form

### Zakopane style: carved wooden highlander buildings
- Look for: villas, guesthouses, stations and churches built mainly of wood with carved decoration modelled on highlander (Górale) farmhouses, mixed with Polish manor and Art Nouveau elements
- Points to: Zakopane, Podhale and the Tatra foothills (Kościelisko, Chochołów-type villages) in the far south; the style began with Villa "Koliba" (1892–1894) and its historic period ends around 1914, with a Neo-Zakopane variant in the 1950s
- Strength: medium (single source; a strong regional marker, but the style travelled)
- Counterexamples: the page lists copies in Wisła, Konstancin-Jeziorna and Warsaw and in Lviv and Vilnius; restaurants and hotels in "highlander" style are built far from the mountains; Slovak and Ukrainian Carpathian wooden architecture looks similar
- Sources: en.wikipedia "Zakopane Style" (Witkiewicz, Podhale, wood as primary material, Villa Koliba 1892–1894, cut-off 1914, Neo-Zakopane 1950s, spread to Wisła, Konstancin-Jeziorna, Warsaw, Lviv, Vilnius), https://en.wikipedia.org/wiki/Zakopane_Style
