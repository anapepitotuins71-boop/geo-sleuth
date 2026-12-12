# Taiwan clues

Entries use the shared format (`references/clues/README.md`). Clues that tell Taiwan apart from mainland China or its other neighbours belong in `references/clues/global.md`. The `cn` pack lists Taiwan under `also_children` and is untouched; Taiwan has its own pack.

**Important for area codes:** Taiwan's landline codes share a format with mainland China's (`0` plus 1 to 3 digits), so a bare lookup without a country can hit both packs. Use `--country tw`: `clues.py lookup area-code <number> --country tw`. Shared codes (03, 04, 05, 06) are keyed by the code plus the first digit of the subscriber number, so a full number is needed.

Data not turned into lookups on purpose: **number plates** (since 1 January 2007 plates no longer carry the issuing jurisdiction and numbering is national), **mobile numbers** (09x, assigned by operator range, not by place) and the data for operators that share fixed-line codes. Landline area codes are in `data/area_codes.json`.

## Text and numbers

### Landline area code on shop signs
- Look for: a fixed-line number `02-xxxx-xxxx` (10 digits) or `0x-xxx-xxxx` (9 digits), e.g. `03-5xxxxxx`
- Points to: 02 Taipei, New Taipei and Keelung; 03 Taoyuan, Hsinchu City/County, Hualien, Yilan (by the first digit after the code); 037 Miaoli; 04 Taichung and Changhua; 049 Nantou; 05 Chiayi and Yunlin; 06 Tainan and Penghu; 07 Kaohsiung; 08 Pingtung; 089 Taitung -> `clues.py lookup area-code <number> --country tw`
- Strength: medium (single source; one code often covers several cities, so the next digit matters)
- Counterexamples: 09x is mobile and nationwide; 070 is VoIP, 0800/0809 toll-free; a chain's head-office number can appear far from the branch (own reasoning); Hsinchu City and County, and Chiayi City and County, share ranges and cannot be told apart by number; code 07 is also listed for Pratas Island and the Spratly Islands, whose sovereignty is contested (the table marks that disputed)
- Sources: https://en.wikipedia.org/wiki/Telephone_numbers_in_Taiwan (section Area code)

### Kinmen and Matsu area codes
- Look for: a number starting `082` (Kinmen), `0826` (Wuqiu in Kinmen County) or `0836` (Matsu, Lienchiang County), with 6 or 5 digits after the code
- Points to: the outlying islands: Kinmen County or Matsu, not the main island
- Strength: medium (single source)
- Counterexamples: a business on the main island may still print an island number (own reasoning); `082` could be confused with `08` + 2 digits on a malformed or truncated number
- Sources: https://en.wikipedia.org/wiki/Telephone_numbers_in_Taiwan

### Postal code, first digit and three-digit district code
- Look for: a three-digit (older three plus two, since 2020 three plus three) postal code on an address, parcel or sign
- Points to: the first digit is a greater postal zone (1 Taipei, 2 Keelung/New Taipei/Matsu/Yilan, 3 Hsinchu/Taoyuan/Miaoli, 4 Taichung, 5 Changhua/Nantou, 6 Chiayi/Yunlin, 7 Tainan, 8 Kaohsiung/Penghu/Kinmen, 9 Pingtung/Taitung/Hualien), the three digits one township, county-administered city or district
- Strength: medium (single source)
- Counterexamples: Hsinchu City's three districts share one code (300) and Chiayi City's two share 600; Matsu has codes in the 2xx block and Penghu and Kinmen in the 8xx and 9xx blocks, so the zone digit is not a geographic strip; codes 290, 817 and 819 are entries for disputed islands (Senkaku, Pratas, Spratly)
- Sources: https://en.wikipedia.org/wiki/Postal_codes_in_Taiwan

### Highway numbers by class
- Look for: a route shield on a sign: National Freeway `1`-`10`, provincial highway `1`-`39` (and `61`-`88` for expressways), county or city highway `101`-`205`
- Points to: the class of road; odd numbers run north-south and even numbers east-west, with numbers rising from west to east and from north to south
- Strength: medium (single source)
- Counterexamples: the numbering system does not apply to Kinmen, Lienchiang and the South China Sea islands; special routes use suffixes (`3A`) and township roads are unnumbered
- Sources: https://en.wikipedia.org/wiki/Highway_system_in_Taiwan

### Freeway exit numbers equal kilometres
- Look for: an exit sign on a National Freeway showing a number such as `27` with an exit-only lane diagram
- Points to: after 2005 the number is the kilometre of the exit measured from the freeway's northern or western end (provincial expressways too since 2007), so it gives a position along the route
- Strength: medium (single source)
- Counterexamples: before 2006 exit numbers counted exits in sequence, so an old sign gives the 27th exit instead; Chinese-only signs mark exit-only lanes
- Sources: https://en.wikipedia.org/wiki/Highway_system_in_Taiwan

### Plate colours by vehicle type
- Look for: plate colours and ridges: white background for ordinary cars, red letters on white for taxis (`T`/`Y` series), green background for trucks and buses, yellow or red backgrounds for tour buses and large motorcycles, green ridges and the characters `電動車` for electric vehicles
- Points to: the type of vehicle; useful for telling bus, taxi, truck and motorcycle classes, not places
- Strength: weak (single source)
- Counterexamples: the table lists several patterns per class and the same letters repeat between classes; foreign-affairs plates use different colours; temporary plates are paper
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Taiwan

### Plates without a place name
- Look for: a plate with Latin letters and digits only (e.g. `ABC-5678`), without a jurisdiction name
- Points to: a vehicle registered after 1 January 2007; plates made before that carried a legend such as 台灣省 (Taiwan Province) and sometimes Taipei or Kaohsiung, so such a legend dates the plate to 2006 or earlier and names the then-jurisdiction
- Strength: weak (single source; place of registration only)
- Counterexamples: since 2007 plates are still issued separately by each jurisdiction but carry no mark, so a plate says nothing about the photo's location; the numbering is national
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Taiwan

### No digit 4 on new plates
- Look for: a plate series after December 2012 (extra digit, security features) with no digit `4` in the serial
- Points to: a plate issued on or after 17 December 2012 when the missing 4 is combined with the newer format
- Strength: weak (single source; absence of a digit is a dating hint only)
- Counterexamples: older plates may contain 4; rare special-order or personalised cases (own reasoning)
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Taiwan

### Romanisation systems on signs
- Look for: street and place names romanised inconsistently: Hanyu Pinyin on some signs, Tongyong Pinyin or older Wade-Giles-like spellings on others
- Points to: Taiwan; Tongyong Pinyin was the official romanisation between 2002 and 2008, so signs in it date from or around that period, while use of the system became a political matter
- Strength: weak (single source; no signage dates are given)
- Counterexamples: local governments chose different systems and many signs were never replaced; place names on the same sign can mix systems; Hanyu Pinyin is also used in mainland China (global clue)
- Sources: https://en.wikipedia.org/wiki/Romanization_of_Chinese (section Tongyong Pinyin)

### Typhoon and monsoon weather
- Look for: heavy rain, storm damage or mudslides; winter rain on the north-east coast; dry winter in the south
- Points to: typhoons strike mostly between July and October, about four direct hits a year; northern Taiwan is humid subtropical and central and southern Taiwan tropical monsoon; in winter (November to March) the north-east gets steady rain
- Strength: weak (single source; without a month it only helps seasons)
- Counterexamples: typhoon rain can reach anywhere on the island; the Tropic of Cancer crosses the island so the climate boundary is gradual (own reasoning)
- Sources: https://en.wikipedia.org/wiki/Geography_of_Taiwan (section Climate)
