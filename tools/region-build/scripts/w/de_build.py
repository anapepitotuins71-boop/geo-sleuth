import csv,json,re,collections,sys
from de_spec import SPEC
from tok import toks
from de_resolve import resolve, ALIAS
from de_post import map_comm, land_of, IDX

# ---- OSM names
OSM={}
for line in open('de_verify.log',encoding='utf-8'):
    line=line.rstrip('\n')
    if ' -> ' not in line: continue
    a,b=line.split(' -> ',1)
    land,kind,base=a.split(' ',2)
    name=b.split(' [')[0].strip()
    if name in('None',''): continue
    OSM[(land,kind,base)]=name
MANUAL={('Bayern','LK','Lindau (Bodensee)'):'Landkreis Lindau',('Niedersachsen','LK','Nienburg (Weser)'):'Landkreis Nienburg/Weser',('Niedersachsen','ST','Oldenburg (Oldenburg)'):'Oldenburg'}
OSM.update(MANUAL)
KIND={'LK':'LK','ST':'ST'}
MISSING=set()
def osm(land,kind,base):
    n=OSM.get((land,kind,base))
    if n is None:
        MISSING.add((land,kind,base)); return base
    return n
def entry(land,kind,base):
    if kind=='STATE': return {"admin1":land}
    return {"admin1":land,"admin2":osm(land,kind,base)}

# ---- plates
OVR={
 'AC':[('Nordrhein-Westfalen','LK','Städteregion Aachen')],
 'MON':[('Nordrhein-Westfalen','LK','Städteregion Aachen'),('Nordrhein-Westfalen','LK','Düren')],
 'FS':[('Bayern','LK','Freising')],
 'HU':[('Hessen','LK','Main-Kinzig-Kreis')],
 'IGB':[('Saarland','LK','Saarpfalz-Kreis')],
 'VK':[('Saarland','LK','Regionalverband Saarbrücken')],
 'WW':[('Rheinland-Pfalz','LK','Westerwaldkreis')],
 'MZ':[('Rheinland-Pfalz','ST','Mainz'),('Rheinland-Pfalz','LK','Mainz-Bingen')],
 'DA':[('Hessen','ST','Darmstadt'),('Hessen','LK','Darmstadt-Dieburg')],
 'OF':[('Hessen','ST','Offenbach am Main'),('Hessen','LK','Offenbach')],
 'OL':[('Niedersachsen','ST','Oldenburg (Oldenburg)'),('Niedersachsen','LK','Oldenburg')],
 'SR':[('Bayern','ST','Straubing'),('Bayern','LK','Straubing-Bogen')],
 'GÖ':[('Niedersachsen','LK','Göttingen')],
 'HB':[('Bremen','ST','Bremen'),('Bremen','ST','Bremerhaven')],
 'SB':[('Saarland','LK','Regionalverband Saarbrücken')],
 'TR':[('Rheinland-Pfalz','ST','Trier'),('Rheinland-Pfalz','LK','Trier-Saarburg')],
 'BK':[('Sachsen-Anhalt','LK','Börde'),('Baden-Württemberg','LK','Rems-Murr-Kreis'),('Baden-Württemberg','LK','Schwäbisch Hall')],
 'N':[('Bayern','ST','Nürnberg'),('Bayern','LK','Nürnberger Land')],
 'LU':[('Rheinland-Pfalz','ST','Ludwigshafen am Rhein')],
}
BOTH_FN={'1','2'}
def plate_rows():
    r=list(csv.DictReader(open('dl/de_kfz.csv',encoding='utf-8')))
    out={}
    unresolved=[]
    for x in r:
        code=x['Unterscheidungszeichen'].upper(); fn=x['Fußnoten']; ts=toks(x['StadtOderKreis'])
        if code in OVR: res=OVR[code]
        else:
            res=[]
            for t in ts: res+=resolve(t,x,len(ts))
            fixed=[]
            for land,k,b in res:
                if k=='AMB':
                    if len(ts)==1 and (fn in BOTH_FN or code in ('L','H')):
                        fixed+= [(land,'ST',b),(land,'LK',b)]
                    else: fixed.append((land,'LK',b))
                elif k=='?': unresolved.append((code,b))
                else: fixed.append((land,k,b))
            res=fixed
        # dedupe
        seen=[];[seen.append(t) for t in res if t not in seen]
        ents=[]
        for land,k,b in seen:
            e=entry(land,k,b)
            ents.append(e)
        notes=[]
        multi=len(ents)>1
        rem=x['Bemerkung'].strip()
        if code=='BÜS': ents[0]['note']='Büsingen am Hochrhein, a German exclave inside Switzerland, in Landkreis Konstanz'
        if code in('HST','HGW','HWI','NB','HRO'): pass
        out[code]=ents
        out.setdefault('_notes',{})
        if x['StadtOderKreis'] and (('3' in fn) ) and len(ents)>1:
            for e in ents: e['note']=(e.get('note','')+'; ' if e.get('note') else '')+'code valid in several districts (reactivated old code)'
    return out,unresolved
if __name__=='__main__':
    out,unr=plate_rows(); print(unr)
    out.pop('_notes',None)
    print(len(out))
    for k in ('M','A','AIB','HB','BK','HD','B','HH','NB','HST','EA','BHV','COC','CO','NEC','L'):
        print(k,out.get(k))
