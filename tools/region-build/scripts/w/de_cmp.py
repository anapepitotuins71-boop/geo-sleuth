import json,re
from de_build import plate_rows, OSM
from de_post import map_comm, IDX, fold
out,unr=plate_rows(); out.pop('_notes',None)
d=json.load(open('gh/unterscheidungszeichen/unterscheidungszeichen.json'))
def js_set(x):
    land=x['Bundesland'] if x['Bundesland'] not in('Berlin','Hamburg') else x['Bundesland']
    res=set()
    for s in x['Stadt_Landkreis_oder_Erklärung']:
        s=re.sub(r' ohne .*| \(.*\)$','',s)
        parts=[s]
        if ' und ' in s and s.startswith('Stadt '): parts=[p.strip() for p in s.split(' und ')]
        for p in parts:
            p=p.replace('Stadt Bremen, Senat und Bürgerschaft','Stadt Bremen').replace('Gemeinde Büsingen am Hochrhein','Landkreis Konstanz')
            m=map_comm(land,p,'')
            if len(m)==1: res.add((m[0][1],m[0][2]))
            elif len(m)>1: res.add(('AMB?',p))
            else: res.add(('?',p))
    return land,res
mine={}
for code,ents in out.items():
    # reconstruct canonical key set from OSM names reverse
    pass
