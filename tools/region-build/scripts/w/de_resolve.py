import csv,re,collections
from de_spec import SPEC
from tok import toks
ALIAS={
"Alb-Donaukreis":"Alb-Donau-Kreis","Dillingen a. d. Donau":"Dillingen an der Donau","Donau-Ries in Donauwörth":"Donau-Ries",
"Kehlheim":"Kelheim","Raststatt":"Rastatt","Neumarkt i. d. Opf.":"Neumarkt in der Oberpfalz",
"Neustadt a. d. Aisch-Bad Windsheim":"Neustadt an der Aisch-Bad Windsheim","Neustadt an der Aisch-Bad Winsheim":"Neustadt an der Aisch-Bad Windsheim",
"Neustadt a. d. Waldnaab":"Neustadt an der Waldnaab","Pfaffenhofen a. d. Ilm":"Pfaffenhofen an der Ilm",
"Wunsiedel i. Fichtelgebirge":"Wunsiedel im Fichtelgebirge","Neunkirchen Saar":"Neunkirchen",
"Rheingau-Taunus Kreis":"Rheingau-Taunus-Kreis","Lahn-Dill-Kreis in Wetzlar, Kreis":"Lahn-Dill-Kreis",
"Wetteraukreis in Friedberg Hessen":"Wetteraukreis","Saarpfalz-Kreis außer Stadt St. Ingbert (IGB)":"Saarpfalz-Kreis",
"Mühldorf am Inn":"Mühldorf am Inn","Rhein-Hunsrück-Kreis":"Rhein-Hunsrück-Kreis",
"Hannover":"Region Hannover","Saarbrücken, Stadt und Stadtverband":"Regionalverband Saarbrücken",
"Herzogtum Lauenburg":"Herzogtum Lauenburg","Nürnberg Stadt":"Nürnberg, Stadt",
"Hansestadt Rostock":"Rostock, Stadt","Rostock, Landkreis":"Rostock, Landkreis","Landkreis Rostock":"Rostock, Landkreis",
"Landkreis Karlsruhe":"Karlsruhe, Landkreis","Landkreis München":"München, Landkreis","München, Stadt":"München, Stadt",
"Hansestadt Lübeck":"Lübeck, Stadt","Hansestadt Greifswald":"Vorpommern-Greifswald","Hansestadt Wismar":"Nordwestmecklenburg",
"Hansestadt Stralsund, Stadt":"Vorpommern-Rügen","Neubrandenburg, Stadt":"Mecklenburgische Seenplatte",
"Gemeinde Büsingen am Hochrhein":"Konstanz","Stadt und Trier-Saarburg":"Trier-Saarburg",
"Zulassungsstelle Coburg":"COBURG-BOTH","Zweckverband":"COBURG-BOTH",
"Freie Hansestadt Bremen":"BREMEN-STATE","Freie und Hansestadt Hamburg":"HAMBURG","Berlin":"BERLIN",
"Landshut Straubing-Bogen":"LANDSHUT-SR",
"Heilbronn":"Heilbronn","Ulm, Stadt":"Ulm, Stadt",
}
def build():
    cities={};lks={}
    for land,(a,b) in SPEC.items():
        for x in a: lks.setdefault(x,[]).append(land)
        for x in b: cities.setdefault(x,[]).append(land)
    return cities,lks
cities,lks=build()
def resolve(tok,row,ntok):
    land=row['Bundesland.Name']; fn=row['Fußnoten']
    t=ALIAS.get(tok,tok)
    if t=="COBURG-BOTH": return [('Bayern','ST','Coburg'),('Bayern','LK','Coburg')]
    if t=="BREMEN-STATE": return [('Bremen','ST','Bremen'),('Bremen','ST','Bremerhaven')]
    if t in("HAMBURG","BERLIN"): return [(t.title(),'STATE',t.title())]
    if t=="LANDSHUT-SR": return [('Bayern','LK','Landshut'),('Bayern','LK','Straubing-Bogen')]
    if t.endswith(", Stadt"):
        b=t[:-7]; b={"Frankfurt/Main":"Frankfurt am Main","Halle":"Halle (Saale)","Brandenburg":"Brandenburg an der Havel","Oldenburg":"Oldenburg (Oldenburg)","Weiden in der Oberpfalz":"Weiden in der Oberpfalz"}.get(b,b)
        if b=="Rostock": pass
        if b in cities: return [(cities[b][0] if land not in cities[b] else land,'ST',b)]
        return [('?','?',t)]
    if t.endswith(", Landkreis"):
        b=t[:-11]; return [(land,'LK',b)]
    if t in("Hamburg",):return [('Hamburg','STATE','Hamburg')]
    b=t
    # ambiguous?
    inl=land in lks.get(b,[]); inc=land in cities.get(b,[])
    if not inl and not inc:
        for alt in (b,):
            if alt in lks: return [(lks[alt][0],'LK',alt)]
            if alt in cities: return [(cities[alt][0],'ST',alt)]
        return [('?','?',t)]
    if inl and inc:
        return [(land,'AMB',b)]
    return [(land,'LK' if inl else 'ST',b)]
if __name__=='__main__':
    r=list(csv.DictReader(open('dl/de_kfz.csv',encoding='utf-8')))
    for x in r:
        ts=toks(x['StadtOderKreis'])
        res=[]
        for t in ts: res+=resolve(t,x,len(ts))
        if any(k in('?','AMB') for _,k,_ in res):
            print(x['Unterscheidungszeichen'],'|',x['StadtOderKreis'],'|',x['Herleitung'],'|',x['Fußnoten'],'|',x['Bundesland.Name'],'->',[(k,b) for _,k,b in res if k in('?','AMB')])
