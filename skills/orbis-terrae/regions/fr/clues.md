# France clues

Entries use the shared format (`references/clues/README.md`). Clues that tell France apart from other countries belong in `references/clues/global.md`. Scope: metropolitan France first; the overseas départements (971 to 974, 976) are in the tables; the collectivities (975, 977, 978, 98x) are not.

## Text and numbers

### Postal code on shop signs, vans and ads
- Look for: a 5-digit number next to a commune name on an awning, delivery van, poster, letterbox or invoice (`69003 Lyon`, `F-33000 Bordeaux`, `75008 Paris`)
- Points to: the first two digits are the département of the delivery post office (three digits overseas: 971 Guadeloupe, 972 Martinique, 973 Guyane, 974 La Réunion, 976 Mayotte) → `clues.py lookup postal-code <number> --country fr`; Paris, Lyon and Marseille end with the arrondissement (75008 = 8th), a `…000` code is usually the préfecture
- Strength: medium (names where the business is; the head-office address on a chain's van breaks it)
- Counterexamples: about 23 communes (2022) carry the code of a neighbouring département because their mail is routed from there (Laveyrune, Ardèche, has 48250, the Lozère code; Le Fresne-sur-Loire, Loire-Atlantique, has 49123); all of Corsica uses the old 20 (201xx Corse-du-Sud, 202xx and 206xx Haute-Corse); `00` is military mail; 980xx is Monaco, a separate state; CEDEX codes belong to organisations
- Sources: en.wikipedia "Postal codes in France" (first two digits = département, 3 digits overseas, arrondissement codes, CEDEX, Monaco 980xx, Le Fresne-sur-Loire), https://en.wikipedia.org/wiki/Postal_codes_in_France; fr.wikipedia "Code postal en France" (201xx / 202xx for Corsica, Ajaccio 20000, 23 communes in 2022, Laveyrune), https://fr.wikipedia.org/wiki/Code_postal_en_France

### Département number at the right end of an old FNI plate
- Look for: a plate like `1234 ABC 75` or `123 AB 2A`: one to four digits, one to three letters, then two digits (three overseas); the pre-2009 FNI system; often a small region logo above or beside the number on plates with the blue band
- Points to: the département where the car was registered in 1950–2009 → `clues.py lookup plate 75 --country fr` (type only the last two or three characters)
- Strength: weak for where the photo was taken; medium when most older cars in a quiet village street share one code
- Counterexamples: owners had to re-register when they moved, so a plate is usually fresh, but cars are sold between départements before then; corporate fleets were registered in low-tax départements such as Oise (60) until 1999; plate codes 75 and 78 covered more before the 1968 Paris-region split (Seine, Seine-et-Oise), and 91–94 were Algerian départements before 1962; special plates (WW temporary, green diplomatic, military with a unit digit, police and fire) have no département code
- Sources: en.wikipedia "Vehicle registration plates of France" (FNI format, département code at the right, re-registration on moving, Oise quirk until 1999, 1968 split, Algerian codes 91 to 94), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_France

### Region band on a new SIV plate (AA-123-AA)
- Look for: a blue band at the right with a two-digit number and a region logo (Île-de-France, Brittany's flag, Corsica's flag, Alsace's coat of arms …) on a plate `AB-123-CD` issued from 15 April 2009
- Points to: the département and region the **owner chose** → it says where the owner has ties (home, family, holiday home), not where the car was registered; the registration itself carries no location
- Strength: weak (a hint for the owner's home area only; one source)
- Counterexamples: the code can be changed at any time without new papers; many owners pick their birth département, a holiday département or a fashionable one; hire and fleet cars show the company's choice; a logo cannot belong to a region the chosen département is not in, so logo and number agree even when they say nothing about the owner's current home
- Sources: en.wikipedia "Vehicle registration plates of France" (SIV 15 April 2009, free choice of département, region symbol must match, Alsace coat of arms and Brittany and Corsica flags), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_France

### Plate details as a chronolocation bound (FNI and SIV)
- Look for: blue EU band with `F` on the left (introduced 1998, compulsory on new plates 2004); a white front and **yellow** rear plate (until 2007; since then white rear plates are allowed); reflective plates (introduced 1963, compulsory on new cars 1993); SIV letters `AA` upward from April 2009
- Points to: lower bounds on the date: a plate with the blue band cannot be pre-1998; a white rear plate with SIV format cannot be older than April 2009; SIV letter series advance nationally (first car AA-001-AA; no I, O, U or SS; the series skip from HZ to JA, NZ to PA, SR to ST and TZ to VA)
- Strength: weak (only bounds; a car can carry an older plate for decades; single source)
- Counterexamples: classic cars may carry black plates without the blue bands; a plate can be swapped; the SIV series started in 2004 for small mopeds with fewer characters; FNI plates were issued in each département on its own schedule
- Sources: en.wikipedia "Vehicle registration plates of France" (blue band 1998 and 2004, yellow rear plate until 2007, reflective plates 1963 and 1993, SIV numbering and skips), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_France

### Special plates: red (transit, free zones), green (diplomatic), WW
- Look for: red plates with white characters, a red plate with the regional code on the right, green plates with orange or white lettering, SIV plates starting with `WW` or `W`
- Points to: red plate with a regional code on a car bought in the free-trade zones of Gex or Savoie (Ain and Savoie border area); a red plate with an expiry date instead of a code is a vehicle in transit; green plates are diplomatic; `WW` is temporary
- Strength: weak (flags a vehicle category; the Gex and Savoie red plate is a local hint)
- Counterexamples: the zones are small; diplomatic cars are mostly in Paris and a few cities; transit plates can be anywhere
- Sources: en.wikipedia "Vehicle registration plates of France" (red plates for transit and for Gex and Savoie, green diplomatic plates, WW temporary plates), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_France

### Landline number: overseas prefix, or an old metropolitan zone
- Look for: a ten-digit number written in pairs (`01 42 68 53 00`, `+33 4 91 …`, `0590 12 34 56`) on a sign, awning or van
- Points to: overseas fixed lines 0262/0263 (Réunion), 0269 (Mayotte), 0590 (Guadeloupe, also Saint-Barthélemy and Saint-Martin), 0594 (Guyane), 0596 (Martinique) → `clues.py lookup area-code <number> --country fr`. Metropolitan 01–05 numbers return no place on purpose: read the old zone by hand (01 Île-de-France, 02 north-west, 03 north-east, 04 south-east, 05 south-west) only as a weak hint for a sign that predates 2023, and record it with `board.py add`/`evidence` at a low weight, never `board.py apply`
- Strength: medium for the overseas prefixes (each territory keeps its own numbers); weak, historical only, for 01–05
- Counterexamples: since 1 January 2023 a metropolitan number is no longer tied to its zone (a subscriber who moves keeps it; a new line may get another zone's number, Arcep); numbers were already portable between operators since 2006; 06/07 are mobiles; 08 special numbers and 09 box (VoIP) numbers are not geographic; 0508 is Saint-Pierre-et-Miquelon
- Sources: en.wikipedia "Telephone numbers in France" (zones 01 to 05, 09 for VoIP, overseas prefixes), https://en.wikipedia.org/wiki/Telephone_numbers_in_France; Arcep "Fin du découpage géographique des numéros fixes" (1 January 2023), https://www.arcep.fr/mes-demarches-et-services/consommateurs/fiches-pratiques/fin-du-decoupage-geographique-des-numeros-fixes-les-nouvelles-regles-en-vigueur.html

## Language on signs

### Breton names next to French in Brittany
- Look for: town-entry signs and street plates with a second Breton name (`Roazhon` under `Rennes`), place names starting with `Plou-` (Plouhinec), and the black-and-white Gwenn-ha-du flag
- Points to: Brittany (Finistère, Côtes-d'Armor, Morbihan, Ille-et-Vilaine) and the historical Loire-Atlantique; Breton is the western two-thirds
- Strength: medium (names in Breton separate Brittany from the rest of France)
- Counterexamples: Loire-Atlantique (Nantes) is historic Brittany but not in the administrative region; Gallo (a langue d'oïl) is spoken in the east of Ille-et-Vilaine; Cornish and Welsh names look similar but are in other countries; a Breton flag is flown by enthusiasts elsewhere
- Sources: en.wikipedia "Brittany" (Breton names Roazhon, Plouhinec, Breton revival and bilingual schools, Nantes excluded from the 1956 region), https://en.wikipedia.org/wiki/Brittany; en.wikipedia "Languages of France" (Breton as a regional language), https://en.wikipedia.org/wiki/Languages_of_France

### Alsatian (German) names and half-timbered houses in Alsace
- Look for: street plates in French and Alsatian/German (`rue`/`Strasse`), German-looking village names, tall houses with exposed timber frames and flat tiles, stork motifs (the A35 is nicknamed the Storks' motorway)
- Points to: Alsace (Bas-Rhin 67, Haut-Rhin 68), and the Moselle (57) for German-looking names
- Strength: medium (the timber-framed vernacular is also common in nearby Germany and Switzerland; with French signage it points to Alsace-Moselle)
- Counterexamples: half-timbered houses also stand in Normandy, Champagne, Lorraine and the Loire valley; German-looking names occur along the Belgian and Luxembourg borders and in Lorraine Franconian areas of Moselle; the stork is a cultural symbol of Alsace but nests in other regions too
- Sources: en.wikipedia "Alsace" (street signs often bilingual, Alsatian dialect, timber-framing as the traditional habitat), https://en.wikipedia.org/wiki/Alsace; en.wikipedia "Autoroutes of France" (A35 l'Alsacienne, Storks' motorway), https://en.wikipedia.org/wiki/Autoroutes_of_France; en.wikipedia "Languages of France" (Alsatian 660,000 speakers, Lorraine Franconian), https://en.wikipedia.org/wiki/Languages_of_France

### Corsican and Italian-looking names in Corsica
- Look for: Corsican or Italian-form names on town signs (the French name is sometimes painted over), round Genoese watch towers on headlands
- Points to: Corsica (2A and 2B); the Genoese towers line the coast
- Strength: medium (separates Corsica from mainland Provence; the towers are the stronger cue)
- Counterexamples: Genoese-style towers also stand on Ligurian and Sardinian coasts; Corsican activists have blacked out French names on road signs
- Sources: en.wikipedia "Corsica" (Genoese rule 1284 to 1755, coastal towers, signs with French names removed), https://en.wikipedia.org/wiki/Corsica; en.wikipedia "Languages of France" (Corsican as an Italo-Dalmatian language), https://en.wikipedia.org/wiki/Languages_of_France

## Roads

### Autoroute numbers cluster by region; routes nationales radiate from Paris
- Look for: a blue-box motorway `A 7`, `A 35`, `A 89`; a red national road `N 7` on a kilometre post; `péage` (toll) signs
- Points to: A1, A3, A4, A5, A6, A10, A13, A14, A15, A16 leave Paris clockwise; 20s north and north-west, 30s east, 40s Alps (A40 = the white motorway), 50s south-east, 60s south, 70s centre, 80s west; named motorways (A6/A7 du Soleil, A35 l'Alsacienne, A26 des Anglais); N 1 runs to Calais, N 7 to the Côte d'Azur; `osm.py route --kind road --ref A7`
- Strength: medium (an ID is a corridor; the regional band narrows it)
- Counterexamples: A89 crosses the country from south-west to east in the 80s; many N roads were downgraded to D roads (N 7 among them), so signs and maps differ; in Brittany most motorways are free of toll, elsewhere 76 % are toll roads
- Sources: en.wikipedia "Autoroutes of France" (clustering of numbers by region, named routes, toll share, A89), https://en.wikipedia.org/wiki/Autoroutes_of_France; en.wikipedia "Route nationale" (clockwise radial numbering from Paris, point zéro at Notre-Dame, N 7 Paris to Italy, downgrades), https://en.wikipedia.org/wiki/Route_nationale

### Départemental road `D 123`: the number belongs to the département
- Look for: a road ID `D 790` on a road sign or a kilometre post
- Points to: a road inside one département (378,000 km of routes départementales against 21,100 km of national roads and motorways in 2010); the same `D` number repeats in every département, so the number alone is ambiguous; combine with a commune name or a kilometre value and `osm.py route --kind road --ref "D 790"`
- Strength: weak (the ID alone is ambiguous across 96 départements; single source for the lengths)
- Counterexamples: former N roads transferred to the départements keep their old posts for years; motorway-parallel roads have their own D number; a few départements renumbered their roads in the 2000s
- Sources: en.wikipedia "Route nationale" (routes départementales 378,000 km against 21,100 km of national and motorway in 2010; transfer to the départements), https://en.wikipedia.org/wiki/Route_nationale

### Blue signs for motorway destinations, `péage` toll plazas
- Look for: blue direction signs with a motorway logo on motorway-reached destinations, the word `péage`, emergency call boxes, the 107.7 MHz traffic radio sign
- Points to: France (also Monaco's approaches); toll plazas name the operator (APRR, ASF, Sanef, Cofiroute, Escota, AREA, ATMB), which fixes the corridor
- Strength: medium (operator and corridor; not the département)
- Counterexamples: Italian and Spanish motorways use similar toll plazas; Brittany's free motorways have no plazas; some operators merged
- Sources: en.wikipedia "Autoroutes of France" (blue destination signs, péage, operators and lengths, 107.7 MHz), https://en.wikipedia.org/wiki/Autoroutes_of_France; en.wikipedia "Road signs in France" (conventions), https://en.wikipedia.org/wiki/Road_signs_in_France

## Vegetation, climate and terrain

### Bocage: small fields with thick hedgerows and sunken lanes
- Look for: small pastures and fields enclosed by tall thick hedgerows on earth banks, narrow lanes below field level, scattered farms
- Points to: western France: Normandy (Manche, Calvados, Orne), Brittany, Pays de la Loire and the west of the Massif Central
- Strength: medium (hedgerow landscapes of this density are typical of the west; remaining Breton bocage has shrunk since the 1960s)
- Counterexamples: bocage also exists in southern England, Ireland and Belgium; Breton hedges have been removed on large areas for modern farming
- Sources: en.wikipedia "Bocage" (terrain of mixed woodland and pasture, hedgerows on banks, sunken lanes, Normandy), https://en.wikipedia.org/wiki/Bocage; en.wikipedia "Brittany" (Breton bocage almost disappeared since the 1960s), https://en.wikipedia.org/wiki/Brittany

### Mistral: cypress windbreaks and trees leaning south
- Look for: rows of tall cypresses on the north-west side of fields and houses, trees leaning toward the south or south-east, stone farmhouses with few north windows
- Points to: the lower Rhône valley and Provence, including Languedoc's north-east plain
- Strength: medium (a good indicator of the lower Rhône valley and la Crau)
- Counterexamples: cypress windbreaks are also planted in Tuscany, Catalonia and the Languedoc-Roussillon plain with the tramontane; decorative cypresses stand in cemeteries across southern Europe
- Sources: en.wikipedia "Mistral (wind)" (trees lean south in the Rhône valley and la Crau, cypress windbreaks, Provence and Languedoc), https://en.wikipedia.org/wiki/Mistral_(wind)

### Oceanic, semi-continental, mountain and Mediterranean climates
- Look for: green year-round pastures and mild winters (west); hot summers, cold snowy winters (Alsace, Franche-Comté, Lorraine); dry summers (south-east); snow-covered peaks (Alps, Pyrenees)
- Points to: oceanic (Brest, west and north-west), semi-continental (Besançon, east), Mediterranean (Provence, Languedoc, Corsica), mountain (Alps, Pyrenees, Vosges, Massif Central); a large part of the country is Cfb, the Mediterranean margin Csa
- Strength: weak (vegetation without a month is always weak; best to exclude the south from a green summer photo)
- Counterexamples: Alsace's rain shadow behind the Vosges is drier than the rest of the east; irrigated fields stay green in Provence; altitude overrides latitude
- Sources: en.wikipedia "Climate of France" (oceanic, semi-continental, mountain, Mediterranean types, Brest, Besançon, Cfb and Csa, Alsace föhn effect), https://en.wikipedia.org/wiki/Climate_of_France
