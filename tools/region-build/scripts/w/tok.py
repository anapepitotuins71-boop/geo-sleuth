import csv,re,collections
def toks(s):
    s=s.strip()
    if s.startswith('Saarbrücken, Stadt und'): return ['Saarbrücken, Stadt und Stadtverband']
    parts=[p.strip() for p in s.split(', ')]
    out=[]
    for p in parts:
        if p in('Stadt','Landkreis','Kreis') and out: out[-1]+=', '+p
        else: out.append(p)
    return out
if __name__=='__main__':
    r=list(csv.DictReader(open('dl/de_kfz.csv',encoding='utf-8')))
    d=collections.defaultdict(set)
    for x in r:
        for t in toks(x['StadtOderKreis']): d[t].add(x['Bundesland.Name'])
    print(len(d))
    for t in sorted(d): print(t,'|',','.join(sorted(d[t])))
