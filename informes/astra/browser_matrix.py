# /// script
# dependencies = ["playwright", "pillow", "pillow-heif"]
# ///
"""No external traffic. Real Chromium DOM with local Playwright route fixtures."""
import sys,asyncio,tempfile,json,time
from pathlib import Path
from PIL import Image
from playwright.async_api import async_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"skills/orbis-terrae/scripts"))
import revimg
link='<li class="b_algo"><h2><a href="https://example.org/ref">Example bridge</a></h2></li>'
landing='<input type="file" onchange="location.href=\'/s?cbir_id=1\'">'
cases={'good':(200,link),'empty':(200,''),'quota':(429,link),'unavailable':(503,link),
       'html':(200,'Bad gateway'),'challenge':(200,'安全验证'),'timeout':(0,'')}
async def main():
    with tempfile.TemporaryDirectory() as d:
        img=Path(d)/'input.png'
        Image.new('RGB',(100,80),'blue').save(img)
        async with async_playwright() as pw:
            b,channel=await revimg.launch_browser(pw)
            for engine in [*revimg.TEXT_URL,'yandex','baidu']:
                for name,(status,body) in cases.items():
                    ctx=await b.new_context(service_workers='block')
                    calls=[]
                    async def route(r):
                        calls.append(r.request.url)
                        if engine in ('baidu','yandex') and 'cbir_id' not in r.request.url:
                            return await r.fulfill(status=200,content_type='text/html',body=landing)
                        if not status:
                            return await r.abort('timedout')
                        await r.fulfill(status=status,content_type='text/html',body='<meta charset=utf-8>'+body)
                    await ctx.route("**/*",route)
                    shot=Path(d)/'shot.png'
                    shot.unlink(missing_ok=True)
                    start=time.time()
                    try:
                        if engine in revimg.TEXT_URL:
                            result=await revimg._text(ctx,engine,'bridge',shot)
                        elif engine=='baidu':
                            result=await revimg._baidu(ctx,img,shot)
                        else:
                            result=await revimg._yandex(ctx,img,shot)
                    except Exception as e:
                        result={'error':str(e)[:160]}
                    expected=name=='good'
                    print(json.dumps(dict(channel=channel,engine=engine,case=name,requests=len(calls),
                          shot=shot.exists(),error=result.get('error'),links=len(result.get('links',[])),
                          ok=(bool(result.get('links')) and not result.get('error')) if expected else bool(result.get('error')),
                          seconds=round(time.time()-start,1))),flush=True)
                    await ctx.close()
            await b.close()
asyncio.run(main())
