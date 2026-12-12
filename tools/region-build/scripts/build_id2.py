import json
exec(open('/tmp/build_id.py').read().split("items=[")[0])
R='/home/user/orbis-terrae/skills/orbis-terrae/regions/id/data/'
def L(*ns): return [{"admin1":E[n]} for n in ns]
Z={"1":[{"admin1":E["Jakarta"],"note":"Jakarta metropolitan area"},{"admin1":E["West Java"],"note":"Bekasi (city, regency), Bogor (city, regency), Depok"},{"admin1":E["Banten"],"note":"Tangerang (city, regency), South Tangerang"}],
"2":L("Aceh","North Sumatra","West Sumatra","Riau","Riau Islands"),
"3":L("Bengkulu","Jambi","Bangka Belitung Islands","South Sumatra","Lampung"),
"4":[{"admin1":E["Banten"],"note":"except the Jakarta metropolitan area"},{"admin1":E["West Java"],"note":"except the Jakarta metropolitan area"}],
"5":L("Central Java","Yogyakarta"),"6":L("East Java"),"7":L("West Kalimantan","Central Kalimantan","South Kalimantan","East Kalimantan","North Kalimantan"),
"8":L("Bali","West Nusa Tenggara","East Nusa Tenggara"),
"9":L("North Sulawesi","Gorontalo","Central Sulawesi","West Sulawesi","South Sulawesi","South East Sulawesi","Maluku","North Maluku","Papua","West Papua","Southwest Papua","South Papua","Central Papua","Highland Papua")}
pm={"_meta":{"kind":"postal-code","normalize":{"strip":" -","drop_prefix":["ID-","ID"],"digits_only":True},"key_pattern":r"^[1-9](?:\d{4})?$","usage":"a 5-digit kode pos (10110, 40115, 80361) or just its first digit; the first digit is the postal zone",
"note":"The first digit of the 5-digit kode pos gives one of 9 zones (an island group, not a province), so a hit lists several provinces; the 2nd-3rd digits are the regency or city, the 4th the district. Jakarta codes differ: the third digit is the district (kecamatan), the fourth the village, the fifth 0. Zone 1 covers the Jakarta metropolitan area including Bekasi, Bogor, Depok and Tangerang, which lie in Jawa Barat and Banten.",
"miss_note":"first digit 0 does not exist; not 5 digits: a foreign code (Malaysia 5 digits too, Timor-Leste has none), a house number or a misread digit",
"source":["https://en.wikipedia.org/wiki/Postal_codes_in_Indonesia (zones; the page cites kodepos.nomor.net)"],"fetched":"2026-12-12","license":"Derived from Wikipedia, CC BY-SA 4.0","count":len(Z)},"entries":Z}
json.dump(pm,open(R+'postal_codes.json','w'),ensure_ascii=False,indent=1)
