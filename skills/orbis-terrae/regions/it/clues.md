# Italy clues

Entries use the shared format (`references/clues/README.md`). Clues that tell Italy apart from other countries belong in `references/clues/global.md`. Since the 2025 Sardinian reform OpenStreetMap carries eight Sardinian provinces (Cagliari, Sassari, Nuoro, Oristano, Gallura Nord-Est Sardegna, Ogliastra, Medio Campidano, Sulcis Iglesiente); older plates, phone books and postal data still use the pre-2025 sigle (OT, OG, VS, CI, SU).

## Text and numbers

### Landline prefix on shop signs, vans and ads
- Look for: a number starting with 0 on an awning, shop window, delivery van or poster (`06 6988 1234`, `0471 123456`, `+39 02 …`); the prefix is 2 to 4 digits (02, 011, 0121, 0421) and is part of the number
- Points to: a numbering district around a seat town → `clues.py lookup area-code <number> --country it` or `board.py apply --kind area-code --value <number>`; the lookup returns every province the prefix reaches
- Strength: medium (232 districts, official structure; the businesses are usually local, but about a sixth of the prefixes cover comuni in two or more provinces, e.g. 02 reaches six provinces besides Milan)
- Counterexamples: 3xx numbers are mobile; 80x free and 89x premium numbers are national; a chain's head-office number sits on its vans; Campione d'Italia uses Swiss +41 91, San Marino 0549 and Vatican City 06 698 are other countries; the prefix of an old sign survives after a business moves; the board keeps all provinces of a multi-province prefix as hypotheses
- Sources: libphonenumber geocoding data for Italy (232 districts and their seat), https://github.com/google/libphonenumber/blob/master/resources/geocoding/it/39.txt; en.wikipedia "List of dialling codes in Italy" (multi-province districts such as 0363, 0375, 0431, 0439, 0571, 0572, 0578, 0934), https://en.wikipedia.org/wiki/List_of_dialling_codes_in_Italy; tuttitalia.it prefix pages per province (comuni by prefix, e.g. 0331 Busto Arsizio area in Varese, Milano, Como and Novara provinces), https://www.tuttitalia.it/lombardia/provincia-di-varese/59-prefisso/

### CAP (postal code) next to a town name
- Look for: a 5-digit number before or after a town name on a shop sign, invoice, parcel van, letterbox or street advert (`20121 Milano`, `I-39100 Bolzano`)
- Points to: the first 3 digits name the province in most cases → `clues.py lookup postal-code <number> --country it`; big cities have a block (Rome 001xx, Milan 201xx, Turin 101xx, Naples 801xx)
- Strength: medium (the code names where the business is, unlike a plate)
- Counterexamples: CAPs follow Poste Italiane routes, not boundaries: a few comuni use the neighbouring province's code (238 Lecco/Bergamo, 120 Cuneo/Savona, 180 Imperia/Cuneo, 330 Udine/Pordenone, 340/341 Gorizia/Trieste, 860 Campobasso/Isernia, 090 mixes Cagliari/Oristano/Sud Sardegna); the table was built from a 2019 comuni list whose author warns it is not guaranteed complete; Sardinian codes follow the pre-2025 provinces; San Marino (478xx) and Vatican City (00120) are other states
- Sources: matteocontrini/comuni-json, CAP per comune from ISTAT and ANCI data (December 2019), https://github.com/matteocontrini/comuni-json; the 3-digit mixes listed above come from aggregating that file (single source)

### Two-letter province sigla on a pre-1994 plate
- Look for: two letters at the left of an older plate, followed by up to six digits or a letter and digits (`MI 123456`, `TO A12345`, `RM 7B1234`), black on reflective white or the older white-on-black; the 1927 to 1994 provincial system
- Points to: the province where the car was **registered** → `clues.py lookup plate <letters> --country it`
- Strength: weak for where the photo was taken; medium when most old cars in a quiet village share one sigla
- Counterexamples: plates issued from 28 February 1994 (`AB 123 CD`) carry no province at all; cars and used cars move across provinces; provinces created after 1927 (PN, LC, LO, RN, BI, PO, VB, KR, VV …) only have their sigla from their creation, so older cars from those areas carry the parent province; EE (export), CD/CC (diplomatic and consular) and the red-letter military series EI, AM, MM are not provincial; AO is the Aosta Valley, which is a region and has no province in OSM
- Sources: en.wikipedia "Vehicle registration plates of Italy" (two-letter system from 28 February 1927, highest number MI 01D000 on 28 February 1994, switch to reflective white in 1985), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Italy; comuni-json (sigla automobilistica of each province), https://github.com/matteocontrini/comuni-json

### Province code on the right band of a modern plate
- Look for: small capital letters on the right-hand blue band of a plate in the EU format (`BB 000 HH`, since 7 February 1999), sometimes with a yellow circle holding the last two digits of the registration year; Rome shows `Roma`
- Points to: the owner's chosen province, usually where the car was registered → `clues.py lookup plate <letters> --country it`
- Strength: weak (the band is optional and mostly empty; one source)
- Counterexamples: most plates leave the band blank; it can be added when the car is re-registered elsewhere; a leasing company's cars carry its head-office province
- Sources: en.wikipedia "Vehicle registration plates of Italy" (1999 EU format, optional province code and year on the right band, "the right band remains empty in most cases"), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Italy

### National plate series as a lower bound on the date
- Look for: a plate `AA 000 AA` with the letters visible on a car that looks new (national serial since 28 February 1994, never reset; letters I, O, Q and U are not used)
- Points to: a lower bound: the photo cannot be older than the first issue of the plate's letter pair; the page lists current series reaching `HA 000AA` in May 2025
- Strength: weak (single source; no year table for older series, so find the issue year in a registry list before using the bound)
- Counterexamples: special series (EE, CD/CC, EI, AM, MM, historic plates) follow their own order; plates can be swapped between cars after a theft or a bad photo edit; the sticker year on the right band is optional and unrelated to the series
- Sources: en.wikipedia "Vehicle registration plates of Italy" (series table through HA in May 2025, letters excluded, 1994 and 1999 formats), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Italy

## Language on signs

### German-Italian bilingual signs in South Tyrol and Ladin in the Dolomites
- Look for: every street plate, road sign and town sign twice, German first or equal (`Bozen/Bolzano`, `Brixen/Bressanone`, `Meran/Merano`, `Straße/Via`); in the Gardena, Badia and Fassa valleys a third line in Ladin
- Points to: the Province of Bolzano/Bozen (South Tyrol); Ladin as well → the Dolomite valleys (Val Gardena, Val Badia in Bolzano; Val di Fassa in Trento)
- Strength: medium (separates South Tyrol from the rest of Italy; German alone could also be Austria or Switzerland, so use it with the Italian line and the plate)
- Counterexamples: German is also spoken in a Walser pocket in the Aosta Valley and in a few small enclaves; Italian-only signs are normal in the Trentino half of the region; in the Province of Trento Ladin is recognised only in the Fassa valley; German-speaking tourists' notices appear on lake Garda
- Sources: en.wikipedia "South Tyrol" (German 57.6 %, Italian 22.6 %, Ladin 3.7 %; official names in three languages), https://en.wikipedia.org/wiki/South_Tyrol; en.wikipedia "Road signs in Italy" (bilingual signs: Italian/German in South Tyrol, Italian/French in the Aosta Valley, Italian/Slovene on the Slovenian border, Italian/Friulian, Italian/Sardinian), https://en.wikipedia.org/wiki/Road_signs_in_Italy; en.wikipedia "Ladin language" (Fassa valley municipalities, Ladin share), https://en.wikipedia.org/wiki/Ladin_language

### French-Italian signs in the Aosta Valley, Slovene signs near Trieste and Gorizia
- Look for: French beside Italian on road and town signs (`Aoste`, `Courmayeur`, `Vallée d'Aoste`); in the provinces of Trieste and Gorizia Slovene names next to Italian ones
- Points to: the Aosta Valley (French has equal status in the region); Slovene → Trieste and Gorizia provinces
- Strength: medium (official regional status; one source for the legal details)
- Counterexamples: French place names also occur in the Waldensian valleys of Piedmont and Franco-Provençal is spoken there, with far fewer signs; Slovene is also used in Friuli's Natisone valleys (Udine); French on a sign in Liguria or the Riviera is usually for tourists
- Sources: en.wikipedia "Languages of Italy" (French equal to Italian in the Aosta Valley; Slovene minorities in Trieste and Gorizia; twelve recognised minority languages), https://en.wikipedia.org/wiki/Languages_of_Italy; en.wikipedia "Road signs in Italy", https://en.wikipedia.org/wiki/Road_signs_in_Italy

## Roads

### State road ID: SS number, SP and SR prefixes
- Look for: a road ID `SS 16` (strada statale), `SP 12` (strada provinciale) or `SR 69` (strada regionale) on a kilometre post, a blue direction sign or a map; the old state roads also have a name (`SS 1 Aurelia`, `SS 7 Appia`, `SS 4 Salaria`)
- Points to: a corridor; low SS numbers (1–137 date from 1928 and follow ancient routes, numbering from city centres) vs numbers up to 700 added later; SP and SR roads were handed to provinces and regions in 2001, so the prefix names the tier; `osm.py route --kind road --ref "SS 1"`
- Strength: medium (an ID is a corridor of hundreds of km; pair it with a kilometre number)
- Counterexamples: since 2018 about 7,000 km of roads were returned to ANAS and took back their SS numbers, so an old SP sign and a new SS sign can describe the same road; the same number repeats with `dir`, `bis`, `ter` suffixes; NSA roads are ANAS roads outside the SS list
- Sources: en.wikipedia "State highway (Italy)" (SS numbering 1 to 700, 1928 numbering from Aurelia/Appia/Salaria, 2001 handover to regions and provinces, 2018 return of about 7,000 km), https://en.wikipedia.org/wiki/State_highway_(Italy)

### Motorway ID in a green octagon, sign colours by road class
- Look for: `A1`, `A14`, `A4` … in a green octagon on a green sign; blue signs with white letters on main roads, white with black in cities, brown for tourist sites; `T1`, `T2`, `T4` for Alpine tunnels
- Points to: one national numbering for all concessionaires (A1 Milan to Naples, A14 Adriatic coast, A16 Naples to Canosa, A30 Caserta to Salerno); `osm.py route --kind road --ref A14`
- Strength: medium (an ID names a corridor; operator logos and toll plazas help to place the section)
- Counterexamples: a motorway junction takes a combination of numbers or the RA prefix; Alpine tunnels with France or Switzerland (T1, T2, T4) are signed like motorways; blue and green signs also appear on roads outside Italy with Italian names (Ticino, Slovenia, San Marino)
- Sources: en.wikipedia "Autostrade of Italy" (single numbering, green octagon, T-tunnels, A2 renamed after 2017, A14, A16, A30 laws of 1961), https://en.wikipedia.org/wiki/Autostrade_of_Italy; en.wikipedia "Road signs in Italy" (directional sign colours), https://en.wikipedia.org/wiki/Road_signs_in_Italy

## Vehicles and special plates

### Special plate series that carry no province
- Look for: `EE` plates (export, temporary), `CD`/`CC` (diplomatic, consular), red-letter `EI` (army), `AM` (air force), `MM` (navy), carabinieri `CC`; the blue band with the EU flag and `I` on the left
- Points to: Italy and a non-provincial vehicle: do not look up a province
- Strength: weak (confirms Italy and the vehicle type only)
- Counterexamples: `CC` is both consular and carabinieri; foreign diplomats in Rome often use their own country's plates
- Sources: en.wikipedia "Vehicle registration plates of Italy" (EE from 1985, CD/CC, EI/AM/MM red prefixes), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Italy

## Architecture

### Trulli: conical dry-stone houses
- Look for: round or square limestone huts with a grey conical roof of stacked slabs, often painted with a white sign on the cone, in fields or whole villages
- Points to: the Itria Valley and the Murge in Apulia (Bari, Brindisi and Taranto provinces); Alberobello is the largest cluster
- Strength: strong for the area when the cone is a dry-stone slab roof, since the building type is specific to this part of Apulia
- Counterexamples: stone huts with conical or domed roofs also exist in other Mediterranean countries (Croatian kažuni, Spanish and Sardinian shelters); recent trulli-style holiday houses and copies are built outside the Itria Valley
- Sources: en.wikipedia "Trullo" (traditional Apulian dry stone hut with conical roof, specific to the Itria Valley in the Murge, Alberobello), https://en.wikipedia.org/wiki/Trullo

### Nuraghi: stone towers in the Sardinian landscape
- Look for: truncated-cone towers of large unmortared basalt or granite blocks, singly or in a ring of towers, in fields, hills and on plateaux
- Points to: Sardinia (more than 7,000 found)
- Strength: strong (the building type is the symbol of the island; no other region has them)
- Counterexamples: modern replicas in parks and hotels; small cairns and defensive towers exist elsewhere; ruined sheepfold walls can look similar from a distance
- Sources: en.wikipedia "Nuraghe" (main megalithic edifice of Sardinia, Nuragic Age 1900–730 BC, more than 7,000 found), https://en.wikipedia.org/wiki/Nuraghe

### Terraced slopes down to the sea in eastern Liguria
- Look for: steep dry-stone terraces with vines and olives falling to cliffs and a village of tall, narrow, pastel houses, reached by a railway or path rather than by a big road
- Points to: the Cinque Terre and nearby eastern Ligurian Riviera (La Spezia and Genoa provinces)
- Strength: medium (terracing also covers other Ligurian and southern coasts; one source)
- Counterexamples: terraces with vines and olives are common on the Amalfi Coast, Cilento, parts of Sicily and on the French Riviera; a heavy flood in October 2011 reshaped some slopes
- Sources: en.wikipedia "Cinque Terre" (terraced landscape to the cliffs, grapes and olives, access by paths, trains and boats), https://en.wikipedia.org/wiki/Cinque_Terre

## Vegetation, climate and terrain

### Fog, flat fields and rice: the Po Valley in winter
- Look for: a dead-flat plain with poplar rows, irrigation canals and paddy fields; in winter a persistent grey fog and damp cold
- Points to: the Po Valley (Piedmont, Lombardy, Emilia, Veneto, Friuli)
- Strength: weak (the plain extends over many provinces; with the month it separates the plain from the hills)
- Counterexamples: fog has become rarer with the urban heat effect and cleaner air; coastal Veneto and Romagna plains look alike; the Tuscan Maremma and the Tavoliere in Apulia are flat but dry in summer
- Sources: en.wikipedia "Po Valley" (fog and mist frequent in winter, flat plain, irrigation), https://en.wikipedia.org/wiki/Po_Valley; en.wikipedia "Climate of Italy" (Po Valley humid subtropical, fog between November and March), https://en.wikipedia.org/wiki/Climate_of_Italy

### Dry Mediterranean summer in the south and on the islands
- Look for: brown dry grass in July and August, olive groves, prickly pear, pines and holm oaks; in the north the same month is green with thunderstorms
- Points to: the Tyrrhenian and Ionian south, Sicily and Sardinia (Csa climate; the coasts of Liguria and the northeast differ)
- Strength: weak (vegetation without a month is always weak; a dry summer excludes the north and the Alpine arc)
- Counterexamples: the Ligurian coast is humid subtropical in some classifications; irrigated fields stay green; a wet summer can occur in Sicily's northeast
- Sources: en.wikipedia "Climate of Italy" (Csa along coasts, distinct dry season in Naples, Rome, Bari, Palermo; Sicily, Sardinia and Apulia with the most sun), https://en.wikipedia.org/wiki/Climate_of_Italy

### Bora wind around Trieste
- Look for: Gulf of Trieste views with streets and bridges fitted with ropes or railings, gusts blowing from the north-east in winter and spring, boats with extra mooring lines
- Points to: Trieste and the north-eastern Adriatic coast
- Strength: weak (a weather effect, not seen in most photos; one source)
- Counterexamples: the bora also blows in Croatia, Slovenia and Montenegro; Rimini, Ancona and Pescara feel it more weakly
- Sources: en.wikipedia "Bora (wind)" (katabatic north-east wind of the Adriatic, strongest around Trieste), https://en.wikipedia.org/wiki/Bora_(wind); en.wikipedia "Climate of Italy" (bora on the Adriatic coast, Trieste), https://en.wikipedia.org/wiki/Climate_of_Italy
