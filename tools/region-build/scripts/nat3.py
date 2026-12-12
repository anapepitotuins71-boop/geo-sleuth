import json,urllib.request,urllib.parse,time
res=json.load(open('ext.json'))
for t,v in list(res.items()):
    if v: continue
    u="https://en.wikipedia.org/api/rest_v1/page/summary/"+urllib.parse.quote(t.replace(' ','_'),safe='')
    for _ in range(3):
        try:
            d=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'orbis-terrae-pack-builder/1.0'}),timeout=30))
            res[t]=d.get('extract','')+' '+d.get('description',''); break
        except Exception as e: time.sleep(1)
json.dump(res,open('ext.json','w'),ensure_ascii=False)
print(sum(1 for v in res.values() if not v),[t for t,v in res.items() if not v])
