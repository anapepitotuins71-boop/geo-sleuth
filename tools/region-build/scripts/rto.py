import re,json,collections
L=open('/tmp/t.html',encoding='utf-8').read().split('\n')
def clean(s):
    s=re.sub(r'<ref[^>]*?/>','',s); s=re.sub(r'<ref.*?</ref>','',s)
    s=re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]',r'\1',s)
    s=re.sub(r"'''?",'',s); s=re.sub(r'<[^>]+>','',s)
    s=re.sub(r'\{\{[^}]*\}\}','',s)
    return re.sub(r'\s+',' ',s).strip()
sec=None;out=collections.defaultdict(dict)
i=0
while i<len(L):
    l=L[i]
    m=re.match(r'==\s*([A-Z]{2})—',l)
    if m: sec=m.group(1)
    elif sec:
        m=re.match(r'[|!]\s*(?:[a-z]+="?[^|"]*"?\s*\|\s*)?(?:scope=row\s*\|\s*)?([A-Z]{2})[\s\-–]?(\d{1,2})\s*(?:<br\s*/?>.*)?$',l)
        if m and m.group(1)==sec:
            code=m.group(1)+m.group(2).zfill(2) if sec!='DL' else m.group(1)+str(int(m.group(2)))
            j=i+1
            cands=[]
            for k in range(i+1,min(i+6,len(L))):
                if L[k].startswith('|-'): break
                c=clean(re.sub(r'^[|!]+','',L[k]).split('|')[-1] if '[[' not in L[k].split('|')[0] else re.sub(r'^[|!]+','',L[k]))
                c=c.replace(']]','').replace('[[','')
                if c: cands.append(c)
            cell=''
            for c in cands:
                if not re.search(r'Government|Police|vehicles|Defunct|Governor',c): cell=c;break
            cell=re.sub(r'^Location:\s*','',cell)
            if code not in out[sec]: out[sec][code]=cell
    i+=1
for k,v in out.items(): print(k,len(v),list(v.items())[:2])
json.dump(out,open('/tmp/rto.json','w'),ensure_ascii=False)
