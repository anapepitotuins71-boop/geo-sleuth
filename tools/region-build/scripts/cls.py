import json,re
rows=[r for r in json.load(open('dr.json')) if r[2] and 'See' not in r[1]]
ext=json.load(open('ext.json'))
MAN={'Dingwall':'Scotland','Diss, Norfolk':'England','Dulverton':'England','Fionnphort':'Scotland'}
MAN={'Dingwall':'Scotland','Diss, Norfolk':'England','Dulverton':'England','Fionnphort':'Scotland'}
def nation(txt):
    s=txt[:350]
    pats=[('Scotland',r'Scotland|Scottish|Highland|Aberdeenshire|Argyll|Ayrshire|Lanarkshire|Fife|Perth and Kinross|Dumfries and Galloway|Scottish Borders|Orkney|Shetland|Hebrides|Moray|Angus|Lothian|Stirling|Renfrewshire|Dunbarton|Mull'),
      ('Wales',r'Wales|Welsh|Gwynedd|Powys|Ceredigion|Pembrokeshire|Carmarthenshire|Conwy|Denbighshire|Flintshire|Wrexham|Anglesey|Monmouthshire|Glamorgan|Gwent|Torfaen|Caerphilly|Merthyr|Rhondda|Swansea|Neath'),
      ('Northern Ireland',r'Northern Ireland'),
      ('England',r'England|English|Devon|Somerset|Northumberland|Northamptonshire|Cornwall|Norfolk|Cumbria|Surrey|Kent|Yorkshire|Lancashire|Essex|Shropshire|Herefordshire|Bedfordshire|Gloucestershire')]
    best=None
    for n,p in pats:
        m=re.search(p,s)
        if m and (best is None or m.start()<best[1]): best=(n,m.start())
    return {best[0]:1} if best else {}
out=[];un=[]
for code,name,links in rows:
    ns=[]
    for l in links:
        c=nation(ext.get(l,'')) if l not in MAN else {MAN[l]:1}
        ns.append(max(c,key=c.get) if c else None)
    out.append((code,name,links,ns))
    if None in ns: un.append((code,name,[(l,ext.get(l,'')[:80]) for l,n in zip(links,ns) if n is None]))
print(len(un))
for u in un: print(u)
json.dump(out,open('cls.json','w'),ensure_ascii=False)

from collections import Counter
print(Counter(n for r in out for n in r[3]))
for r in out:
    if any(n!='England' for n in r[3]): print(r[0],r[1][:40],r[3])
