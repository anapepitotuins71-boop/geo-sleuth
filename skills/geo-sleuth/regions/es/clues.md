# Spain clues

Entries use the shared format (`references/clues/README.md`). Clues that tell Spain apart from other countries belong in `references/clues/global.md`. Official sources for confirmation (orthophotos, cadastre facade photos) are in `search.md` of this pack.

## Text and numbers

### Postal code on shop signs, vans and ads
- Look for: a 5-digit number next to a town name on an awning, a delivery van, a poster, a letterbox or a shop window (`50001 Zaragoza`, `C.P. 28013`, `E-08002`)
- Points to: the first two digits are the province (INE code 01–52) → `clues.py lookup postal-code <number> --country es` or `board.py apply --kind postal-code --value <number>`; a third digit `0` means the provincial capital
- Strength: medium (names where the business is, unlike plates, which name where a car was registered)
- Counterexamples: a chain's van or poster can carry its head-office address; a few border municipalities use the neighbouring province's code (Petilla de Aragón, an enclave of Navarra, has 50686; Montenegro de Cameros in Soria has a La Rioja code); before 1995 Ceuta and Melilla used Cádiz and Málaga codes; the order is alphabetical by the old Spanish names, so 20 is Gipuzkoa and 48 Bizkaia
- Sources: en.wikipedia "Postal codes in Spain" (01–52, third digit 0 = capital, Ceuta and Melilla 1995), https://en.wikipedia.org/wiki/Postal_codes_in_Spain; Universitat de València / Ivie "Códigos postales" (cross-province exceptions), https://www.uv.es/goerlich/Ivie/CodPost

### Landline number on awnings and vans
- Look for: a 9-digit number starting with 9 or 8 (`976 12 34 56`, `91 555 12 34`, `+34 876 …`) on a sign, awning, van or banner
- Points to: the province → `clues.py lookup area-code <number> --country es`; Madrid (91/81) and Barcelona (93/83) use two digits, every other province three
- Strength: medium (official numbering plan, single source, but a business's own landline is usually local)
- Counterexamples: 6xx and 71x–74x are mobiles; 900/800 free, 901/902 caller-paid and 90x premium numbers are nationwide; 8xx lines are often VoIP and may be used anywhere; Ceuta shares 956 with Cádiz and Melilla 952 with Málaga; old numbers survive on faded signs after a move
- Sources: Ministerio para la Transformación Digital "El Plan Nacional de Numeración – Guía práctica de usuario", Anexo I (provincial codes, mobile and special ranges), https://avance.digital.gob.es/es-ES/Servicios/Numeracion/Documents/Guia_Numeracion.pdf

### Province letters on an older number plate
- Look for: one to three letters at the left of a plate, followed by four digits and one or two letters (`Z-1234-AB`, 1971–2000) or by up to six digits (`M-123456`, before 1971)
- Points to: the province where the car was **registered** → `clues.py lookup plate <letters> --country es` or `board.py apply --kind plate --value <letters>`
- Strength: weak for where the photo was taken; medium when most of the old cars in a quiet village street share one code
- Counterexamples: plates issued since 18 September 2000 (`1234 BCD`) carry no province; cars move and old ones are sold across provinces; old codes GE (Girona until 1992), OR (Ourense until 1998) and PM (Balearics until 1997) still circulate; green `CC` plates with digits only are consular, not Cáceres; `C` followed by four digits and three letters is a moped plate, not A Coruña
- Sources: en.wikipedia "Vehicle registration plates of Spain" (codes and changes), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Spain; DGT "Matrículas de todos los colores" (the three systems and their dates), https://www.dgt.es/comunicacion/noticias/tipos-matricula/index.html

### National plate letters as an earliest date (chronolocation)
- Look for: on plates issued since 2000 (`1234 BCD`), the three consonants; take the plate whose letters are furthest along in the alphabet (`LXX` is later than `HXX`)
- Points to: a lower bound on the capture date: the series is national and sequential (started at `0000 BBB` on 18 September 2000; the `N` series began in 2025), so the photo can't be older than the newest plate in it. Look up when that letter series was issued (press articles "nueva matrícula <letters>") before stating a year
- Strength: medium for the lower bound (single source for the series dates); says nothing about the upper bound
- Counterexamples: special plates (`H` historic, `E` special vehicles, `R` trailers, `C` mopeds) use their own series; a photo can be edited or a plate swapped; foreign plates in tourist areas; vowels, Ñ and Q are never used, so a "vowel" is a misread
- Sources: en.wikipedia "Vehicle registration plates of Spain" (format, consonants used, N series in 2025), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Spain; Motorpasión "los primeros coches que se matricularon en cada provincia" (start on 18 September 2000; no vowels, Ñ or Q), https://www.motorpasion.com/motorpasion/estos-primeros-coches-que-se-matricularon-cada-52-provincias-ciudades-autonomas-espana

## Language on signs

### Co-official language on street and official signs
- Look for: words of the co-official language on street plates, town-hall signs and road signs. Catalan / Valencian: `carrer`, `plaça`, `ajuntament`, `sortida`, letters `l·l`, `ny`, `ç`. Basque: `kalea`, `plaza`, `udala`, `irteera`, many `tx`, `tz`, `k`. Galician: `rúa`, `praza`, `concello`, `saída`. Aranese (Occitan): `carrèr`, `plaça`, in the Val d'Aran only
- Points to: Catalan → Catalonia or the Balearic Islands; Valencian → Valencian Community; Basque → Basque Country or northern Navarre; Galician → Galicia; Aranese → Val d'Aran (Lleida)
- Strength: medium (separates the six bilingual communities from the rest; Catalan alone still leaves three communities)
- Counterexamples: national bodies (state roads, Renfe, Correos) often sign in Spanish only; Catalan is spoken but not official in La Franja (eastern Aragón) and is official in Andorra; Basque is also used in the French Basque Country; western inland parts of the Valencian Community are historically Spanish-speaking; Spanish-only signs don't exclude a bilingual community
- Sources: en.wikipedia "Official languages of Spain", https://en.wikipedia.org/wiki/Official_languages_of_Spain; en.wikipedia "Languages of Spain" (La Franja, Valencian, Aranese), https://en.wikipedia.org/wiki/Languages_of_Spain; Ministerio de Política Territorial "Lenguas cooficiales", https://mptmd.gob.es/en/portal/politica-territorial/autonomica/lenguas-cooficiales

## Roads

### Road ID: A-1 to A-6 are the radials from Madrid
- Look for: the road ID on a blue box (`A-2`, `AP-7`), a red box (`N-232`) or on a kilometre post
- Points to: A-1 to A-6 (and AP-1 to AP-6) leave Madrid clockwise, numbered after the old N-I to N-VI; A-7 follows the Mediterranean coast and A-8 the Cantabrian coast; AP- is a toll motorway; R-2 to R-5 are toll radials near Madrid. Then `osm.py route --ref <ID>` or `osm.py along` gives the corridor
- Strength: medium (an ID is a corridor of hundreds of km; pair it with a kilometre post or a town name)
- Counterexamples: tolls were lifted on many AP- roads, but the IDs stay; the same corridor changes ID along its length (A-6 becomes AP-6 between Collado Villalba and Adanero); regional autovías also use blue boxes
- Sources: en.wikipedia "Highways in Spain" (A-1 to A-6 radials, A-7, A-8, AP-, R-2 to R-5), https://en.wikipedia.org/wiki/Highways_in_Spain; en.wikipedia "Autovía A-6" (A-6/AP-6 sections), https://en.wikipedia.org/wiki/Autov%C3%ADa_A-6; Road numbering systems "Spain" (clockwise order, derived from N-I to N-VI), https://sites.google.com/site/roadnumberingsystems/home/countries/backup/spain-backup

### Colour of the road-ID box: tier, and the prefix names the region
- Look for: the background colour of the box holding a road ID on direction signs and kilometre posts
- Points to: blue = autopista or autovía; red = state national road (N-); orange = first-tier regional road; green = second tier; yellow = third tier or local. On orange, green and yellow boxes the letters before the dash name the community or province (`M-` Madrid, `CL-` Castilla y León, `CM-` Castilla-La Mancha, `CV-` Valencian Community, `CR-` Ciudad Real; Andalucía uses `A-` plus three or four digits) → `osm.py route --ref <ID>`
- Strength: medium (the colour code is national; prefixes vary by community, so check an unknown prefix with `osm.py route` before trusting it)
- Counterexamples: some communities sign regional autovías in orange (Madrid's M-45) and some kilometre posts use non-standard colours; brown boxes appear on some second-tier roads; `A-` with one or two digits is a state autovía, but A-92 is Andalusian; `CA-` can be Cantabria or Cádiz provincial roads
- Sources: OpenStreetMap wiki "ES:Key:ref:colour" (tiers, M-45/M-506 orange, M-512 green, brown variant), https://wiki.openstreetmap.org/wiki/ES:Key:ref:colour; RACE "Tipos de carretera" (orange, green, yellow tiers), https://www.race.es/clasificacion-tipos-carretera; Junta de Andalucía "Red de Carreteras de Andalucía" (A-XXX numbering), https://juntadeandalucia.es/sites/default/files/inline-files/2023/10/2022_Memoria_v1.pdf; Autofácil (M-45 in orange, non-standard posts in Zamora), https://www.autofacil.es/senalizan-distintos-tipos-carreteras/

### Kilometre post (hito kilométrico)
- Look for: a post or plate at the roadside with the road ID and a number (`N-232 / 245`), often with the box colour of the road
- Points to: the distance in km from the road's origin → with `osm.py route --ref <ID>` it places the photo within about a kilometre along that road
- Strength: medium (two sources); in practice the best single clue on a rural road once the ID and the number are both legible and the road is resolved with `osm.py route`
- Counterexamples: roads renumbered after transfer to a community keep old posts for years; a stretch duplicated by an autovía may carry the old N- kilometre count; the origin of regional roads is not always the obvious end
- Sources: OpenStreetMap wiki "ES:Key:ref:colour", https://wiki.openstreetmap.org/wiki/ES:Key:ref:colour; Autofácil "señalizan distintos tipos de carreteras", https://www.autofacil.es/senalizan-distintos-tipos-carreteras/

## Field identification supplement

Sources for these additional entries checked on 2026-12-12. Use country-level traits with independent local evidence.

### Modern ordinary plate appearance
- Look for: A white plate with a blue E band and four digits followed by three consonants.
- Points to: Spanish registration; the current series provides no provincial prefix. Use the existing older-plate lookup only for provincial formats.
- Strength: medium (single source) for registration; weak for camera location.
- Counterexamples: Special series differ, and vehicles travel between provinces and countries.
- Sources: [DGT: plate types](https://www.dgt.es/comunicacion/noticias/tipos-matricula/index.html)

### Pedestrian crossing signs
- Look for: Eight stripes under the pedestrian.
- Points to: A Spanish crossing-sign pattern; read nearby destinations to locate the road.
- Strength: weak (single source).
- Counterexamples: Andorra also uses eight stripes; blurred figures cannot be counted reliably.
- Sources: [Plonk It: spain](https://www.plonkit.net/spain)

### Roadside delineators (bollards)
- Look for: White posts with a black panel and a narrow yellow-orange reflector; the reverse may have two white dots.
- Points to: The common Spanish delineator family; regional exceptions require comparison.
- Strength: weak (single source).
- Counterexamples: Some reverse faces are blank and regional variants exist. Generic black-and-white posts are shared abroad.
- Sources: [Plonk It: spain](https://www.plonkit.net/spain)

### Utility poles
- Look for: Concrete ladder poles with repeated recesses, or wooden poles in rural areas.
- Points to: Common Spanish distribution-pole designs.
- Strength: weak (single source).
- Counterexamples: Portugal and France use related designs; this alone does not identify a province.
- Sources: [Plonk It: spain](https://www.plonkit.net/spain)

### Telephone prefixes
- Look for: An explicitly international number beginning +34 on a fixed business sign.
- Points to: Spain calling code. For provincial landlines use the sourced area-code table above.
- Strength: medium (single source) for the numbering country; weak for the camera location.
- Counterexamples: Foreign businesses, advertisements and travelling vehicles may carry a number from elsewhere. A bare digit sequence without an international prefix is ambiguous.
- Sources: [ITU: national numbering plans](https://www.itu.int/ITU-T/inr/nnp/)

### Driving side
- Look for: Vehicles consistently keeping to the right on an ordinary two-way road.
- Points to: Spain uses right-hand traffic; this does not distinguish regions.
- Strength: weak (single source); corroborate with fixed signs.
- Counterexamples: One-way streets, overtaking, parked cars and mirrored images can reverse the apparent direction.
- Sources: [Traffic rules](https://en.wikipedia.org/wiki/Left-_and_right-hand_traffic)
