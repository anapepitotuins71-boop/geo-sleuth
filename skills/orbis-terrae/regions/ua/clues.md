# Ukraine clues

Entries use the shared format (`references/clues/README.md`). Clues that tell Ukraine apart from other countries belong in `references/clues/global.md`. Lookups: `clues.py lookup plate|area-code|postal-code <value> --country ua`. Crimea, Sevastopol and parts of Donetsk, Luhansk, Kherson and Zaporizhzhia oblasts are occupied by Russia; Russian plates, phone codes and postal codes used there are in the RU pack.

## Text and numbers

### Two region letters at the start of a plate
- Look for: two letters, four digits, two letters on a plate (`AA 1234 BB`, `KX 0001 AA`), with a blue national-colour strip at the left
- Points to: the oblast or city where the car was registered → `clues.py lookup plate <letters> --country ua`. First codes: AA Kyiv, AX Kharkiv, BC Lviv, BH Odesa, AE Dnipropetrovsk. Second codes added in 2013 replace the first letter (KA Kyiv, KX Kharkiv, HC Lviv); a third and fourth pair appeared from 2021 (TT, KK Kyiv; EX, XX Kharkiv)
- Strength: weak for where the photo was taken; medium when most cars on a quiet street share a code
- Counterexamples: since 2021 plates are issued by the service centre where the car is registered or re-registered, so a series no longer follows the owner's home; KK is Crimea in the 2013 series and Kyiv in 2021; cars move across oblasts and Kyiv codes appear countrywide; nationwide and special series (DI, DC, ED, PD) have no region
- Sources: en.wikipedia "Vehicle registration plates of Ukraine" (2004, 2013 and 2021 regional code table), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Ukraine; hsc.gov.ua (Order No. 166 of 2 March 2021: plates issued by the service centre of registration), https://hsc.gov.ua/2021/03/24/zakriplyuyemo-nomerni-znaki-po-novomu/; biz.nv.ua (2013 new letter intervals НА–НХ, ІА–ІН, КА–КХ), https://biz.nv.ua/markets/v-ukraine-pojavilis-novye-avtonomera-2485733.html. The 2021 codes rest on one source (en.wikipedia)

### Plate series as a date bound (chronolocation)
- Look for: the newest-looking second code on a plate: a first letter K, H, I (2013 series) or the 2021 pairs (TT, KK, EX, XX, CM, TC…)
- Points to: a lower bound on the date. The second codes (KA for Kyiv, KK for Crimea, I-series extended to Cherkasy, Chernihiv, Chernivtsi and Sevastopol) were introduced in late 2013 under amendments to DSTU 4278:2004; the third and fourth pairs followed from 2021
- Strength: medium for the lower bound (plates stay on the road for years, so there is no upper bound)
- Counterexamples: old plates remain in use; a plate can come from a different oblast than the photo
- Sources: news.dtkt.ua (December 2013: KA added beside AA for Kyiv, KK for Crimea, first-letter substitution rule), https://news.dtkt.ua/society/auto/27092-v-ukrayini-vveli-novi-nomerni-znaki-dlia-avtomobiliv; biz.nv.ua (2013 amendments to DSTU 4278:2004; the series II dropped in 2006), https://biz.nv.ua/markets/v-ukraine-pojavilis-novye-avtonomera-2485733.html; en.wikipedia "Vehicle registration plates of Ukraine" (2021 series), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Ukraine

### Landline code after +380 or 0
- Look for: a landline written `044 …`, `(0322) …` or `+380 57 …` on a sign, van or banner
- Points to: the oblast → `clues.py lookup area-code <code> --country ua`: the two digits after the 0 are the oblast (44 Kyiv, 45 Kyiv Oblast, 32 Lviv, 48 Odesa, 56 Dnipropetrovsk, 57 Kharkiv, 61 Zaporizhzhia, 65 Crimea, 692 Sevastopol).
- Strength: medium (names where the number was issued; a business line is usually local)
- Counterexamples: 050, 063, 066, 067, 068, 073 and 09x are mobile; numbers are portable; a chain's head office number appears on branches; in occupied areas Russian codes (856, 857, 365, 8692) exist
- Sources: index.minfin.com.ua (city dialing codes per oblast), https://index.minfin.com.ua/ua/telecom/city-dialing-codes-for-ukraine/; en.wikipedia "Telephone numbers in Ukraine" (Kyiv 44, trunk 0, country code 380, Russian codes in occupied areas), https://en.wikipedia.org/wiki/Telephone_numbers_in_Ukraine

### Five-digit postal index
- Look for: five digits next to a town name on an envelope, parcel label, shop sign or post-office plaque (`79000 Львів`, `01001 Київ`)
- Points to: the first two digits are the oblast → `clues.py lookup postal-code <digits> --country ua`: 01–06 Kyiv, 07–09 Kyiv Oblast, 61–64 Kharkiv Oblast, 79–82 Lviv Oblast, 99 Sevastopol; the lowest numbers of a range are the oblast centre
- Strength: medium (an address names where the business or parcel is, but head-office addresses mislead)
- Counterexamples: the Wikipedia table lists prefixes 49 and 69 under two oblasts, so check the full index; Crimea and occupied areas remain in the Ukrainian index as offices temporarily out of service; six-digit codes belong to Russia and Belarus
- Sources: en.wikipedia "Postal codes in Ukraine" (2-digit ranges per oblast, offices temporarily out of service), https://en.wikipedia.org/wiki/Postal_codes_in_Ukraine (single source)

## Language and script

### Ukrainian letters and words on signs
- Look for: the letters і, ї, є, ґ, and words like `вулиця`, `проспект`, `провулок`, `аптека`, `магазин` on street plates and shop signs; Ukrainian is the only state language
- Points to: Ukraine (not Russia or Belarus): `ї` and `є` do not exist in Russian, and `і` alone (not `и`) separates Ukrainian from Russian text
- Strength: medium (the letters are a reliable script test; the language mix inside Ukraine is a weak regional hint)
- Counterexamples: Russian is widely spoken and appears on private signs in the east, south and Kyiv; Belarusian also has і and ў; the 2001 census gives Ukrainian 67.5 % and Russian 29.6 % native speakers
- Sources: en.wikipedia "Languages of Ukraine" (Ukrainian sole official language; 2001 census shares), https://en.wikipedia.org/wiki/Languages_of_Ukraine (single source)

## Roads and road numbering

### State road prefix and the region index in a territorial road
- Look for: a road ID on a sign or kilometre post: `М-05`, `Н-31`, `Р-65`, or a longer code such as `Т-18-22`, `О-210000`
- Points to: the class. M (international) and H (national) two-digit roads, P (regional), T (territorial), O (oblast). In T-NN-NN and O-NNxxxx the first two digits are the oblast index, which matches the old numeric plate code (18 Rivne, 21 Kharkiv) → decode with `clues.py lookup admin <oblast> --country ua`, which prints the code
- Strength: medium (T- and O- IDs name the oblast directly once decoded)
- Counterexamples: IDs on older signs may predate renumbering; many local roads have no visible ID; M-06 and others change between Ukraine's Kyiv–Chop corridor and ring roads, so check with `osm.py route --kind road --ref <ID>`
- Sources: en.wikipedia "Roads in Ukraine" (M, H, P, T classes; T-18-22 is Rivne's road 22; O-21xxxx Kharkiv), https://en.wikipedia.org/wiki/Roads_in_Ukraine (single source)

## Vehicles and urban transport

### Bogdan marshrutka minibuses
- Look for: a minibus with a route number in the windscreen, often a Bogdan A091 or A092, plus fares paid to the driver or a conductor and stops on request
- Points to: a Ukrainian city: in Ukraine the Bogdan A091 and A092 are the most common marshrutky; fast "everybody pays" routes in Kyiv carry higher fares than municipal buses
- Strength: weak (the type is regional; models change and others use GAZelle or Sprinter)
- Counterexamples: Russia, Belarus and others also run marshrutky; many Ukrainian cities replaced them with municipal buses or trolleybuses; a GAZelle alone is not decisive
- Sources: en.wikipedia "Marshrutka" (Bogdan A091/A092 in Ukraine; payment; Kyiv fares), https://en.wikipedia.org/wiki/Marshrutka (single source)

## Architecture and urban form

### Khrushchyovka and panel housing
- Look for: 4–5 storey rectangular blocks of panel or brick with a repetitive grid of panel seams and balconies, built about 1956–late 1970s
- Points to: a Ukrainian city of the Soviet building boom; regional cities kept building them into the late 1970s
- Strength: weak (the same types stand across the former USSR)
- Counterexamples: identical blocks exist in Russia, Belarus, the Baltics, Central Asia and Moldova; many are insulated and repainted in bright colours
- Sources: en.wikipedia "Khrushchevka" (years, storeys, series, spread), https://en.wikipedia.org/wiki/Khrushchevka

## Vegetation, climate and terrain

### Natural zones and the Dnipro
- Look for: flat farmland on black soil with wheat, sunflower and maize, steppe with few trees (south, along the Black Sea and Azov coast), mixed forest (north, Polissia and the Polesian Lowland), mountains with forest in the west (Carpathians, Hoverla 2,061 m) and on the Crimean south coast
- Points to: a zone: steppe points to the south and east; mixed forest and lowland marsh to the north; high mountains to Zakarpattia, Ivano-Frankivsk and Lviv Oblasts; the Crimean Mountains to the peninsula (occupied)
- Strength: weak (zones are wide; a month and a second clue are needed)
- Counterexamples: the same zones continue into Russia, Belarus, Moldova and Poland; steppe also stretches into Kazakhstan; black earth covers about two-thirds of the surface, so soil colour alone says little
- Sources: en.wikipedia "Geography of Ukraine" (mixed forest, steppe, Polesian Lowland, Carpathians, Crimean Mountains, chernozem), https://en.wikipedia.org/wiki/Geography_of_Ukraine (single source)
