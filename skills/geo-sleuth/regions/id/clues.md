# Indonesia clues

Entries use the shared format (`references/clues/README.md`). Cross-country clues (driving on the left, Indonesian language, plate shape) belong in `references/clues/global.md`.

## Text and numbers

### Regional prefix letters on vehicle number plates (TNKB)
- Look for: 1–2 Latin letters (or `PBD`) at the start of a plate before 1–4 digits and 1–3 trailing letters (`B 1234 ABC`, `DK 4567 XY`, `BK 8901 ZZ`); private plates switched from black-on-white-text to black-text-on-white from 2022 onward, commercial plates are yellow, government plates are red
- Points to: the residency or province where the vehicle was **registered** → `clues.py lookup plate <plate> --country id` or `board.py apply --kind plate --value <plate>`; `B` spans Jakarta, Depok, Bekasi and Tangerang, while `D`, `L`, `DK`, `BK`, `DD` narrow to a single city or province
- Strength: medium when several parked cars and motorbikes in a residential street share one prefix; weak for a single vehicle on a highway
- Counterexamples: `B` (Greater Jakarta) cars and trucks travel across Java and Sumatra; inter-island ferries and rental fleets carry out-of-province plates; Papua's legacy `DS` prefix still appears alongside newer `PA`, `PB`, `PG`, `PS`, `PT`, `PBD` plates; diplomatic (`CD`, `CC`) and military plates do not follow the regional table
- Sources: en.wikipedia "Vehicle registration plates of Indonesia" (prefix list, colour reform, Papua codes), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Indonesia

### Landline area code on shopfronts and banners
- Look for: a fixed-line number starting with `02x`–`07x` or `09x` (or `+62`), such as `(021) 555-1234`, `0361-234567`, `061-4567890`
- Points to: the city or regency of that exchange → `clues.py lookup area-code <number> --country id`
- Strength: medium (local shops and offices usually display their own landline)
- Counterexamples: `08xx` numbers are mobile and non-geographic; national chains and banks often print a Jakarta `021` call-centre number anywhere in the country; `021` itself covers DKI Jakarta plus neighbouring Depok, Bekasi (West Java) and Tangerang (Banten)
- Sources: en.wikipedia "Telephone numbers in Indonesia" (regional prefixes and exchange codes), https://en.wikipedia.org/wiki/Telephone_numbers_in_Indonesia

### Five-digit postal code first digit (postal zone)
- Look for: a 5-digit code (`Kode Pos`) on shop signs, government boards or delivery vans
- Points to: the broad island/regional zone: `1xxxx` Greater Jakarta (Jabodetabek), `2xxxx` northern Sumatra (Aceh, North Sumatra, West Sumatra, Riau, Riau Islands), `3xxxx` southern Sumatra (Jambi, Bengkulu, South Sumatra, Bangka Belitung, Lampung), `4xxxx` Banten and West Java (outside Jabodetabek), `5xxxx` Central Java and Yogyakarta, `6xxxx` East Java, `7xxxx` Kalimantan, `8xxxx` Bali, West Nusa Tenggara and East Nusa Tenggara, `9xxxx` Sulawesi, Maluku and Papua
- Strength: medium for excluding other islands and regions (single source)
- Counterexamples: Zone 1 spans three provinces (Jakarta, West Java, Banten); Zone 9 spans 14 provinces across Sulawesi, Maluku and Papua; national advertisers may show a Jakarta head-office address
- Sources: en.wikipedia "Postal codes in Indonesia" (zone 1–9 provincial breakdown), https://en.wikipedia.org/wiki/Postal_codes_in_Indonesia

### Regional scripts on street and government signs
- Look for: a second script below Latin text on street-name plates, city welcome gates or official buildings: Balinese (`ᬅᬓ᭄ᬱᬭ ᬩᬮᬶ`), Javanese (`ꦄꦏ꧀ꦱꦫꦗꦮ`), Sundanese (`ᮃᮊ᮪ᮞᮛ ᮞᮥᮔ᮪ᮓ`), Batak, Lampung, or Jawi (Arabic-derived script)
- Points to: the corresponding province or cultural area — Balinese → Bali; Javanese → Special Region of Yogyakarta, Central Java, or East Java; Sundanese → West Java; Jawi → Aceh, Riau, Riau Islands, or West Sumatra; Lampung script → Lampung
- Strength: medium (single source; official bilingual street-sign regulations are provincial or municipal)
- Counterexamples: Balinese and Javanese scripts look similar at low resolution; cultural restaurants, hotels and heritage sites outside the home province may use decorative regional script; Latin-only signs are still the norm in most neighbourhoods
- Sources: en.wikipedia "Writing systems of Indonesia", https://en.wikipedia.org/wiki/Writing_systems_of_Indonesia; en.wikipedia "Balinese script", https://en.wikipedia.org/wiki/Balinese_script

## Infrastructure and architecture

### Balinese temple gates (Candi Bentar) and household shrines (Sanggah)
- Look for: split sandstone or red-brick temple gates (*candi bentar*), thatched or tiled *meru* shrines, and walled family compounds with carved entrance shrines along residential streets
- Points to: Bali (with smaller Hindu communities in western Lombok, West Nusa Tenggara, and parts of East Java)
- Strength: medium (dense presence along ordinary residential streets is characteristic of Bali)
- Counterexamples: western Lombok (Mataram, Cakranegara) has a sizeable Balinese Hindu community with similar shrines; Balinese-style resort gates are built at hotels and restaurants across Java and other tourist islands
- Sources: en.wikipedia "Balinese architecture", https://en.wikipedia.org/wiki/Balinese_architecture; en.wikipedia "Candi bentar", https://en.wikipedia.org/wiki/Candi_bentar
