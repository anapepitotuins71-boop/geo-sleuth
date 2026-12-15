# /// script
# dependencies = ["pillow", "numpy", "pillow-heif"]
# ///
"""Real curl against a loopback-only server. All artifacts are temporary.
Run from the root with uv run informes/astra/transport.py.
"""
import base64,collections,contextlib,http.server,io,json,os,sys,tempfile,threading,time
from pathlib import Path
from unittest.mock import patch
from PIL import Image
sys.path.insert(0,str(Path("skills/orbis-terrae/scripts").resolve()))
import osm,poi,gsv,baidu_pano,terrain,tiles,refresh
def png(size,mode='RGB',color=(128,3,200)):
    b=io.BytesIO()
    im=Image.new(mode,size,color)
    im.save(b,format='PNG',compress_level=0)
    return b.getvalue()
good=png((256,256))
half=png((256,128))
transparent=png((256,256),'RGBA',(128,3,200,0))
pid='a'*22
doc=json.dumps([[0], [[1], [2, pid], None, None, None,[[None, [[None, None, 49.21598, -123.10927], None, [90.4]], None, [[]], None, None, None, None, []]],[None] * 7 + [[2024, 5]]]]).encode()
cov=b")]}'\n"+json.dumps([None,[None,[[[[2,pid], None, [[None,None,40.0,-3.0]]],[27,113]]]]]).encode()
valid=dict(osm=b'{"elements":[{"type":"node","id":1}]}',gsv=doc,coverage=cov,poi=b'[{"lat":"40", "lon":"-3"}]',so=b'{"poi":[{"x":110,"y":35}]}',sug=b'{"s":["a$b$c$d"]}',baidu=b'{"content":{"id":"a","x":100,"y":200}}',refresh=b'good '*400,tiles=good,terrain=good,street=good,pano=good)
bad=dict(osm=b'{"elements":{},"error":"quota"}',gsv=b'[[0],[]]',coverage=b")]}'\n[null,[null,[[1]]]]",poi=b'[{"lat":"110","lon":"10"}]',so=b'{"poi":[{}]}',sug=b'{"s":["??"]}',baidu=b'{"error":"quota","content":null}',refresh=b'')
settings={}
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def answer(self):
        if self.command=="POST":self.rfile.read(int(self.headers['Content-Length']))
        settings['n']+=1
        self.send_response(settings['status'])
        self.send_header('Content-Type','application/octet-stream')
        self.send_header('Content-Length',str(len(settings['data'])+settings['extra']))
        self.end_headers()
        self.wfile.write(settings['data'])
    do_GET=do_POST=answer
def check(service,root,url):
    cache=root/'cache';cache.mkdir()
    if service=='osm':return osm._post(url,'node(1);out;','direct',2)[0] is not None
    if service=='gsv':
        with patch.object(gsv,'META',url):gsv.near(40,-3,15,None);return True
    if service=='coverage':
        with patch.object(gsv,'COVERAGE',url):gsv.tile_panos(0,0,None,cache);return True
    if service in ('poi','so','sug'):
        orig=poi._curl
        with patch.object(poi,'_curl',lambda *a,**kw:orig(url)):
            if service=='poi':r=poi.search_osm('A',None,1,None,'')
            elif service=='so':r=poi.search_so('A',None,1)[0]
            else:r=poi.search_sug('A')
            return not isinstance(r,poi._FailedLookup)
    if service=='baidu':
        with patch.object(baidu_pano,'API',url):baidu_pano.near_bdmc(1,2);return True
    if service=='refresh':return bool(refresh._fetch(url,None))
    if service=='tiles':
        with patch.dict(tiles.SOURCES,{'local':url}):
            return tiles.fetch((40,-3),10,0,root/'map.jpg','local',None,cache)['failed_tiles']==0
    if service=='terrain':
        with patch.object(terrain,'TILE',url),patch.object(terrain,'FETCH_TRIES',1):
            return terrain._fetch(5,1,1,cache,None) is not None
    mod=gsv if service=='street' else baidu_pano
    with patch.object(mod,'THUMB' if mod==gsv else 'API',url):
        return mod.render(pid,0,pitch=0,fov=90,w=256,h=256,proxy=None,cache=cache,strict=True).size==(256,256)
def main():
    with http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
        worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
        url='http://127.0.0.1:%s/fixture'%server.server_port
        for service,data in valid.items():
            tests=[('good',200,data,0),('429-good-body',429,data,0),('truncated-good-body',200,data,25),('empty',200,b'',0)]
            if service in bad:tests.append(('schema',200,bad[service],0))
            else:tests.extend([('half',200,half,0),('transparent',200,transparent,0)])
            for name,status,body,extra in tests:
                settings.update(n=0,status=status,data=body,extra=extra)
                with tempfile.TemporaryDirectory() as d,contextlib.redirect_stderr(io.StringIO()) as err:
                    try:
                        ok=check(service,Path(d),url)
                    except (SystemExit,RuntimeError,ValueError,TypeError,KeyError) as exc:
                        ok=False
                        print(type(exc).__name__,exc,file=sys.stderr)
                    assert settings['n']==1,(service,name,settings['n'])
                    print(json.dumps(dict(service=service,case=name,accepted=ok,expected=(name=='good'),diagnostic=err.getvalue()[:150])),flush=True)
        server.shutdown();worker.join()
if __name__=='__main__':main()
