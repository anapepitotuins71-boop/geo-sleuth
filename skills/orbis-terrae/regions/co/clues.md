# Colombia clues

Entries use the shared format (`references/clues/README.md`). Cross-country clues (Spanish text, driving side) are in `references/clues/global.md`. Sources were read on 2026-12-12 as raw Wikipedia wikitext; Wikipedia pages are the only sources fetched, so no entry is marked strong.

Omitted on purpose: **plate-prefix lookup** (the sources fetched give no table of Colombian plate letters to place, and the municipality named on the plate is the registration place, not where the car is) and **mobile 3XX prefixes** (not tied to place). The only lookup is `area-code` (landline dialing zones).

## Text and plates

### Plate format and colour
- Look for: ABC·123 letters-digits plate, black on yellow (private); black on white (commercial/public service); white on green (official, starts with O); motorcycles ABC·12F
- Points to: Colombia
- Strength: medium (single source)
- Counterexamples: other countries also use yellow plates; plates in the 1972-1990 style (white on black, two letters + four digits) still circulate
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Colombia

### Municipality printed under the plate number
- Look for: a city or department name embossed at the bottom of a car plate; "BOGOTA D.C." (since 2000), older "STFE DE BOGOTA" (from 1991) or "BOGOTA D.E." (until 1991)
- Points to: the municipality where the vehicle was registered; the Bogotá variants date the plate
- Strength: weak for the photo location (single source)
- Counterexamples: vehicles are bought and driven across the country; motorcycle plates say "COLOMBIA" instead
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Colombia

### Plate repeated on the side of commercial vehicles
- Look for: a large white decal copy of the plate on the side of a taxi, bus or truck
- Points to: Colombia (all commercial and public-transport vehicles must display it), but the practice also appears in Panama and Peru for taxis
- Strength: weak (single source)
- Counterexamples: taxis in Peru and Panama do the same; see the Peru pack's taxi entry
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Colombia

### Landline numbers: 60X zone code
- Look for: a fixed-line number on a shop sign or van, 10 digits starting 601-608 (e.g. 601 xxx xxxx); mobiles start with 3 (e.g. 300)
- Points to: the dialing zone: 601 Bogotá/Cundinamarca, 602 Valle del Cauca/Cauca/Nariño, 604 Antioquia/Chocó/Córdoba, 605 Caribbean departments, 606 Caldas/Risaralda/Quindío, 607 Santanders/Arauca, 608 Boyacá/Tolima/Huila/Meta/Llanos/Amazon departments/San Andrés. Run `clues.py lookup area-code <number> --country co`
- Strength: medium (single source)
- Counterexamples: before September 2021 numbers had a one-digit zone plus 7 digits (the 60 was inserted), so old signs show e.g. "(1) 222 5555" or just 7 digits; businesses keep numbers; chains show head-office numbers; mobile numbers say nothing about place
- Sources: https://en.wikipedia.org/wiki/Telephone_numbers_in_Colombia

## Roads and vehicles

### Road signs and driving side
- Look for: diamond-shaped warning signs, Vienna-style regulatory signs, driving on the right, metric speed limits (SR-30 style signs)
- Points to: Colombia among right-hand-traffic countries; Colombian signs follow the national Manual de Señalización Vial
- Strength: weak (single source; excludes left-hand countries only)
- Counterexamples: most of the Americas share this sign mix
- Sources: https://en.wikipedia.org/wiki/Road_signs_in_Colombia

### Chiva (escalera) bus
- Look for: a rustic bus painted in bright colours (often yellow, blue and red) with arabesque art, a roof rack with a ladder, bench seats and open sides
- Points to: rural Colombia or Ecuador, mountainous Andean areas; first introduced in the Antioquia department
- Strength: medium (single source)
- Counterexamples: tourist "chiva" party buses in cities; Panama uses "chiva" for white minibuses; Ecuador has the same bus
- Sources: https://en.wikipedia.org/wiki/Chiva_bus

### Mototaxi / tuk-tuk in small towns
- Look for: three-wheeled motorised taxis
- Points to: some towns in Antioquia (e.g. small tourist towns) in Colombia; also used in Peru under the name motocar/mototaxi
- Strength: weak (single source)
- Counterexamples: very common in Peru and elsewhere in Latin America and Asia
- Sources: https://en.wikipedia.org/wiki/Auto_rickshaw

### Red articulated BRT buses and cable cars
- Look for: red articulated or bi-articulated buses running in dedicated lanes with station platforms, with green or blue non-articulated feeder buses; aerial cable cars (Metrocable) attached to a metro system
- Points to: Bogotá and neighbouring Soacha (TransMilenio, opened December 2000); Medellín (Metro plus Metrocable)
- Strength: medium (two Wikipedia pages)
- Counterexamples: Lima's Metropolitano is a similar BRT system inspired by TransMilenio; colours differ
- Sources: https://en.wikipedia.org/wiki/TransMilenio ; https://en.wikipedia.org/wiki/Medell%C3%ADn_Metro ; https://en.wikipedia.org/wiki/Metropolitano_%28Lima%29

## Language

### Regional pronouns and slang on signs and in speech
- Look for: voseo ("vos") in written text or speech; "sumercé"; "usted" between friends; "parce/parcero", "¿Quiubo?", "chimba", "chino" (child)
- Points to: voseo to the Paisa region (Antioquia, Quindío, Risaralda, Caldas) and Valle del Cauca; "sumercé" to Cundinamarca and Boyacá; strong "ustedeo" to Bogotá and Santander; "parce" and "chimba" especially Paisa
- Strength: medium (single source)
- Counterexamples: slang spreads nationwide; "parce" is now used in almost every urban centre; voseo is declining and nonstandard in schools; Costeño speech (aspirated final s) is the Caribbean coast marker
- Sources: https://en.wikipedia.org/wiki/Colombian_Spanish

## Vegetation

### Quindío wax palm
- Look for: extremely tall, slender palms with smooth pale waxed trunks and dark leaf-scar rings, in cloud-forest pasture at 2000-3100 m
- Points to: central and eastern Andes of Colombia (rarely the western range)
- Strength: medium (single source)
- Counterexamples: a disjunct population grows in the Andes of northern Peru; genus Ceroxylon has other species in the Andes
- Sources: https://en.wikipedia.org/wiki/Ceroxylon_quindiuense

### Páramo grassland
- Look for: treeless high-Andean grass and shrub land with rosette plants (Espeletia) in cool, foggy, humid conditions
- Points to: northern Andes: most páramo is in the Colombian Andes (Sumapaz is the largest in the world); also Ecuador, Peru, Venezuela
- Strength: weak (single source; high altitude, not a country)
- Counterexamples: northern Peru and southern Ecuador páramos are drier; puna grassland further south is different
- Sources: https://en.wikipedia.org/wiki/P%C3%A1ramo
