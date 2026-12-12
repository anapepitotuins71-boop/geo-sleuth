import json,re,urllib.request,urllib.parse,time
rows=[r for r in json.load(open('dr.json')) if r[2] and 'See' not in r[1]]
titles=sorted({l for r in rows for l in r[2]})
print(len(rows),len(titles))
res={}
def q(batch):
    u="https://en.wikipedia.org/w/api.php?action=query&format=json&redirects=1&prop=extracts&exintro=1&explaintext=1&exlimit=20&titles="+urllib.parse.quote("|".join(batch))
    for _ in range(3):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'orbis-terrae-pack-builder/1.0'}),timeout=40))
        except Exception as e: time.sleep(2)
    return {}
for i in range(0,len(titles),20):
    b=titles[i:i+20]; d=q(b).get('query',{})
    mp={}
    for n in d.get('normalized',[]): mp[n['from']]=n['to']
    rd={x['from']:x['to'] for x in d.get('redirects',[])}
    ex={p['title']:p.get('extract','') for p in d.get('pages',{}).values()}
    for t in b:
        k=mp.get(t,t); k=rd.get(k,k)
        res[t]=ex.get(k,'')
json.dump(res,open('ext.json','w'),ensure_ascii=False)
print(sum(1 for v in res.values() if not v))
