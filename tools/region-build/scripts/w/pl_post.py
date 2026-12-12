import csv,collections,re,sys
sys.path.insert(0,'/tmp/w')
from pl_spec import UNITS
WOJ_EN={'Lower Silesia':'dolnośląskie','Kujawsko-Pomorskie':'kujawsko-pomorskie','Lublin':'lubelskie','Lubusz':'lubuskie','Łódź Voivodeship':'łódzkie','Lesser Poland':'małopolskie','Mazovia':'mazowieckie','Opole Voivodeship':'opolskie','Subcarpathia':'podkarpackie','Podlasie':'podlaskie','Pomerania':'pomorskie','Silesia':'śląskie','Świętokrzyskie':'świętokrzyskie','Warmia-Masuria':'warmińsko-mazurskie','Greater Poland':'wielkopolskie','West Pomerania':'zachodniopomorskie'}
def load():
    return list(csv.DictReader(open('/tmp/w/x/pl/zipcodes.pl.csv',encoding='utf-8')))
def codemap():
    rows=load()
    byw=collections.defaultdict(dict)  # woj -> code -> province name
    for x in rows:
        if not x['province_code']: continue
        byw[WOJ_EN[x['state']]][x['province_code']]=x['province']
    return byw
if __name__=='__main__':
    byw=codemap()
    for w,m in byw.items():
        land=[u for u in UNITS if u[0]==w and u[2]=='powiat']
        city=[u for u in UNITS if u[0]==w and u[2]!='powiat']
        names=[n for c,n in m.items()]
        unk=[(c,n) for c,n in sorted(m.items()) if not n.startswith('Powiat ') and int(c[2:])<61]
        cities=[(c,n) for c,n in sorted(m.items()) if int(c[2:])>=61]
        print(w,len(m),'land',len(land),'city',len(city),'countyform',unk,'cities',len(cities))

def fold(s):
    s=s.lower()
    for a,b in zip('ąćęłńóśźżü','acelnoszzu'): s=s.replace(a,b)
    return re.sub(r'[^a-z0-9]','',s)
def build_map():
    byw=codemap(); res={}; bad=[]
    for w,m in byw.items():
        units=[u for u in UNITS if u[0]==w]
        used=set()
        for c,n in sorted(m.items()):
            cityform=int(c[2:])>=61
            hit=None
            if cityform:
                cand=[u for u in units if u[2]!='powiat' and fold(u[1])==fold(n)]
                hit=cand[0] if len(cand)==1 else None
            elif re.match(r'(?i)powiat ',n):
                adj=n.split(' ',1)[1]
                cand=[u for u in units if u[2]=='powiat' and fold(u[1])==fold(adj)]
                hit=cand[0] if len(cand)==1 else None
            else:
                seat=re.sub(r'(?i)[ _]county$','',n)
                s=fold(seat)
                cand=[u for u in units if u[2]=='powiat' and u[1] not in used and fold(u[1]).startswith(s[:max(4,min(len(s)-2,6))])]
                if len(cand)!=1:
                    cand=[u for u in cand if fold(u[1]).startswith(s[:4])]
                hit=cand[0] if len(cand)==1 else None
            if hit: res[(w,c)]=hit; used.add(hit[1])
            else: bad.append((w,c,n))
    return res,bad
if __name__=='__main__':
    r,b=build_map(); print(len(r),b)
