import json,urllib.request,urllib.parse,time
res=json.load(open('ext.json'))
miss=[t for t,v in res.items() if not v]
def get(u):
    for _ in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'orbis-terrae-pack-builder/1.0'}),timeout=40))
        except Exception: time.sleep(2)
    return {}
for i in range(0,len(miss),10):
    b=miss[i:i+10]
    base="https://en.wikipedia.org/w/api.php?action=query&format=json&redirects=1&prop=extracts&exintro=1&explaintext=1&exlimit=10&titles="+urllib.parse.quote("|".join(b))
    cont="";ex={};mp={}
    while True:
        d=get(base+cont)
        q=d.get('query',{})
        for n in q.get('normalized',[])+q.get('redirects',[]): mp[n['from']]=n['to']
        for p in q.get('pages',{}).values():
            if p.get('extract'): ex[p['title']]=p['extract']
        if 'continue' in d:
            cont="&"+urllib.parse.urlencode(d['continue'])
        else: break
    for t in b:
        k=mp.get(t,t); k=mp.get(k,k); res[t]=ex.get(k,'')
json.dump(res,open('ext.json','w'),ensure_ascii=False)
print(sum(1 for v in res.values() if not v))
