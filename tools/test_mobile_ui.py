#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright"]
# ///
import functools, json, os, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
handler=functools.partial(Quiet,directory=str(root/'docs'))
server=ThreadingHTTPServer(('127.0.0.1',0),handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
    browser=p.chromium.launch(**({'executable_path':os.environ['ORBIS_BROWSER_PATH']} if os.environ.get('ORBIS_BROWSER_PATH') else {}))
    for width in [320,390,430,1280]:
        context=browser.new_context(viewport={'width':width,'height':844},permissions=['clipboard-read','clipboard-write'],is_mobile=width<500,has_touch=width<500)
        page=context.new_page(); errors=[]
        page.on('pageerror',lambda error: errors.append(str(error)))
        page.goto(base)
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'),width
        for key in ['gemini','chatgpt','claude','deepseek','codex','antigravity']:
            page.select_option('#platform',key)
            expected=page.evaluate('platforms[active].prompt')
            page.click('#copy')
            page.wait_for_function("document.getElementById('copy-status').textContent.startsWith('Copiado.')")
            assert page.evaluate('navigator.clipboard.readText()')==expected,key
            assert 'orbis-terrae' in expected.lower(),key
            assert page.locator('#open-ai').get_attribute('href')==page.evaluate('platforms[active].url')
            assert page.locator('#save-steps li').count()>=3
            assert page.locator('#copy').bounding_box()['height']>=48
        page.select_option('#platform','gemini')
        if width==390:
            page.screenshot(path='/tmp/orbis-mobile.png',full_page=True)
        with page.expect_download() as downloaded:
            page.locator('a[download="SKILL.md"]').first.click()
        download=downloaded.value
        assert download.suggested_filename=='SKILL.md'
        assert Path(download.path()).read_bytes()==(root/'docs/SKILL.md').read_bytes()
        assert not errors,errors
        context.close()
    context=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
    context.add_init_script("Object.defineProperty(navigator,'clipboard',{value:undefined})")
    page=context.new_page(); page.goto(base+'#chatgpt'); page.click('#copy')
    assert page.locator('#manual').get_attribute('open') is not None
    assert 'Copiar' in page.locator('#copy-status').inner_text()
    assert page.evaluate("document.getElementById('instructions').selectionEnd")>100
    context.close()
    context=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':844})
    page=context.new_page(); page.goto(base); page.click('#manual summary')
    assert page.locator('#instructions').is_visible()
    assert len(page.locator('#instructions').input_value())>1000
    context.close(); browser.close()
server.shutdown()
print('Mobile UI passed: six platforms, four widths, clipboard success and fallback, no-JavaScript route, full-file download, no horizontal overflow or JavaScript errors.')
