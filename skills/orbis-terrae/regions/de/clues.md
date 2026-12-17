# Germany clues

Entries use the shared format (`references/clues/README.md`). Clues that tell Germany apart from other countries belong in `references/clues/global.md`. Lookups: `clues.py lookup plate|area-code|postal-code <value> --country de`.

## Text and numbers

### District letters on a number plate (Unterscheidungszeichen)
- Look for: the 1–3 letters at the left of a plate, before the first space or hyphen and the round seal (`M-AB 1234`, `B XY 123`, `HH AB 123E`, `ÜB-XY 12`)
- Points to: the district (Landkreis or kreisfreie Stadt) that registered the car → `clues.py lookup plate <letters> --country de` or `board.py apply --kind plate --value <letters>`; the first letters of the pair after the separator are the owner's own letters, not a place
- Strength: weak for where the photo was taken; medium when several parked cars in a quiet village street share one code (cars are mostly registered where the owner lives)
- Counterexamples: since the 2012 liberalisation, old codes are back, so one district has several codes and a few codes serve several districts (the table lists them all; `BK`, `HD`, `WOR`, `ÜB`); a city and its surrounding district often share one code (`M`, `A`, `HN`, `KS`); leasing and rental fleets are registered at the company's seat, not where the car drives; seasonal and personalised plates keep the code, so a typed `MAB 1234` without a separator cannot be cut
- Sources: Kraftfahrt-Bundesamt-derived list with footnotes ("Stadt- und Landkreis führen das gleiche Unterscheidungszeichen", multi-district codes), https://github.com/openpotato/kfz-kennzeichen; en.wikipedia "Vehicle registration plates of Germany" (1–3 letters, reintroduced codes, the space matters), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Germany; en.wikipedia list as JSON (cross-check, 2023), https://github.com/MarkTiedemann/unterscheidungszeichen

### Old codes of abolished districts on older cars
- Look for: a code that is not in the current list of a district, on a car that looks 10+ years old (`MT`, `WEB`, `ESA`, `SOL`, `HUS`)
- Points to: the former district of that code, now merged into a larger one (`MT` Montabaur → Westerwaldkreis; `HUS` Husum → Nordfriesland) → the plate table marks these "old code, no longer issued"
- Strength: medium (the code names the former district exactly, as the car's origin; 52 such codes are in the table)
- Counterexamples: some old codes have been reintroduced since 2012 and are issued again (`BR`, `DS`, `MÜL`, `NEU` among others), so a new car can carry them; cars are sold across districts
- Sources: KBA-derived list of phasing-out codes with their former district and the registering district today (`kennzeichen.auslaufend.csv`), https://github.com/openpotato/kfz-kennzeichen

### Registration seal (Zulassungsplakette) between the letters and the digits
- Look for: a round sticker about 45 mm wide on the plate with a coat of arms in colour; on the front and rear plate; a small ring of text around it names the state and the registering office
- Points to: the Land (coat of arms: the Bavarian lozenges, the Berlin bear, the Hessian lion, …) and the exact registration office (district or city); federal vehicles carry the federal eagle instead → read the ring text and look the district up in the plate table
- Strength: medium (single source for the sticker's description; identifies Land and office, but only where the car was registered)
- Counterexamples: the seal is only legible at close range or in a high-resolution photo; stickers fade or are replaced after a re-registration in another district, and old cars keep a seal of a district they no longer belong to
- Sources: en.wikipedia "Vehicle registration plates of Germany" (45 mm sticker with the state seal, state name and issuing district printed on it, federal eagle on federal vehicles), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Germany

### Inspection sticker colour and year (HU-Plakette)
- Look for: the second sticker on the rear plate above the seal: a coloured disc with a number at the centre (the year the next inspection is due) and a black notch mark at the 12 o'clock position that points to the month
- Points to: the colour repeats every six years, so the colour plus the number gives the due year: copper brown 2022, light pink 2023, yellow-green 2024, yellow-orange 2025, sky blue 2026, lemon yellow 2027, then copper brown again in 2028. The sticker is normally issued for two years, so a photo is most likely taken in the due year or the two years before it; a photo after the due year means an overdue car
- Strength: medium (single source for the colour cycle; the sticker limits the capture date, not the place)
- Counterexamples: the sticker is the due date, not the inspection date, and cars are driven past it; the interval is not always two years (new cars get a longer first period), so the window is a guess; a number and colour that do not fit together (a 2025 number on a blue disc) means a misread or a forged sticker
- Sources: en.wikipedia "Vehicle registration plates of Germany" (colour by due year since 1974, month notch at the top, six-year cycle), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Germany

### Plate font and European strip as a date
- Look for: plate type: black characters in the tamper-resistant FE-Schrift with equal-width characters and a blue strip on the left with the stars and the letter `D`, against older plates with the DIN 1451 font and no strip
- Points to: FE-Schrift plates were introduced in 1994 and became mandatory in 2000, so a plate with the DIN 1451 look is from before 2000 and the car is old; both plate types are still valid
- Strength: weak for dating (single source; old plates can stay on a car until it is re-registered)
- Counterexamples: old-timer (`H`) and some enthusiast cars keep the older plates; a replica or fashion plate is possible; the strip is also on plates in the rest of the EU
- Sources: en.wikipedia "Vehicle registration plates of Germany" (FE-Schrift introduced 1994, mandatory 2000, easier OCR than DIN 1451, EU strip with D), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Germany

### Plates that carry no district
- Look for: plates starting with `Y` (`Y-123 456`), `X`, `BD`, `BP`, `THW`, a digit (`0-123-4`) or a Land code of three letters (`BYL`, `NRW`, `SH`, `MVL`)
- Points to: not a place of registration: `Y` is the Bundeswehr, `X` NATO headquarters, `BD` federal ministries, `BP` Bundespolizei, `THW` the civil protection service, `0` diplomatic missions (registered in Berlin or Bonn), the Land codes are state governments and parliaments (for example `BYL` Bavaria) → no district lookup; the vehicle can be anywhere, but diplomatic and federal plates are common around Berlin and Bonn
- Strength: weak (they remove a plate as a location clue rather than give one)
- Counterexamples: the plate table answers with `not applicable` for these, which is correct; a misread `Y` or `0` can look like a letter code
- Sources: en.wikipedia "Vehicle registration plates of Germany" (Y, 0, X, BP, BD, BW, THW and Land codes), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Germany; KBA-derived list of special codes (`sonderkennzeichen.csv`, registering offices in Berlin and Bonn), https://github.com/openpotato/kfz-kennzeichen

### Landline area code (Vorwahl) on signs and vans
- Look for: a number starting with `0` and 2–5 digits before the subscriber number on a shop sign, a van or an ad (`030 …`, `0201 …`, `+49 89 …`); inside Germany the first digits after 0 say where the line was allocated
- Points to: the town network: Berlin 030, Hamburg 040, Frankfurt 069, München 089 (two digits), a three-digit code for big cities (0201 Essen, 0211 Düsseldorf, 0221 Köln, 0341 Leipzig, 0711 Stuttgart), longer codes for smaller towns → `clues.py lookup area-code <number> --country de`; the table holds the 2- and 3-digit codes and the longer codes named after a district town
- Strength: medium (official numbering plan; businesses usually keep a local landline; single source for the list)
- Counterexamples: `015x`/`016x`/`017x` are mobile, `0800` free, `0900` premium, `032` national numbers: none geographic; numbers can be ported or be VoIP; a company's signage can carry its head-office line; most 4- and 5-digit codes are not in the table
- Sources: en.wikipedia "Telephone numbers in Germany" (2–5 digit geographic codes, 15/16/17 mobile, 800, 900, 32, the four 2-digit codes), https://en.wikipedia.org/wiki/Telephone_numbers_in_Germany; Bundesnetzagentur list of Ortsnetzkennzahlen as JSON, https://github.com/pigulla/ortsnetzkennzahlen

### Postcode (Postleitzahl) on signs, parcels and ads
- Look for: a 5-digit number in front of a town name (`80331 München`, `D-04109 Leipzig`) on a business sign, a delivery van, a poster
- Points to: the first two digits are the Leitregion: `0` Saxony and parts of Brandenburg, Thuringia and Saxony-Anhalt, `1` Berlin and Brandenburg, `2` Hamburg, Bremen and the north, `8` southern Bavaria; many regions cross a Land border, and the table lists every Land and, with three digits, the districts → `clues.py lookup postal-code <number> --country de`
- Strength: medium (names where the business is; single source for the structure)
- Counterexamples: large customers (mail-order firms, ministries) have own codes; three states (Lower Saxony, Saxony-Anhalt, Baden-Württemberg) cover four zones; Austrian and Swiss codes have 4 digits
- Sources: en.wikipedia "Postal codes in Germany" (5 digits since 1993, ten zones, the first two digits are the Leitregion, large customers' own codes), https://en.wikipedia.org/wiki/Postal_codes_in_Germany; GeoNames postal codes via https://github.com/zauberware/postal-codes-json-xml-csv

## Language, dialect and toponyms

### Place-name endings: Slavic in the east, -büttel and -stedt in the north, -ach and -weiler in the west and south-west
- Look for: the last syllables of a town or village name on a sign: `-itz`, `-ow`, `-in`, `-gast` (Rochlitz, Malchow, Schwerin, Wolgast); `-büttel`, `-stedt`, `-fehn`, `-siel` (Brunsbüttel, Greetsiel); `-ach`, `-ich` (Andernach, Jülich); `-weiler` (Mönchweiler); `-ing`, `-ingen` (Villingen); `-leben` (Aschersleben)
- Points to: Slavic-origin names (`-itz`, `-witz`, `-ow`, stressed `-in`, `-gast`) lie east of the Elbe and Saale; `-büttel`, `-stedt` and coastal, marsh and dike names (`-fehn`, `-siel`, `-warden`) belong to the north and north-west; Gallo-Roman `-ach` and `-ich` to the Rhineland; Romance `-weiler` to the south-west; `-ing` to Bavarian settlements; `-leben` to the Old Saxon–Thuringian area
- Strength: medium (separates broad zones; single source, and the page itself gives some endings without a region)
- Counterexamples: Slavic names also occur in the south (Graz is cited from Slovene `gradec`); `-hausen`, `-dorf`, `-heim` and `-bach` are common everywhere; `-rode`, `-reuth` and `-weiler` mark clearings and hamlets without a firm region; new names were imposed in the 19th and 20th centuries
- Sources: de.wikipedia "Ortsname" (endings -ing, -heim, -hausen, -dorf, -büttel, -stedt, -fehn, -siel, -itz, -ow, -in, -gast, -ach, -weiler, -leben with their areas), https://de.wikipedia.org/wiki/Ortsname

### Sorbian second names on signs in Lusatia
- Look for: a second, Slavic spelling of a place name on a sign, station board or street plate: `Bautzen` with `Budyšin`, `Cottbus` with `Chóśebuz`, `Kamenz` with `Kamjenc`, `Spremberg` with `Grodk`, `Görlitz` with `Zhorjelc`; also `Radibor/Radwor`, `Crostwitz/Chrósćicy`
- Points to: Lusatia: Upper Sorbian in Saxony (districts of Bautzen, Kamenz and Hoyerswerda; strongest in the Catholic villages Radibor, Crostwitz and Rosenthal) and Lower Sorbian around Cottbus in Brandenburg
- Strength: medium (names and areas from one source; the page does not cover the signage rules)
- Counterexamples: some towns use a Sorbian name on signs without a speaking population; Polish and Czech place names are similar to Sorbian ones, so check the German name and the context; the German-Polish border towns (Görlitz/Zgorzelec) show Polish names, not Sorbian
- Sources: en.wikipedia "Sorbs" (Upper Lusatia in Saxony, Lower Lusatia in Brandenburg, paired German and Sorbian names, Upper and Lower Sorbian recognised as minority languages), https://en.wikipedia.org/wiki/Sorbs

### Low German (Platt) in the north
- Look for: words in Low German on inns, shop signs and murals (`Moin`, `Plattdüütsch`, `Wi snackt Platt`) and local names with `-hem`, `-em`, `-um` instead of `-heim`
- Points to: northern Germany: Lower Saxony, Schleswig-Holstein, Hamburg, Bremen, Mecklenburg-Vorpommern, northern Nordrhein-Westfalen, and Saxony-Anhalt and Brandenburg; Schleswig-Holstein has the highest share of speakers (24.5% speak it well or very well)
- Strength: weak (single source; a dialect marker, not a boundary, and tourism uses these words as decoration)
- Counterexamples: Low German signs or "Moin" greetings are decoration in tourist places outside the north, and Standard German signs dominate in the north; High German dialects (Bavarian, Alemannic, Franconian) are the language of the centre and south
- Sources: en.wikipedia "Low German" (spoken mainly in northern Germany, states listed, recognised as a regional language in 1999, Schleswig-Holstein 24.5% speaking well or very well, accepted in offices there), https://en.wikipedia.org/wiki/Low_German

## Roads

### Autobahn numbers: single digit is long distance, even is east–west
- Look for: a blue road sign with `A` and a number (`A 7`, `A 24`, `A 555`) or a blue exit sign
- Points to: A 1 to A 9 are the long-distance axes; two-digit numbers are regional (A 24 Berlin–Hamburg); three-digit numbers are short ring or connector roads whose first digit depends on the region (A 555 Cologne–Bonn); north–south roads are odd and numbers grow from west to east, east–west roads are even and numbers grow from north to south → `osm.py route --kind road --ref "A 7"` gives the corridor
- Strength: medium (an ID is a corridor of hundreds of km; pair it with an exit number or a town)
- Counterexamples: a motorway can change ID along its length; only federally built roads with two lanes per direction are `Bundesautobahn`, so a short road marked `A` is a connector, and a road in a motorway style can be a Bundesstraße with yellow signs
- Sources: en.wikipedia "Roads in Germany" (A + number scheme, odd north–south, even east–west, three-digit rule, A 555), https://en.wikipedia.org/wiki/Roads_in_Germany

### Road prefix B, L, St, S, K
- Look for: a yellow rectangle with a black border and `B` plus a number on direction signs (Bundesstraße), the prefix `L` (Landesstraße) or `K` (Kreisstraße) on kilometre posts and small signs, `St` or `S` on small kilometre posts
- Points to: B odd numbers run north–south and even east–west; L roads belong to the Land; `St` means a Staatsstraße (Bavaria's wording) and `S` one in Saxony; K roads are maintained by the district; a number is unique only within its Land, so `L 1234` plus a town gives a place → `osm.py route --kind road --ref "St 2045"`
- Strength: medium (single source; the prefix names the owner, not the sign colour)
- Counterexamples: L, S, St and K numbers are usually not shown on direction signs, only on small posts and maps; bypasses carry suffixes `a` and `n` (`B 56n`); the same number exists in several Länder
- Sources: en.wikipedia "Roads in Germany" (B yellow signs, odd/even rule, L/S/St/K maintained by Länder and districts, numbers unique within a Land, posts), https://en.wikipedia.org/wiki/Roads_in_Germany

### Station signs (Stationszeichen) along federal and state roads
- Look for: small kilometre or station plates at the roadside, marked with a section number and a distance, repeated at regular spacing (every 200 or 500 m, depending on the Land)
- Points to: the position along a road section: stationing runs by rule from west to east and from south to north and starts at a network node (a junction of classified roads) → read the section number and the station value, name the road and use `osm.py route --kind road` and `osm.py along` to place the photo
- Strength: medium (single source; very precise once road ID, section and station are all legible)
- Counterexamples: Autobahn plates are not described by this source and follow a separate system; sections are numbered separately, so the station number alone is not unique; roads change numbers at Land borders
- Sources: de.wikipedia "Kilometrierung" (stationing at network nodes, west to east and south to north, station sign every 200 or 500 m depending on the Bundesland, sections numbered separately), https://de.wikipedia.org/wiki/Kilometrierung

## Architecture and urban form

### Plattenbau blocks point to the former GDR
- Look for: long blocks of prefabricated concrete panels, 5 or more storeys with a regular joint grid, often with murals or colourful mosaics on the short sides, in large estates on the edge of a town
- Points to: former East Germany (including East Berlin: Marzahn, Hellersdorf): "virtually all new residential buildings since the 1960s" there were panel blocks of the series P2 and WBS 70
- Strength: medium (single source; large estates also exist in West Germany, but at a smaller scale and with another look)
- Counterexamples: panel construction was also used in West Germany for social housing; refurbished blocks (new insulation, new colours) look like ordinary West German estates; Plattenbau is also typical in Poland, the Czech Republic and the former Soviet bloc
- Sources: en.wikipedia "Plattenbau" (East German panel housing since the 1960s, series P2 and WBS 70, Marzahn and Hellersdorf, murals and mosaics), https://en.wikipedia.org/wiki/Plattenbau


### Brick Gothic churches and gates on the Baltic coast
- Look for: tall churches and town halls built of red brick with glazed ornament and white lime plaster, little figurative sculpture, in a Hanseatic town
- Points to: the Baltic coast of Germany: Lübeck, Stralsund, Wismar, Greifswald, Anklam, and Brandenburg an der Havel inland
- Strength: medium (single source; the style is regional but not exclusive)
- Counterexamples: the same style is found in Poland, Denmark, the Baltic States and Kaliningrad; there are outliers in Bavaria (the Frauenkirche in Munich, St Martin's in Landshut), so brick alone does not give the coast
- Sources: en.wikipedia "Brick Gothic" (Baltic region, red brick with glazed brick and lime plaster, lack of figurative sculpture, German examples Lübeck, Stralsund, Wismar, Greifswald, Anklam, Brandenburg, plus Munich and Landshut), https://en.wikipedia.org/wiki/Brick_Gothic

### Timber-framing types: Niedersachsen house, Franconian, Alemannic
- Look for: the frame pattern of half-timbered buildings: carved ornament on a big hall house (Fachhallenhaus) in the north, a Franconian type with curved Andreas crosses and the typical Ernhaus, an Alemannic type in the south-west
- Points to: Niedersächsisches Fachwerk in northern Germany between the Netherlands and the east, Fränkisches Fachwerk in Franconia, Thuringia, Hesse, NRW and Rhineland-Palatinate, Alemannisches Fachwerk in the south-west (Baden-Württemberg, Switzerland, Alsace); curved Andreas crosses link to the Franconian and Württemberg areas
- Strength: weak (the page gives areas but few features; the types overlap and many framings were later plastered)
- Counterexamples: half-timbering is also common in England, France, Switzerland and Denmark; reconstructed town centres and tourist "Fachwerk" new builds exist everywhere
- Sources: de.wikipedia "Fachwerkhaus" (Alemannic in the south-west, Franconian in Franconia, Thuringia, Hesse, NRW, Rhineland-Palatinate, Niedersächsisches Fachhallenhaus in the north, curved Andreas crosses), https://de.wikipedia.org/wiki/Fachwerkhaus

## Terrain, climate and vegetation

### Four landscape zones from north to south
- Look for: flat country with wetlands, marsh and dikes near the North Sea (Frisian coast, Wadden Sea) and sandy lake country in Mecklenburg; forested hills and basins (Eifel, Taunus, Thuringian Forest, Rhön, Black Forest, Bavarian Forest) in the middle; an open Alpine foreland and low Alb ridges in the south; high mountains only in the far south
- Points to: the North German Plain in the northern third, the Central Uplands (partly volcanic) in the middle, the Swabian and Franconian Alb and the Alpine foreland in the south, the Alps only in southeastern Swabia and Upper Bavaria (Zugspitze, 2962 m) → `terrain.py view` per candidate
- Strength: medium (separates north, centre and south; a single source for the zoning)
- Counterexamples: low ridges and hills appear inside the plain (Fläming, Lüneburg area, Holsteinische Schweiz); the Rhine valley cuts through the uplands and is flat; a mountain skyline in the background can be foreign (Austria, Switzerland, France)
- Sources: en.wikipedia "Geography of Germany" (northern third plain, Central Uplands, Alb and Bavarian Forest, Alps in the southeast, Zugspitze 2962 m), https://en.wikipedia.org/wiki/Geography_of_Germany

### Climate bands: maritime northwest, continental east, warm southwest
- Look for: tree and crop state in a known month, snow or its absence in winter shots, grass colour in summer, Rhine-valley orchards and vines
- Points to: an oceanic climate with cool winters and warm summers in the northwest, a continental climate with colder winters and dry periods in the east, and the Rhine Rift Valley in the southwest as the warmest area (Palatinate, Baden)
- Strength: weak (single source; a climate band cannot reach a Land without another clue)
- Counterexamples: elevation changes everything (the Alpine foreland and the Black Forest are cold and snowy); a single photo cannot tell a year from an average
- Sources: en.wikipedia "Geography of Germany" (oceanic northwest, continental east, warm Rhine Rift Valley), https://en.wikipedia.org/wiki/Geography_of_Germany

### Forest composition: beech and oak low, spruce and fir high, pine on sand
- Look for: broadleaf forest (beech, oak) in lowlands and lower hills, spruce and fir stands on the upper slopes, pine plantations on pale sandy soil
- Points to: pine on sandy soil is typical of the northeastern lowlands (Brandenburg, Mecklenburg, Lüneburg area) and spruce and fir of the high Central Uplands and the Alps; about 31% of the land is forest
- Strength: weak (single source; managed forests mix the species)
- Counterexamples: spruce has been planted widely in lowlands and many stands died back after 2018; urban green and parks use mixed species
- Sources: en.wikipedia "Geography of Germany" (deciduous trees one third of forests, spruce and fir in upper mountains, pine and larch on sandy soil, forest cover about 31%), https://en.wikipedia.org/wiki/Geography_of_Germany


### Vineyards on steep slopes: the 13 wine regions
- Look for: rows of vines on steep, south-facing slopes above a river, often with terraces and stone walls, in a river valley
- Points to: the 13 Anbaugebiete: Mosel, Nahe, Pfalz, Rheinhessen, Mittelrhein and Ahr (Rhineland-Palatinate has 6 of 13 and about 60% of German wine), Baden and Württemberg (Baden-Württemberg), Franken (the only one in Bavaria, along the Main), Rheingau and Hessische Bergstraße (Hesse), Sachsen (Elbe near Dresden) and Saale-Unstrut (Germany's northernmost region)
- Strength: medium (single source; names the river valley but needs the river or the town to reach a district)
- Counterexamples: vines also grow in Austria, Switzerland, Alsace, Luxembourg and South Tyrol, so only Germany-wide context makes this a German clue; hobby vines occur in gardens everywhere
- Sources: en.wikipedia "German wine" (13 Anbaugebiete, Rhineland-Palatinate with 6 of 13 and about 60% of production, steep sites, Riesling and Müller-Thurgau), https://en.wikipedia.org/wiki/German_wine
