import json,re,collections
from de_spec import SPEC
from de_post import fold
data=json.load(open('gh/ortsnetzkennzahlen/data.json'))
# manual map for 2/3-digit codes: number -> list of (land,kind,base)
M={
201:[('Nordrhein-Westfalen','ST','Essen')],202:[('Nordrhein-Westfalen','ST','Wuppertal')],203:[('Nordrhein-Westfalen','ST','Duisburg')],
208:[('Nordrhein-Westfalen','ST','Oberhausen')],209:[('Nordrhein-Westfalen','ST','Gelsenkirchen')],211:[('Nordrhein-Westfalen','ST','Düsseldorf')],
212:[('Nordrhein-Westfalen','ST','Solingen')],214:[('Nordrhein-Westfalen','ST','Leverkusen')],221:[('Nordrhein-Westfalen','ST','Köln')],228:[('Nordrhein-Westfalen','ST','Bonn')],
231:[('Nordrhein-Westfalen','ST','Dortmund')],234:[('Nordrhein-Westfalen','ST','Bochum')],241:[('Nordrhein-Westfalen','LK','Städteregion Aachen')],251:[('Nordrhein-Westfalen','ST','Münster')],
261:[('Rheinland-Pfalz','ST','Koblenz')],271:[('Nordrhein-Westfalen','LK','Siegen-Wittgenstein')],281:[('Nordrhein-Westfalen','LK','Wesel')],291:[('Nordrhein-Westfalen','LK','Hochsauerlandkreis')],
30:[('Berlin','STATE','Berlin')],331:[('Brandenburg','ST','Potsdam')],335:[('Brandenburg','ST','Frankfurt (Oder)')],340:[('Sachsen-Anhalt','ST','Dessau-Roßlau')],341:[('Sachsen','ST','Leipzig')],
345:[('Sachsen-Anhalt','ST','Halle (Saale)')],351:[('Sachsen','ST','Dresden')],355:[('Brandenburg','ST','Cottbus')],361:[('Thüringen','ST','Erfurt')],365:[('Thüringen','ST','Gera')],
371:[('Sachsen','ST','Chemnitz')],375:[('Sachsen','LK','Zwickau')],381:[('Mecklenburg-Vorpommern','ST','Rostock')],385:[('Mecklenburg-Vorpommern','ST','Schwerin')],391:[('Sachsen-Anhalt','ST','Magdeburg')],
395:[('Mecklenburg-Vorpommern','LK','Mecklenburgische Seenplatte')],40:[('Hamburg','STATE','Hamburg')],421:[('Bremen','ST','Bremen')],431:[('Schleswig-Holstein','ST','Kiel')],
441:[('Niedersachsen','ST','Oldenburg (Oldenburg)')],451:[('Schleswig-Holstein','ST','Lübeck')],461:[('Schleswig-Holstein','ST','Flensburg')],471:[('Bremen','ST','Bremerhaven')],
481:[('Schleswig-Holstein','LK','Dithmarschen')],491:[('Niedersachsen','LK','Leer')],511:[('Niedersachsen','LK','Region Hannover')],521:[('Nordrhein-Westfalen','ST','Bielefeld')],
531:[('Niedersachsen','ST','Braunschweig')],541:[('Niedersachsen','ST','Osnabrück')],551:[('Niedersachsen','LK','Göttingen')],561:[('Hessen','ST','Kassel')],571:[('Nordrhein-Westfalen','LK','Minden-Lübbecke')],
581:[('Niedersachsen','LK','Uelzen')],591:[('Niedersachsen','LK','Emsland')],611:[('Hessen','ST','Wiesbaden')],621:[('Baden-Württemberg','ST','Mannheim')],631:[('Rheinland-Pfalz','ST','Kaiserslautern')],
641:[('Hessen','LK','Gießen')],651:[('Rheinland-Pfalz','ST','Trier')],661:[('Hessen','LK','Fulda')],671:[('Rheinland-Pfalz','LK','Bad Kreuznach')],681:[('Saarland','LK','Regionalverband Saarbrücken')],
69:[('Hessen','ST','Frankfurt am Main')],711:[('Baden-Württemberg','ST','Stuttgart')],721:[('Baden-Württemberg','ST','Karlsruhe')],731:[('Baden-Württemberg','ST','Ulm')],741:[('Baden-Württemberg','LK','Rottweil')],
751:[('Baden-Württemberg','LK','Ravensburg')],761:[('Baden-Württemberg','ST','Freiburg im Breisgau')],771:[('Baden-Württemberg','LK','Schwarzwald-Baar-Kreis')],781:[('Baden-Württemberg','LK','Ortenaukreis')],
791:[('Baden-Württemberg','LK','Schwäbisch Hall')],811:[('Bayern','LK','Freising')],821:[('Bayern','ST','Augsburg')],831:[('Bayern','ST','Kempten (Allgäu)')],841:[('Bayern','ST','Ingolstadt')],
851:[('Bayern','ST','Passau')],861:[('Bayern','LK','Traunstein')],871:[('Bayern','ST','Landshut')],881:[('Bayern','LK','Weilheim-Schongau')],89:[('Bayern','ST','München')],906:[('Bayern','LK','Donau-Ries')],
911:[('Bayern','ST','Nürnberg')],921:[('Bayern','ST','Bayreuth')],931:[('Bayern','ST','Würzburg')],941:[('Bayern','ST','Regensburg')],951:[('Bayern','ST','Bamberg')],961:[('Bayern','ST','Weiden in der Oberpfalz')],
971:[('Bayern','LK','Bad Kissingen')],981:[('Bayern','ST','Ansbach')],991:[('Bayern','LK','Deggendorf')],
}
short={x['number'] for x in data if len(str(x['number']))<=3}
assert short==set(M), (short^set(M))
# extend: 4/5-digit codes whose folded name equals a unique city or LK base
bases=collections.defaultdict(list)
for land,(lk,st) in SPEC.items():
    for b in lk: bases[fold(b)].append((land,'LK',b))
    for b in st: bases[fold(b)].append((land,'ST',b))
ext={}
names=collections.Counter(fold(x['name']) for x in data if x['active'])
for x in data:
    n=x['number']
    if len(str(n))<=3 or not x['active']: continue
    f=fold(x['name'])
    cand=bases.get(f)
    if cand and names[f]==1:
        # prefer ST if ambiguous city/LK (the network is the city)
        sts=[c for c in cand if c[1]=='ST']
        lks=[c for c in cand if c[1]=='LK']
        if len(cand)==1: ext[n]=cand
        elif len(sts)==1 and len({c[0] for c in cand})==1: ext[n]=sts
if __name__=='__main__':
    print(len(ext))
    print([(n,[b for _,_,b in v],) for n,v in sorted(ext.items())][:300])
