# Mexico clues

Entries use the shared format (`references/clues/README.md`). Cross-country clues that lead here (driving side, plate shape, script) are in `references/clues/global.md`. The admin1 level of this pack is the entidad federativa (31 states and Mexico City). Tables for postal codes and phone codes: `clues.py lookup postal-code|area-code <value> --country mx`. There is no plate table (see "Plate letters and numbers: why there is no table").

## Text and numbers

### Código postal on signs, street plates and ads
- Look for: a five-digit CP (`C.P. 06600`, `CP 44100`) on a shop sign, delivery van, invoice or street-name plate; the first two digits matter here
- Points to: the state, via the first two digits: 01-16 Ciudad de México, 20 Aguascalientes, 21-22 Baja California, 23 Baja California Sur, 24 Campeche, 25-27 Coahuila, 28 Colima, 29-30 Chiapas, 31-33 Chihuahua, 34-35 Durango, 36-38 Guanajuato, 39-41 Guerrero, 42-43 Hidalgo, 44-49 Jalisco, 50-57 Estado de México, 58-61 Michoacán, 62 Morelos, 63 Nayarit, 64-67 Nuevo León, 68-71 Oaxaca, 72-75 Puebla, 76 Querétaro, 77 Quintana Roo, 78-79 San Luis Potosí, 80-82 Sinaloa, 83-85 Sonora, 86 Tabasco, 87-89 Tamaulipas, 90 Tlaxcala, 91-96 Veracruz, 97 Yucatán, 98-99 Zacatecas → `clues.py lookup postal-code <value> --country mx`
- Strength: strong (built from the full national list, one state per prefix in the dataset)
- Counterexamples: a chain's van or a mail-order box carries its head office; a colonia at a state line may use the neighbour's range; the leading zero is lost when typed as a number (6600 is 06600); five-digit codes from the US, France, Spain, Germany and others look alike, so use `--country mx` only when other clues point to Mexico
- Sources: https://github.com/zauberware/postal-codes-json-xml-csv (GeoNames data for Mexico, CC BY 4.0)

### Clave LADA on shop signs and vans
- Look for: a phone number with its area code (`(33) 1234 5678`, `55 1234 5678`, `998 123 4567`) on a van, shop sign, billboard or wall ad; 55/56 Mexico City, 33 Guadalajara, 81 Monterrey are the two-digit codes, all others have three digits
- Points to: a city or region and its state: 222/221 Puebla, 442/446 Querétaro, 614 Chihuahua, 656/657 Ciudad Juárez, 662 Hermosillo, 664/663 Tijuana, 686 Mexicali, 722/729 Toluca, 998 Cancún, 999/990 Mérida; a code that spans two or three states is listed as several places → `clues.py lookup area-code <value> --country mx`; the first digit of a LADA is a macro-region (2 east, 3 west, 4 centre-north, 5 centre, 6 north-west, 7 south-west/Hidalgo-Morelos, 8 north-east, 9 south-east)
- Strength: medium (every code is backed by two sources: the directories and either libphonenumber's numbering data or the Wikipedia locality lists (checked 2026-12-12))
- Counterexamples: mobile numbers keep their area code after a move; 800 numbers are toll-free; the old 01, 044 and 045 prefixes and the `+52 1` mobile prefix are all dropped by the lookup; a business may print a head-office number
- Sources: https://skipcall.io/es/blog/ladas-de-mexico; https://infolada.com.mx/ladas/; https://en.wikipedia.org/wiki/Telephone_numbers_in_Mexico (10-digit numbers since 2019 and the overlay pairs)

### Plate letters and numbers: why there is no table
- Look for: the letters and digits of a plate (`ABC-123-A`, `A12-BCD`, `JAL-1234`) and the state name printed on it
- Points to: nothing by itself: each state issues its own series, formats change by year and by vehicle type (private, taxi, transport, motorcycle), and letter ranges overlap between states, so there is no sourced letter-to-state table in this pack; the state name printed along the plate's top or bottom edge (`JALISCO`, `NUEVO LEÓN`) is the state clue, and federal and diplomatic plates are separate
- Strength: weak for the letters, medium for the printed state name
- Counterexamples: cars are bought across states and keep their plates for a while; the plate shows where the car was registered, and Mexico City and Estado de México plates are common everywhere; fronterizo (border-region imported) cars carry plates of the border states; the standard format changes after national reforms and old plates stay in use
- Sources: case; https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Mexico (not re-fetched)

### Plate background color (usable even when blurry)
- Look for: the overall background color and graphic placement of the rear plate; no need to read the characters
- Points to: state level. Per the reference chart used in the video, nearly pure white plates are Mexico City and Nuevo León; most other states carry prominent colored graphics or color bands
- Strength: medium (single source)
- Counterexamples: vehicles from other states; states change plate designs; federal plates are a separate system; overexposure
- Sources: v002

### Street-name plates with colonia and CP (Mexico City) and cross-street style (Yucatán)
- Look for: a street plate that carries the street name, `Col.` plus the colonia and a CP, and the alcaldía (typical of Mexico City and large cities); or streets named by number with cross streets written `Calle 60 x 55 y 57` (the `x` or `por`) as in Mérida and the Yucatán peninsula
- Points to: Mexico City (colonia and CP on the plate); Mérida and the peninsula (numbered streets with even numbers running one way and odd the other, the `x` cross-street style on house signs)
- Strength: medium (the Mexico City design is well known; the Mérida pattern holds in the centre of Mérida, Valladolid, Campeche and Cancún's old districts)
- Counterexamples: other cities also add CP to the plate; other cities also number their streets; plates are replaced in different years and some are missing; a house number can be `S/N` (sin número)
- Sources: case

### Public-works signs naming the state government
- Look for: a large sign at a construction site (`OBRA`) with a government logo and name (`Gobierno del Estado de …`, `Gobierno de Jalisco`, `Gobierno de Nuevo León`), the administration's years and a project number
- Points to: the state named on the sign, with the municipality when the sign names it (`H. Ayuntamiento de …`)
- Strength: medium (the name is explicit; the photographer may be outside the state)
- Counterexamples: federal programmes (SEDATU, SCT, CFE) carry the federal logo and no state; municipal signs name the town only; a sign may be old or from a previous administration; the same logo may be used by a neighbouring state's agency after cooperation
- Sources: case

## Roads

### Federal highway shields and kilometre posts
- Look for: a shield with the route number (`MEX 15`, `MEX 200`) or a white post with black numerals and `Km` at the roadside; toll roads signed `cuota` vs free roads `libre`
- Points to: the route and a position on it: odd numbers run north-south and even east-west, and numbers rise from west to east (1 Baja California peninsula, 15 Pacific north-west to Mexico City, 45 central north-south, 85 and 57 the eastern/central corridors, 200 the Pacific coast, 180 the Gulf coast, 190 Oaxaca and Chiapas, 307 the Quintana Roo coast); the kilometre post measures along the route from its start in the state
- Strength: medium (the numbering rule is official; the examples list a few trunk routes only)
- Counterexamples: state routes (`Carretera Estatal`, state-number shields) look similar, kilometre posts restart at a state border and after route changes and toll roads carry their own kilometre posts
- Sources: https://en.wikipedia.org/wiki/Mexican_Federal_Highway_system (not re-fetched); case

### Topes and vibradores
- Look for: speed bumps (`topes`) at the entrance and exit of every town, sometimes painted yellow or with warning posts and hand-lettered signs `TOPE` or `Reductor de velocidad`, and rumble strips (`vibradores`); vendors selling at the bump are a common sight in some regions
- Points to: Mexico (the country-level clue belongs to `references/clues/global.md`); inside the country they are universal in rural and town roads, so they add nothing to a state
- Strength: weak (it only confirms the country)
- Counterexamples: speed humps also exist in many other countries, so the clue confirms Mexico only with the sign wording or the town context
- Sources: case

## Commerce and infrastructure

### OXXO, Soriana, Chedraui and other chains
- Look for: a red-and-yellow OXXO convenience store, a Soriana or Chedraui supermarket, Coppel and Elektra stores, Farmacias Guadalajara, Farmacia del Ahorro, Calimax (Baja California), Casa Ley (the north-west)
- Points to: Mexico; regional chains narrow it: Calimax is Baja California, Casa Ley the north-west and Sinaloa, Chedraui (founded in Xalapa) is strong in Veracruz and the south-east, Soriana in the north, Farmacias Guadalajara in Jalisco and the west
- Strength: weak (national chains are everywhere; regional ones are weak to medium)
- Counterexamples: chains expand beyond their home regions; OXXO also exists in Colombia, Chile, Peru and Brazil, so it does not prove Mexico alone
- Sources: case

### Painted party walls and political posters
- Look for: a long whitewashed wall (`barda`) painted with a party logo and colours: red-white-green PRI, blue PAN, dark red MORENA, orange Movimiento Ciudadano, yellow PRD, green PVEM
- Points to: a state's political landscape in the year of the paint; a wall dominated by one party shows who was strong locally at the time, not a fixed pattern
- Strength: weak (parties change and paint lasts for years)
- Counterexamples: alliances use combined colours; rural walls repaint every election; old logos fade; a neighbouring state's candidate may campaign across the border
- Sources: case

### Rooftop tinacos and rebar columns
- Look for: black or blue water tanks (`tinacos`, often Rotoplas) on flat concrete roofs, rusty rebar sticking up from roof edges, unfinished upper floors
- Points to: a Mexican residential neighbourhood; tinacos on every roof point to areas with intermittent water supply
- Strength: weak (inside Mexico it is nearly universal)
- Counterexamples: tinacos also appear in Central America; sloped tile roofs in colonial towns and historic centres hide them; roof tanks are also standard in India and parts of Central America
- Sources: case

### Tall single tubular steel transmission poles along roads
- Look for: a gray single tubular steel pole with three tiers of curved crossarms on one side and long insulator strings; the shorter poles beside it carry distribution lines
- Points to: a high-voltage transmission corridor; check OpenInfraMap for which roads lines of this voltage follow in that city, and use that to filter road segments within the city
- Strength: weak (can't fix the city)
- Counterexamples: different voltages look similar; OSM power data may be missing lines or lack voltage tags
- Sources: v002
