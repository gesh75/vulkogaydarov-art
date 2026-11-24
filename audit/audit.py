import sys,json,re
from playwright.sync_api import sync_playwright
U=sys.argv[1].rstrip('/');out={}
routes=sys.argv[2:] or ['/#/','/#/gallery','/#/press','/#/timeline','/#/doc/rb-smolyan-120','/#/doc/rb-smolyan-96','/#/search/Балкански','/#/about']
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for vpn,vp,mob in[('desktop',{'width':1366,'height':900},False),('mobile',{'width':390,'height':844},True)]:
        ctx=b.new_context(viewport=vp,is_mobile=mob,has_touch=mob,device_scale_factor=1)
        for r in routes:
            pg=ctx.new_page();errs=[];reqs=[]
            pg.on('console',lambda m:errs.append(m.text) if m.type in('error','warning') else None)
            pg.on('pageerror',lambda e:errs.append(str(e)))
            pg.on('response',lambda rs:reqs.append((rs.status,rs.url,int(rs.headers.get('content-length',0) or 0))))
            pg.goto(U+r,wait_until='networkidle');pg.wait_for_timeout(600)
            d=pg.evaluate("""()=>({title:document.title,desc:document.querySelector('meta[name=description]')?.content||null,canon:!!document.querySelector('link[rel=canonical]'),og:!!document.querySelector('meta[property="og:title"]'),ld:document.querySelectorAll('script[type="application/ld+json"]').length,h1:document.querySelectorAll('h1').length,imgs:document.images.length,noalt:[...document.images].filter(i=>!i.alt).length,overflow:document.documentElement.scrollWidth>innerWidth,h:document.documentElement.scrollHeight,textlen:document.body.innerText.length})""")
            d['bad']=[x for x in reqs if x[0]>=400];d['errs']=errs[:5];d['reqs']=len(reqs);d['kb']=sum(x[2] for x in reqs)//1024
            out[f'{vpn} {r}']=d;pg.close()
            if vpn=='desktop':
                pg=ctx.new_page();pg.goto(U+r,wait_until='networkidle');pg.wait_for_timeout(500);pg.screenshot(path=f'shot_{re.sub(r"[^a-z0-9]+","_",r.lower())[:30]}_{vpn}.png');pg.close()
json.dump(out,open('audit_result.json','w'),ensure_ascii=False,indent=1)
for k,v in out.items():print(k,{x:v[x] for x in('title','desc','canon','og','ld','h1','imgs','noalt','overflow','kb','reqs','bad','errs','textlen')})
