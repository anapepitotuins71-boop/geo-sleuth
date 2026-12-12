import json,re,collections
t=open('/tmp/w/br_plate.txt').read()
i=t.index('===Vertical distribution of sequences in alphabetical'); j=t.index('===Distribution by number')
rows=[]; una=[]
for m in re.finditer(r'^\|\s*([A-Z]{3}[^|\n]*?)\s*\|\|\s*(.*?)\s*\|\|\s*([^|\n]*?)\s*\|\|\s*(?:\{\{sort\|(\d{6})\|)?',t[i:j],re.M):
    rng,rest,seq,since=m.group(1).strip(),m.group(2),m.group(3).strip(),m.group(4)
    f=re.search(r'\{\{flag\|(?:[^|}]*\|name=)?([^}|]+)',rest)
    if f: rows.append((rng,f.group(1).strip(),seq,since))
    elif 'not allocated' in rest: una.append(rng)
print(len(rows),una)
# single-letter range rows ("OVG ||") may have been missed because of the 'to' form: check
print([r for r in rows if ' ' not in r[0]][:20])
print(sum(1 for r in rows if not r[3]), [r for r in rows if not r[3]][:5])

def n3(s): return (ord(s[0])-65)*676+(ord(s[1])-65)*26+ord(s[2])-65
def nm(x): return chr(65+x//676)+chr(65+x//26%26)+chr(65+x%26)
def cover(lo,hi):
    """minimal set of 1-3 letter prefixes whose blocks lie exactly inside [lo,hi]"""
    out=[]
    def rec(prefix,start,size):
        end=start+size-1
        if end<lo or start>hi: return
        if lo<=start and end<=hi: out.append(prefix); return
        sub=size//26
        for k in range(26): rec(prefix+chr(65+k),start+k*sub,sub)
    for k in range(26): rec(chr(65+k),k*676,676)
    return out
entries={}
mm=lambda s:f"{s[:4]}-{s[4:]}"
sav_note=None
for rng,state,seq,since in rows:
    parts=re.split(r' (?:to|a) ',rng)
    if parts[0].startswith('SAV'):
        continue
    lo=n3(parts[0]); hi=n3(parts[1]) if len(parts)>1 else lo
    label=f"{parts[0]}–{parts[1]}" if len(parts)>1 else parts[0]
    for k in cover(lo,hi):
        entries.setdefault(k,[]).append({"admin1":state,"note":f"{label}, allocation no. {seq.replace('.ª','')}, issued since {mm(since)}"})
# SAV: shared
entries['SAV']=[{"admin1":"São Paulo","note":"SAV0A01–SAV1A00 only (Mercosur-format numbers; issued since 2009-09)"},
                {"admin1":"Ceará","note":"SAV1A01–SAV9J99 (SAV1A01–SBV allocated 2021-12)"}]
# multi-owner check
for k,v in entries.items():
    assert len(v)==1 or k=='SAV',(k,v)
# verify exact cover count
allocated=set()
for k in entries:
    if k=='SAV': continue
    lo=n3(k.ljust(3,'A')); hi=n3(k.ljust(3,'Z'))
    for x in range(lo,hi+1): assert x not in allocated; allocated.add(x)
print('keys',len(entries),'combos covered',len(allocated))
json.dump(entries,open('br_plate_entries.json','w'),ensure_ascii=False)
