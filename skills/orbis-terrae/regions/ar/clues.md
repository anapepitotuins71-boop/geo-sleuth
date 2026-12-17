# Argentina clues

Entries use the shared format (`references/clues/README.md`). Clues that tell Argentina apart from other countries (voseo, Mercosur plate shape, right-hand traffic) belong in `references/clues/global.md`. Tables: `clues.py lookup postal-code|plate|area-code <value> --country ar`.

## Text and numbers

### CPA postal code on signs, vans and ads
- Look for: a postal code written with a leading letter (`C1425ABC`, `B1900`, `X5000`) on a shop sign, delivery van, parcel or letterbox; the letter is the first character
- Points to: the province, from the first letter: A Salta, B Buenos Aires, C Ciudad Autónoma de Buenos Aires, D San Luis, E Entre Ríos, F La Rioja, G Santiago del Estero, H Chaco, J San Juan, K Catamarca, L La Pampa, M Mendoza, N Misiones, P Formosa, Q Neuquén, R Río Negro, S Santa Fe, T Tucumán, U Chubut, V Tierra del Fuego, W Corrientes, X Córdoba, Y Jujuy, Z Santa Cruz → `clues.py lookup postal-code <value> --country ar`; the first digit is a zone (1 capital and north Buenos Aires, 2 Santa Fe, 3 north-east, 4 north-west, 5 centre-west, 6 west Buenos Aires and La Pampa, 7 east/centre/south Buenos Aires, 8 south Buenos Aires, Río Negro and Neuquén, 9 Patagonia)
- Strength: medium (names where the business is; the CPA is not mandatory, so most signs still show only the 4-digit old code, which carries no letter)
- Counterexamples: a head-office address on a chain's van or ad; a bare 4-digit code gives only the zone; the same letters were used on pre-1995 plates, so a plate letter and a postal letter agree (a letter-only match with no digits is weak)
- Sources: https://en.wikipedia.org/wiki/Postal_codes_in_Argentina (CPA structure, first-letter rule, digit zones); https://en.wikipedia.org/wiki/ISO_3166-2:AR (the same letters per province); https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Argentina (the letters originate in the plates)

### Area code (código de área) on awnings, vans and walls
- Look for: a landline written `(0221) 456-7890`, `0351 …`, `011 4321-0987`, or a mobile `0261 15 …`
- Points to: the region: 11 (011) is Buenos Aires city and the surrounding conurbation (AMBA); 3-digit 2xx/3xx codes are larger cities (221 La Plata, 223 Mar del Plata, 261 Mendoza, 341 Rosario, 351 Córdoba, 381 Tucumán, 387 Salta, 299 Neuquén) and 4-digit codes towns; the table lists 298 of them → `clues.py lookup area-code <value> --country ar`
- Strength: medium (the table is a selection, not the full official list; a business's own landline is usually local)
- Counterexamples: 21 city codes changed in 2011–2012 (Posadas 3752→376, Tandil 2293→249, San Rafael 2627→260 …), so old signs show the former code; mobile numbers keep the code of where they were activated; 0800/0810 numbers are not geographic; a town near a provincial border can share a code zone with the neighbouring province
- Sources: https://www.enacom.gob.ar/indicativos-interurbanos_p143 (ENACOM list of area codes; only the first rows read); https://www.itu.int/dms_pub/itu-t/oth/02/02/T02020000090001PDFS.pdf (the 21 code changes of 2011–2012); https://en.wikipedia.org/wiki/Telephone_numbers_in_Argentina (2-, 3-, 4-digit codes, trunk 0, mobile 15)

### One letter and six digits on an old black plate (1964–1994)
- Look for: a black plate with embossed white characters, one letter then six digits (`C 123456`), sometimes a seventh digit raised above the letter (Buenos Aires province and the capital after a million plates)
- Points to: the province of first registration, from the letter (same letters as the CPA: B Buenos Aires province, C capital, X Córdoba, A Salta, N Misiones, Q Neuquén, P Formosa …) → `clues.py lookup plate <letter> --country ar`; also dates the car to before 1995
- Strength: weak for where the photo was taken; medium when most old cars in a village street share a letter (single source for the full letter table)
- Counterexamples: cars move and were repatented across provinces; plates of 1995–2016 (`AAA 123`) and Mercosur plates (`AB 123 CD`) carry no province; a three-letter plate starting R–X from 1995 belonged to an older car, not to a province (R is Río Negro on old plates only)
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Argentina (letter table, dates of rollout, 1995 format); https://en.wikipedia.org/wiki/ISO_3166-2:AR (letters as province codes)

### Plate series as an earliest date (chronolocation)
- Look for: on a 1995–2016 plate (`ABC 123`) the first letters; on a Mercosur plate (`AB 123 CD`) the first two letters
- Points to: a lower bound on the photo date: 1995–2016 plates started at `AA` in January 1995 and reached `A` Jan 1995, `B` Oct 1996, `C` Mar 1998, `D` Nov 1999, `E` May 2002, `F` Jun 2005, `G` Dec 2006, `H` Feb 2008, `I` Apr 2009, `J` Jul 2010, `K` May 2011, `L` Feb 2012, `M` Jan 2013, `N` Aug 2013, `O` Jul 2014, `P` Jul 2015; Mercosur series started AA Apr 2016, AB Feb 2017, AC Nov 2017, AD Jul 2018, AE Oct 2019, AF Aug 2021, AG Apr 2023, AH Nov 2024, AI Dec 2025; the Mercosur plate also has a blue band with the country name and a map of the Falklands as a security feature
- Strength: medium (single source for the dates; lower bound only, and cars from 1995 for older vehicles started at R)
- Counterexamples: plates were also issued as duplicates (a small D or T between letters and digits) and swapped; re-registered old cars received plates starting R–X in 1995; series dates are approximate ("approximate start dates")
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Argentina (series dates, Mercosur format, duplicate marks)

## Language and toponyms

### Regional dialects of Rioplatense Spanish
- Look for: spoken or written forms: the sheísmo (ll and y pronounced like English "zh" or "sh": "ca-zhe" for calle), voseo imperatives (`vení`, `tomá`, `mirá`) and `vos` in ads and on shop windows; the dialect map lists norteño (north), guaranítico (north-east), cuyano (west), cordobés (centre), litoraleño (coast), bonaerense (east) and patagónico (south)
- Points to: Argentina (and Uruguay) as a whole; inside Argentina the sub-dialect list gives a rough region by ear
- Strength: weak (the same features occur in Uruguay, Paraguay and eastern Bolivia; the sub-dialects are only a hint)
- Counterexamples: voseo is also used in Chile, Central America and Uruguay; Buenos Aires media dialect is heard everywhere in Argentina
- Sources: https://en.wikipedia.org/wiki/Rioplatense_Spanish (dialect list, yeísmo/sheísmo, voseo); https://en.wikipedia.org/wiki/Voseo (use in Argentina advertising, other countries)

### Welsh place names in Chubut
- Look for: town and street names of Welsh origin (Trelew, Gaiman, Dolavon, Trevelin, Puerto Madryn)
- Points to: Chubut Province, around Gaiman, Dolavon, Trelew and Trevelin (the Welsh colony of Y Wladfa, settled from 1865)
- Strength: medium (one source for the colony; names are unusual outside the area)
- Counterexamples: Welsh surnames and business names occur elsewhere in Argentina through migration
- Sources: https://en.wikipedia.org/wiki/Y_Wladfa (Welsh-Argentine community around Gaiman, Dolavon, Trelew and Trevelin; Mimosa landing 1865)

## Roads

### National route numbers: RN 3 along the Atlantic, RN 9 to the north-west, RN 40 along the Andes
- Look for: a road shield or kilometre post with `RN 3`, `RN 9`, `RN 40` (Ruta Nacional)
- Points to: RN 3 runs from Avenida General Paz in Buenos Aires through Buenos Aires, Río Negro, Chubut, Santa Cruz to Tierra del Fuego (it is interrupted by the Strait of Magellan); RN 9 runs from General Paz across Buenos Aires, Santa Fe, Córdoba, Santiago del Estero, Tucumán, Salta and Jujuy to the bridge at La Quiaca (the Buenos Aires–Rosario–Córdoba stretch is the freeway the sources call Panamerican); RN 40 runs about 5,200 km along the Andes from Santa Cruz to Jujuy through eleven provinces → `osm.py route --kind road --ref "RN 40"`
- Strength: medium (an ID gives a corridor; RN 40 crosses eleven provinces, so it needs a km post or a town)
- Counterexamples: sections change number or are duplicated by autopistas; provincial routes use the province's own prefix; a photo of RN 40 in the north and in the far south look nothing alike
- Sources: https://en.wikipedia.org/wiki/National_Route_3_(Argentina); https://en.wikipedia.org/wiki/National_Route_9_(Argentina); https://en.wikipedia.org/wiki/National_Route_40_(Argentina)

### Kilometre posts count from Buenos Aires (km 0 at Plaza Congreso)
- Look for: a kilometre post on a national route with the route number and a distance
- Points to: the distance along that route from its start in Buenos Aires: kilometre zero is the monolith in Plaza del Congreso; RN 3 in Buenos Aires province begins at km 14 at Avenida General Paz and ends there at km 963 → with `osm.py route --kind road` the post places the photo within about a kilometre
- Strength: medium (three sources, but none gives the post's colour: read the number only)
- Counterexamples: roads that have been renumbered or lengthened show old posts; sections transferred to provinces have their own posts
- Sources: https://en.wikipedia.org/wiki/Kilometre_zero (Argentina section: monolith in Plaza Congreso); https://en.wikipedia.org/wiki/National_Route_3_(Argentina) (km 14 to 963 in Buenos Aires province); https://en.wikipedia.org/wiki/Road_signs_in_Argentina (kilometre markers with road name or number since 1855)

## Vehicles and liveries

### Colectivos by line and company (Buenos Aires) and lettered metro lines
- Look for: city buses painted in a company's colours with a line number (`Línea 60`), historically with hand-painted fileteado decoration; underground lines labelled A to E and H, each with a colour
- Points to: Buenos Aires and its suburbs (the colectivo is the Buenos Aires name for the bus; the metro exists only there)
- Strength: weak (colours change with company mergers; other cities have buses with their own liveries)
- Counterexamples: the name colectivo is used across Argentina, so the word alone proves nothing; line numbers are reused in different cities
- Sources: https://en.wikipedia.org/wiki/Colectivo (lines distinguished by number and company colours; origins 1928); https://en.wikipedia.org/wiki/Buenos_Aires_Underground (lines A to E and H, colours)

## Architecture and urban form

### Spanish colonial grid with a central plaza
- Look for: a regular grid of square blocks (cuadras) laid out around a central plaza, with straight streets meeting at right angles
- Points to: towns of the colonial or republican period across the pampas, the north-west and Cuyo; the grid was prescribed by the Laws of the Indies (1573)
- Strength: weak (also common in Uruguay, Chile, Peru and Mexico)
- Counterexamples: newer suburbs and railway towns often depart from the original grid; grids are found in many other former Spanish colonies
- Sources: https://en.wikipedia.org/wiki/Grid_plan (Spanish colonial grids, Laws of the Indies)

## Vegetation, climate and terrain

### Pampas: flat treeless grassland with pampas grass
- Look for: horizon-to-horizon flat plains with grass prairie (Stipa and pampas grass), mostly below 600 m, with wetlands near the coast
- Points to: Buenos Aires, La Pampa, Santa Fe, Entre Ríos and Córdoba provinces (also Uruguay and Rio Grande do Sul)
- Strength: medium (large, uniform area; two sources for extent and vegetation)
- Counterexamples: the same landscape continues in Uruguay and southern Brazil; the low Ventana hills interrupt the plain
- Sources: https://en.wikipedia.org/wiki/Pampas (provinces, grass steppe, low elevations); https://en.wikipedia.org/wiki/Geography_of_Argentina (plains in the east, Andes at the border)

### Patagonian steppe: shingle plains, wind, sheep and oil rigs
- Look for: terraced plains of shingle with sparse low shrubs, strong wind, sheep, oil and gas fields; wet forests on the Andean side; in Tierra del Fuego cool, cloudy and very windy
- Points to: Argentine Patagonia: Neuquén, Río Negro, Chubut, Santa Cruz, Tierra del Fuego; the east coast is warmer and drier than the west
- Strength: medium (distinct biome; sheep farming and oil are the main economies)
- Counterexamples: Chilean Patagonia is the other half of the region; irrigated valleys (Río Negro, Chubut) are green
- Sources: https://en.wikipedia.org/wiki/Patagonia (steppe, shingle plains, climate, sheep and oil)

### Cuyo: irrigated vineyards in an arid Andean foothill
- Look for: rows of vines and poplars watered by canals in desert-brown foothills with the Andes behind; bodegas (wineries)
- Points to: Mendoza (over 60% of national wine), San Juan, La Rioja; also Salta, Catamarca and Río Negro wine areas
- Strength: medium (viticulture is the main activity; two sources)
- Counterexamples: Cafayate (Salta) and the Río Negro valley have vineyards too; Chile's Central Valley is also a wine region across the Andes
- Sources: https://en.wikipedia.org/wiki/Cuyo_(Argentina) (wine-producing region, arid climate, irrigation); https://en.wikipedia.org/wiki/Argentine_wine (Mendoza, San Juan, La Rioja, Salta, Catamarca, Río Negro)

### North-west: Puna plateau, Yungas cloud forest, Chaco plains
- Look for: high arid plateau (Puna), subtropical montane forest (Yungas), sugarcane, tobacco and citrus in the valleys, lithium works in the high Puna
- Points to: Jujuy, Salta, Tucumán, Catamarca, La Rioja (the Argentine Northwest)
- Strength: medium (three sub-regions defined by one source; sugarcane and tobacco belts are typical)
- Counterexamples: the Chaco plain in the east of the region looks like the Chaco proper; the Puna continues into Bolivia and Chile
- Sources: https://en.wikipedia.org/wiki/Argentine_Northwest (Puna, Yungas, Chaco, sugarcane, tobacco, citrus, lithium)

### Gran Chaco dry forest and Mesopotamia wetlands with yerba mate
- Look for: dry broadleaf forest on flat plains (Chaco: Formosa, Chaco, Santiago del Estero, north of Santa Fe); in Mesopotamia between the Paraná and Uruguay rivers lush land, rice paddies, citrus, yerba mate plantations (Misiones), Iberá wetlands (Corrientes) and Iguazú jungle
- Points to: northern Argentina: Chaco region for the dry forest; Entre Ríos, Corrientes and Misiones for Mesopotamia
- Strength: medium (two regions with distinct landscape; one source each)
- Counterexamples: the Chaco continues in Paraguay and Bolivia; Misiones' forest continues in Brazil as Atlantic Forest; Iberá is similar to the Brazilian Pantanal
- Sources: https://en.wikipedia.org/wiki/Gran_Chaco (dry Chaco biome); https://en.wikipedia.org/wiki/Mesopotamia,_Argentina (Paraná and Uruguay rivers, yerba mate in Misiones, Iberá wetlands, Iguazú); https://en.wikipedia.org/wiki/Geography_of_Argentina (Gran Chaco provinces)
