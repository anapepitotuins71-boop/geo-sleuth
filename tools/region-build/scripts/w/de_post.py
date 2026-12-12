import csv,re,collections
from de_spec import SPEC
STATE={'Bavaria':'Bayern','Lower Saxony':'Niedersachsen','Saxony-Anhalt':'Sachsen-Anhalt','Thuringia':'Thüringen','Mecklenburg-Western Pomerania':'Mecklenburg-Vorpommern','Saxony':'Sachsen','Land Berlin':'Berlin'}
def land_of(s): return STATE.get(s,s)
def build_idx():
    idx={}
    for land,(lk,st) in SPEC.items():
        for b in lk: idx[(land,'LK',b)]=1
        for b in st: idx[(land,'ST',b)]=1
    return idx
IDX=build_idx()
def fold(s): return re.sub(r'[^a-zäöüß0-9]','',s.lower())
FIX={('Bayern','Kreisfreie Stadt Kempten'):('ST','Kempten (Allgäu)'),('Bayern','Landkreis Lindau'):('LK','Lindau (Bodensee)'),('Bayern','Nuremberg'):('ST','Nürnberg'),
 ('Rheinland-Pfalz','Landkreis Altenkirchen'):('LK','Altenkirchen (Westerwald)'),('Sachsen','Landkreis Sächsische Schweiz'):('LK','Sächsische Schweiz-Osterzgebirge'),
 ('Sachsen-Anhalt','Kreisfreie Stadt Halle'):('ST','Halle (Saale)'),('Schleswig-Holstein','Lübeck, Hansestadt'):('ST','Lübeck'),
 ('Niedersachsen','Stadt Hannover'):('LK','Region Hannover'),('Niedersachsen','Landkreis Oldenburg'):('LK','Oldenburg'),('Niedersachsen','Stadt Oldenburg'):('ST','Oldenburg (Oldenburg)'),('Niedersachsen','Oldenburg (Oldenburg), Stadt'):('ST','Oldenburg (Oldenburg)'),
 ('Bayern','Bamberg'):('LK','Bamberg')}
def map_comm(land,name,code):
    n=name.strip()
    if (land,n) in FIX:
        k,b=FIX[(land,n)]; return [(land,k,b)]
    if n.startswith('Stadtkreis '): n=n[len('Stadtkreis '):]+', Stadt'
    for suf in (', kreisfreie Stadt',', Hansestadt'):
        if n.endswith(suf): n=n[:-len(suf)]+', Stadt'
    if land in('Berlin','Hamburg'): return [(land,'STATE',land)]
    kind=None; b=n
    for pre,k in (('Kreisfreie Stadt ','ST'),('Landeshauptstadt ','ST'),('Hansestadt ','ST'),('Stadt ','ST'),('Landkreis ','LK'),('Kreis ','LK'),('Städteregion ','LK'),('Region ','LK'),('Regionalverband ','LK')):
        if n.startswith(pre): 
            kind=k;b=n[len(pre):]; 
            if pre in('Städteregion ','Region ','Regionalverband '): b=n
            break
    if n.endswith(', Stadt'): kind='ST'; b=n[:-7]
    if n.endswith(', Landkreis'): kind='LK'; b=n[:-11]
    if n.endswith(', Kreis'): kind='LK'; b=n[:-7]
    if n.endswith(', Universitätsstadt'): kind='ST'; b=n[:-len(', Universitätsstadt')]
    cand=[]
    for (l,k,base) in IDX:
        if l!=land: continue
        if fold(base)==fold(b) or fold(base).replace('an','a',0)==fold(b): cand.append((l,k,base))
    if kind: cand=[c for c in cand if c[1]==kind] or cand
    return cand
if __name__=='__main__':
    r=list(csv.DictReader(open('x/de/zipcodes.de.csv',encoding='utf-8')))
    seen={}
    for x in r:
        k=(land_of(x['state']),x['community'],x['community_code'])
        seen[k]=seen.get(k,0)+1
    bad=[];amb=[]
    for (land,n,c),cnt in sorted(seen.items()):
        m=map_comm(land,n,c)
        if len(m)==0: bad.append((land,n,c,cnt))
        elif len(m)>1: amb.append((land,n,c,cnt,[k for _,k,_ in m]))
    print(len(bad));[print('BAD',b) for b in bad];print(len(amb));[print('AMB',a) for a in amb]
