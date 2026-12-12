import json
D=json.load(open('/tmp/w/gh/polskie-tablice-rejestracyjne/app/src/main/assets/plates.json'))
UNITS=[]  # (woj, name, typ, codes_list(full))
for w in D['wojewodztwa']:
    for u in w['jednostki']:
        UNITS.append((w['wojewodztwo'],u['nazwa'],u['typ'],u['pelne_kody'],w['wyroznik_wojewodztwa'],u['wyroznik_powiatu']))
