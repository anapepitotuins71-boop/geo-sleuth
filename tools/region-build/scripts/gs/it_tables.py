import json,re,collections,unicodedata
exec(open('it_build.py').read())
ph=json.load(open('it_phone_in.json'))
raw={}
for l in open('it_prefix_raw.txt'):
    p=l.strip().split('|')
    if len(p)>1: raw[p[0]]=p[1:]
seat=ph['seat']
# libphonenumber lists 013 for Alessandria; the real prefix is 0131 (tuttitalia)
seat.pop('013',None); seat['0131']='AL'
fetched=set(raw)
# ----- area-code entries
ent=collections.OrderedDict()
def add(k,row):
    L=ent.setdefault(k,[])
    if not any(r['admin1']==row['admin1'] and r.get('admin2')==row.get('admin2') for r in L): L.append(row)
SARD_SEAT={"070":[("CA",None),("VS","unv")],"0781":[("CI",None)],"0782":[("OG",None)],"0783":[("OR",None)],"0784":[("NU",None)],"0785":[("NU",None),("OR","unv")],"0789":[("OT",None)],"079":[("SS",None)]}
def rowfor(s,note=None,unv=False):
    r=rows(s)
    for x in r:
        if note: x["note"]=note
        if unv: x["unverified"]=True
    return r
for k in sorted(seat):
    s=seat[k]
    if s in('VAT','SM'): continue
    if k in SARD_SEAT:
        for (sg,u) in SARD_SEAT[k]:
            for r in rowfor(sg,unv=bool(u),note=("Sardinia's provinces were redrawn in 2025: the district's comuni are placed by the new OSM provinces; this one is inferred, not from a source" if u else None)):
                add(k,r)
    else:
        for r in rowfor(s,note=None): add(k,r)
# seat entries get note 'district seat' only when there are several rows
for s,pp in raw.items():
    for k in pp:
        if k=='004191': continue
        if k not in seat: print('skip',k,s); continue
        if seat[k]==s: continue
        if s in("CA","SS","NU","OR"): pass
        for r in rowfor(s,note="some comuni of this province use this prefix (tuttitalia.it list for the province)"): add(k,r)
EXTRA=[('0439','TN'),('0571','PI'),('0572','LU'),('0578','PG'),('0431','GO'),('0934','EN'),('0375','MN'),('0363','CR')]
for k,sg in EXTRA:
    for r in rowfor(sg,note="some comuni of this province use this prefix (en.wikipedia list of dialling codes)"): add(k,r)
# Vatican
add('06698',{"admin1":"Lazio","admin2":"Roma Capitale","note":"Vatican City (outside Italy) uses 06 698 xxx; the Rome district"})
for k,v in ent.items():
    if len(v)>1:
        for r in v:
            if 'note' not in r: r['note']="district seat or main province; see the other rows for comuni of the same prefix in neighbouring provinces"
print(len(ent), sum(1 for v in ent.values() if len(v)>1))
# which prefixes have unfetched seat province and so may span others
unf=sorted({k for k,s in seat.items() if s not in fetched and s not in('VAT','SM')})
print('unverified span:',len(unf))
json.dump({"entries":ent,"unfetched_prefix_count":len(unf),"fetched":sorted(fetched)},open('it_area_entries.json','w'),ensure_ascii=False)
for k in ('02','0331','0541','0161','011','0141','06','070','0785'): print(k,[(r['admin2'] if 'admin2' in r else r['admin1']) for r in ent.get(k,[])])
