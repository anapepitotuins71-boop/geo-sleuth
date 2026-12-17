# United Kingdom clues

Entries use the shared format (`references/clues/README.md`). Clues that tell the UK apart from other countries (driving on the left, yellow rear plates, "UK" oval) belong in `references/clues/global.md`. The UK's four nations (England, Scotland, Wales, Northern Ireland) are the admin1 level of this pack. The Crown Dependencies (Isle of Man, Jersey, Guernsey) use some UK conventions but are not part of the UK and have their own plates and dialling codes.

## Text and numbers

### Postcode on shop signs, vans and letterheads
- Look for: a postcode written on a shop front, van, poster or letterhead (`M1 1AE`, `EH1 1YZ`, `SW1A 1AA`); only the letters before the first digit matter here
- Points to: the postcode area, a mnemonic for a post town (AB Aberdeen, CF Cardiff, BT Belfast, EH Edinburgh), and therefore the nation → `clues.py lookup postal-code <value> --country gb` or `board.py apply --kind postal-code --value <value>`
- Strength: medium (names where the business is; the area is a whole post town and its hinterland, not a city boundary)
- Counterexamples: a chain's van or letterhead shows the head office; areas CH, DG, GL, HR, LD, LL, NP, SY and TD straddle the England border with Wales or Scotland, so the table lists both nations; post towns do not follow county or council boundaries; GY, JE and IM postcodes are Crown Dependencies, not the UK; London areas (E, EC, N, NW, SE, SW, W, WC) all mean London but the inner letters give only a compass sector
- Sources: en.wikipedia "List of postcode areas in the United Kingdom" (121 areas plus GY, JE, IM), https://en.wikipedia.org/wiki/List_of_postcode_areas_in_the_United_Kingdom; en.wikipedia "CH postcode area" (England and Wales) and "TD postcode area" (Scotland and England), https://en.wikipedia.org/wiki/CH_postcode_area, https://en.wikipedia.org/wiki/TD_postcode_area; en.wikipedia "LL postcode area" (Wales plus part of Shropshire), https://en.wikipedia.org/wiki/LL_postcode_area

### Landline number on vans, shopfronts and signs
- Look for: a number starting 01 or 02 on a van, shop window, banner or trade sign (`020 7946 0000`, `0161 496 0000`, `01202 123456`, `029 2018 0000`)
- Points to: the exchange area where the line was set up → `clues.py lookup area-code <number> --country gb`. 020 London, 023 Southampton and Portsmouth, 024 Coventry, 028 Northern Ireland, 029 Cardiff, and 0113–0118, 0121, 0131 (Edinburgh), 0141 (Glasgow), 0151, 0161, 0191 are the short codes; every other 01xxx code is named after a town and often covers a rural catchment
- Strength: medium (official numbering plan; a local trader's landline is usually local)
- Counterexamples: 03 (UK-wide), 07 (mobile), 08 (freephone and shared cost) and 09 (premium) numbers carry no place; businesses keep a number after moving; 01481 Guernsey, 01534 Jersey and 01624 Isle of Man are Crown Dependencies; 01xxx codes can be five or six digits long for a few places (013873, 016977, 017683) and the longest match wins; an old pre-2000 code (0171, 0181 for London, 01222 for Cardiff) on a faded sign dates it
- Sources: en.wikipedia "List of dialling codes in the United Kingdom" (code list, short codes, ELNS areas, mandatory dialling), https://en.wikipedia.org/wiki/List_of_dialling_codes_in_the_United_Kingdom; area names there come from the Ofcom National Telephone Numbering Plan, https://www.ofcom.org.uk/phones-and-broadband/phone-numbers

### Memory tag at the start of a post-2001 number plate
- Look for: on a plate in the format `AB12 CDE` (two letters, two digits, three letters, in use since 1 September 2001), the first two letters
- Points to: the first letter is a region (A Anglia, B Birmingham, C Cymru/Wales, D Deeside to Shrewsbury, E Essex, F Forest and Fens, G Kent and Sussex, H Hampshire and Dorset, K Northamptonshire area, L London, M Manchester and Merseyside, N North East, O Oxford, P Preston and Carlisle, R Reading, S Scotland, V Severn Valley, W West of England, Y Yorkshire); the two letters name the DVLA office that registered the vehicle → `clues.py lookup plate <two letters> --country gb`; type only the tag
- Strength: weak for where the photo was taken; medium when most older cars in a quiet street share one tag
- Counterexamples: all DVLA local offices closed by December 2013 and tags are now allocated in batches to dealers and online, so a new car says little about where its owner lives; cars are sold across the country; personalised plates carry any tag; X marks personal export and says nothing about place; pre-2001 plates use different letters (old AB was Worcester, new AB is Peterborough); tag T was used for some Scottish registrations in 2007 only
- Sources: en.wikipedia "Vehicle registration plates of the United Kingdom", Local memory tags and Characters sections (offices, closure of local offices by December 2013), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_the_United_Kingdom; DVLA INF104 "Vehicle registration numbers and number plates", https://www.gov.uk/government/publications/vehicle-registration-numbers-and-number-plates

### Age identifier on a post-2001 plate (earliest date of a photo)
- Look for: the two digits in the middle of `AB12 CDE`
- Points to: the registration period, a lower bound on the capture date (the car cannot be older than its plate): digits from `02` to `50` mean March–August of that year (`18` = 1 March–31 August 2018), digits from `51` to `99` and `00` mean September to the end of February (`68` = September 2018–February 2019, `51` = September 2001–February 2002); the system started 1 September 2001 and is planned to run to 2051. The newest plate in a street scene gives the earliest date
- Strength: medium for the lower bound (the format is national and official; several sources agree); nothing for the upper bound
- Counterexamples: a vehicle may display an older identifier than its registration date but not a newer one, so personalised and transferred plates can make a car look older than it is (the bound still holds for the plate, not for the car); dealers hold batches, so a car registered shortly after a changeover can still carry the previous identifier; plates before September 2001 use a letter in the first or last place instead
- Sources: en.wikipedia "Vehicle registration plates of the United Kingdom", Age identifiers table, https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_the_United_Kingdom; DVLA INF104, https://www.gov.uk/government/publications/vehicle-registration-numbers-and-number-plates; The AA "Number plate format" (system runs until 28 February 2051), https://www.theaa.com/car-buying/number-plates

### Year letter on a pre-2001 plate
- Look for: an older plate of the form `A123 BCD` (letter first, 1983–2001) or `ABC 123D` (letter last, 1963–1983)
- Points to: the year letter dates the car: suffix letters A (February 1963) to Y (August 1982–July 1983), then prefix letters A (1 August 1983) to Y (1 March–31 August 2001), each running from 1 August to 31 July until 1999 (`S` = 1 August 1998–28 February 1999, `T` = March–August 1999). The last two letters of the old plate name the registering district, not the same as today's tags
- Strength: medium (official issue dates; a lower bound on the photo's date)
- Counterexamples: old cars can be bought and kept for decades; cherished transfers put an old plate on a newer car; the letters I, O, U and Z were never issued as year letters
- Sources: en.wikipedia "Vehicle registration plates of the United Kingdom", Year identifiers and Pre-2001 codes sections, https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_the_United_Kingdom

### Northern Ireland plate with I or Z
- Look for: a plate with three letters and up to four digits (`AXX 1234`) where the second or third letter, or both, includes `I` or `Z` (`DVZ 1234`, `XIA 123`), with no age identifier
- Points to: Northern Ireland; the two letters containing I or Z are the county or city code (AZ, CZ, EZ Belfast; HZ, JI, VZ Tyrone; IB, LZ, XZ, WZ Armagh; DZ, KZ, RZ, IA Antrim; UI, VI Derry; IG, IL Fermanagh; IW, NZ, YZ Londonderry; BZ, IJ, JZ, SZ Down) → `clues.py lookup plate <the two letters> --country gb`
- Strength: medium (the format is distinctive; three independent descriptions agree)
- Counterexamples: Northern Ireland cars drive in Great Britain and the Republic and the reverse; since 2025 TZ, UZ and WZ moved from Belfast to Downpatrick, Ballymena and Armagh, so older ones are Belfast; Republic of Ireland plates (`12-D-1234`) use a different format; the pre-1966 format was two letters and a number (`AZ 1234`)
- Sources: en.wikipedia "Vehicle registration plates of Northern Ireland" (format, county codes, reassignments), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Northern_Ireland; en.wikipedia "Vehicle registration plates of the United Kingdom", Northern Ireland section, https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_the_United_Kingdom

## Language and place names

### Welsh-first bilingual road and street signs
- Look for: a sign with Welsh and English texts, Welsh on top (`Araf / Slow`, `Cyfeiriad / Direction`, a town in both forms such as `Caerdydd / Cardiff`)
- Points to: Wales; Welsh first on every new sign since regulations that came into force in 2016, English first on older south Wales signs that have not yet been replaced
- Strength: medium (two independent sources and a legal rule; still only Wales, not the part of Wales)
- Counterexamples: signs in the English border counties may carry Welsh names for a place across the border (Chepstow, Oswestry directions); Welsh is also used by tourist-oriented signs elsewhere; old English-first signs in south Wales; private and rail signs in Wales are often English only
- Sources: en.wikipedia "Road signs in the United Kingdom", Bilingual signs section (Welsh first from 2016; Wales, Highlands, Northern Ireland), https://en.wikipedia.org/wiki/Road_signs_in_the_United_Kingdom; en.wikipedia "Welsh toponymy" (Welsh and English forms such as Caerdydd), https://en.wikipedia.org/wiki/Welsh_toponymy

### Scottish Gaelic on road signs and in place names
- Look for: Scottish Gaelic in green or orange under or beside English on road signs (`Inbhir Nis`, `Port Rìgh`, `An t-Òban`); place-name elements `Inver-`, `Bal-`, `Kil-`, `Glen-`, `Ben`, `Strath-`, `Dun-`, `Auchter-`
- Points to: the Highlands and Islands and the Gaelic-influenced west (and, for names alone, most of Scotland); `Inver-` and `Bal-` give the extent of medieval Gaelic settlement, the Northern Isles are almost entirely Norse (`-wick`, `-ness`, `-ster`)
- Strength: medium for signs (Highlands and Islands), weak for names (Gaelic names are spread across Scotland and in Ireland and Canada)
- Counterexamples: Gaelic names also exist in Ireland, the Isle of Man (Manx) and Nova Scotia; a Gaelic element is not evidence of Gaelic signage; Lowland Scotland has many names of Brittonic (Lanark) and Old English origin
- Sources: en.wikipedia "Road signs in the United Kingdom", Bilingual signs (Highlands and Islands, green or orange Gaelic text), https://en.wikipedia.org/wiki/Road_signs_in_the_United_Kingdom; en.wikipedia "Scottish toponymy" (Highland Gaelic, Norse Northern Isles, Brittonic and Old English in the Lowlands, `Bal-` map), https://en.wikipedia.org/wiki/Scottish_toponymy

### Welsh place-name elements
- Look for: town and village names with `Llan-` (church or parish), `Aber-` (river mouth), `Caer-` (fort), `Pen-` (head, end), `Pont-`, `Tre-`; double `ll`, `dd`, `ff`, `w` and `y` as vowels
- Points to: Wales; names of the same Brittonic origin also exist in Cornwall (`Tre-`, `Pol-`, `Pen-`), Devon and Somerset, and `Aber-` appears in eastern Scotland
- Strength: weak (a place name on a sign or shop says where the sign is, but names such as Pen- or Aber- are shared with Cornwall and Scotland)
- Counterexamples: Cornwall and the western English border counties; `Aber-` is common in Scotland (Aberdeen, Aberfeldy); a business named after a Welsh town far away
- Sources: en.wikipedia "Welsh toponymy" (llan, aber, caer, pen; Cornish and Devon names of the same origin), https://en.wikipedia.org/wiki/Welsh_toponymy; en.wikipedia "Cornish language" (bilingual signs in Cornwall), https://en.wikipedia.org/wiki/Cornish_language

### Norse place-name endings in the north and east of England
- Look for: town and village names ending `-by` (village), `-thorpe` (hamlet) or `-howe`, such as many in Lincolnshire, Yorkshire and the East Midlands
- Points to: the Danelaw: the north and east of England and the East Midlands; also usable as a bound on where a village name is plausible
- Strength: weak (settlement history, not an infrastructure marker; a name can appear anywhere in a chain or housing estate)
- Counterexamples: `-by` also appears in Scotland (Wigtownshire) and in the Isle of Man; new estates and developers reuse names; a bus-stop or shop named after a Danelaw place says nothing about where the shop stands
- Sources: en.wikipedia "Danelaw" (Scandinavian place-name endings in the north and East Midlands), https://en.wikipedia.org/wiki/Danelaw

### Street types: wynd, close, ginnel, snicket
- Look for: street-name signs ending `Wynd` or `Vennel` (Scotland), or `Ginnel` and `Snicket` (northern England)
- Points to: `Wynd` for a narrow lane in Scotland and northern England (many in North Yorkshire and County Durham); `Ginnel` for a narrow passage between houses in Scottish and northern English (Yorkshire) dialect
- Strength: weak (two sources; a name type, not a boundary)
- Counterexamples: `Wynd` also occurs in English housing estates far from the north; street names are reused by developers; `Wynd` appears even in the United States (Bald Head Island) by choice
- Sources: en.wikipedia "Wynd" (Scotland and Northern England; North Yorkshire and County Durham examples), https://en.wikipedia.org/wiki/Wynd; en.wikipedia "Ginnel" (Scottish and northern English dialects), https://en.wikipedia.org/wiki/Ginnel

## Roads

### Road-number zones: the first digit of an A or B road
- Look for: an A or B number on a green or white sign or a milestone (`A38`, `B4040`, `A82`); M-prefixed motorways and A(M) have their own series
- Points to: the first digit is the zone, radial from London in England and Wales (and from Edinburgh in Scotland): 1 north-east of London to Edinburgh (Essex, East Anglia, Lincolnshire, north-east England), 2 south-east England, 3 the south west, 4 the Midlands, south and mid Wales, 5 north Wales and the north-west Midlands, 6 Yorkshire and the north-east, 7 south and south-west Scotland, 8 the Highlands and Western Isles, 9 Fife, the north east and the Northern Isles → `osm.py route --kind road --ref <ID>`
- Strength: medium (a published scheme from the Ministry of Transport; broad zones, not points)
- Counterexamples: some roads are numbered out of zone after re-designation; two unrelated roads can share a number (A594); Northern Ireland has its own A, B and M numbers with no zone rule; the zone is a wide area (for example zone 4 spans the Midlands, Oxfordshire, Bristol and south Wales)
- Sources: en.wikipedia "Great Britain road numbering scheme" (zones 1–9, out-of-zone exceptions, duplicate numbers), https://en.wikipedia.org/wiki/Great_Britain_road_numbering_scheme

### Direction sign colours: motorway, primary, non-primary
- Look for: the background of a direction sign: blue with white text for motorways, green with white text for primary routes (with a yellow route number), white with black text for non-primary routes; route numbers start with M or A on the larger signs
- Points to: the rank of the road: blue = motorway (M or A(M)), green = a primary route of the national network, white = a local or non-primary road; read the whole number and destinations, then `osm.py route --kind road --ref <ID>` to get the corridor
- Strength: medium (official signing system; ranks the road but does not place the photo)
- Counterexamples: a panel can show a connecting road and not the road being photographed; A-numbered roads can be primary or non-primary, so colour alone does not pick a region; temporary and diversion signs use other colours
- Sources: DfT "The signing system", https://www.gov.uk/government/publications/know-your-traffic-signs/the-signing-system; The Highway Code "Traffic signs", https://www.gov.uk/guidance/the-highway-code/traffic-signs

### 20 mph default in built-up areas
- Look for: a built-up Welsh street with 20 mph limit signs or road markings on ordinary residential roads, where a 30 would be expected elsewhere in the UK
- Points to: Wales, as a photo taken after 17 September 2023, when 20 mph became the default on restricted roads (street-lit roads) in Wales instead of 30 mph in England, Scotland and Northern Ireland
- Strength: medium for dating a Welsh scene (single national rule; several news sources); weak as an indicator of Wales in general, because many English and Scottish streets are 20 mph by local decision
- Counterexamples: England, Scotland and Northern Ireland have many local 20 mph zones; some Welsh roads were exempted and kept 30 mph; later changes may revert some roads to 30 mph
- Sources: en.wikipedia "Road speed limits in the United Kingdom" (Wales 20 mph default from 17 September 2023), https://en.wikipedia.org/wiki/Road_speed_limits_in_the_United_Kingdom

## Street furniture

### Post box with the crown of Scotland
- Look for: a red pillar box with the royal cypher `E II R` topped by the Crown of Scotland instead of the usual crown
- Points to: Scotland; the first boxes of Elizabeth II's reign were produced with the Scottish crown after a 1952 dispute known as the Pillar Box War
- Strength: medium (documented; applies to boxes made in her reign, not to older or newer boxes)
- Counterexamples: boxes of George VI, Victoria and earlier carry English crowns even in Scotland; the crown is small and needs a close image to tell the two apart; boxes of other reigns carry no Scottish crown
- Sources: en.wikipedia "Pillar box", Scotland section (E II R boxes with the Scottish crown, 1952 dispute), https://en.wikipedia.org/wiki/Pillar_box; National Records of Scotland "Queen Elizabeth II and Scotland: Symbols of monarchy", https://www.nrscotland.gov.uk/research/learning/features/queen-elizabeth-ii-and-scotland

### Painted kerbs and murals in Northern Ireland
- Look for: kerbstones and lamp posts painted in unionist or nationalist colours along a street; gable-end political murals
- Points to: Northern Ireland, in particular working-class housing estates of Belfast, Derry and towns across the province; painting increases in the marching season
- Strength: medium (two independent sources; very distinctive but not on every street)
- Counterexamples: mural-like street art exists in Great Britain and the Republic of Ireland; red-and-white kerb painting is also used for road safety or parking restrictions elsewhere; the painted kerb is an offence in Northern Ireland and often removed
- Sources: en.wikipedia "Kerb painting" (Northern Ireland, unionist and nationalist, marching season), https://en.wikipedia.org/wiki/Kerb_painting; en.wikipedia "Murals in Northern Ireland", https://en.wikipedia.org/wiki/Murals_in_Northern_Ireland

## Vehicles and liveries

### City bus operators and liveries
- Look for: operator name and livery on a city bus: Lothian Buses (Edinburgh) in madder (dark red) and white, Translink Metro and Glider (Belfast), Ulsterbus and Foyle Metro (Northern Ireland)
- Points to: the city or region of the operator → `revimg.py --query "<operator> bus" --text-engines bingintl` and match route numbers to the network
- Strength: weak (a bus can be on loan, in a photo of a tourist route or a museum); medium when the route number, destination and operator name all match one network
- Counterexamples: buses are sold and repainted; Edinburgh's low-floor "harlequin" livery (late 1990s to 2016) differed from the traditional madder and white; private coach firms sub-contract to operators in other cities
- Sources: en.wikipedia "Lothian Buses" (madder and cream or white livery, harlequin livery phased out 2010–2016), https://en.wikipedia.org/wiki/Lothian_Buses; en.wikipedia "Translink (Northern Ireland)" (subsidiaries Ulsterbus, Metro, Glider, Foyle Metro), https://en.wikipedia.org/wiki/Translink_(Northern_Ireland)

## Architecture and urban form

### Scottish tenements
- Look for: continuous four- or five-storey blocks of flats built of stone along a street, with shared stairs (the close or stair), found in city centres and older suburbs
- Points to: Scotland, in particular Glasgow and Edinburgh (Old Town and later Victorian tenements), where multi-storey dwellings held individually are a legal and architectural tradition
- Strength: weak (tenements also exist in other countries; the English terrace or semi is far more common outside Scotland)
- Counterexamples: tenement-like mansion blocks in London, Newcastle's Tyneside flats, and Victorian flats in Bristol; tenements outside Scotland are rare but exist; modern Scottish suburbs are mostly houses
- Sources: en.wikipedia "Tenement" (Scotland section: Gladstone's Land in the Edinburgh Old Town, individually held flats under Scots law), https://en.wikipedia.org/wiki/Tenement

### Dry-stone walls
- Look for: field boundaries or road verges built of stone without mortar, climbing steep hillsides (Yorkshire Dales, Pennines, Peak District, Lake District, Wales, Scotland); in Scotland called dykes or drystane dykes
- Points to: upland areas of Britain and Ireland rather than the lowland south and east, where hedgerows dominate
- Strength: weak (upland indicator; also found in Ireland, Brittany and elsewhere in Europe)
- Counterexamples: Cotswold, Cornish and Dorset stone walls also exist in lowland England; Ireland has many; hedgerows with a stone base appear in Devon and Cornwall
- Sources: en.wikipedia "Dry stone" (upland Britain and Ireland, dykes in Scotland, Yorkshire Dales image), https://en.wikipedia.org/wiki/Dry_stone

## Vegetation, climate and terrain

### The Fens: flat drained farmland
- Look for: very flat farmland with straight drainage channels, drains and dykes at higher level than the fields, peat soil and almost no hills
- Points to: the Fens of eastern England (Cambridgeshire, Lincolnshire, Norfolk, Suffolk); most of the area lies within a few metres of sea level and parts are below it
- Strength: medium (distinct terrain with two independent sources; a flat landscape alone is not enough)
- Counterexamples: other flat reclaimed land (Somerset Levels, Romney Marsh, Norfolk Broads, Humberside) looks similar; the Netherlands and Poland have comparable polders
- Sources: en.wikipedia "The Fens" (flat, drained, below mean sea level in places, drainage banks and pumps), https://en.wikipedia.org/wiki/The_Fens

### Machair on the north-west Scottish coast
- Look for: a low, flat, fertile grassy plain behind a beach, grazed or cultivated, with no trees, on a north-western Scottish coast or island
- Points to: the Outer Hebrides (North and South Uist, Harris, Lewis) and parts of the north-west Scottish coast
- Strength: medium (a specific landform with a restricted range; two sources)
- Counterexamples: machair also exists on the north-west coast of Ireland; dune grassland elsewhere in Britain is not machair; a photo taken from a distance may confuse it with dunes
- Sources: en.wikipedia "Machair" (found in north-western Scotland and Ireland, best examples in the Outer Hebrides), https://en.wikipedia.org/wiki/Machair
