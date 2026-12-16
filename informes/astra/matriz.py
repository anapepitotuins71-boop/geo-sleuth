# /// script
# dependencies = ["pillow", "numpy", "pillow-heif", "playwright"]
# ///
"""Exercise main() with isolated CLI arguments and intercept curl/browser/storage.
Run with uv run informes/astra/matriz.py > informes/astra/matriz-antes.jsonl
"""
import sys,os,io,contextlib,json,tempfile,errno,time,subprocess,re,importlib,shlex
from pathlib import Path
from unittest.mock import patch,AsyncMock
from types import SimpleNamespace
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'skills/orbis-terrae/scripts'))
import osm,poi,gazetteer,gsv,baidu_pano,tiles,terrain,revimg,refresh
P='40,-3'
BOX='40,-3,40.01,-2.99'
cases={}
def add(module,name,args,cache=False,partial=False,net=True):
    cases[module.__name__+'.'+name]=(module,shlex.split(args),cache,partial,net)
for sub,args in {
 'find':'[building]', 'near':'--a [building] --b [school]', 'crossings':'--line [highway]',
 'route':'--ref 12','raw':'query.ql','intersect':'--a [highway] --b [waterway]',
 'along':'--line [highway]', 'buildings':'', 'geom':'[highway]', 'street-scan':'--bearing 0:90'
}.items():
    add(osm,sub,f'{sub} {args} --bbox {BOX} --out out.json',True)
add(osm,'ocr','ocr intake.json --candidate Demo --out out.json',True)
add(osm,'coverage','coverage --areas Madrid --filter [school]',True)
for sub in ['info','urban','children']:
    add(gazetteer,sub,sub+' Madrid'+(' --out out.json' if sub!='info' else ''),True)
for src in ['osm','so','sug']:
    add(poi,src,'Madrid --sources '+src+' --out out.json')
for mod in [gsv,baidu_pano]:
    add(mod,'near','near '+P)
    add(mod,'render','render abc --heading 0 --out out.jpg',True,True)
    add(mod,'sheet','sheet --ids abc --headings 0 --out out.jpg',True,True)
    if mod == gsv: add(mod,'sheet-points','sheet --points pts.json --headings 0 --out out.jpg',True,True)
add(gsv,'targets-sheet','targets --points pts.json --out index.json --sheet preview.jpg',True,True)
add(gsv,'targets','targets --points pts.json --out index.json',True)
add(gsv,'cover','cover --bbox 40,-3,40.001,-2.999 --out index.json',True)
add(baidu_pano,'info','info abc')
add(baidu_pano,'scan','scan '+P+' --radius 1 --out out.json')
add(baidu_pano,'sample',f'sample --bbox {BOX} --n 1 --out out.jpg',True,True)
add(tiles,'fetch',f'fetch {P} --radius 0 --out out.jpg',True,True)
add(tiles,'sheet','sheet --points pts.json --out out.jpg',True,True)
add(tiles,'mark','mark map.jpg --points pts.json --out out.jpg',net=False)
add(tiles,'px2ll','px2ll map.jpg --px 100,200 --out out.json',net=False)
add(terrain,'elev','elev --at '+P,True,True)
for sub,ext in [('view','jpg'),('profile','json')]:
    add(terrain,sub,f'{sub} --at {P} --heading 0 --range 1000 --width 400 --out out.{ext}',True,True)
add(terrain,'scan','scan --lines road.json --out out.json',True,True)
add(terrain,'fit',f'fit --at {P} --ridge ridge.json --radius 50 --range 2000 --out out.json',True,True)
add(terrain,'ridge','ridge map.jpg --points 10,90;50,70;80,60;155,70;180,60;220,90 --out out.json',net=False)
for eng in ['baidu','yandex']:
    add(revimg,eng,'map.jpg --engines '+eng+' --out-dir rev')
for eng in revimg.TEXT_URL:
    add(revimg,eng,'--query Madrid --text-engines '+eng+' --out-dir rev')
for name in refresh.SOURCES:
    add(refresh,name,name)

def pic(size,fmt='JPEG'):
    b=io.BytesIO()
    Image.effect_noise(size,60).convert('RGB').save(b,format=fmt)
    return b.getvalue()

render_default=pic((1024,768))
render_sheet=pic((640,480))
small=pic((128,128))
full=pic((256,256))
dem=pic((256,256),'PNG')
def fixtures():
    Path('board.json').write_text(json.dumps({"candidates":{"Demo":{"bbox":[40,-3,40.01,-2.99]}}}))
    Path('intake.json').write_text(json.dumps({"ocr":[{"text":"Puerta del Sol"}]}))
    Path('query.ql').write_text('[out:json];node(1);out;')
    Path('road.json').write_text(json.dumps({'type':'FeatureCollection','features':[{'type':'Feature','properties':{},'geometry':{'type':'LineString','coordinates':[[-3,40],[-2.99,40]]}}]}))
    Path('map.jpg').write_bytes(full)
    Path('map.json').write_text(json.dumps(dict(zoom=1,origin_tile=[0,0],center=[40,-3],size=[256,256])))
    Path('pts.json').write_text('{"test":[40,-3]}')
    Path('ridge.json').write_text(json.dumps(dict(image_size=[256,256],hrow=120,f0=200,ridge=[[i,80+i%7] for i in range(10,240,5)])))
    Path('cn').mkdir(exist_ok=True)
    Path('cn/admin.json').write_text('{"items":[]}')

def exercise(key,mode):
    mod,args,cache,part,net=cases[key]
    original_mode=mode
    destination=mode.startswith('dest-')
    mode=mode.removeprefix('dest-')
    hits=[]
    calls=[]
    def success(cmd):
        if mod==gazetteer:
            ql=' '.join(cmd)
            bounds=dict(minlat=40,minlon=-3,maxlat=40.1,maxlon=-2.9)
            def rel(i):
                return dict(id=i,type='relation',tags=dict(name=('Madrid' if i==1 else f'Child {i}'),admin_level=str(3+i)),bounds=bounds)
            els=[rel(1)]
            if 'map_to_area' in ql:
                els=[rel(2),rel(3)]
                if 'landuse' in ql: els=[]
                if 'town' in ql: els=[dict(type='node',id=42,lat=40.05,lon=-2.95,tags=dict(place='town',name='Demo'))]
            return json.dumps(dict(elements=els)).encode()
        if mod==osm:
            return b'{"elements":[]}'
        if mod == poi:
            return dict(osm=b'[]',so=b'{"poi":[]}',sug=b'{"s":[]}')[key.split('.')[1]]
        if mod==terrain: return dem
        if mod==tiles: return full
        if mod==gsv:
            pid='a'*22
            if key=='gsv.sheet-points' and '-o' not in cmd:
                return json.dumps([[0], [[1], [2, pid], None, None, None,[[None, [[None, None, 40.0, -3.0], None, [90.4]], None, [[]], None, None, None, None, []]],[None] * 7 + [[2024, 5]]]]).encode()
            if key=='gsv.targets-sheet' and '-o' not in cmd:
                return b")]}'\n"+json.dumps([None,[None,[[[[2,pid], None, [[None,None,40.0003,-3.0]]],[27,113]]]]]).encode()
            if key in ('gsv.targets','gsv.cover'): return b")]}'\n[null,null,[]]"
            if '-o' not in cmd: return b'[[5, "generic", "Search returned no images."]]'
            return render_default if key=='gsv.render' or mod==baidu_pano else render_sheet
        if mod==baidu_pano:
            if key.endswith('scan'): return b'{"content":null}'
            if key.split('.')[-1] in ('sample','near','info'):
                x,y=baidu_pano.geo.convert(40.005,-2.995,'wgs','bdmc')
                if 'qt=qsdata' in cmd[-1]: return json.dumps(dict(content=dict(x=x*100,y=y*100,id='abc',RoadName='Main'))).encode()
                if 'qt=sdata' in cmd[-1]: return json.dumps(dict(content=[dict(X=x*100,Y=y*100,Date='202001')])).encode()
            return render_default if key=='gsv.render' or mod==baidu_pano else render_sheet
        if mod==refresh:
            if key.endswith('admin'):
                return json.dumps([dict(name='Demo',code=str(i)) for i in range(60)]).encode()
            return b'x'*1200
        raise AssertionError(key)
    def curl(cmd,**kw):
        assert cmd[0]=='curl',cmd
        calls.append('curl')
        rc=0
        status=200
        is_image=('-o' in cmd if mod==gsv else 'qt=pr3d' in str(cmd) if mod==baidu_pano else True)
        if mode=='partial' and not is_image:
            data=success(cmd)
        elif mode in ('empty','html','timeout','quota','partial','error_json'):
            hits.append(mode)
            if mode=='quota':
                status=429
                if any(c.startswith('-') and not c.startswith('--') and 'f' in c for c in cmd): rc=22
            if mode=='timeout': rc=28
            data={'empty':b'', 'html':b'<html>Unavailable</html>'*100,'error_json':b'{}','quota':b'{"error":"quota"}',
                  'timeout':b'', 'partial':small}[mode]
        else:
            data=success(cmd)
        if '-o' in cmd:
            if not rc: Path(cmd[cmd.index('-o')+1]).write_bytes(data)
            data=b''
        if '-w' in cmd: data+=f'\n{status}'.encode()
        if kw.get('text'):data=data.decode()
        return subprocess.CompletedProcess(cmd,rc,data,'' if kw.get('text') else b'')
    class Browser:
        async def new_context(self,**kw): return self
        async def new_page(self): return self
        def on(self,*a): pass
        async def goto(self,url,**kw):
            self.url=url
            calls.append('page')
            if mode in ('timeout','quota','empty','html','error_json'): hits.append(mode)
            if mode=='timeout': raise TimeoutError('request timed out')
            return SimpleNamespace(status=429 if mode=='quota' else 200,ok=mode!='quota')
        async def wait_for_timeout(self,x): pass
        async def evaluate(self,s):
            if 'querySelectorAll' in s:
                if mode in ('denied','full','control'):
                    return [dict(h='https://example.org/a',t='Example',s='example',site='example.org')]
                return []
            return dict(empty='',html='Gateway unavailable',quota='Too many requests',error_json='{}').get(mode,'Search results')
        async def query_selector(self,*a): return self
        async def set_input_files(self,*a): self.url='https://graph.baidu.com/s?cbir_id=1'
        async def close(self): pass
        async def screenshot(self,path,**kw): Path(path).write_bytes(full)
    def fail(*a,**kw):
        hits.append(str(a[0])[:120] if a else 'write')
        code=errno.EACCES if mode=='denied' else errno.ENOSPC
        raise OSError(code,os.strerror(code))
    out=io.StringIO()
    result=0
    with contextlib.ExitStack() as stack:
        def mock(*a,**kw):stack.enter_context(patch.object(*a,**kw))
        mock(sys,'argv',[mod.__name__+'.py',*args])
        mock(subprocess,'run',curl)
        mock(time,'sleep',lambda sec:None)
        mock(terrain,'FETCH_TRIES',1)
        mock(refresh,'CN',Path.cwd()/'cn')
        mock(refresh,'HERE',Path.cwd()/'scripts')
        mock(refresh,'DATA',Path.cwd()/'data')
        mock(revimg,'launch_browser',AsyncMock(return_value=(Browser(),None)))
        if mod==revimg:
            import playwright.async_api
            class Fake:
                async def __aenter__(self):return self
                async def __aexit__(self,*a):pass
            mock(playwright.async_api,'async_playwright',Fake)
        if mode in ['denied','full','control']:
            # Reach persistence independently of the source parser.
            if mod==refresh:
                mock(refresh,'parse_calling_codes',lambda s:{'1':[{'country':'test'}]})
                mock(refresh,'parse_driving_side',lambda s:{'X':{'side':'right'}})
                mock(refresh,'parse_territories',lambda s:dict(by_sovereign={'A':[{'name':'B'}]},count=1))
                mock(refresh,'cn_plates_table',lambda *a:[{'name':'X'}])
                mock(refresh,'cn_area_codes_table',lambda *a:[{'name':'X'}])
            if mode != 'control':
                def block(real):
                    def write(obj,*a,**kw):
                        path=a[0] if isinstance(obj,Image.Image) else obj
                        if destination and ('.geo-cache' in str(path) or Path(path).suffix not in ('.jpg','.json')):
                            return real(obj,*a,**kw)
                        return fail(path)
                    return write
                for name in ['write_text','write_bytes']: mock(Path,name,block(getattr(Path,name)))
                mock(Image.Image,'save',block(Image.Image.save))
                if not destination:mock(os,'replace',fail)
        if mode=='stale':
            orig_open=io.open
            def tracked(path,*a,**kw):
                if '.geo-cache' in str(path) and Path(path).is_file() and Path(path).stat().st_mtime<time.time()-86400*90:
                    hits.append('read')
                return orig_open(path,*a,**kw)
            mock(io,'open',tracked)
            orig=Path.stat
            def stat(path,*a,**kw):
                r=orig(path,*a,**kw)
                if '.geo-cache' in str(path) and not path.suffix in ('.tmp','.part','') and r.st_mtime<time.time()-86400*90:
                    hits.append('old')
                return r
            mock(Path,'stat',stat)
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(out):
            try: mod.main()
            except SystemExit as exc:
                result=exc.code if isinstance(exc.code,int) else 1
                print('exit:',exc.code)
            except Exception as exc:
                result=1
                print(type(exc).__name__,exc)
    log=out.getvalue()
    warn=bool(re.search('warning|incomplete|lookup failed|error:|stale|not confirmed|failed to download',log,re.I))
    status='MISS' if not hits else 'EXIT' if result else 'WARN' if warn else 'SILENT'
    if mode=='control':
        status='NEGATIVE' if result or warn else 'POSITIVE'
    return dict(case=key,argv=args,mode=original_mode,calls=len(calls),hits=len(hits),status=status,rc=result,tail=log[-500:],write_site=hits[0] if hits and mode in ('denied','full') else None)

def run(key,mode):
    with tempfile.TemporaryDirectory() as d:
        os.chdir(d)
        try:
            fixtures()
            if mode=='stale':
                warm=exercise(key,'warm')
                paths=[]
                for p in Path('.geo-cache').rglob('*'):
                    if p.is_file(): os.utime(p,(1,1));paths.append(str(p))
            r=exercise(key,mode)
            if mode=='stale':
                r.update(paths=paths[:2],warm=warm['tail'][-120:])
                if paths and not r['hits'] and not r['calls']:r['status']='REVIEW'
                if r['status']=='EXIT' and not r['calls'] and 'stale' not in r['tail'].lower(): r['status']='REVIEW'
            return r
        finally: os.chdir(ROOT)

if __name__=='__main__':
    for key,(mod,args,cache,partial,net) in cases.items():
        if sys.argv[1:] and not any(re.search(p,key) for p in sys.argv[1:]): continue
        modes=['empty','html','timeout','quota','error_json'] if net else []
        if partial: modes+=['partial']
        if cache:modes+=['stale']
        if key not in ('gsv.near','baidu_pano.near','baidu_pano.info'):modes+=['denied','full']
        if (cache and key not in ('gazetteer.info','terrain.elev','osm.coverage')) or mod==revimg:
            modes+=['dest-denied','dest-full']
        if os.environ.get('CONTROLS'): modes=['control']
        for mode in modes:
            print(json.dumps(run(key,mode)),flush=True)
