import sys
from playwright.sync_api import sync_playwright
L='https://vulko-gaydarov-archive.geshfinance.workers.dev';U='http://localhost:8765'
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    def shot(url,path,w=1366,h=900,mob=False,full=False,actions=None):
        c=b.new_context(viewport={'width':w,'height':h},is_mobile=mob,has_touch=mob,device_scale_factor=2 if mob else 1);pg=c.new_page();pg.goto(url,wait_until='networkidle')
        if full:
            H=pg.evaluate('document.body.scrollHeight');y=0
            while y<H:pg.evaluate(f'scrollTo(0,{y})');pg.wait_for_timeout(120);y+=700
            pg.evaluate('scrollTo(0,0)');pg.wait_for_timeout(400)
        if actions:actions(pg)
        pg.wait_for_timeout(500);pg.screenshot(path=path,full_page=full);c.close()
    shot(L+'/','screenshots/before/home-live.png')
    shot(L+'/','screenshots/before/home-live-mobile.png',390,844,True)
    shot(L+'/#/doc/rb-smolyan-120','screenshots/before/doc120-live-mobile.png',390,844,True)
    A='screenshots/after/'
    shot(U+'/',A+'home.png');shot(U+'/',A+'home-mobile.png',390,844,True)
    shot(U+'/kartini/',A+'gallery.png',full=False)
    shot(U+'/kartini/0001/',A+'painting.png');shot(U+'/kartini/0001/',A+'painting-mobile.png',390,844,True)
    shot(U+'/presa/',A+'press.png')
    shot(U+'/presa/rb-smolyan-120/',A+'doc120.png');shot(U+'/presa/rb-smolyan-120/',A+'doc120-mobile.png',390,844,True)
    def openv(pg):
        pg.click('.pg >> nth=0');pg.wait_for_timeout(1500)
        pg.mouse.move(600,450);pg.mouse.wheel(0,-600);pg.wait_for_timeout(800)
    shot(U+'/presa/rb-smolyan-120/',A+'doc120-viewer-zoomed.png',actions=openv)
    shot(U+'/hronologia/',A+'timeline.png');shot(U+'/search/?q=Балкански',A+'search.png')
