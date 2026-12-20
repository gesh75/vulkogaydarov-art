#!/usr/bin/env python3
"""Static site generator for the Vulko Gaydarov archive (museum edition).
Usage: python3 build.py [--mode preview|launch] [--site-url https://...]
Web images live in assets-base/img, with assets-extra/img layered on top. images.py may still cache into dist/img as a local fallback. Reuses data/texts from the repo."""
import ast,json,os,re,html,shutil,hashlib,sys,argparse,datetime,base64,io,subprocess,urllib.parse,concurrent.futures
from PIL import Image,ImageDraw,ImageFont
ap=argparse.ArgumentParser();ap.add_argument('--mode',default='preview');ap.add_argument('--site-url',default=os.environ.get('SITE_URL','https://vulkogaydarov.art'));ap.add_argument('--gsc-token',default='');ap.add_argument('--out',default='dist');ap.add_argument('--no-originals',action='store_true',help='Skip copying *-original.jpg press scans into build output');ap.add_argument('--include-originals',action='store_true',help='Include *-original.jpg press scans even in --mode launch')
A=ap.parse_args();PREVIEW=A.mode=='preview';SITE=A.site_url.rstrip('/');NO_ORIGINALS=A.no_originals or (A.mode=='launch' and not A.include_originals)
R=os.path.dirname(os.path.abspath(__file__))+'/';S=R;D=R+A.out.rstrip('/')+'/'
TODAY=datetime.date.today().isoformat()
E=lambda s:html.escape(str(s or ''),quote=True)

# Deterministic git-commit date lookup per relative path (fast single git log call, fallback to TODAY)
_GIT_DATES={}
try:
    _gl=subprocess.check_output(['git','-C',R,'log','--name-only','--format=DATE:%cs','-n','60'],stderr=subprocess.DEVNULL).decode('utf-8','replace')
    _cur=TODAY
    for _ln in _gl.splitlines():
        if _ln.startswith('DATE:'):_cur=_ln[5:].strip() or TODAY
        elif _ln.strip() and _ln.strip() not in _GIT_DATES:_GIT_DATES[_ln.strip()]=_cur
except Exception:
    pass
def src_lastmod(*rels):
    ds=[_GIT_DATES.get(r) for r in rels if _GIT_DATES.get(r)]
    if ds:return max(ds)
    for r in rels:
        fp=S+r
        if os.path.exists(fp):
            return datetime.date.fromtimestamp(os.path.getmtime(fp)).isoformat()
    return TODAY

items=json.load(open(S+'data/items.json'))['items']
_ALL_ART=json.load(open(S+'data/paintings.json'))['items']
art=[a for a in _ALL_ART if not a.get('hidden')]
_HIDDEN_ART=[a for a in _ALL_ART if a.get('hidden')]
for i in items:
    v=i['images'];i['images']=ast.literal_eval(v) if isinstance(v,str) else v
yr=lambda i:(re.search(r'\d{4}',i.get('date') or '') or [''])[0] if re.search(r'\d{4}',i.get('date') or '') else ''
NAME='Вълко Гайдаров'
# publication range computed from the press items (not hard-coded)
YRS=[int(yr(i)) for i in items if yr(i)];RANGE=f'{min(YRS)}–{max(YRS)}';RANGE_TO=f'{min(YRS)} до {max(YRS)}'
# duplicate working titles -> deterministic (I), (II)... in the DISPLAY title only (ids/URLs unchanged).
# If every work in a group already has a distinct non-empty technique, leave titles plain; technique is shown in captions and on the work page.
def strip_roman(s): return re.sub(r' \([IVXLCDM]+\)$','',s)
def roman(n):
    o=''
    for v,r in((100,'C'),(90,'XC'),(50,'L'),(40,'XL'),(10,'X'),(9,'IX'),(5,'V'),(4,'IV'),(1,'I')):
        while n>=v:o+=r;n-=v
    return o
_g={}
for a_ in art:
    if a_.get('title_batch') in ('2026-12-18','2026-12-15'):
        continue
    _g.setdefault(re.sub(r'\s+',' ',a_['title']).strip().lower(),[]).append(a_)
for g_ in _g.values():
    if len(g_)>1:
        # same title + distinct techniques: keep titles plain (technique already shown)
        _techs=[(a.get('technique') or '').strip() for a in g_]
        if len(set(_techs))==len(g_) and all(_techs):
            continue
        if len(g_)<=5:
            for k_,a_ in enumerate(sorted(g_,key=lambda x:x['id'])):a_['title']=f"{a_['title']} ({roman(k_+1)})"
        # Groups > 5: do NOT append (№ XXXX) to displayed titles/descriptions (per Georgi 2026-12-18)

LQF=S+'data/lqip-cache.json';LQC=json.load(open(LQF)) if os.path.exists(LQF) else {};_LQC_INIT=len(LQC)
_IMGVER={}
def imgv(rel):
    # content hash on painting/OG (and other /img) URLs so replaced files bust immutable caches
    rel0=rel.split('?')[0]
    if rel0 not in _IMGVER:
        fp=D+rel0.lstrip('/')
        _IMGVER[rel0]=hashlib.sha256(open(fp,'rb').read()).hexdigest()[:10] if os.path.exists(fp) else ''
    v=_IMGVER[rel0]
    return f'{rel0}?v={v}' if v else rel0
def lqip(rel):
    # tiny blurred inline preview (CSS background-image) built from an already generated derivative
    rel=rel.split('?')[0]
    fp=D+rel.lstrip('/')
    if not os.path.exists(fp):return ''
    k=rel+':'+str(os.path.getsize(fp))
    if k not in LQC:
        im=Image.open(fp).convert('RGB');im.thumbnail((28,28),Image.LANCZOS);b=io.BytesIO();im.save(b,'WEBP',quality=45);LQC[k]=base64.b64encode(b.getvalue()).decode()
    return f'background-image:url(data:image/webp;base64,{LQC[k]})'
def pglq(iid,j):return f'style="{lqip(f"/img/s/{iid}-{j}-700.webp")}"'
def pgwh(iid,j):
    try:w,h=Image.open(D+f'img/s/{iid}-{j}-700.webp').size;return f'width="{w}" height="{h}"'
    except Exception:return ''
def cardlq(i):return lqip('/img/s/'+i['id']+'-card.webp')
def ptype(i):
    p=(i.get('publication') or '').strip()
    if i.get('collection')=='family' and re.match(r'(Телеграма|Слово|Ръкописна|Характеристика|Машинопис)',p):return 'doc'
    return 'catalog' if p.startswith('Каталог') else 'book' if p.startswith('Кн.') else 'press'

SBH_BG='Година на приемане в СБХ: 1973 – по каталога на СБХ от 1987 г. и по сайта на СБХ, които архивът следва. Част от публикациите, включително пресата от 2001 и 2009 г. на този сайт, посочват 1971. Страницата на художника в Domino Art Galleries също дава 1971 („От 1971 г. Вълко Гайдаров е член на Съюза на българските художници.“).'
SBH_EN='SBH membership: 1973, per the 1987 SBH catalogue and the SBH website, which the archive follows. Some publications, including the 2001 and 2009 press on this site, give 1971, as does his artist page on Domino Art Galleries.'
PX=json.load(open(S+'data/paintings-extra.json'))
def sizeline(a):
    x=PX.get(a['id'])
    if not x:return ''
    return f'<p class="meta">Размер: <b>{E(x["size"])}</b> ({E(x["tech"])}) · по <a href="/presa/{x["item"]}/">{E(x["src"])}</a>. Идентифицирана по {E(x["check"])}.</p>'
def dec(i):
    y=yr(i);return f'{y[:3]}0' if y else 'nd'
LIB='Регионална библиотека „Николай Вранчев“ – Смолян'
PERSON_ID=SITE+'/#vulko'
SBH='Съюз на българските художници'

# ---------- static assets ----------
os.makedirs(D,exist_ok=True)
_VALID_PIDS={a['id'][1:] for a in art}
_DZ_DIR_RE=re.compile(r'^[A-Za-z0-9]+-[0-9a-f]{8}$')
_DZ_PREFIX_RE=re.compile(r'^/img/dzi/[A-Za-z0-9]+-[0-9a-f]{8}$')
def _dz_meta(a):
    dz=a.get('deep_zoom')
    if not isinstance(dz,dict):return None
    pref=str(dz.get('prefix',''))
    if not _DZ_PREFIX_RE.match(pref):return None
    try:
        w,h=int(dz['width']),int(dz['height'])
        ts,ov=int(dz.get('tileSize',256)),int(dz.get('overlap',1))
    except (KeyError,TypeError,ValueError):return None
    if w<1 or h<1 or ts<64 or ov<0:return None
    return {'prefix':pref,'width':w,'height':h,'tileSize':ts,'overlap':ov}
def _copy_img_tree(src_root,dst_root):
    if not os.path.isdir(src_root):return 0,0
    copied=skipped=0
    for dp,_,fns in os.walk(src_root):
        rel_dir=os.path.relpath(dp,src_root)
        parts=rel_dir.split(os.sep)
        if parts[0]=='dzi':
            if len(parts)==1:
                skipped+=len(fns);continue
            if not _DZ_DIR_RE.match(parts[1]):
                skipped+=len(fns);continue
        out_dir=dst_root if rel_dir=='.' else os.path.join(dst_root,rel_dir)
        os.makedirs(out_dir,exist_ok=True)
        for fn in fns:
            if parts[0]=='dzi':
                if not fn.endswith('.webp'):
                    skipped+=1;continue
            elif rel_dir=='a':
                m=re.match(r'^([^/-]+)-',fn)
                if m and m.group(1) not in _VALID_PIDS:
                    skipped+=1;continue
            elif rel_dir=='og':
                m=re.match(r'^a-(\d+)\.jpg$',fn)
                if m and m.group(1) not in _VALID_PIDS:
                    skipped+=1;continue
            elif rel_dir=='s' and NO_ORIGINALS and fn.endswith('-original.jpg'):
                skipped+=1;continue
            src_f=os.path.join(dp,fn);dst_f=os.path.join(out_dir,fn)
            if not os.path.exists(dst_f) or os.path.getsize(src_f)!=os.path.getsize(dst_f) or os.path.getmtime(src_f)>os.path.getmtime(dst_f):
                shutil.copy2(src_f,dst_f)
            copied+=1
    return copied,skipped
_c1,_s1=(0,0)
if os.path.exists(R+'assets-base/img'):_c1,_s1=_copy_img_tree(R+'assets-base/img',D+'img')
elif A.out!='dist' and os.path.exists(R+'dist/img'):_c1,_s1=_copy_img_tree(R+'dist/img',D+'img')
_c2,_s2=_copy_img_tree(R+'assets-extra/img',D+'img') if os.path.exists(R+'assets-extra/img') else (0,0)
if os.path.isdir(D+'img/dzi'):
    for _ent in list(os.listdir(D+'img/dzi')):
        _ep=os.path.join(D+'img/dzi',_ent)
        if os.path.isdir(_ep):
            if not _DZ_DIR_RE.match(_ent):shutil.rmtree(_ep)
        else:
            os.remove(_ep)
if _s1+_s2:print(f'Image sync: {_c1+_c2} copied, {_s1+_s2} orphan/excluded skipped')
# ---------- OG 1200x630 cover-crop (Batch B9, build-time, cached) ----------
_ogcache=R+'.web-img-cache/og630';os.makedirs(_ogcache,exist_ok=True);_ogfixed=0
for _fn in (sorted(os.listdir(D+'img/og')) if os.path.isdir(D+'img/og') else []):
    if not re.match(r'^a-\d+\.jpg$',_fn):continue
    _fp=D+'img/og/'+_fn
    try:_im0=Image.open(_fp)
    except Exception:continue
    if _im0.size==(1200,630):continue
    _ck=_fn+'.'+str(os.path.getsize(_fp))+'.'+str(int(os.path.getmtime(_fp)))
    _cp=os.path.join(_ogcache,_ck)
    if os.path.exists(_cp):shutil.copy2(_cp,_fp)
    else:
        _im0=_im0.convert('RGB');_w,_h=_im0.size;_sc=max(1200/_w,630/_h);_nw,_nh=int(round(_w*_sc)),int(round(_h*_sc));_im0=_im0.resize((_nw,_nh))
        _x=(_nw-1200)//2;_y=(_nh-630)//2;_im0=_im0.crop((_x,_y,_x+1200,_y+630));_im0.save(_cp,format='JPEG',quality=88);shutil.copy2(_cp,_fp)
    _ogfixed+=1
if _ogfixed:print(f'OG cover-crop to 1200x630: {_ogfixed} files')

def _find_wm_font():
    candidates=[
        R+'src/fonts/watermark.ttf',
        '/System/Library/Fonts/Supplemental/Arial.ttf',
        '/Library/Fonts/Arial.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
        '/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf',
        'C:\\Windows\\Fonts\\arial.ttf',
    ]
    for p in candidates:
        if os.path.exists(p):return p
    return ''

def _protect_web_art(img_a_dir,cache_dir):
    if not os.path.isdir(img_a_dir):return
    os.makedirs(cache_dir,exist_ok=True)
    font_path=_find_wm_font()
    font_tag=os.path.basename(font_path) if font_path else 'default'
    wm_text='© vulkogaydarov.art'
    ver_tag='v3-1200-xmp'
    copyright_utf8='© Архив „Вълко Гайдаров“ — vulkogaydarov.art'
    ex=Image.Exif()
    ex[33432]='Copyright (c) Archive Vulko Gaydarov - vulkogaydarov.art'
    ex[315]='Vulko Gaydarov (1937-2009)'
    ex_bytes=ex.tobytes()
    _ce=html.escape(copyright_utf8,quote=False)
    xmp_bytes=(
        '<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>'
        '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        '<rdf:Description rdf:about="" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:xmpRights="http://ns.adobe.com/xap/1.0/rights/" '
        'xmlns:photoshop="http://ns.adobe.com/photoshop/1.0/">'
        '<dc:rights><rdf:Alt><rdf:li xml:lang="x-default">'+_ce+'</rdf:li></rdf:Alt></dc:rights>'
        '<dc:creator><rdf:Seq><rdf:li>Вълко Гайдаров (1937–2009)</rdf:li></rdf:Seq></dc:creator>'
        '<photoshop:Credit>'+_ce+'</photoshop:Credit>'
        '<xmpRights:Marked>True</xmpRights:Marked>'
        '<xmpRights:WebStatement>https://vulkogaydarov.art/</xmpRights:WebStatement>'
        '</rdf:Description></rdf:RDF></x:xmpmeta><?xpacket end="w"?>'
    ).encode('utf-8')
    targets=[fn for fn in sorted(os.listdir(img_a_dir)) if fn.endswith(('-full.webp','-1000.webp'))]
    def _one(fn):
        fp=os.path.join(img_a_dir,fn)
        with open(fp,'rb') as fh:
            fhash=hashlib.sha256(fh.read()).hexdigest()[:16]
        key=f'{ver_tag}_{font_tag}_{fhash}'
        cp=os.path.join(cache_dir,fn)
        sp=cp+'.sig'
        if os.path.exists(cp) and os.path.exists(sp):
            try:
                if open(sp,'r',encoding='utf-8').read()==key:
                    shutil.copy2(cp,fp)
                    return 'cached'
            except OSError:pass
        max_dim=1200 if fn.endswith('-full.webp') else 1000
        with Image.open(fp) as im:
            im.load()
            if max(im.size)>max_dim:
                im.thumbnail((max_dim,max_dim),Image.Resampling.LANCZOS)
            base=im.convert('RGBA')
        w,h=base.size
        ov=Image.new('RGBA',(w,h),(0,0,0,0))
        dr=ImageDraw.Draw(ov)
        fs=max(14,int(round(w*0.022)))
        if font_path:
            fnt=ImageFont.truetype(font_path,fs)
        else:
            try:fnt=ImageFont.load_default(size=fs)
            except TypeError:fnt=ImageFont.load_default()
        bx=dr.textbbox((0,0),wm_text,font=fnt)
        tw,th=bx[2]-bx[0],bx[3]-bx[1]
        tx=max(12,w-tw-max(18,int(w*0.07)))-bx[0]
        ty=max(12,h-th-max(18,int(h*0.09)))-bx[1]
        dr.text((tx+1,ty+1),wm_text,font=fnt,fill=(0,0,0,58))
        dr.text((tx,ty),wm_text,font=fnt,fill=(255,250,240,66))
        out=Image.alpha_composite(base,ov).convert('RGB')
        tmp=cp+'.tmp'
        try:out.save(tmp,format='WEBP',quality=80,method=4,exif=ex_bytes,xmp=xmp_bytes)
        except TypeError:out.save(tmp,format='WEBP',quality=80,method=4,exif=ex_bytes)
        os.replace(tmp,cp)
        with open(sp,'w',encoding='utf-8') as sf:sf.write(key)
        shutil.copy2(cp,fp)
        return 'built'
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex_pool:
        res=list(ex_pool.map(_one,targets))
    print(f'Web art protection: {len(res)} files ({res.count("built")} processed, {res.count("cached")} cached)')
_protect_web_art(D+'img/a/',R+'.web-img-cache/')
for d in('assets','assets/fonts','assets/vendor','docs'):os.makedirs(D+d,exist_ok=True)
for f in os.listdir(R+'src/fonts'):shutil.copy(R+'src/fonts/'+f,D+'assets/fonts/'+f)
if os.path.isdir(R+'src/audio'):
    os.makedirs(D+'assets/audio',exist_ok=True)
    for f in os.listdir(R+'src/audio'):
        if f.endswith('.mp3'):shutil.copy(R+'src/audio/'+f,D+'assets/audio/'+f)
if os.path.isdir(R+'src/vendor'):
    for f in os.listdir(R+'src/vendor'):shutil.copy(R+'src/vendor/'+f,D+'assets/vendor/'+f)
if os.path.isdir(R+'assets-extra/docs'):
    for f in os.listdir(R+'assets-extra/docs'):
        if f.endswith('.pdf'):shutil.copy(R+'assets-extra/docs/'+f,D+'docs/'+f)
def _min_css(s):
    s=re.sub(r'/\*.*?\*/','',s,flags=re.S)
    s=re.sub(r'\s+',' ',s)
    s=re.sub(r'\s*([{}:;,>+~])\s*',r'\1',s)
    return s.replace(';}','}').strip()
def _min_js(s):
    s=re.sub(r'/\*[^*]*\*+(?:[^/*][^*]*\*+)*/','',s)
    return '\n'.join(ln.strip() for ln in s.splitlines() if ln.strip())
css=_min_css(open(R+'src/fonts.css',encoding='utf-8').read()+'\n'+open(R+'src/style.css',encoding='utf-8').read())
open(D+'assets/style.css','w',encoding='utf-8').write(css)
open(D+'assets/app.js','w',encoding='utf-8').write(_min_js(open(R+'src/app.js',encoding='utf-8').read()))
def ver(f):return hashlib.md5(open(D+f,'rb').read()).hexdigest()[:8]
CSSV,JSV=ver('assets/style.css'),ver('assets/app.js')

# Crisp SVG favicon + vector-drawn PNG icons (apple-touch-icon & 32x32)
open(D+'favicon.svg','w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#1f1b16"/><rect x="5" y="5" width="54" height="54" rx="8" fill="none" stroke="#e0966f" stroke-opacity=".4" stroke-width="1.5"/><text x="32" y="43" font-family="Georgia,serif" font-size="29" font-weight="700" text-anchor="middle" fill="#e0966f">ВГ</text></svg>')
def _save_png_icon(size,out_path):
    im=Image.new('RGB',(size,size),'#1f1b16');dr=ImageDraw.Draw(im)
    m=max(2,round(size*0.09));sw=max(2,round(size*0.04))
    dr.rectangle([m,m,size-m-1,size-m-1],outline='#e0966f',width=max(1,sw//2))
    # Geometric "VG" monogram (works reliably across all platforms without TTF dependency)
    s=size/180.0
    # V
    dr.line([(36*s,52*s),(62*s,128*s),(88*s,52*s)],fill='#e0966f',width=max(2,round(10*s)),joint='curve')
    # G (arch + crossbar)
    dr.arc([94*s,50*s,148*s,130*s],start=40,end=325,fill='#f3ead9',width=max(2,round(10*s)))
    dr.line([(122*s,92*s),(148*s,92*s),(148*s,122*s)],fill='#f3ead9',width=max(2,round(10*s)),joint='curve')
    im.save(out_path,'PNG',optimize=True)
_save_png_icon(180,D+'apple-touch-icon.png')
_save_png_icon(32,D+'favicon-32x32.png')
_ico_im=Image.open(D+'apple-touch-icon.png').convert('RGBA')
_ico_im.save(D+'favicon.ico',format='ICO',sizes=[(16,16),(32,32),(48,48)])
open(D+'manifest.webmanifest','w').write(json.dumps({
    "name":"Архив „Вълко Гайдаров“ (1937–2009)",
    "short_name":"Вълко Гайдаров",
    "start_url":"/",
    "display":"standalone",
    "background_color":"#f6f1e7",
    "theme_color":"#1f1b16",
    "icons":[
        {"src":"/favicon.svg","sizes":"any","type":"image/svg+xml"},
        {"src":"/apple-touch-icon.png","sizes":"180x180","type":"image/png"},
        {"src":"/favicon-32x32.png","sizes":"32x32","type":"image/png"}
    ]
},ensure_ascii=False,indent=2))

# ---------- helpers ----------
pages=[]  # (path, lastmod, images)
def inline(s):
    s=E(s);s=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',s);return re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])',r'<em>\1</em>',s)
def parse_text(i):
    fn=S+i['text_file'] if i.get('text_file') else None
    md=open(fn).read() if fn and os.path.exists(fn) else (i.get('ocr_text') or '')
    meta={};body=md
    m=re.match(r'\s*#[^\n]*\n+((?:\|[^\n]*\n)+)\s*(?:---\s*\n)?(.*)',md,re.S)
    if m:
        for r in m.group(1).strip().split('\n'):
            c=[x.strip() for x in r.strip().strip('|').split('|')]
            if len(c)==2 and c[0] and not set(c[0])<=set('-'):meta[c[0]]=c[1]
        body=m.group(2)
    out=[]
    for p in re.split(r'\n\s*\n',body.strip()):
        p=p.strip()
        if not p or p=='---':continue
        if p.startswith('|'):
            rows=[r for r in p.split('\n') if not re.match(r'^\|[-\s|]+\|$',r)]
            out.append('<table>'+''.join('<tr>'+''.join(f'<td>{inline(c.strip())}</td>' for c in r.strip().strip('|').split('|'))+'</tr>' for r in rows)+'</table>')
        elif p.startswith('#'):
            lvl=2 if len(p)-len(p.lstrip('#'))<=2 else 3;out.append(f'<h{lvl}>{inline(p.lstrip("# "))}</h{lvl}>')
        elif p.startswith('::'):out.append('<p class="verse">'+inline(re.sub(r'^::','',p,flags=re.M))+'</p>')
        elif p.startswith('>'):out.append('<blockquote>'+inline(re.sub(r'^>\s?','',p,flags=re.M))+'</blockquote>')
        else:out.append(f'<p>{inline(p)}</p>')
    return meta,'\n'.join(out),re.sub(r'\s+',' ',re.sub(r'(?m)^::|[#*>|]','',body)).strip()

def tech_word(a):return a['technique']
_TH_ADJ_BG=[('rhodope','родопски'),('autumn','есенен'),('winter','зимен'),('sea','морски')]
def art_alt(a):
    if a['technique']=='снимка':return 'Архивна портретна снимка на българския художник Вълко Гайдаров (1937–2009)'
    g=art_genre(a);tl=a['title'].lower();th=set(art_themes(a))
    if g=='drawing':kind='рисунка'
    elif g=='portrait':kind='автопортрет' if 'автопортрет' in tl else 'портрет'
    elif g=='still-life':kind='натюрморт'
    else:
        adj=[lbl for k,lbl in _TH_ADJ_BG if k in th][:2]
        kind=(' '.join(adj)+' пейзаж') if adj else 'пейзаж'
    bits=[kind]
    if tech_known(a):bits.append(a['technique'])
    if a.get('year'):bits.append(f'{a["year"]} г.')
    return f'„{a["title"]}“ – {", ".join(bits)} от българския художник Вълко Гайдаров (1937–2009), Кат. № VG-{a["id"][1:]}'
def tech_display(a):
    t=(a.get('technique') or '').strip()
    return t if t else 'техника и размер не са известни'
def tech_known(a):
    t=(a.get('technique') or '').strip()
    return bool(t) and t!='снимка'
def tech_bucket(a):
    if not tech_known(a):return 'unspecified'
    t=a['technique'].strip()
    for b in ('масло','акрил','акварел','рисунка','смесена'):
        if t.startswith(b):return b
    return t
def art_genre(a):
    t=a['title'].lower()
    if t.startswith(('рисунка','скица')):return 'drawing'
    if a.get('portrait') or any(w in t for w in('портрет','жена в','старци','родопчанка','баба добра','девойка','мъж','плетачка','старец','академичен етюд','почивка','момиче','момче','фигурална')) or t=='пепа':return 'portrait'
    if any(w in t for w in('цветя','лилии','ваза','кана','стомна','прозорец','натюрморт','букет')):return 'still-life'
    return 'landscape'
def art_themes(a):
    t=a['title'].lower();out=[]
    if any(w in t for w in('родоп','девин','смолян','широка','триград','батак','златоград','долен','средногор','орфей','рожен','мугла','чепеларе','рудозем')):out.append('rhodope')
    if 'есен' in t:out.append('autumn')
    if any(w in t for w in('зим','сняг','снеж')):out.append('winter')
    if any(w in t for w in('морски','море','бряг','кипър','пристанищ','лодк','яхт','залив','остров')):out.append('sea')
    if any(w in t for w in('къщ','село','улица','уличк','махала','мост','църкв','камбанар','мелник','мелниш')):out.append('houses')
    if a.get('collection')=='hg-smolyan':out.append('hg-smolyan')
    return out
THEME_LABELS=[('hg-smolyan','Галерия Смолян'),('rhodope','Родопите'),('autumn','Есен'),('winter','Зима'),('sea','Море'),('houses','Къщи и села')]
def art_motif(a):
    t=a['title'].lower()
    if t.startswith(('рисунка: портрет','скица – портрет')):return 'draw-portrait'
    if t.startswith(('рисунка','скица')):return 'draw-landscape'
    if any(w in t for w in('морски','море','бряг','кипър')):return 'sea'
    if any(w in t for w in('зим','сняг')):return 'winter'
    if 'есен' in t:return 'autumn'
    if 'пролет' in t:return 'spring'
    if any(w in t for w in('лято','лет')):return 'summer'
    if any(w in t for w in('родоп','девин','смолян','широка','триград')):return 'rhodope'
    return art_genre(a)
def related_works(a,k=4):
    m0=art_motif(a);g0=art_genre(a);t0=a.get('technique') or ''
    cands=[x for x in PAINTINGS if x['id']!=a['id']]
    key=lambda x:hashlib.sha256(f"{a['id']}:{x['id']}".encode()).hexdigest()
    tiers=[
        [x for x in cands if art_motif(x)==m0 and (x.get('technique') or '')==t0],
        [x for x in cands if art_motif(x)==m0],
        [x for x in cands if art_genre(x)==g0],
        cands,
    ]
    out=[];seen=set()
    for tier in tiers:
        for x in sorted(tier,key=key):
            if x['id'] not in seen:
                seen.add(x['id']);out.append(x)
                if len(out)>=k:return out
    return out

EMAIL='info@vulkogaydarov.art'
FB_URL='https://www.facebook.com/vulkoart';IG_URL='https://www.instagram.com/art_vulko/'
YT_URL='https://www.youtube.com/channel/UCYi4FE1b-arrIQo_4w691Nw'
WD_URL='https://www.wikidata.org/wiki/Q141796012'
COPY='© Архив „Вълко Гайдаров“'
SOCIAL=f'<p class="social"><a href="{FB_URL}" rel="noopener" target="_blank">Facebook</a> · <a href="{IG_URL}" rel="noopener" target="_blank">Instagram</a></p>'
NAV=[('/kartini/','Картини'),('/kartini/galeriya-smolyan/','Галерия Смолян'),('/biografiya/','Биография'),('/izlozhbi/','Изложби'),('/presa/','Преса')]
ARCH_NAV=[('/yubiley-2027/','Юбилей 2027'),('/mesta/','Местата на Вълко'),('/hronologia/','Хронология'),('/kritici/','Критици'),('/filmi/','Филми'),('/galeriya-smolyan/','История на ХГ – Смолян'),('/otlichiya/','Отличия'),('/arhivni-snimki/','Архивни снимки'),('/kolekciya/','От колекцията на Вълко'),('/domino/','Domino Art Galleries'),('/printove/','Музейни принтове'),('/podkrepi/','Подкрепи архива'),('/za-arhiva/','За архива и контакт')]
ARCH_GROUPS=[
    ('Изследвания и история',[('/yubiley-2027/','90 години · Юбилей 2027'),('/mesta/','Местата на Вълко'),('/hronologia/','Хронология'),('/kritici/','Критици'),('/filmi/','Филми'),('/galeriya-smolyan/','История на ХГ – Смолян'),('/otlichiya/','Отличия'),('/arhivni-snimki/','Архивни снимки'),('/kolekciya/','От колекцията на Вълко')]),
    ('Принтове и партньори',[('/printove/','Музейни принтове'),('/domino/','Domino Art Galleries')]),
    ('Подкрепа и контакт',[('/podkrepi/','Подкрепи архива'),('/za-arhiva/','За архива и контакт')]),
]
PILOT_PRINT_IDS=['p0001','p0005','p0009','p0010','p0014','p0017','p0050','p0051','p0295','p0044','p0138','p0301','p0013','p0227']
PILOT_PRINT_SET=set(PILOT_PRINT_IDS)
ARCH_PATHS={h for h,_ in ARCH_NAV}

_PRELOAD_BG=(
    '<link rel="preload" href="/assets/fonts/co3bmX5slCNuHLi8bLeY9MK7whWMhyjYrXtKgS4.woff2" as="font" type="font/woff2" crossorigin>'
    '<link rel="preload" href="/assets/fonts/vEFI2_tTDB4M7-auWDN0ahZJW1gf8tenXg.woff2" as="font" type="font/woff2" crossorigin>'
    '<link rel="preload" href="/assets/fonts/UcC73FwrK3iLTeHuS_nVMrMxCp50SjIa0ZL7SUc.woff2" as="font" type="font/woff2" crossorigin>'
)
_PRELOAD_EN=(
    '<link rel="preload" href="/assets/fonts/co3bmX5slCNuHLi8bLeY9MK7whWMhyjYqXtK.woff2" as="font" type="font/woff2" crossorigin>'
    '<link rel="preload" href="/assets/fonts/vEFI2_tTDB4M7-auWDN0ahZJW1gb8tc.woff2" as="font" type="font/woff2" crossorigin>'
    '<link rel="preload" href="/assets/fonts/UcC73FwrK3iLTeHuS_nVMrMxCp50SjIa1ZL7.woff2" as="font" type="font/woff2" crossorigin>'
)

def head(title,desc,path,og,ld=(),robots=None,alt=None,extra='',lang='bg',og_type='website'):
    url=SITE+path
    r=robots or ('noindex,nofollow' if PREVIEW else 'index,follow,max-image-preview:large')
    ogu=SITE+(imgv(og) if og.startswith("/img/") else og)
    pre=_PRELOAD_EN if lang=='en' else _PRELOAD_BG
    og_alt='<meta property="og:locale:alternate" content="bg_BG">' if lang=='en' else '<meta property="og:locale:alternate" content="en_GB">'
    h=f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}"><meta name="robots" content="{r}"><link rel="canonical" href="{url}">
<meta name="theme-color" content="#1f1b16"><link rel="icon" href="/favicon.ico" sizes="any"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="icon" href="/favicon-32x32.png" sizes="32x32" type="image/png"><link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png"><link rel="manifest" href="/manifest.webmanifest">
<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="{"Vulko Gaydarov Archive" if lang=="en" else "Архив „Вълко Гайдаров“"}"><meta property="og:locale" content="{"en_GB" if lang=="en" else "bg_BG"}">{og_alt}<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{ogu}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{E(title)}"><meta name="twitter:description" content="{E(desc)}"><meta name="twitter:image" content="{ogu}">{extra}
{('<meta name="google-site-verification" content="'+E(A.gsc_token)+'">') if (A.gsc_token and not PREVIEW) else ''}
{pre}
<link rel="stylesheet" href="/assets/style.css?v={CSSV}">'''
    for l in ld:h+='<script type="application/ld+json">'+json.dumps(l,ensure_ascii=False,separators=(',',':'))+'</script>'
    return h+'</head>'

def shell(path,title,desc,body,og='/img/og/home.jpg',ld=(),hero='',robots=None,extra='',active=None,bodyclass='',og_type='website'):
    act=active or path
    nav=''.join(f'<a href="{h}"{" class=on aria-current=page" if (act.startswith(h) and not any(act.startswith(h2) and len(h2)>len(h) for h2,_ in NAV)) else ""}>{t}</a>' for h,t in NAV)
    arch_on=any(act.startswith(h) for h in ARCH_PATHS)
    sub=''.join(f'<span class="nav-grp" role="presentation">{gl}</span>'+''.join(f'<a href="{h}" role="menuitem"{" class=on" if act.startswith(h) else ""}>{t}</a>' for h,t in glinks) for gl,glinks in ARCH_GROUPS)
    _arch_st=' style="color:var(--accent)"' if (arch_on and 'dark-page' not in bodyclass) else ''
    nav+=f'<div class="nav-drop"><button type="button" class="nav-more" aria-expanded="false" aria-haspopup="true"{_arch_st}>Архив ▾</button><div class="nav-sub" role="menu">{sub}</div></div>'
    banner='<div class="draft">ЧЕРНОВА · предварителен преглед · не е публикуван</div>' if PREVIEW else ''
    enp,pair=en_of(path)
    if pair and 'hreflang' not in extra:extra+=f'<link rel="alternate" hreflang="bg" href="{SITE}{path}"><link rel="alternate" hreflang="en" href="{SITE}{enp}"><link rel="alternate" hreflang="x-default" href="{SITE}{path}">'
    smodal='''<div class="smodal" id="smodal" hidden role="dialog" aria-modal="true" aria-labelledby="smodal-title"><div class="smodal-box"><div class="smodal-hd"><b id="smodal-title">Търсене в архива</b><button type="button" class="smodal-x" aria-label="Затвори">✕</button></div><form class="smodal-form" action="/search/" method="get" role="search"><input id="smodal-q" name="q" type="search" placeholder="Картина, издание, година…" aria-label="Търсене в архива" autocomplete="off"><button class="btn" type="submit">Търси</button></form><p class="smodal-tags">Опитайте: <a href="/search/?q=%D0%9A%D1%80%D0%B0%D0%B9+%D0%94%D0%B5%D0%B2%D0%B8%D0%BD">Край Девин</a><a href="/search/?q=%D0%94%D0%B5%D0%B2%D0%B8%D0%BD">Девин</a><a href="/search/?q=%D0%97%D0%BB%D0%B0%D1%82%D0%BE%D0%B3%D1%80%D0%B0%D0%B4">Златоград</a><a href="/search/?q=%D0%B0%D0%BA%D0%B2%D0%B0%D1%80%D0%B5%D0%BB">акварел</a></p></div></div>'''
    ft_links=NAV+ARCH_NAV
    ft='''<footer><div class="ft-grid"><div><p class="ft-h">Архив „Вълко Гайдаров“</p><p>Създава се със съдействието на <b>Регионална библиотека „Николай Вранчев“ – Смолян</b> (библиографска справка № 37/2026), материали от <b>Художествена галерия – Смолян</b>, <b>Държавен архив – Смолян</b> и семейния архив.</p></div><div><p class="ft-h">Раздели</p><ul>'''+''.join(f'<li><a href="{h}">{t}</a></li>' for h,t in ft_links)+f'''</ul></div><div><p class="ft-h">Достъп и контакти</p><p><a href="mailto:{EMAIL}">{EMAIL}</a> · <a href="/za-arhiva/#kontakt">Връзка с архива</a> · <a href="/poveritelnost/">Поверителност</a></p><p><a href="{enp}" hreflang="en" lang="en">English version</a> · <a href="{FB_URL}" rel="noopener" target="_blank">Facebook</a> · <a href="{IG_URL}" rel="noopener" target="_blank">Instagram</a> · <a href="{YT_URL}" rel="noopener" target="_blank">YouTube</a></p><p><button type="button" class="link-btn" data-consent>Настройки за бисквитките</button></p></div></div><div class="ft-copy"><span>Дигитален архив на творчеството на Вълко Гайдаров (27.01.1937 – 7.02.2009)</span><span>{COPY}</span></div></footer>'''
    return head(title,desc,path,og,ld,robots,extra=extra,og_type=og_type)+f'''<body class="{bodyclass}"><a class="skip" href="#main">Към съдържанието</a>{banner}
<header class="top"><a href="/" class="brand">Вълко Гайдаров <span>1937–2009</span></a><nav id="site-nav" aria-label="Основно меню">{nav}</nav><div class="top-acts"><button type="button" class="icon-btn search-open" aria-label="Търсене в архива" title="Търсене (/)">⌕</button><a class="lang" href="{enp}" hreflang="en" lang="en" title="English version">EN</a><button type="button" class="icon-btn menu-btn" aria-expanded="false" aria-controls="site-nav" aria-label="Меню">☰</button></div></header>
{smodal}{hero}<main id="main">{body}</main>{ft}
<script src="/assets/app.js?v={JSV}" defer></script></body></html>'''

def write(path,content,images=(),index=True,lastmod=None):
    fp=D+path.lstrip('/')
    if path.endswith('/'):fp+='index.html'
    os.makedirs(os.path.dirname(fp),exist_ok=True);open(fp,'w').write(content)
    if index:pages.append((path,lastmod or TODAY,images))

PERSON={"@context":"https://schema.org","@type":"Person","@id":PERSON_ID,"name":NAME,"alternateName":["Vulko Gaydarov","Vulko Gaidarov","Вълко Димитров Гайдаров"],"description":"Български художник от Родопите (Девин, 1937 – София, 2009). Работи в Художествената галерия в Смолян от основаването ѝ през 1964 г. – уредник от 1 юли 1964 г. и дългогодишен директор до 2003 г. Член на Съюза на българските художници от 1973 г. (по каталога на СБХ, 1987, и сайта на СБХ).","birthDate":"1937-01-27","birthPlace":{"@type":"Place","name":"Девин, България"},"deathDate":"2009-02-07","deathPlace":{"@type":"Place","name":"София, България"},"jobTitle":"Художник","worksFor":{"@type":"Organization","name":"Художествена галерия – Смолян"},"nationality":{"@type":"Country","name":"България"},"memberOf":{"@type":"Organization","name":SBH},"url":SITE+"/","sameAs":[FB_URL,IG_URL,YT_URL,WD_URL]}
def crumbs(*c):
    return {"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":k+1,"name":n,"item":SITE+u} for k,(n,u) in enumerate(c)]}
def ai(a,w=480):return imgv(f'/img/a/{a["id"][1:]}-{w}.webp')
def fig(a,lazy=True,sizes='(max-width:600px) 90vw,(max-width:1100px) 33vw,300px',uniform_badge=False,feat=False):
    n=a['id'][1:]
    sub_parts=[]
    if tech_known(a):sub_parts.append(a['technique'])
    if a['year']:sub_parts.append(str(a['year']))
    if feat:
        sub_html=f'<i><span class="cat-badge feat">Избрана</span>{(" · "+E(" · ".join(sub_parts))) if sub_parts else ""}</i>'
    elif uniform_badge:
        badge=f'<span class="cat-badge">№ {n}</span>'
        sub_html=f'<i>{badge}{(" · "+E(" · ".join(sub_parts))) if sub_parts else ""}</i>'
    else:
        if not sub_parts and f'(№ {n})' not in a['title']:sub_parts.append(f'№ {n}')
        sub_html=f'<i>{E(" · ".join(sub_parts))}</i>' if sub_parts else ''
    return f'<figure data-t="{E(tech_bucket(a))}" data-g="{art_genre(a)}" style="--ar:{a["w"]/a["h"]:.3f}"><a class="lq" href="/kartini/{n}/" style="{lqip(ai(a,480))}"><img src="{ai(a,480)}" srcset="{ai(a,480)} 480w,{ai(a,1000)} 1000w" sizes="{sizes}" width="{a["w"]}" height="{a["h"]}" alt="{E(art_alt(a))}" draggable="false"{" loading=lazy decoding=async" if lazy else ""}></a><figcaption>{E(a["title"])}{sub_html}</figcaption></figure>'

def badge(i):return '' if i['status']=='verified' else '<span class="badge o">OCR, за корекция</span>'
def card(i,aid=None):
    b=badge(i)
    ida=f' id="{aid}"' if aid else ''
    return f'<a class="card"{ida} data-type="{ptype(i)}" data-dec="{dec(i)}" href="/presa/{i["id"]}/"><img style="{cardlq(i)}" src="{imgv("/img/s/"+i["id"]+"-card.webp")}" width="700" height="392" alt="Скан на „{E(i["title"])}“, {E(i["publication"])}" loading="lazy" decoding="async"><div><span class="meta">{yr(i) or "без дата"} · {E(i["publication"])}</span><p class="card-h">{E(i["title"])}</p><span class="meta">{E(i["author"] or "без подпис")}</span>{(" "+b) if b else ""}</div></a>'

_MON={'януари':1,'февруари':2,'март':3,'април':4,'май':5,'юни':6,'юли':7,'август':8,'септември':9,'октомври':10,'ноември':11,'декември':12}
def datekey(i):
    raw=i.get('date') or ''
    y=yr(i)
    yi=int(y) if y and str(y).isdigit() else 9999
    m=re.search(r'(\d{1,2})\s+([А-Яа-яё]+)\.?\s+(\d{4})', raw)
    if m:
        g=m.group(2).lower().rstrip('.')
        mon=_MON.get(g) or next((v for k,v in _MON.items() if k.startswith(g) or g.startswith(k[:3])), 0)
        return (yi, mon or 0, int(m.group(1)), i['id'])
    return (yi, 6, 15, i['id'])
ITEMS=sorted(items,key=datekey)
byid={i['id']:i for i in items}
PAINTINGS=[a for a in art if a['technique']!='снимка']
art_by_id={a['id']:a for a in art}
featured_a=next((a for a in art if a.get('portrait')),None) or next(a for a in art if a['id']=='p0001')
# ---------- featured work rotation (homepage hero; works list in data/featured.json) ----------
try:
    FEAT=json.load(open(R+'data/featured.json'))
except Exception:
    FEAT={}
FEAT_WORKS=FEAT.get('works') or ([dict(FEAT)] if FEAT.get('work_id') else [])
feat_a=None
for _w in FEAT_WORKS:
    _cand=art_by_id.get(str(_w.get('work_id','')))
    if _cand is not None:
        feat_a=_cand; break
FEAT_OG=(FEAT.get('og_img') or (FEAT_WORKS[0].get('og_img') if FEAT_WORKS else '') or '/img/og/home.jpg') if feat_a is not None else '/img/og/home.jpg'
_feat_audio_fn=os.path.basename(str(FEAT.get('audio_src','gymnopedie-no1.mp3')))
_feat_audio_v=ver('assets/audio/'+_feat_audio_fn) if os.path.exists(D+'assets/audio/'+_feat_audio_fn) else ''
def feat_hero_html(lang):
    en=(lang=='en')
    works=[]
    for _w in FEAT_WORKS:
        _a=art_by_id.get(str(_w.get('work_id','')))
        if _a is not None and _w.get('hero_img'):works.append((_w,_a))
    if not works:return ''
    kick='Featured work' if en else 'Избрана творба'
    cta='View up close \u2192' if en else 'Разгледай отблизо \u2192'
    slides=[];labels=[]
    for i,(_w,a) in enumerate(works):
        n=a['id'][1:];path=f'/en/paintings/{n}/' if en else f'/kartini/{n}/'
        title=(_w.get('display_title') or {}).get(lang) or (title_en(a) if en else a['title'])
        labels.append(title)
        tech=(tech_en(a) if en else (a.get('technique','') if tech_known(a) else ''))
        size=str(a.get('size_cm',''))
        if en:size=size.replace('см','cm')
        meta=' \u00b7 '.join(x for x in [tech,size,str(a['year']) if a.get('year') else ''] if x)
        alt=en_alt(a) if en else art_alt(a)
        _fw=int(_w.get('hero_width') or a['w']);_fh=int(_w.get('hero_height') or a['h'])
        _ld='loading="eager" fetchpriority="high"' if i==0 else 'loading="lazy"'
        slides.append(
          f'<div class="feat-slide{" on" if i==0 else ""}" data-title="{E(title)}">'
          f'<a class="feat-media" href="{path}" style="aspect-ratio:{_fw}/{_fh};max-width:calc(min(76vh,820px)*{_fw}/{_fh})"><span class="feat-zoom"><img src="{ai(a,1000)}" srcset="{ai(a,1000)} 1000w,{imgv(str(_w["hero_img"]))} {_fw}w" sizes="(max-width:900px) 96vw,1340px" width="{_fw}" height="{_fh}" alt="{E(alt)}" draggable="false" {_ld} decoding="async"></span></a>'
          f'<div class="feat-cap"><span class="kick">{E(kick)}</span><h2><a href="{path}">{E(title)}</a></h2>'
          +(f'<p class="feat-meta">{E(meta)}</p>' if meta else '')
          +f'<p class="feat-acts"><a class="btn" href="{path}">{cta}</a></p></div></div>')
    dots=''.join(f'<button type="button" class="feat-dot{" on" if i==0 else ""}" data-i="{i}" aria-label="{E(labels[i])}"></button>' for i in range(len(works)))
    prev_l='Previous work' if en else 'Предишна творба';next_l='Next work' if en else 'Следваща творба'
    nav=(f'<div class="feat-ctrl"><button type="button" class="btn alt feat-arrow" data-feat-prev aria-label="{prev_l}">&#8249;</button><span class="feat-count" aria-live="polite">1 / {len(works)}</span>{dots}<button type="button" class="btn alt feat-arrow" data-feat-next aria-label="{next_l}">&#8250;</button>')
    audio_html=''
    if _feat_audio_v:
        credit=str(FEAT.get('audio_credit_en' if en else 'audio_credit',''))
        btn_label='\u266a Music: off' if en else '\u266a Музика: изключена'
        audio_html=(f'<button type="button" class="btn alt feat-music" data-feat-music aria-pressed="false">{btn_label}</button>'
            f'<audio data-feat-audio preload="none" loop src="/assets/audio/{_feat_audio_fn}?v={_feat_audio_v}"></audio>'
            +(f'<span class="feat-credit">{E(credit)}</span>' if credit else ''))
    nav=nav+audio_html+'</div>'
    return (f'<section class="feat-hero" aria-label="{E(kick)}"><div class="wrap"><div class="feat-slides">'
        +''.join(slides)+f'</div>{nav}</div></section>')
feat_bio_bg=(f'<p><b>Избрана творба:</b> <a href="/kartini/{feat_a["id"][1:]}/">\u201e{E((FEAT_WORKS[0].get("display_title") or {}).get("bg") or feat_a["title"])}\u201c</a> \u2014 разгледайте я отблизо с детайлен преглед (deep zoom) на страницата на творбата.</p>' if feat_a is not None else '')
NP=len(PAINTINGS)

# ---------- Bozhkov key quote (verbatim from rb-smolyan-46) ----------
BOZ='Атанас Божков';BOZ_TEXTS=['rb-smolyan-46','rb-smolyan-46_1','rb-smolyan-56']
_bt=byid['rb-smolyan-46']['ocr_text'];_a=_bt.index('Очевидно Вълко Гайдаров помни');_b=_bt.index('всред която живее.',_a)+len('всред която живее.')
BQ1=_bt[_a:_b];_c=_bt.index('Не ми се иска да си служа');_d=_bt.index('от своето поколение.',_c)+len('от своето поколение.');BQ2=_bt[_c:_d]
def keyquote_bg():
    return f'<figure class="keyq" id="bozhkov-quote"><blockquote cite="{SITE}/presa/rb-smolyan-46/"><p>„{E(BQ1)}</p><p class="gap">[…]</p><p>{E(BQ2)}“</p></blockquote><figcaption><a href="/presa/rb-smolyan-46/">Проф. д-р Атанас Божков, „С емоционална обагреност“, Отечествен глас, 17 март 1988</a> · <a class="kqs" href="/presa/fam-1988-bozhkov-slovo-pazardzhik/">пълното слово</a></figcaption></figure>'

import importlib.util as _ilu_gd
_sp_gd=_ilu_gd.spec_from_file_location('en_data',R+'en_data.py');_ENGD=_ilu_gd.module_from_spec(_sp_gd);_sp_gd.loader.exec_module(_ENGD)
def _gd_te(a):
    t=a['title']
    if t in _ENGD.TITLES:return _ENGD.TITLES[t]
    m=re.match(r'(.*) \(([IVXLCDM]+)\)$',t)
    if m and m.group(1) in _ENGD.TITLES:return _ENGD.TITLES[m.group(1)]+' ('+m.group(2)+')'
    m=re.match(r'(.*) \(№ (\d+)\)$',t)
    if m and m.group(1) in _ENGD.TITLES:return _ENGD.TITLES[m.group(1)]+' (No. '+m.group(2)+')'
    return t
th_counts={tk:sum(1 for a in PAINTINGS if tk in art_themes(a)) for tk,_ in THEME_LABELS}
gd_rows=[{
    'n':a['id'][1:],'t':a['title'],'te':_gd_te(a),
    'g':art_genre(a),'th':art_themes(a),
    'tb':tech_bucket(a),'tc':(a.get('technique') or '').strip(),
    'tce':_ENGD.TECH.get((a.get('technique') or '').strip(),'') if tech_known(a) else '',
    'yr':str(a.get('year') or ''),'st':1 if a.get('title_status')=='потвърдено' else 0,
    'at':' '.join(a.get('alt_titles',[])),
    'feat':1 if (feat_a is not None and a['id']==feat_a['id']) else 0,
    'w':a['w'],'h':a['h'],'s4':ai(a,480),'s1':ai(a,1000)
} for a in PAINTINGS]
json.dump(gd_rows,open(D+'assets/gallery-data.json','w'),ensure_ascii=False,separators=(',',':'))
GDV=ver('assets/gallery-data.json')
json.dump([r for r,_a in zip(gd_rows,PAINTINGS) if _a.get('collection')=='hg-smolyan'],open(D+'assets/gallery-smolyan-data.json','w'),ensure_ascii=False,separators=(',',':'))
GSV=ver('assets/gallery-smolyan-data.json')

# BG -> EN counterparts (EN pages are generated by build_en.py)
EN_EXACT={'/':'/en/','/kartini/':'/en/paintings/','/kartini/katalog/':'/en/paintings/catalogue/','/kartini/rodopi/':'/en/paintings/rhodopes/','/kartini/esen/':'/en/paintings/autumn/','/kartini/zima/':'/en/paintings/winter/','/kartini/more/':'/en/paintings/sea/','/kartini/risunki/':'/en/paintings/drawings/','/kartini/portreti/':'/en/paintings/portraits/','/kartini/galeriya-smolyan/':'/en/paintings/smolyan-gallery/','/mesta/':'/en/places/','/yubiley-2027/':'/en/90th-anniversary/','/yubiley-2027/press-kit/':'/en/90th-anniversary/press-kit/','/biografiya/':'/en/biography/','/galeriya-smolyan/':'/en/smolyan-gallery/','/izlozhbi/':'/en/exhibitions/','/hronologia/':'/en/timeline/','/presa/':'/en/press/','/filmi/':'/en/films/','/printove/':'/en/prints/','/podkrepi/':'/en/support/','/za-arhiva/':'/en/about/','/kritici/':'/en/critics/','/poveritelnost/':'/en/privacy/','/search/':'/en/search/','/mcp/':'/en/mcp/'}
def en_of(path):
    if path in EN_EXACT:return EN_EXACT[path],True
    m=re.match(r'^/kartini/(\d+)/$',path)
    if m:return f'/en/paintings/{m.group(1)}/',True
    if path.startswith('/presa/'):return '/en/press/',False
    if path=='/arhivni-snimki/':return '/en/archive-photos/',True
    if path=='/kolekciya/':return '/en/collection/',True
    if path=='/otlichiya/':return '/en/awards/',True
    return '/en/',False

# ---------- home ----------
f=featured_a
CURATED_IDS=['p0001','p0356','p0060','p0013','p0500','p0514','p0552','p0301']
curated_art=[art_by_id[cid] for cid in CURATED_IDS if cid in art_by_id]
hero=f'''<section class="wall-hero"><div class="wrap"><div class="ht"><div class="kick">Дигитален архив</div><h1>Вълко Гайдаров</h1><p class="years">27 януари 1937, Девин – 7 февруари 2009, София</p><p class="lede">Майстор на родопския пейзаж и акварела, възпитаник на проф. Ненко Балкански в Художествената академия (1964). Свързан с Художествената галерия – Смолян от основаването ѝ през 1964 г. — неин уредник от 1964 г. и дългогодишен директор до 2003 г. Пълен дигитален архив на картините му и публикациите за него ({RANGE}).</p>
<div class="stats"><div><b>{NP}</b><span>картини</span></div><div><b>{len(items)}</b><span>статии и документи</span></div><div><b>{RANGE}</b><span>публикации</span></div></div>
<a class="btn" href="/kartini/">Разгледай картините</a><a class="btn alt" href="/biografiya/">Биография</a>{SOCIAL}</div>
<a class="hf" href="/kartini/{f["id"][1:]}/" style="--ar:{f["w"]/f["h"]:.3f};--pfx:42%;--pfy:39%"><span class="hf-frame"><span class="hf-zoom"><img src="{ai(f,1000)}" srcset="{ai(f,1000)} 1000w,{ai(f,'full')} 1200w" sizes="(max-width:900px) 92vw,560px" width="{f["w"]}" height="{f["h"]}" alt="{E(art_alt(f))}" draggable="false" fetchpriority="high"></span></span><span>{E(strip_roman(f["title"]))}{(" · "+E(f["technique"])) if f["technique"] else ""}</span></a></div></section>'''

def theme_card(href,img_id,kick,title,desc):
    im=art_by_id.get(img_id)
    pic=f'<div class="theme-img"><img src="{ai(im,480)}" width="{im["w"]}" height="{im["h"]}" alt="" draggable="false" loading="lazy" decoding="async"></div>' if im else ''
    return f'<a class="theme" href="{href}">{pic}<div class="theme-body"><span class="kick">{E(kick)}</span><h3>{E(title)}</h3><p>{desc}</p></div></a>'

jub_bar=f'<div class="jub-bar"><div><span class="kick">Юбилей 2027 · 27 януари 2027</span><b>90 години от рождението на Вълко Гайдаров (1937–2009)</b></div><div class="jub-acts"><a class="btn" href="/yubiley-2027/">Юбилейна страница 2027 →</a><a class="btn alt" href="/izlozhbi/#jubilee-2027">Изложби</a></div></div>'
themes_bg=('<div class="sec-head"><h2>Тематични посоки</h2></div><div class="themes">'
    +theme_card('/kartini/rodopi/','p0001','Албум','Родопи','Девин, Смолян, Широка лъка, Триград, Батак, Златоград, Долен и пътуванията в Испания и Кипър.')
    +theme_card('/kartini/zima/','p0022','Албум','Зима','Зимни пейзажи в Родопите: снежни върхове, тихи села и студена светлина.')
    +theme_card('/kartini/portreti/','p0398','Жанрове','Портрети','Автопортрети, академични етюди и камерни портрети от семейния архив.')
    +theme_card('/yubiley-2027/','p0356','Юбилей 2027','90 години','Юбилейната страница за 90-годишнината на 27 януари 2027: архив, изложби, филми и материали за пресата.')
    +'</div>')

collectors_call_bg=f'<aside class="collectors-call" aria-label="Покана към колекционери"><div><span class="kick">Частни колекции</span><p>Притежавате картина на Вълко Гайдаров? Изпратете снимка и размери на <a href="mailto:{EMAIL}?subject={urllib.parse.quote("Картина в частна колекция – Вълко Гайдаров")}">{EMAIL}</a>, за да я включим в дигиталния каталог (с опция за анонимност).</p></div><a class="btn alt" href="mailto:{EMAIL}?subject={urllib.parse.quote("Картина в частна колекция – Вълко Гайдаров")}">Изпрати снимка →</a></aside>'
feat=[byid['rb-smolyan-'+n] for n in('1','19','39','96','114','120')]
body=(feat_hero_html('bg')+themes_bg+jub_bar+keyquote_bg()
 +f'<div class="sec-head"><h2>Избрани картини</h2><p class="more"><a href="/kartini/">Всички {NP} картини →</a></p></div><div class="grid">{"".join(fig(a,uniform_badge=True) for a in curated_art)}</div>'
 +f'<div class="sec-head"><h2>Избрано от пресата</h2><p class="more"><a href="/presa/">Всички {len(items)} материала →</a></p></div><div class="cards featured">{"".join(card(i) for i in feat)}</div>'
 +collectors_call_bg)
ld=[PERSON,{"@context":"https://schema.org","@type":"WebSite","name":"Архив „Вълко Гайдаров“","url":SITE+"/","inLanguage":"bg","about":{"@id":PERSON_ID},"potentialAction":{"@type":"SearchAction","target":SITE+"/search/?q={search_term_string}","query-input":"required name=search_term_string"}}]
write('/',shell('/','Вълко Гайдаров (1937–2009) – дигитален архив на картини и публикации','Дигитален архив на художника Вълко Гайдаров от Девин и Смолян: картини, публикации във вестници и списания от '+RANGE_TO+' г., биография и филми.',body,og=FEAT_OG,ld=ld,hero=hero,active='/x',extra='<link rel="alternate" hreflang="bg" href="'+SITE+'/"><link rel="alternate" hreflang="en" href="'+SITE+'/en/"><link rel="alternate" hreflang="x-default" href="'+SITE+'/">'),[SITE+ai(f,'full')],lastmod=src_lastmod('build.py','data/paintings.json','data/items.json','data/featured.json'))

# ---------- gallery ----------
techs=sorted({tech_bucket(a) for a in PAINTINGS if tech_known(a)})
Npriv=sum(1 for a in PAINTINGS if a.get('origin')=='private')
Nnew=sum(1 for a in PAINTINGS if a.get('origin')=='added-2026-11')
unspec_cnt=sum(1 for a in PAINTINGS if not tech_known(a))
genre_labels=[('landscape','Пейзажи'),('drawing','Рисунки'),('portrait','Портрети'),('still-life','Натюрморти')]
g_counts={gk:sum(1 for a in PAINTINGS if art_genre(a)==gk) for gk,_ in genre_labels}
gallery_sub=f'{NP} картини и рисунки на Вълко Гайдаров от семейния архив и частни колекции. Натиснете творба за голям мащаб и каталожни данни.'
tech_opts=''.join(f'<option value="{E(t)}">{E(t)} ({sum(1 for a in PAINTINGS if tech_bucket(a)==t)})</option>' for t in techs)+(f'<option value="unspecified">Неуточнена техника ({unspec_cnt})</option>' if unspec_cnt else '')
gb=(f'<h1>Картини</h1><p class="sub">{gallery_sub}</p><div class="filter-bar gf">'
    f'<div class="filters" role="group" aria-label="Филтър по жанр"><button class="on" data-gg="">Всички ({NP})</button>'
    +''.join(f'<button data-gg="{gk}">{gl} ({g_counts[gk]})</button>' for gk,gl in genre_labels if g_counts[gk])+'</div>'
    f'<div class="filters" role="group" aria-label="Тематични албуми"><button class="on" data-gth="">Всички теми</button>'
    +''.join(f'<button data-gth="{tk}">{tl} ({th_counts[tk]})</button>' for tk,tl in THEME_LABELS if th_counts[tk])+'</div>'
    f'<div class="gtools"><input id="gq" type="search" placeholder="Търси по заглавие или №…" aria-label="Филтър в галерията" autocomplete="off">'
    f'<select id="gsort" aria-label="Подредба"><option value="cat">По каталожен №</option><option value="conf">Потвърдени заглавия първи</option><option value="az">По заглавие (А–Я)</option></select>'
    f'<select id="gtech" aria-label="Техника"><option value="">Всички техники</option>{tech_opts}</select></div>'
    f'</div><p class="meta" id="gcount" role="status" aria-live="polite">Показани {min(48,NP)} от {NP} творби</p>'
    +f'<div class="grid" id="ggrid" data-src="/assets/gallery-data.json?v={GDV}" data-total="{NP}">'+''.join(fig(a,lazy=(k>7)) for k,a in enumerate(PAINTINGS[:48]))+'</div>'
    +f'<div class="gmore" id="gmore"><button type="button" class="btn" id="gmore-btn">Покажи още 48</button><button type="button" class="btn alt" id="gall-btn">Покажи всички ({NP})</button></div>'
    +f'<p class="meta" style="text-align:center;margin-top:8px"><a href="/kartini/katalog/">Пълен HTML индекс на всички {NP} картини (без JavaScript) →</a></p>'
    +'<p class="more">Тематични страници: <a href="/kartini/galeriya-smolyan/">Фонд на ХГ – Смолян</a> · <a href="/kartini/rodopi/">Родопите</a> · <a href="/kartini/esen/">Есен</a> · <a href="/kartini/zima/">Зима</a> · <a href="/kartini/more/">Море</a> · <a href="/kartini/risunki/">Рисунки</a> · <a href="/kartini/portreti/">Портрети</a> · <a href="/mesta/">Местата на Вълко</a></p>'
    +'<p class="more">Още в архива: <a href="/arhivni-snimki/">Архивни снимки</a> – творби, запазени само на снимка · <a href="/kolekciya/">От колекцията на Вълко</a> – творби на други художници</p>')
_kat_items=''.join(f'<li><a href="/kartini/{a["id"][1:]}/"><b>{E(a["title"])}</b></a> <span class="meta">№ {a["id"][1:]}{(" · "+E(a["technique"])) if tech_known(a) else ""}{(" · "+str(a["year"])) if a.get("year") else ""}</span></li>' for a in PAINTINGS)
write('/kartini/katalog/',shell('/kartini/katalog/',f'Пълен каталог на картините ({NP}) – Вълко Гайдаров',f'Пълен HTML списък с директни връзки към всички {NP} картини и рисунки на Вълко Гайдаров.',f'<nav class="crumb" aria-label="Пътека"><a href="/kartini/">← Картини</a></nav><h1>Пълен каталог ({NP} творби)</h1><p class="sub">Директни връзки към всички {NP} произведения в архива.</p><ol class="prose">{_kat_items}</ol>',og='/img/og/a-0001.jpg',ld=[crumbs(('Начало','/'),('Картини','/kartini/'),('Пълен каталог','/kartini/katalog/'))],active='/kartini/'),[],lastmod=src_lastmod('data/paintings.json','build.py'))
write('/kartini/',shell('/kartini/','Картини – Вълко Гайдаров',f'Галерия с {NP} картини и рисунки на Вълко Гайдаров: родопски пейзажи, рисунки, натюрморти и портрети.',gb,og='/img/og/a-0001.jpg',ld=[crumbs(('Начало','/'),('Картини','/kartini/'))],active='/kartini/'),[],lastmod=src_lastmod('data/paintings.json','build.py'))

# ---------- Curated static SEO theme pages ----------
SEO_THEMES=[
    ('/kartini/rodopi/','Родопски пейзажи','Родопски пейзажи – Вълко Гайдаров','Девин, Смолян, Широка лъка, Триград, Батак, Златоград и Долен са сърцето в живописта и акварела на Вълко Гайдаров. Преглед на родопските творби с препратки към <a href="/biografiya/">биографията</a> и <a href="/galeriya-smolyan/">Художествената галерия в Смолян</a>.','/kartini/#theme=rhodope','/img/og/a-0001.jpg',lambda a:'rhodope' in art_themes(a)),
    ('/kartini/esen/','Есенни пейзажи','Есенни пейзажи – Вълко Гайдаров','Есента в Родопите и планинските долини заема централно място в живописта и акварелите на Вълко Гайдаров с богати охри, червени и златни тонове. Избрани есенни творби от семейния архив и частни колекции.','/kartini/#theme=autumn','/img/og/a-0552.jpg',lambda a:'autumn' in art_themes(a)),
    ('/kartini/zima/','Зимни пейзажи','Зимни пейзажи – Вълко Гайдаров','Снежни родопски села, тихи улички, върхове и зимна светлина в акварела и маслената живопис на Вълко Гайдаров (Широка лъка, Долен, Смолян, Девин и Забърдо).','/kartini/#theme=winter','/img/og/a-0356.jpg',lambda a:'winter' in art_themes(a)),
    ('/kartini/more/','Морски пейзажи','Морски пейзажи – Вълко Гайдаров','Акварели и живописни платна с морски хоризонти, лодки, пристанища и крайбрежни пейзажи от България и Кипър. Подбрана селекция от морските мотиви в дигиталния архив на Вълко Гайдаров.','/kartini/#theme=sea','/img/og/a-0044.jpg',lambda a:'sea' in art_themes(a)),
    ('/kartini/risunki/','Рисунки и графики','Рисунки и графики – Вълко Гайдаров','Портретни етюди, архитектурни скици и пейзажни рисунки от семейния архив на Вълко Гайдаров. Подготвителни и самостоятелни графични творби с пестелива и точна линия.','/kartini/#cat=drawing','/img/og/a-9700.jpg',lambda a:art_genre(a)=='drawing'),
    ('/kartini/portreti/','Портрети и автопортрети','Портрети и автопортрети – Вълко Гайдаров','Автопортрет (№ 0398), „Портрет на Симо“ (№ 0149), „Портрет на Симо 2“ (№ 0341), студентски етюди от Художествената академия и камерни портрети от семейния архив. Преглед на фигуралните и портретните творби на Вълко Гайдаров.','/kartini/#cat=portrait','/img/og/a-0341.jpg',lambda a:art_genre(a)=='portrait'),
    ('/kartini/galeriya-smolyan/','Картини в Художествена галерия – Смолян','Картини на Вълко Гайдаров във фонда на Художествена галерия – Смолян','Творби на Вълко Гайдаров (1965–1991), съхранявани във фонда на Художествена галерия – Смолян, с официални инвентарни номера, години, техники и размери, предоставени от галерията. Вижте и историята на <a href="/galeriya-smolyan/">Художествена галерия – Смолян</a>.','/kartini/','/img/og/a-0156.jpg',lambda a:a.get('collection')=='hg-smolyan'),
]
for _tp,_th1,_tt,_tdesc_html,_thash,_tog,_tfn in SEO_THEMES:
    _tworks=[a for a in PAINTINGS if _tfn(a)]
    _tworks=sorted(_tworks,key=lambda a:0 if (feat_a is not None and a['id']==feat_a['id']) else 1)
    _tplain=re.sub(r'<[^>]+>','',_tdesc_html)
    _tog_ok=_tog if os.path.exists(D+_tog.lstrip('/')) else '/img/og/a-0001.jpg'
    _xnav=' · '.join(f'<a href="{p_}">{E(h_)}</a>' for p_,_,_,h_ in [(x[0],x[1],x[2],x[1]) for x in SEO_THEMES] if p_!=_tp)
    _tcta=(f'<p class="gmore"><a class="btn" href="{_thash}">Разгледай всички {len(_tworks)} творби в пълната галерия →</a></p>' if len(_tworks)>48 else f'<p class="gmore"><a class="btn alt" href="/kartini/">Към пълната галерия ({NP} творби) →</a></p>')
    if _tp=='/kartini/galeriya-smolyan/':
        _tworks=sorted(_tworks,key=lambda a:(a.get('year') or 9999,a['id']))
        _gc={gk:sum(1 for a in _tworks if art_genre(a)==gk) for gk,_ in genre_labels}
        _gbtns='<button class="on" data-gg="">Всички (%d)</button>'%len(_tworks)+''.join(f'<button data-gg="{gk}">{gl} ({_gc[gk]})</button>' for gk,gl in genre_labels if _gc[gk])
        _tbody=(f'<p class="crumb"><a href="/kartini/">← Всички картини</a></p>'
            f'<h1>{E(_th1)}</h1><p class="sub">{_tdesc_html} ({len(_tworks)} творби в архива)</p>'
            f'<p class="meta">Тематични страници: {_xnav}</p>'
            f'<div class="filter-bar gf"><div class="filters" role="group" aria-label="Филтър по жанр">{_gbtns}</div>'
            f'<div class="gtools"><input id="gq" type="search" placeholder="Търси по заглавие или №…" aria-label="Филтър в галерията" autocomplete="off">'
            f'<select id="gsort" aria-label="Подредба"><option value="year">По година (хронологично)</option><option value="cat">По каталожен №</option><option value="conf">Потвърдени заглавия първи</option><option value="az">По заглавие (А–Я)</option></select></div></div>'
            f'<p class="meta" id="gcount" role="status" aria-live="polite">Показани {len(_tworks)} от {len(_tworks)} творби</p>'
            f'<div class="grid" id="ggrid" data-src="/assets/gallery-smolyan-data.json?v={GSV}" data-sort-default="year" data-total="{len(_tworks)}">{"".join(fig(a,lazy=(k>7)) for k,a in enumerate(_tworks))}</div>')
    else:
        _tbody=(f'<p class="crumb"><a href="/kartini/">← Всички картини</a></p>'
            f'<h1>{E(_th1)}</h1><p class="sub">{_tdesc_html} ({len(_tworks)} творби в архива)</p>'
            f'<p class="meta">Тематични страници: {_xnav}</p>'
            f'<div class="grid">{"".join(fig(a,lazy=(k>7),feat=(feat_a is not None and a['id']==feat_a['id'])) for k,a in enumerate(_tworks[:48]))}</div>{_tcta}')
    _tld=[{"@context":"https://schema.org","@type":"CollectionPage","name":_th1,"description":_tplain,"url":SITE+_tp,"inLanguage":"bg","about":{"@id":PERSON_ID},"numberOfItems":len(_tworks)},crumbs(('Начало','/'),('Картини','/kartini/'),(_th1,_tp))]
    _timgs=[SITE+ai(_tworks[0],'full')] if _tworks else ()
    write(_tp,shell(_tp,_tt,_tplain,_tbody,og=_tog_ok,ld=_tld,active=(_tp if _tp=='/kartini/galeriya-smolyan/' else '/kartini/')),_timgs,lastmod=src_lastmod('data/paintings.json','build.py'))

# Individual painting pages (also render p0396 at /kartini/0396/ so existing URLs never 404)
from collections import Counter as _Ctr
_BG_TITLE_CNT=_Ctr(re.sub(r'\s+',' ',a_['title']).strip().lower() for a_ in PAINTINGS)
for a in art:
    n=a['id'][1:]
    photo=a['technique']=='снимка'
    if photo:
        prev,nxt=PAINTINGS[-1],PAINTINGS[0]
    else:
        idx_p=PAINTINGS.index(a)
        prev,nxt=PAINTINGS[idx_p-1],PAINTINGS[(idx_p+1)%len(PAINTINGS)]
    t_str=(a.get('technique') or '').strip()
    if photo:
        desc='Фотография на художника Вълко Гайдаров от семейния архив.'
    elif a.get('portrait'):
        desc=f'„{a["title"]}“ (Кат. № VG-{n}) от Вълко Гайдаров.'+((' '+a['source_note']) if a.get('source_note') else '')
    elif a.get('origin')=='private':
        desc=f'„{a["title"]}“ (Кат. № VG-{n}) от Вълко Гайдаров. '+(a.get('note')+' ' if a.get('note') else '')+(a.get('source_note') or '')
    else:
        tech_bit=f' – {t_str}' if t_str else ''
        yr_bit=f', {a["year"]}' if a.get('year') else ''
        note_bit=(' '+a['note']) if a.get('note') else ''
        desc=f'„{a["title"]}“{tech_bit} от Вълко Гайдаров{yr_bit} (Кат. № VG-{n}).{note_bit} Картина от архива на художника (1937–2009), Девин – Смолян.'

    if photo:
        ldx={"@context":"https://schema.org","@type":"ImageObject","name":"Вълко Гайдаров","contentUrl":SITE+ai(a,'full'),"about":{"@id":PERSON_ID},"representativeOfPage":True}
    elif a.get('portrait'):
        ldx={"@context":"https://schema.org","@type":"VisualArtwork","name":a['title'],"identifier":f'VG-{n}',"about":{"@type":"Person","@id":PERSON_ID,"name":NAME},"creator":{"@type":"Person","@id":PERSON_ID,"name":NAME},"copyrightHolder":{"@type":"Person","@id":PERSON_ID,"name":NAME},"artform":"Живопис","image":SITE+ai(a,'full'),"thumbnailUrl":SITE+ai(a,480),"url":SITE+f'/kartini/{n}/',"mainEntityOfPage":SITE+f'/kartini/{n}/',"inLanguage":"bg"}
        if tech_known(a):ldx['artMedium']=a['technique']
        if a['year']:ldx['dateCreated']=str(a['year'])
    else:
        ldx={"@context":"https://schema.org","@type":"VisualArtwork","name":a['title'],"identifier":f'VG-{n}',"creator":{"@type":"Person","@id":PERSON_ID,"name":NAME},"copyrightHolder":{"@type":"Person","@id":PERSON_ID,"name":NAME},"artform":"Живопис","image":SITE+ai(a,'full'),"thumbnailUrl":SITE+ai(a,480),"url":SITE+f'/kartini/{n}/',"mainEntityOfPage":SITE+f'/kartini/{n}/',"inLanguage":"bg"}
        if tech_known(a):ldx['artMedium']=a['technique']
        if a['year']:ldx['dateCreated']=str(a['year'])

    confirmed_bits=[]
    if tech_known(a):confirmed_bits.append(a['technique'])
    if a.get('size_cm'):confirmed_bits.append(a['size_cm'])
    if a['year']:confirmed_bits.append(str(a['year']))
    if a['title_status']=='потвърдено' and not photo:confirmed_bits.append('потвърдено заглавие')
    spec_line=f'<p class="meta">{" · ".join(E(x) for x in confirmed_bits)}</p>' if confirmed_bits else ''
    if a.get('collection')=='hg-smolyan':
        inv_s=f' · Инв. № {E(a["inv_no"])}' if a.get('inv_no') else ''
        spec_line+=f'<p class="meta">Колекция: <a href="/kartini/galeriya-smolyan/">Художествена галерия – Смолян</a>{inv_s}</p>'

    arch_notes=[]
    if photo:arch_notes.append('Фотография на художника от семейния архив.')
    else:
        if not tech_known(a):arch_notes.append('Техниката и размерът не са установени по документи или подпис.')
        if not a['year']:arch_notes.append('Годината на създаване предстои да бъде уточнена.')
        if a['title_status']!='потвърдено':arch_notes.append('Заглавието е работно (по мотива) и предстои да бъде уточнено.')
    if a.get('source_note'):arch_notes.append(a['source_note'])

    cite_str=f'Вълко Гайдаров, „{a["title"]}“, Кат. № VG-{n}, Архив „Вълко Гайдаров“, {SITE}/kartini/{n}/'
    arch_box=f'''<details class="arch-meta"><summary>Каталожни и архивни данни (№ VG-{n})</summary>{"".join(f"<p>{E(x)}</p>" for x in arch_notes)}<p>Притежавате ли информация за година, размер, техника или местонахождение на тази творба? <a href="/za-arhiva/#kontakt">Свържете се с архива →</a></p></details>'''
    artnote=(f'<p class="artnote">{E(a["note"])}</p>' if a.get('note') else '')
    if a['id']=='p0396':artnote+='<p class="artnote">Автопортрет със самоснимачка от Вълко Гайдаров. Свободен лиценз за тази фотография: CC BY-SA 4.0. / Self-timer portrait by Valko Gaydarov. Released under CC BY-SA 4.0.</p>'
    insc=''
    if a.get('inscription_img'):
        iw,ih=a.get('inscription_w') or '',a.get('inscription_h') or ''
        wh=(f' width="{iw}" height="{ih}"' if iw and ih else '')
        insc=f'<figure class="insc"><img src="{E(imgv(a["inscription_img"]))}" alt="Надпис на гърба на „{E(a["title"])}“"{wh} loading="lazy" decoding="async"><figcaption>Надпис на гърба.</figcaption></figure>'

    rel_html=''
    if not photo:
        rel=related_works(a,4)
        rel_html='<section class="related"><h2>Сродни творби</h2><div class="rel-grid">'+''.join(f'<a class="rel-card" href="/kartini/{r["id"][1:]}/"><img src="{ai(r,480)}" width="{r["w"]}" height="{r["h"]}" alt="{E(art_alt(r))}" draggable="false" loading="lazy" decoding="async"><span>{E(r["title"])}</span></a>' for r in rel)+'</div></section>'
    inq_sub=urllib.parse.quote(f'Запитване за творба VG-{n} – {a["title"]}')
    inq_btn='' if photo else f'<a class="btn" href="mailto:{EMAIL}?subject={inq_sub}">Запитване за творбата</a> '
    prt_btn=f' <a class="btn alt" href="/printove/#vg-{n}">Музеен принт →</a>' if a['id'] in PILOT_PRINT_SET else ''
    dz=_dz_meta(a)
    dz_attr=E(json.dumps(dz,separators=(',',':'))) if dz else ''
    dz_btn=f'<p class="dz-cta"><button type="button" class="btn dz-open" data-dz="{dz_attr}" data-title="{E(a["title"])}">🔍 Увеличи до детайл (Deep Zoom)</button></p>' if dz else ''
    wall_btn=(f'<button class="zoom dz-open" type="button" data-dz="{dz_attr}" data-title="{E(a["title"])}" aria-label="Увеличи до детайл: {E(a["title"])}"><img src="{ai(a,1000)}" srcset="{ai(a,1000)} 1000w,{ai(a,"full")} 1200w" sizes="(max-width:1100px) 96vw,1000px" width="{a["w"]}" height="{a["h"]}" alt="{E(art_alt(a))}" draggable="false" fetchpriority="high"><span class="hint-min" aria-hidden="true">⤢</span></button>'
              if dz else
              f'<button class="zoom" type="button" data-vz data-full="{ai(a,"full")}" data-cap="{E(a["title"])}" aria-label="Увеличи: {E(a["title"])}"><img src="{ai(a,1000)}" srcset="{ai(a,1000)} 1000w,{ai(a,"full")} 1200w" sizes="(max-width:1100px) 96vw,1000px" width="{a["w"]}" height="{a["h"]}" alt="{E(art_alt(a))}" draggable="false" fetchpriority="high"><span class="hint">⤢ Увеличи</span></button>')

    _tk_bg=re.sub(r'\s+',' ',a['title']).strip().lower()
    if not photo and _BG_TITLE_CNT.get(_tk_bg,0)>1:
        _seo_qual=f'{t_str}, VG-{n}' if t_str else f'VG-{n}'
        _seo_title=f'{a["title"]} ({_seo_qual}) – Вълко Гайдаров'
    else:
        _seo_title=f'{a["title"]} – Вълко Гайдаров'
    body=f'''<nav class="crumb" aria-label="Пътека"><a href="/kartini/">← Картини</a></nav><section class="wall">{wall_btn}</section>{dz_btn}
<span class="catno">Каталожен № VG-{n}</span><h1>{E(a["title"])}</h1>{spec_line}{sizeline(a)}{artnote}<p class="byline">Вълко Гайдаров (1937–2009)</p>
{arch_box}{insc}
<p class="share">{inq_btn}<a class="btn alt" rel="noopener" target="_blank" href="https://www.facebook.com/sharer/sharer.php?u={SITE}/kartini/{n}/">Сподели във Facebook</a> <button class="btn alt" type="button" data-copy="{SITE}/kartini/{n}/">Копирай връзката</button> <button class="btn alt" type="button" data-copy="{E(cite_str)}">Цитирай творбата</button>{prt_btn}</p>
{rel_html}
<div class="pn"><a href="/kartini/{prev["id"][1:]}/" rel="prev">← {E(prev["title"])}</a><a href="/kartini/{nxt["id"][1:]}/" rel="next">{E(nxt["title"])} →</a></div>'''
    write(f'/kartini/{n}/',shell(f'/kartini/{n}/',_seo_title,desc,body,og=f'/img/og/a-{n}.jpg',ld=[ldx,crumbs(('Начало','/'),('Картини','/kartini/'),(a['title'],f'/kartini/{n}/'))],active='/kartini/',bodyclass='dark-page'),[SITE+ai(a,'full')],lastmod=src_lastmod('data/paintings.json','data/paintings-extra.json'))

# ---------- press list ----------
TL={'press':'Вестници и списания','catalog':'Каталози','book':'Книга','doc':'Документи'}
PFILT='<div class="filters pf" role="group" aria-label="Филтър по вид"><button class="on" data-g="t" data-v="">Всички видове</button>'+''.join(f'<button data-g="t" data-v="{k}">{v} ({sum(1 for i in items if ptype(i)==k)})</button>' for k,v in TL.items() if any(ptype(i)==k for i in items))+'</div><div class="filters pf" role="group" aria-label="Филтър по десетилетие"><button class="on" data-g="d" data-v="">Всички години</button>'+''.join(f'<button data-g="d" data-v="{d}">{d}-те ({sum(1 for i in items if dec(i)==d)})</button>' for d in sorted({dec(i) for i in items if dec(i)!='nd'}))+'</div><div class="psearch"><input id="pq" type="search" placeholder="Заглавие, автор, издание…" aria-label="Филтър в пресата" autocomplete="off"></div><p class="meta" id="pcount" role="status" aria-live="polite"></p>'
_pc='';_seen=set()
for _i in ITEMS:
    _y=yr(_i)
    _cid=(f'py{_y}' if _y and _y not in _seen else None)
    _pc+=card(_i,aid=_cid)
    if _y:_seen.add(_y)
_pjumps='<nav class="jumps" aria-label="Публикации по години">'+''.join(f'<a href="#py{_y}">{_y}</a>' for _y in sorted(_seen,key=lambda v:int(v) if str(v).isdigit() else 9999))+'</nav>' if _seen else ''
pb=f'<h1>Преса</h1><p class="sub">{len(items)} публикации за Вълко Гайдаров от {RANGE_TO} г. – вестници, списания и каталози. Всички {len(items)} текста са преписани и сверени със скановете в голям мащаб.</p>'+PFILT+_pjumps+'<div class="cards">'+_pc+'</div>'
write('/presa/',shell('/presa/','Преса за Вълко Гайдаров '+RANGE+' – статии, рецензии, каталози','Публикации във вестници и списания за художника Вълко Гайдаров '+RANGE+': Родопски устрем, Родопи, Дума, Труд, Култура, каталози – със сканове и пълен текст.',pb,og='/img/og/s-rb-smolyan-120-1.jpg',ld=[crumbs(('Начало','/'),('Преса','/presa/'))],active='/presa/'),[],lastmod=src_lastmod('data/items.json','build.py'))

# ---------- press docs ----------
def credit_bg(i):
    if i.get('collection')=='family':return '<p class="credit">Източник на материала: <b>Семеен архив</b>.</p>'
    s2=f' Допълнителен скан: <b>Семеен архив</b> (снимка на изрезката).' if i.get('source2') else ''
    return f'<p class="credit">Източник на материала: <b>{E(re.sub("РБ „Николай Вранчев“",LIB.split(" – ")[0],i.get("source") or LIB))}</b>.{s2} Архивът се създава със съдействието на {LIB}.</p>'
def scap(i,j):
    c=i.get('scan_caps') or [];return c[j-1] if j-1<len(c) and c[j-1] else ''
search=[]
for k,i in enumerate(ITEMS):
    meta,html_body,plain=parse_text(i)
    n=len(i['images']);Y=yr(i)
    sc=''.join(f'<a class="pg lq" {pglq(i["id"],j)} href="{imgv("/img/s/"+i["id"]+"-"+str(j)+"-full.webp")}" data-vz data-grp="{i["id"]}" data-full="{imgv("/img/s/"+i["id"]+"-"+str(j)+"-full.webp")}" data-cap="{E(scap(i,j) or i["publication"]+" · стр. "+str(j)+" от "+str(n))}"><img {pgwh(i["id"],j)} src="{imgv("/img/s/"+i["id"]+"-"+str(j)+"-1400.webp")}" srcset="{imgv("/img/s/"+i["id"]+"-"+str(j)+"-700.webp")} 700w,{imgv("/img/s/"+i["id"]+"-"+str(j)+"-1400.webp")} 1400w" sizes="(max-width:1100px) 96vw,1100px" alt="{E((scap(i,j)+" – „"+i["title"]+"“") if scap(i,j) else "Скан на „"+i["title"]+"“, "+i["publication"]+", страница "+str(j)+" от "+str(n))}" {"fetchpriority=high" if j==1 else "loading=lazy"} decoding="async"><span class="hint">⤢ {j}/{n}</span></a>' for j in range(1,n+1))
    ocr=i['status']!='verified'
    note='<p class="warn">Този текст е получен чрез машинно разчитане (OCR) и все още не е сверен изцяло със сканирането – възможни са грешки. Сканът горе е авторитетният източник.</p>' if ocr else ''
    ed=''
    SBH71='в този оригинален текст като година на приемане в Съюза на българските художници е посочена 1971 г. Според каталога на СБХ от 1987 г. (№36) членството е от <b>1973</b> г.'
    DIR='в този оригинален текст се сочи, че директорският пост е от 1964 г. Според други източници (№71 – „през 1964 година постъпва като уредник в Смолянската художествена галерия, а през 1971 година става и неин директор“; №96 и №137, където самият художник говори за себе си като за уредник) директор е от <b>1971</b> г.'
    DEATH137='в края на текста се твърди, че Вълко Гайдаров „си отиде на 9 февруари 2009 година“. Според семейството (потвърдено) той почива на <b>7 февруари 2009 г. в София</b>, а на 9 февруари 2009 г. е погребан в Девин.'
    CUR137='в този текст (стр. 339) самият Вълко Гайдаров разказва, че през 1964 г. започва в галерията като <b>уредник</b> („не искам да останете в заблуда, че аз съм първият ѝ уредник“ – преди него са били доц. Никола Гелов и Петър Стайков), а като самостоятелна институция галерията се отделя през <b>1971</b> г.'
    DIR+=' Списъкът на директорите в историята на Художествена галерия – Смолян (artgallery-smolyan.com/istoriya) също дава <b>1971–2003</b> г. Според същата история 1964 г. е годината на създаването на галерията, а като уредник Вълко Гайдаров е документиран при откриването на Окръжната художествена галерия на 4 юни 1967 г.'
    CUR64='в текста уредническата длъжност е сочена от 1964 г. Според историята на Художествена галерия – Смолян (artgallery-smolyan.com/istoriya) 1964 г. е годината, в която галерията е създадена, и Вълко Гайдаров участва в нея от основаването ѝ; като уредник той е документиран при откриването на Окръжната художествена галерия на 4 юни 1967 г. („Нейният уредник - художникът Вълко Гайдаров“), а директор е от 1971 до 2003 г.'
    W64='текстът свързва работата му в галерията с периода 1964–2003 г. Според историята на Художествена галерия – Смолян (artgallery-smolyan.com/istoriya) 1964 г. е годината на създаването на галерията, уредник той е от 1967 г., а директор – от 1971 до 2003 г.'
    NOTES={'rb-smolyan-71':[CUR64],'rb-smolyan-112':[DIR],'rb-smolyan-128':[DIR],'rb-smolyan-114':[SBH71,W64],'rb-smolyan-120':[SBH71,DIR],'rb-smolyan-96':[SBH71],'rb-smolyan-137':[SBH71,DEATH137,CUR137,CUR64],'rb-smolyan-121':[DIR],'fam-2006-duma-maxim':[W64],'rb-smolyan-110':[DIR],'rb-smolyan-111':[SBH71,DIR],'rb-smolyan-104':[CUR64],'fam-1997-diplyana-zhivopis':[SBH71,W64],'fam-2005-katalog-orfey':[SBH71,W64],'fam-2008-katalog-tekstove':[SBH71,W64]}
    for n_ in NOTES.get(i['id'],[])+i.get('archive_notes',[]):ed+=f'<p class="edit">Бележка на архива: {n_}</p>'
    mt=''.join(f'<tr><th>{E(a)}</th><td>{E(b)}</td></tr>' for a,b in meta.items() if a not in('Статус',))
    metah=f'<details class="src"><summary>Данни за източника</summary><table>{mt}</table></details>' if mt else ''
    qn=i.get('quality_note') or ''
    qnote=f'<details class="src qnote-box"><summary>Техническа бележка за сканирането</summary><p>{E(qn)}</p></details>' if qn else ''
    b_tag=badge(i)
    line=' · '.join(x for x in [E(i['publication']),(('дата: '+E(i['date'])) if i['date'] else ''),(('стр. '+E(i['page'])) if i.get('page') else ''),'автор: '+E(i['author'] or 'без подпис')] if x)
    prev=ITEMS[k-1] if k>0 else None;nxt=ITEMS[k+1] if k<len(ITEMS)-1 else None
    pn='<div class="pn">'+(f'<a href="/presa/{prev["id"]}/" rel="prev">← {E(prev["title"])}</a>' if prev else '<span></span>')+(f'<a href="/presa/{nxt["id"]}/" rel="next">{E(nxt["title"])} →</a>' if nxt else '')+'</div>'
    orig_rel=f'img/s/{i["id"]}-1-original.jpg'
    orig_l=f'<a class="btn alt" href="{imgv("/"+orig_rel)}" target="_blank" rel="noopener">Оригинален скан (необработен)</a>' if os.path.exists(D+orig_rel) else ''
    full_l=f'<a class="btn alt" href="{imgv("/img/s/"+i["id"]+"-1-full.webp")}" target="_blank" rel="noopener">Пълен размер (обработен)</a>'
    pdf_l=f' <a class="btn alt" href="/docs/{E(i["pdf"])}" target="_blank" rel="noopener">Свали PDF</a>' if i.get('pdf') and os.path.exists(D+'docs/'+i['pdf']) else ''
    scanlinks=f'<p class="scanlinks">{full_l} {orig_l}{pdf_l}</p>'
    body=f'''<nav class="crumb" aria-label="Пътека"><a href="/presa/">← Преса</a></nav><h1 class="doc">{E(i["title"])}</h1><p class="meta">{line}{(" · "+b_tag) if b_tag else ""}</p>
<p class="tools2"><a class="btn" href="#text">Към текста ↓</a> <span class="hintline">Натиснете страница за голям мащаб; в прегледа – колелце/щипване за увеличение, влачене за придвижване.</span></p>
<div class="scans">{sc}</div>{scanlinks}{credit_bg(i)}<article class="text" id="text"><div class="tbar"><b>Текст</b><span><button type="button" data-fs="-1" aria-label="A−, по-дребен шрифт">A−</button><button type="button" data-fs="1" aria-label="A+, по-едър шрифт">A+</button></span></div>{note}{ed}{html_body}{metah}{qnote}</article>
<p class="share"><a class="btn alt" rel="noopener" target="_blank" href="https://www.facebook.com/sharer/sharer.php?u={SITE}/presa/{i["id"]}/">Сподели във Facebook</a> <button class="btn alt" type="button" data-copy="{SITE}/presa/{i["id"]}/">Копирай връзката</button></p>{pn}'''
    desc=re.sub(r'\s+',' ',(i.get('summary') or plain[:200]))[:190]
    desc=f'{i["publication"]}: {desc}'[:300]
    ldx={"@context":"https://schema.org","@type":"CreativeWork","name":i['title'],"inLanguage":"bg","about":{"@type":"Person","@id":PERSON_ID,"name":NAME},"isPartOf":{"@type":"CreativeWork","name":i['publication']},"image":[SITE+imgv(f'/img/s/{i["id"]}-{j}-full.webp') for j in range(1,n+1)][:5],"url":SITE+f'/presa/{i["id"]}/',"provider":{"@type":"Organization","name":"Регионална библиотека „Николай Вранчев“ – Смолян"}}
    if i.get('collection')=='family':ldx['provider']={"@type":"Organization","name":"Семеен архив"}
    if Y:ldx['datePublished']=Y
    if i['author'] and 'без подпис' not in i['author']:ldx['author']={"@type":"Person","name":i['author']}
    robots='noindex,follow' if ocr else None
    tfile=i.get('text_file') or 'data/items.json'
    write(f'/presa/{i["id"]}/',shell(f'/presa/{i["id"]}/',f'{i["title"]} – {i["publication"]} | Вълко Гайдаров',desc,body,og=f'/img/og/s-{i["id"]}-1.jpg',ld=[ldx,crumbs(('Начало','/'),('Преса','/presa/'),(i['title'],f'/presa/{i["id"]}/'))],robots=robots,active='/presa/',bodyclass='doc-page',og_type='article'),[SITE+imgv(f'/img/s/{i["id"]}-1-full.webp')] if not ocr else [],index=not ocr,lastmod=src_lastmod(tfile,'data/items.json'))
    search.append({'id':i['id'],'u':f'/presa/{i["id"]}/','t':i['title'],'p':i['publication'],'y':Y,'x':plain[:30000],'k':'p'})
for a in PAINTINGS:
    search.append({'id':a['id'],'u':f'/kartini/{a["id"][1:]}/','ue':f'/en/paintings/{a["id"][1:]}/','t':a['title'],'p':a['technique'] or 'картина','y':'','x':' '.join(a.get('alt_titles',[])),'k':'a','i':ai(a,480)})

# ---------- timeline ----------
def sl(n):
    return f'<a href="/presa/rb-smolyan-{n}/">№{str(n).replace("_",".")}</a>'
GALU='https://artgallery-smolyan.com/istoriya/';DOMAU='https://art.domino.bg/artists.php?artID=201&amp;lang=';DOMGU='https://art.domino.bg/gallery.php?galID=9'
GAL=f'<a href="{GALU}" target="_blank" rel="noopener">Худ. галерия – Смолян, „История“ ↗</a>'
DOMA=f'<a href="{DOMAU}" target="_blank" rel="noopener">Domino, страница на художника ↗</a>'
DOMG=f'<a href="{DOMGU}" target="_blank" rel="noopener">Domino, страница на галерията ↗</a>'
def NT(t):
    plain_t=re.sub(r'<[^>]+>','',t).strip()
    if len(plain_t)>160:return f'<details class="tl-note"><summary>Източници и версии</summary><p>{t}</p></details>'
    return ' <span class="note">'+t+'</span>'
def fl(i,lbl='семеен архив'):return f'<a href="/presa/{i}/">{lbl}</a>'
ARH='<a href="/arhivni-snimki/">Архивни снимки</a>'
V64=('Версии за длъжността му от 1964 г., с източниците: '
 '(1) '+sl("71")+' (1995): „През 1964 година се завръща в родния си край и постъпва като уредник в Смолянската художествена галерия, а през 1971 година става и неин директор“; '
 'в '+sl("137")+' самият художник разказва, че през 1964 г. започва в галерията като уредник. '
 '(2) '+sl("112")+' (2007): „Основател и директор на Художествената галерия в Смолян е в продължение на близо 40 години – от 1964 г. до 2003 г.“; '+sl("128")+' (2012): „от 1964 до септември 2003 г. е директор на галерията“. '
 '(3) '+DOMG+': текст за 35-годишнината на галерията (около 1999 г.), подписан „Вълко Гайдаров директор на Художествена галерия - Смолян, от 1964 до 2003 г.“ – подписът с крайната 2003 г. е добавен или обновен след 2003 г. '
 '(4) '+DOMA+': „Завършва през 1964 г. През същата година става директор на току-що основаната Художествена галерия - Смолян.“ '
 '(5) '+GAL+': 1964 г. е годината на създаването на „Постоянна художествена галерия“; при откриването на Окръжната художествена галерия на 4 юни 1967 г. „Нейният уредник - художникът Вълко Гайдаров“; в списъка на директорите – „Вълко Гайдаров – 1971 г. – 2003 г.“ Същото (уредник от 1967, директор 1971–2003) дават и проверените документи от семейния архив. '
 'Архивът следва историята на галерията и документите: 1964 е годината на основаването, в което той участва от самото начало; от 1967 г. е документиран като уредник; директор е от 1971 до 2003 г.')
LIFE=[
("1937","Роден на 27 януари в Девин",sl("120")+", "+DOMA),
("1964","Завършва Художествената академия в София в класа на проф. Ненко Балкански",sl("36")+", "+sl("71")+", "+sl("96")+", "+sl("44_1")+", "+sl("46_1")+", "+DOMA),
("1964","По решение на Окръжния комитет в Смолян е създадена „Постоянна художествена галерия“ – част от експозицията на Историческия музей, в новата сграда на читалище „Христо Ботев“. Вълко Гайдаров работи в галерията от основаването ѝ",GAL+", "+DOMA+NT('Domino, страница на художника: „Завършва през 1964 г. През същата година става директор на току-що основаната Художествена галерия - Смолян.“ Вж. версиите по-долу.')+NT(V64)),
("1964","Първа изложба на смолянската галерия, май 1964, в читалище „Христо Ботев“",sl("30")+", "+sl("50")+NT('По '+sl("30")+' (Гайдаров, 1986) изложбата започва с 25 платна във фоайето на театър-читалище „Христо Ботев“. По '+sl("50")+' (Гайдаров, 1989) първата изложба е през май 1964 в читалище „Христо Ботев“ и е от около 35 творби – живопис, графика, скулптура, част от тях от Националната художествена галерия. Архивът не избира между двете версии.')),
("1964","След 1964 г. започват на всеки пет години общите художествени изложби „Родопа“",sl("31")),
("1969","Първа самостоятелна изложба – Смолян","справка 37/2026 "+sl("2")+"; "+sl("120")+", "+DOMA+NT("По Domino: „1969 Смолян, Художествена галерия“.")),
("1969","Открита на 24 май 1969 в залата на художествената галерия в Смолян от Тодор Гугински, председател на Окръжния съвет за изкуство и култура; прочетена е поздравителна телеграма от проф. Ненко Балкански",sl("2")+"; "+fl("fam-1969-telegrama-balkanski","телеграма, семеен архив")+NT("В семейния архив е запазена поздравителна телеграма от Ненко Балкански; тя няма четлива дата и не е сигурно, че е същата.")),
("1969","Композиция „Хайдути“ – фигурална композиция, запазена само на черно-бяла снимка с надпис на гърба „Композиция „Хайдути“ В. Гайдаров 1969 г.“",ARH+" (семеен архив)"),
("1965","Участва в първата голяма обща изложба „Родопа“ в Смолян, 27 ноември – 12 декември 1965, в салоните на Профсъюзния дом на културата (над 250 творби)",sl("104")),
("1965","Сред учредителите на групата на художниците (СБХ) в Смолян – първо организационно събрание на 23 декември 1965; за творчески секретар е избран Петър Стайков",sl("104")+NT("По "+sl("104")+" в състава на групата той е посочен като уредник на Окръжната художествена галерия. За годината, от която е уредник, вж. бележките при 1964 и 1967.")),
("1966","Списание „Изкуство“, бр. 3, 1966, отбелязва „трудовите натюрморти“ на Вълко Гайдаров, тематичната му картина „Строители“ и „Родопски пейзаж“",sl("104")+NT("По преразказа в "+sl("104")+"; самото списание не е в архива.")),
("1967","На 4 юни тържествено е открита Окръжната художествена галерия в Смолян – в единствения засега салон са изложени 35 живописни творби и 2 скулптури; слово произнася председателят на Окръжния народен съвет Иван Теофилов. Уредник на галерията е Вълко Гайдаров",GAL+"; проверени документи от семейния архив"+NT('Историята на галерията: „Нейният уредник - художникът Вълко Гайдаров дава сведения за нея.“ Тогава той заявява, че е нужна по-подходяща сграда, тъй като останалите 124 творби от фонда не могат да бъдат изложени.')),
("1971","Става директор на Художествената галерия – Смолян (до 2003); същата година галерията се обособява като самостоятелна институция",sl("71")+", "+sl("137")+", "+sl("16")+", "+sl("20")+", "+GAL+NT('Списък на директорите в историята на галерията: „Вълко Гайдаров – 1971 г. – 2003 г.“ За версиите с 1964 г. вж. 1964.')),
("1974","Участва в представителна изложба на българско изкуство в Чехословакия",DOMA),
("1974","Отличник на Комитета за култура",fl("fam-1985-harakteristika","характеристика, семеен архив")),
("1975","Участва в представителна изложба на българско изкуство в Полша",DOMA),
("1975","Окръжната художествена галерия издава каталог в тираж 5000 – 23 цветни и 95 черно-бели репродукции, с текст от Вълко Гайдаров, директор на галерията, на български, руски и английски",GAL),
("1973","Приет за член на Съюза на българските художници",sl("36")+", "+sl("44_1")+' <span class="note">'+SBH_BG+'</span>'),
("1976","Награден с орден „Кирил и Методий“ III ст.",sl("36")+", "+sl("44_1")+", "+fl("fam-1985-harakteristika","характеристика, семеен архив")),
("1980","Самостоятелна изложба в София, бул. „Руски“ 6, открита на 14 януари 1980 от народния художник проф. Найден Петков; повече от 30 пейзажа. По Антон Кафезчиев това е първата самостоятелна изложба на смолянски художник в столицата (януари–февруари 1980)",sl("8")+", "+sl("15")+", "+sl("42")+", "+DOMA+", "+fl("fam-1980-belezhka-ruski-6","бележка, семеен архив")+", "+fl("fam-1980-ralcheva-zhivopisen-svyat","Ана Ралчева, 1980")+", "+fl("fam-1980-kurdov-cvyat","Никифор Курдов, 1980")),
("1980","Участва в международния пленер за акварел „Никола Маринов“ в Търговище и в изложбата след него",fl("fam-1980-ralcheva-zhivopisen-svyat","Ана Ралчева, 25 декември 1980")),
("1980","Изложба в Девин на 28 март 1980, в салона на „Хидрострой“, около тридесет пейзажа; открита от Стефан Ашиков",sl("14")),
("1980","„Втора самостоятелна изложба“ в Окръжната художествена галерия в Смолян, открита преди 4 март 1980",sl("12")+NT('Статиите от 1983 наричат смолянската изложба от 1983 „трета“, тези от 1987 – изложбата от 1987 „пета“, а през 1990 се говори за „осма“. Архивът предава номерацията на всеки източник и не я унифицира.')),
("1981","От 1981 г. Художествената галерия – Смолян урежда традиционни есенни международни пленери по живопис. В периода 1981–1998 г. са проведени 18 пленера със 180 участници от 26 страни; всеки участник оставя най-малко две творби във фонда на галерията",GAL+", "+sl("50")+", "+sl("30")+NT('Годината 1981 е по историята на галерията и по '+sl("50")+' (Гайдаров, 1989). В текста на Вълко Гайдаров на '+DOMG+' пленерът „се провежда от 1980 г.“; в '+sl("30")+' (1986) художникът казва, че пленерите се провеждат от 5–6 години. Архивът предава и трите източника.')),
("1983","Трета самостоятелна изложба-живопис, открита в навечерието на 24 май 1983 в залата на Клуба на дейците на културата в Смолян; над 30 платна от последните две години",sl("21")+", "+sl("22")+", "+sl("23")+NT('По-късни статии наричат изложбата от 1987 „пета“, а тази от 1990 – „осма“. Архивът не унифицира номерацията.')+", "+DOMA+NT("По Domino: „1983 Смолян, Художествена галерия“; по статиите от 1983 г. изложбата е в залата на Клуба на дейците на културата.")),
("1983","Награда на Окръжния съвет за култура за изобразително изкуство за периода 1982–1983 (заедно с Александър Хайтов); обявена във връзка с 24 май",sl("20")),
("1983","Нова сграда на Окръжната художествена галерия в Смолян: седем зали, около 1000 кв. м. Обща художествена изложба „Родопа’83“ – над 600 творби и 50 000 посетители",sl("30")+", "+sl("50")+", "+sl("20")+NT('В '+sl("20")+' (24 май 1983) преместването в новия културен комплекс още е „предстоящо“; в '+sl("30")+' и '+sl("50")+' новата база е вече от 1983 г.')+", "+GAL+NT("По историята на галерията през 1983 г. тя се настанява в новата сграда (строена 1978–1984) със седем експозиционни зали с обща площ около 1300 кв. м; по "+sl("30")+" и "+sl("50")+" – около 1000 кв. м. Архивът предава и двете.")),
("1983","Първа самостоятелна изложба в Златоград; златоградски цикъл от девет картини",sl("27")),
("1984","Награден с орден „Кирил и Методий“ I ст.",sl("36")+", "+sl("44_1")+", "+fl("fam-1985-harakteristika","характеристика, семеен архив")),
("1984","Медал „40 години 9.IX.1944“",fl("fam-1985-harakteristika","характеристика, семеен архив")+NT('Медал с надписи „40 години“ и „Социалистическа България“ е запазен в семейния архив – вж. <a href="/otlichiya/">„Отличия“</a>.')),
("1984","Изложба с избрани творби от фонда на Окръжната художествена галерия – Смолян в галерия „Отечество“, бул. „Витоша“ 18, София, открита на 19 ноември 1984 от 17 часа",sl("29")),
("1985","Участва в представителна изложба на българско изкуство в Германия",DOMA),
("1985","Председател на Художествения съвет при групата на СБХ – Смолян",fl("fam-1985-harakteristika","характеристика, семеен архив")+NT("По служебната характеристика, която е без дата и е съставена не по-рано от 1985 г.; от коя година заема поста, не е посочено.")),
("1986","Самостоятелни изложби в Смолян (Художествена галерия) и в Стара Загора (Художествена галерия)",DOMA+NT("По списъка на самостоятелните изложби в Domino; в пресата от библиотеката засега няма материал за тях.")),
("1986","Първа самостоятелна акварелна изложба, открита на 18 юни 1986 в Мадан; около 40 творби",sl("32")+", "+sl("33")+", "+sl("35")),
("1986","Изложба „Акварел“ в Окръжната художествена галерия – Смолян, 10 юли – 10 август 1986",fl("fam-1986-bagri-narodna-kultura","Народна култура, 15 август 1986")+", "+sl("34")),
("1987","Награден с орден „Червено знаме на труда“",sl("44_1")),
("1987","Самостоятелна изложба в София, ул. „Раковски“ 125, юни 1987; по каталожния предговор на Елена Попова – 50 живописни платна",sl("41")+", "+sl("42")+", "+sl("44")+", "+sl("44_1")+", "+DOMA),
("1987","Пета самостоятелна живописна изложба, открита на 31 юли 1987 в Окръжната художествена галерия в Смолян, след показа в София",sl("44")+", "+sl("44_1")+NT('По '+sl("44")+' изложбата е с 50 маслени и 5 акварелни платна; по '+sl("44_1")+' – с 50 маслени и 12 акварела. Архивът не избира между двете версии. За номерацията „пета“ вж. бележката при 1983.')),
("1988","Самостоятелна изложба в галерия „Киклос“, Пафос, Кипър",sl("48")+", "+sl("120")+", "+sl("49")+", "+DOMA),
("1988","Първа самостоятелна изложба в Кипър – Пафос, открита от кмета Андреас Аталиотис по покана на кметството, около 30 платна; по формулировката „в края на миналата година“ в броя от 18 януари 1989 това е станало в края на 1988 г.",sl("49")+NT('Името на галерията „Киклос“ е по '+sl("48")+' и '+sl("120")+'; в '+sl("49")+' то не е посочено.')),
("1988","Самостоятелна изложба в Пазарджик – маслени платна, акварели и рисунки, част от тях рисувани в Амстердам и Толедо; рецензия на проф. д-р Атанас Божков („Отечествен глас“, 17 март 1988)",sl("46")+", "+sl("46_1")+", "+fl("fam-1988-bozhkov-slovo-pazardzhik","словото на Божков, семеен архив")+", "+DOMA+NT("По Domino: „1988 Пазарджик, Художествена галерия“.")),
("1989","25 години от първата изложба на смолянската галерия: фонд над 1500 творби; 90 дарения от български автори, 104 от чужди автори и 10 от частни лица; около 200 000 посетители за пет години и 60 изложби в новата сграда (1983–1989)",sl("50")+", "+sl("30")+NT('През май 1983 ('+sl("20")+') фондът е посочен като над 800 произведения – състояние към тази по-ранна дата, не противоречие.')),
("1990","Осма поред изложба-живопис в залата на Клуба на дейците на културата в Смолян (цикъл „Безсъници“ и други). В рецензията се споменава, че някои творби ще участват в изложба във Великобритания",sl("53")+", "+sl("54")+NT('По '+sl("53")+' изложбата е от 45 картини от последните две-три години, с пейзажи и от творческа командировка в Англия, Гърция и Кипър. Номерацията „осма“ е на източника; вж. бележката при 1983. Съобщението за Великобритания е предадено по статията, без друго потвърждение в този архив.')+", "+DOMA+NT("По Domino самостоятелната изложба в Смолян през 1990 г. е в Художествената галерия; по "+sl("53")+" и "+sl("54")+" – в залата на Клуба на дейците на културата. Domino посочва още за 1990 г. участие в представителни изложби в Англия и Гърция.")),
("1991","Галерия „Джон Кембъл“ представя десет платна на Гайдаров (английски цикъл) на международното изложение за съвременно изкуство „Арт’91“ в зала „Олимпия“, Лондон, 18–21 април 1991; художникът не заминава",sl("57")+NT('В '+sl("81")+' (1997) се говори за „самостоятелни“ изложби в Мадрид, Кипър и Лондон; по '+sl("57")+' в Лондон творбите са показани от галерия на международно изложение. Архивът предава и двете.')+", "+DOMA+NT("Domino: „1991 Лондон, VI международен панаир на изкуството“.")),
("1991","Изложби в Хетафе (каталог, октомври 1991) и Мадрид, Испания",sl("56")+", "+sl("60")+", "+sl("120")+", "+DOMA+NT("Domino посочва самостоятелна изложба „1991 Мадрид - Испания, галерия Хетафе“; по каталога "+sl("56")+" Хетафе (Getafe) е град край Мадрид, а не име на галерия. Архивът предава и двете.")),
("1992","Участва в представителна изложба на българско изкуство в Испания",DOMA),
("1993","Изложба в сградата на ДНА в София, открита на 6 юли 1993 от проф. д-р Атанас Божков – 18 маслени платна и 15 акварела; присъстват представители на Британския съвет и дипломати",sl("64")),
("1993","Самостоятелна изложба в София, галерия „М“",DOMA+NT("По списъка в Domino. Не е ясно дали това е изложбата в ДНА от "+sl("64")+" или друга; архивът ги предава поотделно.")),
("1993","Участва в изложбата „50 български художници“ в Токио",DOMA),
("1994","Самостоятелна изложба в Пловдив, Държавна художествена галерия",DOMA),
("1995","Самостоятелна изложба в София, галерия „Леседра“",DOMA+", "+sl("68")+", "+sl("82")+NT("По "+sl("68")+" (май 1995) изложбата е „в галерия „Леседра“ — Обединена българска банка, клон „Доверие““ и е единадесета самостоятелна; по "+sl("82")+" е „устроена от галерия „Леседра““ и е в салона на банка.")),
("1997","Юбилейна изложба за 60-годишнината в Смолян, ноември – 7 декември 1997: 31 платна от предвидените 50; открита със слово на д-р Марин Добрев, директор на ХГ – Стара Загора; поздравителен адрес от кмета на Смолян Костадин Чаталбашев",sl("80_1")+", "+sl("81")+NT('По '+sl("81")+' изложбата е в изложбената зала в КДК – Смолян и е „15-та самостоятелна“; по '+sl("80_1")+' е в зала „Петър Стайков“. Архивът не избира между двете. За номерацията вж. бележката при 1983.')+", "+DOMA),
("1998","Юбилейна изложба в галерията на СБХ на ул. „Шипка“ 6 в София, открита вечерта преди броя на „Дума“ от 11 февруари 1998 („снощи“); по №84 я представя приятелят му Светлин Русев. Пейзажи от Родопите, от пътуванията в чужбина и от морето",sl("82")+", "+sl("82_1")+", "+sl("84")+", "+DOMA+NT("Domino: „1998 София, галерия „Шипка“ 6“; там е цитирано и слово на Светлин Русев от откриването.")),
("1998","Самостоятелна изложба в София, галерия „Татиарт“",DOMA),
("1998","22 платна в галерия „Дисонанс“, 24 март 1998 – пейзажи от родопския край, Гърция и Англия",sl("84")),
("1998","Участва в национален пленер по живопис в Монтана",sl("86")),
("1998","Последният, 18-и есенен международен пленер по живопис на галерията в периода 1981–1998",GAL),
("1999","Самостоятелни изложби в Кипър – Пафос, галерия „Киклос“, и Ларнака, галерия „Киприаки Гоня“",DOMA),
("1999","35 години от създаването на Художествената галерия – Смолян",GAL+", "+DOMG+", "+fl("fam-1999-galeriya-35-godini","Отзвук, 13 декември 1999")),
("2000","Втора самостоятелна изложба в Кипър – Пафос, галерия „Киприаки Гоня“, 1–15 април 2000: 30 акварела с пейзажи от Кипър",sl("88")+", "+sl("89")+NT("По "+sl("89")+" галерия „Киприаки Гоня“ е в Пафос; по Domino (вж. 1999) – в Ларнака. "+sl("88")+" и "+sl("89")+" наричат изложбата втора в Кипър, след тази от „миналата година“; по "+sl("48")+", "+sl("49")+" и "+sl("120")+" изложба в Пафос има още през 1988 г. Архивът не избира между версиите.")),
("2000","Самостоятелна изложба в Пловдив, галерия „Дяков“",DOMA+", "+sl("100")+NT("По "+sl("100")+" (21 ноември 2001) „през последната година“ е гостувал в пловдивския артсалон „Дяков“.")),
("2000","Участва в коледната изложба „Малък формат“ в галерия „Александър“ – София, 19 декември 2000 – 14 януари 2001",sl("90")+", "+sl("91")+NT("По "+sl("90")+" участват 38 автори; по "+sl("91")+" – 40 автори с над 70 творби.")),
("2001","Самостоятелна изложба в зала „Петър Стайков“ (КДК) – Смолян, февруари 2001: 28 картини – пейзажи от Англия, Кипър и други страни и натюрморти; слово на изкуствоведката Светла Москова",sl("92")+", "+sl("93")+", "+sl("94")+NT("По "+sl("94")+" платната са „около тридесет“.")),
("2001","Самостоятелна изложба в София, галерия „Александър“",DOMA+", "+sl("95")+", "+sl("97")+NT("По "+sl("95")+" е открита на 16 май 2001 с 40 платна – маслени бои и акварел; по "+sl("97")+" я представя проф. Светлин Русев.")),
("2001","Самостоятелна изложба в Градската художествена галерия – Пловдив, ноември 2001",sl("100")+", "+sl("101")),
("2003","Самостоятелна изложба в София, галерия „Аполон и Меркурий“",DOMA),
("2003","Оттегля се от ръководството на галерията",sl("120")+", "+sl("128")+", "+GAL+NT("По "+sl("128")+" директор е до септември 2003 г.; в списъка на директорите след него е Дичо Капушев (2003–2005).")),
("2005","Самостоятелни изложби в Пловдив (галерия „Ромфея“) и в София (Народно събрание)",fl("fam-2008-katalog-tekstove","каталог „Вълко Гайдаров“, семеен архив")+", "+fl("fam-2005-katalog-orfey","каталог „Орфей“, 2005")+", "+sl("103")+", "+sl("108")+NT("Каталогът от 2005 г. посочва само изложбата в Народното събрание. По "+sl("103")+" тя се открива на 29 септември 2005 с 30 творби и е за 15 дни; по "+sl("108")+" през 2005 г. той излага в Народното събрание, в Девин и в Пловдив.")),
("2005","Колекция от негови картини в СПА хотел „Орфей“ в Девин; каталог „Избрани творби“ с 10 репродукции",fl("fam-2005-katalog-orfey","каталог, семеен архив")+", "+sl("103")+", "+sl("108")+NT("По "+sl("103")+" изложбата от 55 творби в СПА хотела в Девин се открива на 7 октомври 2005 от доц. д-р Марин Добрев; в интервюто "+sl("108")+" художникът казва, че едната сграда е изцяло с негови работи.")),
("2005","40 години от учредяването на групата на художниците в Смолян; спомен на Вълко Гайдаров в „Отзвук“",sl("104")),
("2006","Изложба в галерия „MAXIM“ в София, февруари 2006 – около тридесет пейзажа, сред тях и картини от Кипър",fl("fam-2006-duma-maxim","Дума, 7 февруари 2006")+", "+sl("108")+NT("Градът и месецът са по "+sl("108")+" („През февруари т.г. Галерия „Максим“ в София разтвори врати за него“); статията в „Дума“ не ги посочва.")),
("2006","Самостоятелна изложба в галерия „Петър Стайков“ – Смолян",fl("fam-2008-katalog-tekstove","каталог „Вълко Гайдаров“, семеен архив")+", "+sl("106")+", "+sl("107_1")+", "+sl("108")+NT("По "+sl("106")+" и "+sl("107_1")+" изложбата е в зала „Петър Стайков“ (КДК), открита в края на март 2006 като вернисаж „на чаша вино“, без официално слово; платна с маслени бои и акрил от последната година; до 14 април.")),
("2006","Публикува в „Отзвук“ (26–28 юни 2006) статията „Художествената галерия в Смолян – храм на изкуството и духовността“ – отговор на публикация за ревизия в галерията",sl("109")),
("2007","Самостоятелни изложби в Художествената галерия – Смолян и в Градската галерия – Девин",fl("fam-2008-katalog-tekstove","каталог „Вълко Гайдаров“, семеен архив")+", "+sl("111")+NT("По "+sl("111")+" изложбата в Художествената галерия – Смолян е 25-та самостоятелна, юбилейна, за 70-годишнината му, представена от изкуствоведа Марин Добрев. По "+sl("110")+" дотогава той има 24 самостоятелни изложби.")),
("2007","Златен плакет на Община Смолян – решение на Общинския съвет от 27 април 2007, връчен на 24 май 2007 в РДТ – Смолян",sl("110")+", "+sl("111")+", "+sl("113")),
("2008","Самостоятелна изложба в Националния център за изобразително изкуство „Шипка“ 6 – София",fl("fam-2008-katalog-tekstove","каталог „Вълко Гайдаров“, семеен архив")),
("2009","Умира на 7 февруари в София",sl("121")+", "+sl("120")),
("2009","Погребение на 9 февруари в Девин","по данни на семейството; "+sl("121")),
]
FILMS=[("2006","„Родопа планина и художникът“ – документален филм","https://youtu.be/43bSoKUvy8g"),("2008","Разговор с Вълко Гайдаров в ателието му в Смолян – ТВ Евроком България, 2.08.2008 (реж. Симона Маджарова)","https://youtu.be/CXpR4arbDiI")]
ev={}
def add(y,h,k):
    if y:ev.setdefault(y,[]).append((k,h))
for y,b,s in LIFE:add(y,f'<b>{E(b)}</b> <span class="meta">{s}</span>','life')
TL_SKIP=set()
for i in ITEMS:
    if yr(i) and i['id'] not in TL_SKIP:add(yr(i),f'<img src="{imgv("/img/s/"+i["id"]+"-1-700.webp")}" width="64" height="64" alt="Скан: {E(i["title"])}" loading="lazy"><a href="/presa/{i["id"]}/">{E(i["title"])}</a> <span class="meta">{E(i["publication"])}</span>','press')
for y,b,u in FILMS:add(y,f'<b>{E(b)}</b> <a href="{u}" target="_blank" rel="noopener">Гледай в YouTube</a>','film')
for a in PAINTINGS:
    if a['year']:add(str(a['year']),f'<img src="{ai(a,480)}" width="64" height="64" alt="Картина: {E(a["title"])}" loading="lazy"><a href="/kartini/{a["id"][1:]}/">{E(a["title"])}</a> <span class="meta">{E(tech_display(a))}</span>','art')
LBL={'life':'Живот','press':'Преса','art':'Картини','film':'Филм'}
_decnav='<nav class="jumps" aria-label="По десетилетия">'+''.join(f'<a href="#y{min(y for y in ev if int(y)//10*10==_d)}">{_d}–те</a>' for _d in sorted({int(y)//10*10 for y in ev}))+'</nav>'
tb='<h1>Хронология 1937–2009</h1><p class="sub">Биографични етапи (с № от справка 37/2026), публикации в пресата и филми. Новите факти от скановете на Регионална библиотека „Николай Вранчев“ – Смолян са добавени със връзка към съответната пресстраница. Където статиите се разминават, са дадени и двете версии, без архивът да избира между тях. Ордените и медалите са събрани на страница <a href="/otlichiya/">„Отличия“</a>.</p><div class="filters tl-filters" role="group" aria-label="Филтър"><button class="on" data-k="">Всички</button>'+''.join(f'<button data-k="{k}">{v}</button>' for k,v in LBL.items())+'</div>'+_decnav+'<div class="tl">'+''.join(f'<div class="yr" id="y{y}"><em>{y}</em>'+''.join(f'<div class="ev" data-k="{k}"><span class="t">{LBL[k]}</span><div>{h}</div></div>' for k,h in ev[y])+'</div>' for y in sorted(ev))+'</div>'
write('/hronologia/',shell('/hronologia/','Хронология на Вълко Гайдаров 1937–2009','Живот и творчество на Вълко Гайдаров по години: Девин (1937), Художествена академия (1964), ХГ – Смолян (уредник 1967, директор 1971–2003), изложби, 1937–2009.',tb,og='/img/og/home.jpg',ld=[PERSON,crumbs(('Начало','/'),('Хронология','/hronologia/'))],active='/hronologia/'),lastmod=src_lastmod('build.py','data/items.json'))

# ---------- biography (NEW BG) ----------
p396=art_by_id.get('p0396')
p396_fig=(f'<figure><a href="/kartini/0396/"><img src="{ai(p396,1000)}" width="{p396["w"]}" height="{p396["h"]}" alt="Портретна фотография на Вълко Гайдаров (семеен архив)"></a><figcaption>Вълко Гайдаров (1937–2009) · фотография от семейния архив</figcaption></figure>' if p396 else '')
biob=f'''<h1>Биография</h1><div class="bio-hero"><div class="text prose">
<h2>Девин и Художествената академия (1937–1964)</h2>
<p><b>Вълко Димитров Гайдаров</b> е роден на 27 януари 1937 г. в Девин ({sl("120")}, {DOMA}). През 1964 г. завършва специалност „Живопис“ във Висшия институт за изобразително изкуство „Николай Павлович“ (днес Национална художествена академия) в София, в класа на проф. Ненко Балкански ({sl("36")}, {sl("71")}, {sl("96")}, {sl("44_1")}, {sl("46_1")}).</p>
<h2>Художествена галерия – Смолян (1964–2003)</h2>
<p>След дипломирането си се завръща в Родопите и на 1 юли 1964 г. постъпва като уредник в отдел „Художествен“ на Родопския народен музей — основата на Художествената галерия в Смолян, чийто дългогодишен ръководител и директор остава до 22 септември 2003 г. ({GAL}, {sl("71")}, {sl("128")}, {sl("137")}). Под негово ръководство галерията се настанява в новата си сграда през 1983 г. и организира 18 международни есенни пленера по живопис (1981–1998) с участието на 180 художници от 26 страни.</p>
<p class="edit">{SBH_BG} Разминаванията в публикациите за длъжностите му (1964 vs. 1967 и 1971) са представени паралелно на страницата <a href="/galeriya-smolyan/">„Галерия Смолян“</a> и при 1964 г. в <a href="/hronologia/#y1964">хронологията</a>.</p>
<h2>Творчески свят: Родопите, акварелът и живописта</h2>
<p>Вълко Гайдаров е сред най-изявените майстори на родопския пейзаж в българската живопис. Наред с пейзажите от Родопите (Девин, Смолян, Широка лъка, Триград, Батак, Долен), той създава натюрморти, портрети и цикли от пътуванията си в Испания, Англия, Гърция и Кипър, като работи с еднаква сила в маслената живопис, акрила и акварела ({sl("46")}, {sl("53")}, {sl("88")}).</p>
<h2>Къде да видите творбите на живо</h2><div class="visit"><p>Оригинали на Вълко Гайдаров се показват на две места:</p><ul><li><b>Художествена галерия – Смолян</b> — изложена е една творба, „Нощ през прозореца с китара“ (вж. <a href="/galeriya-smolyan/">историята на галерията</a> и <a href="/kartini/galeriya-smolyan/">творбите от фонда ѝ в каталога</a>); останалите творби от фонда са в архив.</li><li><b>Спа хотел „Орфей“</b>, Девин — около 30 творби (изложбата през 2005 г., <a href="/presa/fam-2005-katalog-orfey/">каталог 2005</a>).</li></ul></div>
<h2>Последни години и признание</h2>
<p>Носител е на ордените „Кирил и Методий“ III и I ст. (1976, 1984), „Червено знаме на труда“ (1987), Златен плакет на Община Смолян (2007) и е обявен посмъртно за почетен гражданин на Девин (2012) — вж. <a href="/otlichiya/">„Отличия“</a>. Вълко Гайдаров умира на 7 февруари 2009 г. в София и е погребан на 9 февруари в родния си Девин ({sl("120")}, {sl("121")}).</p>
{feat_bio_bg}<p>Вижте още: <a href="/hronologia/">Пълна хронология 1937–2009 →</a> · <a href="/izlozhbi/">Изложби и колекции →</a> · <a href="/kritici/">Оценки на критиците →</a></p>
</div>{p396_fig}</div>'''
write('/biografiya/',shell('/biografiya/','Биография – Вълко Гайдаров (1937–2009)','Живот и творчески път на Вълко Гайдаров (Девин 1937 – София 2009): НХА при проф. Ненко Балкански (1964), ХГ – Смолян (1964–2003), изложби и отличия.',biob,og='/img/og/a-0396.jpg',ld=[PERSON,crumbs(('Начало','/'),('Биография','/biografiya/'))],active='/biografiya/'),[],lastmod=src_lastmod('build.py'))

# ---------- exhibitions & 90th anniversary 2027 (NEW BG) ----------
DSOLO=[('1969','Смолян, Художествена галерия',sl("2")),('1980','София, бул. „Руски“ 6 (януари–февруари)',sl("8")+', '+sl("15")),('1980','Смолян, Окръжна художествена галерия („Втора самостоятелна“)',sl("12")),('1980','Девин, салон на „Хидрострой“ (28 март)',sl("14")),('1983','Смолян, КДК („Трета самостоятелна“) · Златоград',sl("21")+', '+sl("27")),('1986','Смолян (ХГ) и Стара Загора (ХГ); Мадан (акварел, юни)',sl("32")+', '+DOMA),('1986','Смолян, ОХГ – изложба „Акварел“ (юли–август)',sl("34")),('1987','София, ул. „Раковски“ 125 (юни) · Смолян, ОХГ (юли)',sl("36")+', '+sl("44")),('1988','Пазарджик, ХГ · Пафос (Кипър), галерия „Киклос“',sl("46")+', '+sl("48")),('1990','Смолян, КДК („Осма изложба“ / цикъл „Безсъници“)',sl("53")+', '+sl("54")),('1991','Хетафе (край Мадрид) и Мадрид, Испания',sl("56")+', '+sl("60")),('1993','София, сграда на ДНА (юли) · галерия „М“',sl("64")+', '+DOMA),('1994','Пловдив, Държавна художествена галерия',DOMA),('1995','София, галерия „Леседра“ (май)',sl("68")+', '+DOMA),('1997','Смолян, юбилейна изложба за 60-годишнината (ноември–декември)',sl("80_1")+', '+sl("81")),('1998','София, СБХ на ул. „Шипка“ 6 · галерия „Татиарт“ · галерия „Дисонанс“',sl("82")+', '+sl("84")+', '+DOMA),('1999','Пафос (галерия „Киклос“) и Ларнака (галерия „Киприаки Гоня“), Кипър',DOMA),('2000','Пафос (Кипър), галерия „Киприаки Гоня“ (30 акварела) · Пловдив, галерия „Дяков“',sl("88")+', '+sl("100")),('2001','Смолян, зала „Петър Стайков“ (февруари) · София, галерия „Александър“ (май) · Пловдив, ГХГ (ноември)',sl("92")+', '+sl("95")+', '+sl("100")),('2003','София, галерия „Аполон и Меркурий“',DOMA),('2005','София (Народно събрание) · Пловдив („Ромфея“) · Девин (СПА хотел „Орфей“)',sl("103")+', '+fl("fam-2005-katalog-orfey","каталог 2005")),('2006','София, галерия „MAXIM“ (февруари) · Смолян, зала „Петър Стайков“ (март–април)',fl("fam-2006-duma-maxim","Дума 2006")+', '+sl("106")),('2007','Смолян, ХГ (юбилейна за 70-годишнината) · Девин, Градска галерия',sl("111")+', '+fl("fam-2008-katalog-tekstove","каталог 2008")),('2008','София, НЦИ „Шипка“ 6',fl("fam-2008-katalog-tekstove","каталог 2008"))]
DGRP=[('1974','Чехословакия – представителна изложба на българско изкуство',DOMA),('1975','Полша – представителна изложба на българско изкуство',DOMA),('1980','Търговище – Международен пленер за акварел „Никола Маринов“',fl("fam-1980-ralcheva-zhivopisen-svyat","публикация 1980")),('1985','Германия – представителна изложба на българско изкуство',DOMA),('1990','Англия и Гърция – представителни изложби',DOMA),('1991','Лондон, зала „Олимпия“ – международен панаир „Арт’91“ (галерия „Джон Кембъл“)',sl("57")+', '+DOMA),('1992','Испания – представителна изложба на българско изкуство',DOMA),('1993','Токио, Япония – „50 български художници“',DOMA),('1998','Монтана – национален пленер по живопис',sl("86"))]
exb=f'''<h1>Изложби и юбилей 2027</h1>
<section class="jubilee" id="jubilee-2027"><span class="kick">Предстояща годишнина · 27 януари 2027</span><h2>90 години от рождението на Вълко Гайдаров (1937–2009)</h2><p>На 27 януари 2027 г. се навършват 90 години от рождението на Вълко Гайдаров. Този дигитален архив събира на едно място запазените творби, пресата от {RANGE_TO} г. и документалните филми в подготовка за юбилейната година. Куратори, галерии, изследователи и притежатели на картини могат да пишат на <a href="mailto:{EMAIL}">{EMAIL}</a> за съвместни инициативи, уточняване на произведения и архивни материали.</p><a class="btn" href="/kartini/">Разгледай {NP} картини</a><a class="btn alt" href="mailto:{EMAIL}?subject={urllib.parse.quote('Запитване за юбилей 2027 – Вълко Гайдаров')}">Пиши на {EMAIL}</a><a class="btn alt" href="/za-arhiva/#kontakt">Контакти</a></section>
<div class="text prose">
<h2>Самостоятелни изложби (1969–2008)</h2>
<p class="meta">Списъкът обединява документираните самостоятелни изложби от пресата, каталозите и страницата на художника в <a href="/domino/">Domino Art Galleries</a>. Където има разминаване в зали или номерация, двете версии са запазени в <a href="/hronologia/">хронологията</a>.</p>
<ul class="exh-list">'''+''.join(f'<li><b><a href="/hronologia/#y{y}">{y}</a></b><span>{E(t)} <span class="meta">({src})</span></span></li>' for y,t,src in DSOLO)+'''</ul>
<h2>Представителни и международни изложби</h2>
<ul class="exh-list">'''+''.join(f'<li><b><a href="/hronologia/#y{y}">{y}</a></b><span>{E(t)} <span class="meta">({src})</span></span></li>' for y,t,src in DGRP)+'''</ul>
<h2>Музейни и частни колекции</h2>
<p>По данни от пресата и <a href="/domino/">Domino Art Galleries</a> творби на Вълко Гайдаров се съхраняват в Националната художествена галерия – София, художествените галерии в Смолян, Пловдив, Стара Загора, Пазарджик и Кюстендил, както и в частни колекции в България, Англия, Нидерландия, Кипър, САЩ, Япония и Германия.</p>
</div>'''
write('/izlozhbi/',shell('/izlozhbi/','Изложби и 90-годишен юбилей (2027) – Вълко Гайдаров','Самостоятелни и международни изложби на Вълко Гайдаров (1969–2008), музейни колекции и подготовка за 90-годишнината от рождението му (27 януари 2027).',exb,og='/img/og/home.jpg',ld=[crumbs(('Начало','/'),('Изложби','/izlozhbi/'))],active='/izlozhbi/'),[],lastmod=src_lastmod('build.py','data/domino-works.json'))

# ---------- films ----------
FILMD={"43bSoKUvy8g":{"title":"„Родопа планина и художникът“ – документален филм","dur":1553,"up":"2026-10-11","desc":"Документален филм за родопския художник Вълко Гайдаров (1937–2009), роден в Девин. В него художникът разказва за Родопите, занаята и любовта към зрителя. (По описанието на видеото в YouTube.)"},
"CXpR4arbDiI":{"title":"Вълко Гайдаров – художникът от Родопите (ТВ Евроком България)","dur":1370,"up":"2026-10-16","desc":"Телевизионен разговор с Вълко Гайдаров в ателието му в Смолян: за това какво прави художника, за вдъхновението, за Испания и за годините му в галерията; накрая художникът свири на китара и пее. Режисьор: Симона Маджарова. (По описанието на видеото в YouTube.)"}}
def fdur(sec):return f'{sec//60}:{sec%60:02d}'
os.makedirs(D+'img/films',exist_ok=True)
for f_ in os.listdir(R+'src/films'):
    if f_.endswith('.webp'):shutil.copy(R+'src/films/'+f_,D+'img/films/'+f_)
fcards='';fld=[crumbs(('Начало','/'),('Филми','/filmi/'))]
for y,b,u in FILMS:
    vid=u.rsplit('/',1)[1];fd=FILMD[vid]
    fcards+=f'<article class="film"><div class="meta">{y} · продължителност {fdur(fd["dur"])}</div><h2>{E(fd["title"])}</h2><div class="ytw"><a class="yt" href="{u}" data-yt="{vid}" data-title="{E(fd["title"])}" target="_blank" rel="noopener"><img src="{imgv("/img/films/"+vid+".webp")}" width="480" height="270" alt="Кадър от видеото „{E(fd["title"])}“" loading="lazy" decoding="async"><span class="play" aria-hidden="true">▶</span><span class="sr">Пусни видеото (YouTube, без бисквитки до натискане)</span></a></div><p>{E(fd["desc"])}</p><p class="meta">{E(b)} · <a href="{u}" target="_blank" rel="noopener">Отвори в YouTube ↗</a></p></article>'
    fld.append({"@context":"https://schema.org","@type":"VideoObject","name":fd["title"],"description":fd["desc"],"thumbnailUrl":SITE+imgv(f'/img/films/{vid}.webp'),"uploadDate":fd["up"]+"T00:00:00+03:00","duration":f'PT{fd["dur"]//60}M{fd["dur"]%60}S',"embedUrl":f'https://www.youtube-nocookie.com/embed/{vid}',"inLanguage":"bg","about":{"@id":PERSON_ID}})
fb='<h1>Филми</h1><p class="sub">Видеото се зарежда от YouTube (youtube-nocookie.com) едва след като натиснете картинката.</p><div class="films">'+fcards+'</div>'
write('/filmi/',shell('/filmi/','Филми за Вълко Гайдаров – документален филм и интервю','„Родопа планина и художникът“ (2006) и разговор с Вълко Гайдаров в ателието му в Смолян – ТВ Евроком България, 2008 – със вграден плейър.',fb,ld=fld,active='/filmi/'),[],lastmod=src_lastmod('build.py'))

# ---------- about + contact ----------
ab=f'''<h1>За архива и контакт</h1><div class="text prose"><h2>Благодарност</h2><p>Този архив се създава със съдействието на <b>{LIB}</b> (Културен комплекс, Смолян). Библиотеката предостави сканираните материали от пресата за Вълко Гайдаров – вестници, списания и каталози – по своята библиографска справка № 37/2026 „Художникът Вълко Гайдаров“ (1968–2026). Повечето картини и снимките са от семейния архив. „Мелнишки скали“ е от обява в Bazar.bg (частна собственост), ноември 2026.</p>
<h2 id="kontakt">Контакт и принос към архива</h2><p>Ако притежавате картина на Вълко Гайдаров, снимка от изложба, каталог, посвещение или спомен, или подготвяте изследване и публикация, можете да пишете директно на <a href="mailto:{EMAIL}"><b>{EMAIL}</b></a> или да се свържете с поддържащия архива Георги Гайдаров чрез официалните профили на архива: <a href="{FB_URL}" target="_blank" rel="noopener">Facebook (vulkoart) ↗</a> или <a href="{IG_URL}" target="_blank" rel="noopener">Instagram (@art_vulko) ↗</a>. Всяка предоставена информация за заглавие, техника, размери, година и колекция се добавя с изрично посочване на източника.</p>
<h2>Как да четете текстовете</h2><p>До всеки текст стоят сканираните страници в голям мащаб. Всички {len(items)} текста в пресата са преписани и сверени със сканирането; при съмнение меродавен остава оригиналният скан.</p>
<h2>Бележка за датите и длъжностите</h2><p>Вълко Гайдаров умира на 7 февруари 2009 г. в София; погребението е на 9 февруари в Девин. {SBH_BG} В Художествената галерия – Смолян той работи от основаването ѝ през 1964 г. — назначен е като уредник на 1 юли 1964 г. (по справка от личното досие, Община Смолян) и е дългогодишен директор до 22 септември 2003 г. Всички версии с източниците са събрани при 1964 г. в <a href="/hronologia/#y1964">хронологията</a> и на страницата <a href="/galeriya-smolyan/">Галерия Смолян</a>. <b>Оригиналните творби не се продават</b>; на страницата <a href="/printove/">Музейни принтове</a> са представени само лимитирани номерирани репродукции за поддръжка на архива.</p>
<h2>Раздели на архива</h2><ul>
<li><a href="/kartini/">Картини</a> ({NP} творби) и <a href="/arhivni-snimki/">Архивни снимки</a></li>
<li><a href="/biografiya/">Биография</a> · <a href="/hronologia/">Хронология 1937–2009</a> · <a href="/izlozhbi/">Изложби и юбилей 2027</a></li>
<li><a href="/presa/">Преса ({len(items)} материала)</a> · <a href="/kritici/">Критици</a> · <a href="/filmi/">Филми</a></li>
<li><a href="/galeriya-smolyan/">Художествена галерия – Смолян</a> · <a href="/otlichiya/">Отличия</a> · <a href="/kolekciya/">От колекцията на Вълко</a> · <a href="/domino/">Domino Art Galleries</a></li>
</ul>
<h2>Други източници и предстои</h2><p>Освен материалите от библиотеката архивът ползва историята на галерията на сайта на Художествена галерия – Смолян (<a href="https://artgallery-smolyan.com/istoriya/" target="_blank" rel="noopener">artgallery-smolyan.com/istoriya</a>) и страниците на Domino Art Galleries (<a href="{DOMAU}" target="_blank" rel="noopener">страница на художника</a>, <a href="{DOMGU}" target="_blank" rel="noopener">страница на галерията</a>; MCP достъп за AI агенти и изследователи: <a href="/mcp/">/mcp/</a>). Библиографската справка № 37/2026 обхваща периода 1968–2026 г.; очакват се материали от Държавен архив – Смолян и допълнително сканиране на семейния архив.</p></div>'''+collectors_call_bg
write('/za-arhiva/',shell('/za-arhiva/','За архива и контакт – Вълко Гайдаров','Архивът на Вълко Гайдаров: благодарност към РБ „Николай Вранчев“ – Смолян, контакт за колекционери и изследователи, източници и методология.',ab,ld=[crumbs(('Начало','/'),('За архива','/za-arhiva/'))],active='/za-arhiva/'),[],lastmod=src_lastmod('build.py'))

# ---------- kritici ----------
KQ=json.load(open(S+'data/kritici.json'))
def kq_src(it):return 'Семеен архив' if it.get('collection')=='family' else 'скан: РБ „Николай Вранчев“ – Смолян'
def _sur(n):return n.split()[-1]
_ga={}
for q in KQ:_ga.setdefault(q['author'],[]).append(q)
kb='<h1>Критици</h1><p class="sub">Оценки за творчеството на Вълко Гайдаров – дословни цитати от подписани текстове в пресата, преписани и сверени със скановете от Регионална библиотека „Николай Вранчев“ – Смолян и от семейния архив. Авторите са подредени по азбучен ред на фамилията, а текстовете на всеки автор – по дата.</p><div class="text prose">'
nq=0
_KTR=dict(zip('абвгдежзийклмнопрстуфхцчшщъьюя',['a','b','v','g','d','e','zh','z','i','y','k','l','m','n','o','p','r','s','t','u','f','h','ts','ch','sh','sht','a','y','yu','ya']))
def _kslug(s):
    out=''.join(_KTR.get(c.lower(),c.lower()) for c in s)
    return re.sub(r'[^a-z0-9]+','-',out).strip('-')
kb+=f'<section class="crit-first" id="bozhkov"><h2>Проф. д-р Атанас Божков</h2>{keyquote_bg()}'
for q in sorted(_ga.get(BOZ,[]),key=lambda q:datekey(byid[q['id']])):
    it=byid[q['id']];nq+=1
    kb+=f'<blockquote>„{E(q["quote"])}“</blockquote><p class="meta">{E(q["publication"])} · {E(q["date"])} · <a href="/presa/{it["id"]}/">{E(it["title"])}</a> · {kq_src(it)}</p>'
kb+='<h3>Документ от семейния архив</h3><p><a href="/presa/fam-1988-bozhkov-slovo-pazardzhik/"><b>„Слово при откриването на самостоятелната изложба в Пазарджик, 1988“</b></a> – напечатан текст на 2 страници с ръкописна бележка, пълен препис и скан. Части от словото са публикувани в „Отечествен глас“ (17.03.1988) и в „Родопски устрем“ (6.05.1988).</p>'
kb+='<h3>Текстовете му в архива</h3><ul>'+''.join(f'<li><a href="/presa/{x}/">„{E(byid[x]["title"])}“</a> – {E(byid[x]["publication"])} · пълен текст и скан</li>' for x in BOZ_TEXTS if x in byid)+'</ul></section><h2 class="crit-rest">Критици по азбучен ред</h2>'
_cl={}
for _a in sorted([a_ for a_ in _ga if a_!=BOZ],key=lambda a:(_sur(a),a)):_cl.setdefault(_sur(_a)[0].upper(),_a)
kb+='<nav class="jumps" aria-label="Критици по букви">'+''.join(f'<a href="#{_kslug(_a)}">{E(_l)}</a>' for _l,_a in sorted(_cl.items()))+'</nav>'
for au in sorted([a_ for a_ in _ga if a_!=BOZ],key=lambda a:(_sur(a),a)):
    qs=sorted(_ga[au],key=lambda q:datekey(byid[q['id']]))
    role=next((q['role'] for q in qs if q.get('role')),'')
    kb+=f'<h2 id="{_kslug(au)}">{E(au)}</h2>'+(f'<p class="meta">{E(role)}</p>' if role else '')
    for q in qs:
        it=byid[q['id']];nq+=1
        kb+=f'<blockquote>„{E(q["quote"])}“</blockquote><p class="meta">{E(q["publication"])} · {E(q["date"])} · <a href="/presa/{it["id"]}/">{E(it["title"])}</a> · {kq_src(it)}</p>'
kb+='</div>'
write('/kritici/',shell('/kritici/','Критиците за Вълко Гайдаров – цитати от пресата',f'{nq} дословни цитата от {len(_ga)} автори за живописта на Вълко Гайдаров, с връзки към сканираните публикации от Регионална библиотека „Николай Вранчев“ – Смолян.',kb,ld=[crumbs(('Начало','/'),('Критици','/kritici/'))],active='/kritici/'),[],lastmod=src_lastmod('data/kritici.json','build.py'))
print('kritici',len(_ga),'authors',nq,'quotes')

# ---------- archive photos (B/W photos of works not otherwise preserved + portrait 0396) ----------
ARHP=[('haiduti-1969',1603,2265),('haiduti-1969-grab',1459,2022),('vulko-pred-kompoziciya',2560,1920),('hg-invite-1987',650,512),('hg-old-gallery',1600,901),('hg-opening-group',1600,901),('hg-opening-students',1600,901),('hg-poster-2006-a',901,1600),('hg-poster-2006-b',901,1600),('hg-poster-2017',1617,2400),('hg-smolyan-suzdal-broshura',805,1670),
('da-f1489-ae17-l1-1',1684,2400),('da-f1489-ae17-l1-2',1684,2400),('da-f1489-ae17-l1-3',1672,2400),('da-f1489-ae17-l1-4',1705,2392),('da-f1489-ae17-l1-5',1675,2376),('da-f1489-ae17-l6',2400,855),('da-f1489-ae17-l21',2400,1198),('da-f1489-ae17-l22',2400,1173),('da-f1489-ae30-l1',2400,1522),('da-f1489-ae33-l2',2400,2260),('da-f1489-ae35-l4',1670,2301),('da-f1489-ae35-l5',1674,2296),('da-f1528-ae15-l53',1670,2400),('da-f1528-ae15-l54',1670,2400),
('da-f1489-ae8-l1',1585,2400),('da-f1489-ae8-l8',1568,2400),('da-f1489-ae8-l9',1583,2400),('da-f1489-ae8-l10',1560,2400),('da-f1489-ae8-l14',1548,2400),('da-f1489-ae8-l15',1492,2400),('da-f1489-ae8-l18',1576,2400),('da-f1489-ae8-l19',1573,2400),('da-f1489-ae8-l20',1599,2400),('da-f1489-ae8-l21',1603,2400),('da-f1489-ae8-l22',1569,2400),('da-f1489-ae8-l23',1587,2400),('da-f1489-ae8-l24',1593,2400),('da-f1489-ae8-l25',1585,2400),('da-f1489-ae8-l26',1584,2400),('da-f1489-ae8-l27',1600,2400),('da-f1489-ae15-l1',1559,2400),('da-f1489-ae15-l2',1577,2400),('da-f1489-ae15-l4',1531,2400),('da-f1489-ae15-l5',1525,2400),('da-f1489-ae15-l6',1523,2400),('da-f1489-ae15-l7',1503,2400)]
def arhfig(k,cap,alt,lazy=True,grp='arh'):
    w,h=next((w,h) for k_,w,h in ARHP if k_==k)
    return f'<figure class="arhf"><a class="pg" href="{imgv("/img/arh/"+k+"-full.webp")}" data-vz data-grp="{grp}" data-full="{imgv("/img/arh/"+k+"-full.webp")}" data-cap="{E(alt)}"><img src="{imgv("/img/arh/"+k+"-900.webp")}" width="{w}" height="{h}" alt="{E(alt)}" {"loading=lazy" if lazy else ""} decoding="async"></a><figcaption>{cap}</figcaption></figure>'
ARH_BG=[('haiduti-1969','<b>„Хайдути“</b>, 1969. Фигурална композиция. Запазена е само на тази черно-бяла снимка от семейния архив; техниката и размерът не са известни.','Композиция „Хайдути“ от Вълко Гайдаров, 1969 – черно-бяла снимка от семейния архив'),
('haiduti-1969-grab','Гърбът на снимката: „Композиция „Хайдути“ В. Гайдаров 1969 г.“ Числата, дописани с химикал и молив, не са разчетени като дата и не са използвани.','Гърбът на снимката с надпис „Композиция „Хайдути“ В. Гайдаров 1969 г.“'),
('vulko-pred-kompoziciya','Вълко Гайдаров с четка в ръка пред голяма фигурална композиция с хайдути. Снимка от семейния архив; годината не е отбелязана и не е установено дали това е същата композиция.','Вълко Гайдаров с четка в ръка пред фигурална композиция с хайдути – снимка от семейния архив'),
('hg-old-gallery','<b>Изложба в старата галерия – Смолян.</b> Вълко Гайдаров чете слово при откриване. Източник: Художествена галерия – Смолян.','Вълко Гайдаров чете слово при откриване на изложба в старата галерия – Смолян'),
('hg-opening-group','Вълко Гайдаров (вторият отляво) при откриване на изложба в Художествена галерия – Смолян. Източник: Художествена галерия – Смолян.','Вълко Гайдаров при откриване на изложба в Художествена галерия – Смолян'),
('hg-opening-students','Вълко Гайдаров разговаря с ученици в изложбената зала. Източник: Художествена галерия – Смолян.','Вълко Гайдаров разговаря с ученици в залата на Художествена галерия – Смолян'),
('hg-invite-1987','<b>Покана за самостоятелна изложба живопис на Вълко Гайдаров</b> – откриване 31 юли 1987 г., 18 часа, Зала на Окръжна художествена галерия – Смолян. Източник: Художествена галерия – Смолян.','Покана за самостоятелна изложба живопис на Вълко Гайдаров, 31 юли 1987 г., Смолян'),
('hg-poster-2006-a','<b>Плакат (вариант I)</b> – Изложба живопис, Вълко Гайдаров, 28 март – 14 април 2006 г., зала „Петър Стайков“ – Смолян. Източник: Художествена галерия – Смолян.','Плакат за изложба живопис на Вълко Гайдаров, 28 март – 14 април 2006 г., зала „Петър Стайков“'),
('hg-poster-2006-b','<b>Плакат (вариант II)</b> – Изложба живопис, Вълко Гайдаров, 28 март – 14 април 2006 г., зала „Петър Стайков“ – Смолян. Източник: Художествена галерия – Смолян.','Втори плакат за изложба живопис на Вълко Гайдаров, 28 март – 14 април 2006 г., Смолян'),
('hg-poster-2017','<b>Юбилеен плакат „80 години от рождението на художника“</b> – откриване 9 ноември 2017 г., зала № 6, Художествена галерия – Смолян. Източник: Художествена галерия – Смолян.','Плакат за юбилейна изложба „80 години от рождението на Вълко Гайдаров“, 9 ноември 2017 г., ХГ – Смолян'),
('hg-smolyan-suzdal-broshura','<b>Дипляна на Окръжна художествена галерия – Смолян</b> с репродукция на „Суздал“ (<a href="/kartini/0270/">№ 0270</a>) и текст на немски език, подписан от Вълко Гайдаров. Източник: РБ „Николай Вранчев“ – Смолян.','Дипляна на ОХГ – Смолян с „Суздал“ и текст от Вълко Гайдаров'),
('da-f1489-ae17-l1-1','<b>Каталог „РОДОПА ’83“ (корица)</b> – Пета обща художествена изложба. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 17, л. 1.</i>','Корица на каталог Пета ОХИ „РОДОПА ’83“ – Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 17, л. 1'),
('da-f1489-ae17-l1-2','<b>Каталог „РОДОПА ’83“ (заглавна страница)</b> – Пета обща художествена изложба, откриване 15 юли 1983 г., Окръжна художествена галерия – Смолян. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 17, л. 1.</i>','Заглавна страница на каталог „РОДОПА ’83“, 15 юли 1983 г. – ДА – Смолян, ф. 1489, оп. 1, а.е. 17, л. 1'),
('da-f1489-ae17-l1-3','<b>Жури на „РОДОПА ’83“</b> – председател нар. худ. проф. Светлин Русев; Вълко Гайдаров – член на журито. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 17, л. 1.</i>','Жури на „РОДОПА ’83“ с участие на Вълко Гайдаров – ДА – Смолян, ф. 1489, оп. 1, а.е. 17, л. 1'),
('da-f1489-ae17-l1-4','<b>Каталог „РОДОПА ’83“, стр. 7</b> – Вълко Гайдаров: „Зима в Смолян“, „Родопски пейзаж“, „Родопско момиче“. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 17, л. 1.</i>','Каталог „РОДОПА ’83“, стр. 7 с творбите на Вълко Гайдаров – ДА – Смолян, ф. 1489, оп. 1, а.е. 17, л. 1'),
('da-f1489-ae17-l1-5','<b>Каталог „РОДОПА ’83“</b> – допълнителна страница от каталога. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 17, л. 1.</i>','Допълнителна страница от каталог „РОДОПА ’83“ – ДА – Смолян, ф. 1489, оп. 1, а.е. 17, л. 1'),
('da-f1489-ae17-l6','<b>Покана: IV международен пленер „Смолян ’84“</b> – 20 октомври 1984 г., 18:00 ч. Участник № 4: Вълко Гайдаров (НРБ) сред 16 художници. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 17, л. 6.</i>','Покана за изложба живопис IV международен пленер „Смолян ’84“, 20 октомври 1984 г. – ДА – Смолян, ф. 1489, оп. 1, а.е. 17, л. 6'),
('da-f1489-ae17-l21','<b>Каталог „Избрани творби“ на ОХГ – Смолян</b> – корица и списък живопис № 35–60, скулптура № 1–9. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 17, л. 21.</i>','Каталог „Избрани творби“ на ОХГ – Смолян, корица – ДА – Смолян, ф. 1489, оп. 1, а.е. 17, л. 21'),
('da-f1489-ae17-l22','<b>Каталог „Избрани творби“ на ОХГ – Смолян</b> – уводен текст (галерията от 1964 г., нова база от 1983 г., 1000 кв. м) и списък живопис № 1–34, вкл. № 17 Вълко Гайдаров – „Суздал“ (м. б., платно, 100×100). <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 17, л. 22.</i>','Каталог „Избрани творби“ на ОХГ – Смолян, увод и списък с Вълко Гайдаров – ДА – Смолян, ф. 1489, оп. 1, а.е. 17, л. 22'),
('da-f1489-ae30-l1','<b>Брошура/каталожен лист „Зима в Смолян“</b> – ОХГ – Смолян, цветна репродукция на „Зима в Смолян“ (<a href="/kartini/9107/">№ 9107</a>), м. б. (цена 0,25 лв., № 616086 А; без дата на изданието). <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 30, л. 1.</i>','Брошура на ОХГ – Смолян с репродукция „Зима в Смолян“ от Вълко Гайдаров – ДА – Смолян, ф. 1489, оп. 1, а.е. 30, л. 1'),
('da-f1489-ae33-l2','<b>Плакат на английски език „PAINTINGS BY VALKO GAIDAROV“</b> с репродукция на планински пейзаж (без посочени дата и място върху плаката). <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 33, л. 2.</i>','Плакат „PAINTINGS BY VALKO GAIDAROV“ – Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 33, л. 2'),
('da-f1489-ae35-l4','<b>Складова разписка, 17.XI.1967 г.</b> – доставчик СБХ чрез Вълко Гайдаров (фактура № 2023 от 12.XI.1967 г.): 4 картини за фонда на галерията, сред които „Женски портрет“ от В. Гайдаров (300 лв.). <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 35, л. 4.</i>','Складова разписка от 17.XI.1967 г. за постъпване на 4 картини чрез Вълко Гайдаров – ДА – Смолян, ф. 1489, оп. 1, а.е. 35, л. 4'),
('da-f1489-ae35-l5','<b>Складова разписка</b> (без попълнена дата; доставчик Вълко Гайдаров, фактура № 697): „Плакат за самостоятелна изложба — 1964 г.“. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 35, л. 5.</i>','Складова разписка за плакат за самостоятелна изложба 1964 г., доставчик Вълко Гайдаров – ДА – Смолян, ф. 1489, оп. 1, а.е. 35, л. 5'),
('da-f1528-ae15-l53','<b>Слово на Вълко Гайдаров за Петър Стайков (стр. 1)</b> – машинопис, откриване на ретроспективна изложба на 4 декември 1996 г. в зала „Петър Стайков“ при КДК – Смолян (34 творби). <i>Държавен архив – Смолян, ф. 1528, оп. 1, а.е. 15, л. 53.</i>','Машинописно слово на Вълко Гайдаров за Петър Стайков, 4 декември 1996 г., стр. 1 – ДА – Смолян, ф. 1528, оп. 1, а.е. 15, л. 53'),
('da-f1528-ae15-l54','<b>Слово на Вълко Гайдаров за Петър Стайков (стр. 2, край)</b> – с машинен подписен блок „Вълко Гайдаров / Директор на Художествена галерия / Смолян“. <i>Държавен архив – Смолян, ф. 1528, оп. 1, а.е. 15, л. 54.</i>','Машинописно слово на Вълко Гайдаров за Петър Стайков, 4 декември 1996 г., стр. 2 – ДА – Смолян, ф. 1528, оп. 1, а.е. 15, л. 54')]
p396_arhf=(f'<figure class="arhf"><a class="pg" href="{ai(p396,"full")}" data-vz data-grp="arh" data-full="{ai(p396,"full")}" data-cap="Вълко Гайдаров – портретна фотография"><img src="{ai(p396,1000)}" width="{p396["w"]}" height="{p396["h"]}" alt="Снимка на художника Вълко Гайдаров от семейния архив" loading="lazy" decoding="async"></a><figcaption>Портретна фотография на Вълко Гайдаров. Снимка от семейния архив (<a href="/kartini/0396/">страница на снимката</a>).</figcaption></figure>' if p396 else '')
_arh_groups=[('arh-fam','Семеен архив',[e for e in ARH_BG if not e[0].startswith(('hg-','da-'))]),('arh-hg','Художествена галерия – Смолян',[e for e in ARH_BG if e[0].startswith('hg-')]),('arh-da','Държавен архив – Смолян',[e for e in ARH_BG if e[0].startswith('da-')])]
_arhnav='<nav class="jumps" aria-label="Групи по източник">'+''.join(f'<a href="#{_gid}">{E(_gn)} ({len(_ge)})</a>' for _gid,_gn,_ge in _arh_groups if _ge)+'</nav>'
_arbgroups=''
for _gid,_gn,_ge in _arh_groups:
    if not _ge:continue
    _arbgroups+=f'<h2 id="{_gid}">{E(_gn)}</h2><div class="arhg">'+''.join(arhfig(k,c,a,lazy=True) for k,c,a in _ge)
    if _gid=='arh-fam':_arbgroups+=p396_arhf
    _arbgroups+='</div>'
arb='<h1>Архивни снимки, покани и плакати</h1><p class="sub">Фотографии на художника, изложбени покани, каталози, плакати и архивни документи от семейния архив, Художествена галерия – Смолян и Държавен архив – Смолян. Натиснете изображение за голям мащаб.</p>'+_arhnav+_arbgroups+'<p class="credit">Източници: <b>Семеен архив</b>, <b>Художествена галерия – Смолян</b>, <b>Държавен архив – Смолян</b> и <b>РБ „Николай Вранчев“ – Смолян</b>. Вижте и <a href="/galeriya-smolyan/#da-smolyan">22 документа от Държавен архив – Смолян за историята на галерията →</a></p>'
write('/arhivni-snimki/',shell('/arhivni-snimki/','Архивни снимки – творби и фотографии на Вълко Гайдаров','Черно-бели снимки от семейния архив на творби на Вълко Гайдаров, които не са запазени по друг начин: композицията „Хайдути“ (1969) и портретна фотография.',arb,og='/img/og/home.jpg',ld=[crumbs(('Начало','/'),('Архивни снимки','/arhivni-snimki/'))],active='/arhivni-snimki/'),[SITE+imgv('/img/arh/haiduti-1969-full.webp')],lastmod=src_lastmod('build.py'))

# ---------- awards (otlichiya) ----------
import json as _j
OTL_DIM=_j.load(open(S+'data/otl-dims.json'))
def otlfig(k,cap,alt):
    w,h=OTL_DIM[k]
    return f'<figure class="arhf"><a class="pg" href="{imgv("/img/otl/medal-"+k+"-full.webp")}" data-vz data-grp="otl" data-full="{imgv("/img/otl/medal-"+k+"-full.webp")}" data-cap="{E(alt)}"><img src="{imgv("/img/otl/medal-"+k+"-900.webp")}" width="{w}" height="{h}" alt="{E(alt)}" loading="lazy" decoding="async"></a><figcaption>{cap}</figcaption></figure>'
OTL_BG=[('05','Медал с надписи <b>„40 години“</b> и <b>„Социалистическа България“</b>, с лента в националните цветове.','Медал с надписи „40 години“ и „Социалистическа България“ с трицветна лента, в кутия'),
('06','Медал с надпис <b>„За постигнати успехи в художественото творчество“</b>. Снимана е само тази страна.','Медал с надпис „За постигнати успехи в художественото творчество“, в кутия'),
('07','Медал с надпис <b>„Окръжен съвет за култура Смолян“</b>.','Медал с надпис „Окръжен съвет за култура Смолян“'),
('09','Медал с надпис <b>„Окръжен съвет за култура Смолян“</b> – втори екземпляр, в розова кутия.','Медал с надпис „Окръжен съвет за култура Смолян“ в розова кутия'),
('12','Медал с надпис <b>„Окръжен съвет за изкуство и култура Смолян“</b>.','Медал с надпис „Окръжен съвет за изкуство и култура Смолян“'),
('08','Медал <b>„1100 години от смъртта на Методий 885–1985“</b>, с образа на св. Методий.','Медал „1100 години от смъртта на Методий 885–1985“ с образа на св. Методий, в кутия'),
('11','Медал <b>„Никола Маринов 1879–1948“</b>.','Медал „Никола Маринов 1879–1948“ в червена кутия'),
('10','Позлатен плакет с емблема и зелена лента. Надписът е частично закрит от лентата и не е разчетен.','Позлатен плакет с емблема и зелена лента, в кутия')]
def _src(*x):return ' · '.join(x)
otb='<h1>Отличия</h1><p class="sub">Отличията на Вълко Гайдаров според документите в архива и медалите и плакетите, запазени в семейния архив. Всеки медал е назован само по надписа си; година е посочена само там, където е документирана.</p>'
otb+='<div class="text prose"><h2>По документите</h2><ul>'
otb+='<li><b>Отличник на Комитета за култура</b> – 1974 · '+fl("fam-1985-harakteristika","служебна характеристика")+'</li>'
otb+='<li><b>Орден „Кирил и Методий“ III ст.</b> – 1976 · '+_src(sl("36"),sl("44_1"),fl("fam-1985-harakteristika","характеристика"))+'</li>'
otb+='<li><b>Награда на Окръжния съвет за култура за изобразително изкуство</b> за 1982–1983 (заедно с Александър Хайтов) · '+sl("20")+'</li>'
otb+='<li><b>Орден „Кирил и Методий“ I ст.</b> – 1984 · '+_src(sl("36"),sl("44_1"),fl("fam-1985-harakteristika","характеристика"))+'</li>'
otb+='<li><b>Медал „40 години 9.IX.1944“</b> – 1984 · '+fl("fam-1985-harakteristika","характеристика")+'</li>'
otb+='<li><b>Орден „Червено знаме на труда“</b> – 1987 · '+sl("44_1")+'</li>'
otb+='<li><b>Златен плакет на Община Смолян</b> – 2007 · решение на Общинския съвет от 27 април 2007, връчен на 24 май 2007 · '+sl('110')+', '+sl('111')+', '+sl('113')+'</li>'
otb+='<li><b>Почетен гражданин на Девин</b> (посмъртно) – 2012 · по справка № 37/2026 (№ 130–132; статиите още не са сканирани)</li></ul>'
otb+='<h2>Медали и плакети в семейния архив</h2><p>Годините и поводите на връчване не са отбелязани върху тях и не са посочени тук.</p></div><div class="arhg">'+''.join(otlfig(k,c,a) for k,c,a in OTL_BG)+'</div>'
otb+='<p class="credit">Снимки: <b>Семеен архив</b>.</p>'
write('/otlichiya/',shell('/otlichiya/','Отличия – ордени, медали и плакети на Вълко Гайдаров','Отличията на Вълко Гайдаров по документите – ордени „Кирил и Методий“ III и I ст., „Червено знаме на труда“, медал „40 години 9.IX.1944“ – и медалите от семейния архив.',otb,og='/img/og/otlichiya.jpg',ld=[crumbs(('Начало','/'),('Биография','/biografiya/'),('Отличия','/otlichiya/'))],active='/otlichiya/'),[SITE+imgv('/img/otl/medal-08-full.webp')],lastmod=src_lastmod('data/otl-dims.json','build.py'))

# ---------- from Vulko's collection (works by other artists) ----------
KOLCAP_BG='<p><b>Вл. Рилски</b>, художник от Девин.</p><p>Пейзаж: къщи с червени покриви в подножието на планински склон, дървена постройка на колове и мост над каменисто речно корито. Снимка на картината в рамка.</p><p>Подпис долу вдясно: „Вл. Рилски“. Заглавието, годината, техниката и размерът не са известни.</p><p><b>Творбата не е от Вълко Гайдаров</b> – тя е от неговата колекция.</p><p class="meta">Източник: Семеен архив</p>'
KOLALT_BG='Пейзаж с къщи с червени покриви под планински склон и мост над каменисто речно корито – картина от Вл. Рилски в рамка, от колекцията на Вълко Гайдаров'
def kolfig(cap,alt):
    return f'<figure class="kolf"><a class="pg" href="{imgv("/img/kol/rilski-1-full.webp")}" data-vz data-grp="kol" data-full="{imgv("/img/kol/rilski-1-full.webp")}" data-cap="{E(alt)}"><img src="{imgv("/img/kol/rilski-1-900.webp")}" srcset="{imgv("/img/kol/rilski-1-900.webp")} 900w,{imgv("/img/kol/rilski-1-full.webp")} 2400w" sizes="(max-width:900px) 92vw,760px" width="900" height="719" alt="{E(alt)}" fetchpriority="high" decoding="async"></a><figcaption>{cap}</figcaption></figure>'
kolb='<h1>От колекцията на Вълко</h1><p class="sub">Творби на други художници, които Вълко Гайдаров е притежавал. Те не са негови и не са включени в галерията с неговите картини.</p>'+kolfig(KOLCAP_BG,KOLALT_BG)+'<p class="more"><a href="/kartini/">Картините на Вълко Гайдаров →</a></p>'
write('/kolekciya/',shell('/kolekciya/','От колекцията на Вълко – творби на други художници','Творби на други художници от колекцията на Вълко Гайдаров: пейзаж от Вл. Рилски, художник от Девин. Семеен архив.',kolb,og='/img/og/kol-rilski-1.jpg',ld=[crumbs(('Начало','/'),('От колекцията на Вълко','/kolekciya/'))],active='/kolekciya/'),[SITE+imgv('/img/kol/rilski-1-full.webp')],lastmod=src_lastmod('build.py'))

# ---------- galeriya smolyan ----------
FBA='https://www.facebook.com/media/set/?set=a.3221739204587144&amp;type=3'
gb=f'''<h1>Художествена галерия – Смолян</h1><p class="sub">Галерията, с която е свързан целият живот на Вълко Гайдаров – от основаването ѝ през 1964 г. до 2003 г. Текстът следва историята на галерията на нейния сайт и текста на Вълко Гайдаров в Domino Art Galleries; цитатите са дословни.</p><div class="text prose">
<h2>Основаване – 1964</h2><p>По историята на галерията през 1964 г. „по решение на ОК – (Окръжен комитет на партията) е открит нов културен институт в окръга, който за това време е „Постоянна художествена галерия“ – част от общата експозиция на Историческия музей“. Галерията се помещава в новата постройка на читалище „Христо Ботев“ в Смолян; първата изложба е същата година. Вълко Гайдаров, завършил Художествената академия през 1964 г., работи в галерията от основаването ѝ. <span class="meta">{GAL}, {DOMA}</span></p>
<h2>Окръжна художествена галерия – 1967</h2><p>„Една мечта е вече реалност – на 4 юни при тържествена обстановка бе открита Окръжна художествена галерия. Нейният уредник - художникът Вълко Гайдаров дава сведения за нея.“ В единствения салон са изложени 35 живописни творби и 2 скулптури. Още тогава уредникът казва, че е нужна по-подходяща сграда, защото останалите 124 творби от фонда не могат да бъдат показани. <span class="meta">{GAL}</span></p>
<h2>Директор – 1971–2003</h2><p>В списъка на директорите на галерията: „Вълко Гайдаров – 1971 г. – 2003 г.“; след него са Дичо Капушев (2003–2005), Здравко Палазов (2005–2012) и Иван Пеев (от 2012). През 1971 г. галерията се обособява като самостоятелна институция. През 1975 г. тя издава каталог в тираж 5000 с текст от Вълко Гайдаров, директор на галерията. <span class="meta">{GAL}, {sl("71")}, {sl("137")}, {sl("16")}, {sl("20")}</span></p>
<h2>Нова сграда – 1983</h2><p>Културният комплекс в новия център на Смолян е строен през 1978–1984 г. (архитекти Стойчо Велковски и Антоанета Бръмбарова). През 1983 г. галерията се настанява в новата сграда – по историята на галерията седем експозиционни зали с обща площ около 1300 кв. м; по {sl("30")} и {sl("50")} – около 1000 кв. м. <span class="meta">{GAL}, {sl("30")}, {sl("50")}, {sl("20")}</span></p>
<h2>Международни пленери – 1981–1998</h2><p>„От 1981 г. Художествена галерия – Смолян урежда традиционни есенни международни пленери по живопис. В периода 1981-1998 г. са проведени 18 пленера със 180 участници от 26 страни.“ Всеки участник оставя най-малко две творби във фонда. В текста на Вълко Гайдаров в Domino пленерът „се провежда от 1980 г.“, а в {sl("30")} (1986) той казва, че пленерите се провеждат от 5–6 години. <span class="meta">{GAL}, {DOMG}, {sl("50")}, {sl("30")}</span></p>
<h2>35 години – 1999</h2><p>В текста си за галерията в Domino, подписан като директор, Вълко Гайдаров пише: „Неусетно са изминали 35 години от първата изложба, уредена с няколко десетки платна.“ По същия текст в чуждестранния отдел на галерията се съхраняват над 250 произведения, главно от международния пленер. <span class="meta">{DOMG}</span></p>
<h2>Длъжностите му – версиите в източниците</h2><table><tr><th>Източник</th><th>Какво казва</th></tr>
<tr><td>{GAL}</td><td>1964 – създаване на галерията; 1967 – „Нейният уредник - художникът Вълко Гайдаров“; директор 1971–2003</td></tr>
<tr><td>Документи от семейния архив</td><td>уредник от 1967; директор 1971–2003</td></tr>
<tr><td>{DOMA}</td><td>„Завършва през 1964 г. През същата година става директор на току-що основаната Художествена галерия - Смолян.“</td></tr>
<tr><td>{DOMG}</td><td>подпис: „директор на Художествена галерия - Смолян, от 1964 до 2003 г.“ (текст от около 1999 г., подписът е обновен след 2003 г.)</td></tr>
<tr><td>{sl("71")} (1995), {sl("137")}</td><td>уредник от 1964; директор от 1971</td></tr>
<tr><td>{sl("112")} (2007), {sl("128")} (2012)</td><td>основател и директор от 1964 до 2003</td></tr>
<tr><td>Справка-извлечение от личното досие (Община Смолян, отдел „Личен състав“, предоставена от ХГ – Смолян)</td><td><b>1.07.1964</b> – уредник в отдел „Художествен“ на Родопски народен музей; <b>1972</b> – уредник в ОХГ към Родопския музей; <b>08.1978</b> – завеждащ ХГ към Дирекция „КИН“; <b>1983</b> – главен уредник на ХГ – Смолян; <b>11.03.1985</b> – директор на ХГ – Смолян (заповед на ОСК); <b>1990 – 22.09.2003</b> – директор на ХГ – Смолян (заповед на ОбС). От 1990 г. е творчески секретар на Групата на художниците в Смолян.</td></tr></table>
<p>Архивът представя паралелно историята на галерията и официалната справка от личното досие: 1964 е годината на основаването и постъпването му като уредник (1.07.1964); като ръководител и директор на галерията остава до 22 септември 2003 г.</p>
<h2>Картини във фонда на галерията и визуален архив</h2><p>Във фонда на Художествена галерия – Смолян се съхраняват десетки живописни и акварелни творби на Вълко Гайдаров (1965–1991). <a class="btn" href="/kartini/galeriya-smolyan/">Разгледай 41 творби от фонда на ХГ – Смолян →</a></p><p>Исторически снимки от галерията, покани, каталози и плакати са публикувани в <a href="/arhivni-snimki/">„Архивни снимки“</a> и в албума <a href="{FBA}" target="_blank" rel="noopener">„Художествена галерия – Смолян“ във Facebook ↗</a>.</p>
<h2 id="da-smolyan">Документи от Държавен архив – Смолян (22 листа)</h2><p>Дигитални копия от <b>Държавен архив – Смолян, ф. 1489 („Художествена галерия – Смолян“), оп. 1</b>: официални писма и юбилейни слова на Вълко Гайдаров (а.е. 8 и а.е. 15). Ръкописната чернова за 35-годишнината (а.е. 8, л. 18–27) е представена като изображения с кратки четими бележки, без пълна транскрипция. Натиснете лист за голям мащаб.</p></div><div class="arhg">'''+''.join(arhfig(k,c,a,lazy=True,grp='da-gal') for k,c,a in [
('da-f1489-ae8-l1','<b>Писмо до Държавната комисия по изящни и приложни изкуства, 11.01.1989 г.</b> – възлагане на проф. Димитър Серезлиев за юбилейния плакет, плакат и значки. Подпис: В. Гайдаров. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 8, л. 1.</i>','Писмо от 11.01.1989 г., подписано В. Гайдаров – ДА – Смолян, ф. 1489, оп. 1, а.е. 8, л. 1'),
('da-f1489-ae8-l8','<b>Юбилеен текст за 25-годишнината на галерията (1989 г., стр. 1)</b> – машинопис: първа изложба май 1964 г. в читалище „Хр. Ботев“ (~35 творби), фонд над 1500 творби. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 8, л. 8.</i>','Машинописен текст за 25-годишнината на ХГ – Смолян, стр. 1 – ДА – Смолян, ф. 1489, оп. 1, а.е. 8, л. 8'),
('da-f1489-ae8-l9','<b>Юбилеен текст за 25-годишнината (стр. 2)</b> – международните пленери от 1981 г., новата база 1983 г. (~1000 кв. м), ОХИ „РОДОПА ’83“ (над 600 творби, над 50 000 посетители), изложби 1984–1988 г. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 8, л. 9.</i>','Машинописен текст за 25-годишнината на ХГ – Смолян, стр. 2 – ДА – Смолян, ф. 1489, оп. 1, а.е. 8, л. 9'),
('da-f1489-ae8-l10','<b>Юбилеен текст за 25-годишнината (стр. 3, край)</b> – гостуващи изложби в София, Пловдив, Стара Загора и Пазарджик. Подпис: „Вълко Гайдаров – директор на Художествена галерия – Смолян“. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 8, л. 10.</i>','Машинописен текст за 25-годишнината на ХГ – Смолян, стр. 3 – ДА – Смолян, ф. 1489, оп. 1, а.е. 8, л. 10'),
('da-f1489-ae8-l14','<b>Писмо до кмета Костадин Чаталбашев (1999 г.)</b> – програма за 35-годишнината на галерията (ремонт на покрив, XVIII международен пленер „Смолян ’99“, каталог и др.). Подпис: В. Гайдаров. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 8, л. 14.</i>','Писмо до кмета на Смолян с програма за 35-годишнината, 1999 г. – ДА – Смолян, ф. 1489, оп. 1, а.е. 8, л. 14'),
('da-f1489-ae8-l15','<b>Писмо до министър Емма Москова, 26.11.1999 г.</b> – по повод 35-годишнината (фонд ~2000 творби, 1000 кв. м изложбена площ; молба за компютър за галерията). Подпис: В. Гайдаров. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 8, л. 15.</i>','Писмо от 26.11.1999 г. до министър Емма Москова – ДА – Смолян, ф. 1489, оп. 1, а.е. 8, л. 15'),
('da-f1489-ae8-l18','<b>Ръкописна чернова (молив, стр. 1/10)</b> – юбилейно слово за 35-годишнината на галерията (1999 г.), обръщение към министър Москова, кмета и колеги. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 8, л. 18.</i>','Ръкописна чернова на слово за 35-годишнината, стр. 1 – ДА – Смолян, ф. 1489, оп. 1, а.е. 8, л. 18'),
('da-f1489-ae8-l19','<b>Ръкописна чернова (стр. 2/10)</b> – 1964 г. (първа изложба на галерията) и 1965 г. (първа изложба на Дружеството на художниците в Смолян). <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 8, л. 19.</i>','Ръкописна чернова на слово за 35-годишнината, стр. 2 – ДА – Смолян, ф. 1489, оп. 1, а.е. 8, л. 19'),
('da-f1489-ae8-l20','<b>Ръкописна чернова (стр. 3/10)</b> – класици във фонда: Майстора, Борис Денев, Златю Бояджиев, Васил Бараков, Давид Перец, Ненко Балкански и др. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 8, л. 20.</i>','Ръкописна чернова на слово за 35-годишнината, стр. 3 – ДА – Смолян, ф. 1489, оп. 1, а.е. 8, л. 20'),
('da-f1489-ae8-l21','<b>Ръкописна чернова (стр. 4/10)</b> – български и родопски художници във фонда (част от левия край е отрязана). <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 8, л. 21.</i>','Ръкописна чернова на слово за 35-годишнината, стр. 4 – ДА – Смолян, ф. 1489, оп. 1, а.е. 8, л. 21'),
('da-f1489-ae8-l22','<b>Ръкописна чернова (стр. 5/10)</b> – колекция за Орфей; международни пленери (17 години – 175 участници от 25 страни, 384 творби). <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 8, л. 22.</i>','Ръкописна чернова на слово за 35-годишнината, стр. 5 – ДА – Смолян, ф. 1489, оп. 1, а.е. 8, л. 22'),
('da-f1489-ae8-l23','<b>Ръкописна чернова (стр. 6/10)</b> – фонд близо 2000 творби; специалистите на галерията (работен лист със задрасквания). <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 8, л. 23.</i>','Ръкописна чернова на слово за 35-годишнината, стр. 6 – ДА – Смолян, ф. 1489, оп. 1, а.е. 8, л. 23'),
('da-f1489-ae8-l24','<b>Ръкописна чернова (стр. 7/10)</b> – „стотици“ изложби и стотици хиляди посетители през годините (работен лист със задрасквания). <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 8, л. 24.</i>','Ръкописна чернова на слово за 35-годишнината, стр. 7 – ДА – Смолян, ф. 1489, оп. 1, а.е. 8, л. 24'),
('da-f1489-ae8-l25','<b>Ръкописна чернова (стр. 8/10)</b> – почит и благодарност към починали колеги (сред четимите: доц. Никола Гелов, Петър Стайков). <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 8, л. 25.</i>','Ръкописна чернова на слово за 35-годишнината, стр. 8 – ДА – Смолян, ф. 1489, оп. 1, а.е. 8, л. 25'),
('da-f1489-ae8-l26','<b>Ръкописна чернова (стр. 9/10)</b> – благодарност към Министерството на културата, министър Москова и местното ръководство. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 8, л. 26.</i>','Ръкописна чернова на слово за 35-годишнината, стр. 9 – ДА – Смолян, ф. 1489, оп. 1, а.е. 8, л. 26'),
('da-f1489-ae8-l27','<b>Ръкописна чернова (стр. 10/10, край)</b> – благодарност към г-н Георги Миховски за каталога и ремонта на покрива. Подпис: „В. Гайдаров“. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 8, л. 27.</i>','Ръкописна чернова на слово за 35-годишнината, стр. 10 с подпис В. Гайдаров – ДА – Смолян, ф. 1489, оп. 1, а.е. 8, л. 27'),
('da-f1489-ae15-l1','<b>Слово при откриване на експозиция (април 1976 г., стр. 1)</b> – машинопис с ръкописна бележка „IV, 1976“: галерията от 1964 г. с няколко десетки платна, фонд близо 400 творби. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 15, л. 1.</i>','Машинописно слово на Вълко Гайдаров, април 1976 г., стр. 1 – ДА – Смолян, ф. 1489, оп. 1, а.е. 15, л. 1'),
('da-f1489-ae15-l2','<b>Слово при откриване на експозиция (април 1976 г., стр. 2, край)</b> – гостуване в побратимения окръг Усти над Лабе (Чехословакия), замъка Духцов (8000 посетители). Подпис: „В. Гайдаров“. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 15, л. 2.</i>','Машинописно слово на Вълко Гайдаров, април 1976 г., стр. 2 – ДА – Смолян, ф. 1489, оп. 1, а.е. 15, л. 2'),
('da-f1489-ae15-l4','<b>Слово при откриване на картинната сбирка в Момчиловци (стр. 1, без дата)</b> – „Почти всички творби в сбирката са дар от автори и ведомства.“ <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 15, л. 4.</i>','Машинописно слово на Вълко Гайдаров за сбирката в Момчиловци, стр. 1 – ДА – Смолян, ф. 1489, оп. 1, а.е. 15, л. 4'),
('da-f1489-ae15-l5','<b>Слово за картинната сбирка в Момчиловци (стр. 2, без дата)</b> – договорът със СБХ и провеждането на ОХИ „Родопа“ на всеки 5 години. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 15, л. 5.</i>','Машинописно слово на Вълко Гайдаров за сбирката в Момчиловци, стр. 2 – ДА – Смолян, ф. 1489, оп. 1, а.е. 15, л. 5'),
('da-f1489-ae15-l6','<b>Слово за картинната сбирка в Момчиловци (стр. 3, без дата)</b> – фонд над 800 творби, нова сграда, художници (Мърквичка, Златю Бояджиев, Давид Перец, Васил Бараков, Илия Петров, Бенчо Обрешков). <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 15, л. 6.</i>','Машинописно слово на Вълко Гайдаров за сбирката в Момчиловци, стр. 3 – ДА – Смолян, ф. 1489, оп. 1, а.е. 15, л. 6'),
('da-f1489-ae15-l7','<b>Слово за картинната сбирка в Момчиловци (стр. 4, край, без дата)</b> – финал за страданието като творческа сила. Подпис: „Вълко Гайдаров“. <i>Държавен архив – Смолян, ф. 1489, оп. 1, а.е. 15, л. 7.</i>','Машинописно слово на Вълко Гайдаров за сбирката в Момчиловци, стр. 4 – ДА – Смолян, ф. 1489, оп. 1, а.е. 15, л. 7'),
])+f'''</div><div class="text prose">
<h2>Свързани публикации</h2><p>{sl("16")} · {sl("20")} · {sl("29")} · {sl("30")} · {sl("31")} · {sl("50")} · {sl("86")} · <a href="/hronologia/">Хронология</a> · <a href="/domino/">Domino</a></p></div>'''
write('/galeriya-smolyan/',shell('/galeriya-smolyan/','Художествена галерия – Смолян и Вълко Гайдаров (1964–2003)','Историята на Художествената галерия в Смолян и ролята на Вълко Гайдаров: основаване 1964, уредник 1967, директор 1971–2003, международни пленери 1981–1998 – с източници.',gb,ld=[crumbs(('Начало','/'),('Галерия Смолян','/galeriya-smolyan/'))],active='/galeriya-smolyan/'),[],lastmod=src_lastmod('build.py'))

# ---------- domino ----------
DW=json.load(open(S+'data/domino-works.json'))
DSOLO_DOM=[('1969','Смолян, Художествена галерия'),('1980','София, „Руски“ 6'),('1983','Смолян, Художествена галерия'),('1986','Смолян, Художествена галерия'),('1986','Стара Загора, Художествена галерия'),('1987','София, „Раковски“ 125'),('1988','Пазарджик, Художествена галерия'),('1988','Пафос – Кипър, галерия „Киклос“'),('1990','Смолян, Художествена галерия'),('1991','Мадрид – Испания, галерия Хетафе'),('1993','София, галерия „М“'),('1994','Пловдив, Държавна художествена галерия'),('1995','София, галерия „Леседра“'),('1997','Смолян'),('1998','София, галерия „Шипка“ 6'),('1998','София, галерия „Татиарт“'),('1999','Пафос – Кипър, галерия „Киклос“'),('1999','Ларнака – Кипър, галерия „Киприаки Гоня“'),('2000','Пловдив, галерия „Дяков“'),('2001','София, галерия „Александър“'),('2003','София, галерия „Аполон и Меркурий“')]
DGRP_DOM=[('1974','Чехословакия'),('1975','Полша'),('1985','Германия'),('1990','Англия'),('1990','Гърция'),('1991','Лондон, VI международен панаир на изкуството'),('1992','Испания'),('1993','Токио, „50 български художници“')]
li=lambda L:'<ul>'+''.join(f'<li><a href="/hronologia/#y{y}">{y}</a> – {E(t)}</li>' for y,t in L)+'</ul>'
rows=''.join(f'<tr><td><a href="{E(w["url"])}" target="_blank" rel="noopener">{E(w["title"])}</a></td><td>{E(w.get("year",""))}</td><td>{E(w["technique"])}</td><td>{E(w["size"])}</td><td>{E(w.get("collection",""))}</td></tr>' for w in DW)
db=f'''<h1>Вълко Гайдаров в Domino Art Galleries</h1><p class="sub">Данни от страницата на художника в Domino Art Galleries (<a href="{DOMAU}" target="_blank" rel="noopener">art.domino.bg ↗</a>), © Domino Ltd. Изображенията не са копирани – вижте ги на сайта на Domino. Където Domino се разминава с други източници в архива, са дадени и двете версии.</p><div class="text prose">
<h2>Биография – съпоставка</h2><div class="tscroll"><table><tr><th>Факт</th><th>Domino</th><th>Други източници в архива</th></tr>
<tr><td>Раждане</td><td>Девин, 27 януари 1937</td><td>същото ({sl("120")})</td></tr>
<tr><td>Академия</td><td>класа на проф. Ненко Балкански, завършва 1964</td><td>същото ({sl("36")}, {sl("71")})</td></tr>
<tr><td>Галерията</td><td>„През същата година става директор на току-що основаната Художествена галерия - Смолян.“</td><td>в галерията от основаването ѝ 1964; уредник 1967; директор 1971–2003 ({GAL}); вж. <a href="/galeriya-smolyan/">Галерия Смолян</a></td></tr>
<tr><td>СБХ</td><td>„От 1971 г. … член на Съюза на българските художници“</td><td>1973 – по каталога на СБХ от 1987 г. ({sl("36")}) и сайта на СБХ, които архивът следва</td></tr>
<tr><td>Пленери</td><td>„се провежда от 1980 г.“ ({DOMG})</td><td>от 1981 г. ({GAL}, {sl("50")})</td></tr></table></div>
<h2>Самостоятелни изложби</h2>{li(DSOLO_DOM)}<p class="meta">Разминавания: 1983 и 1990 – по пресата изложбите в Смолян са в залата на Клуба на дейците на културата; 1991 – по каталога {sl("56")} Хетафе е град край Мадрид; 1993 – не е ясно дали галерия „М“ е изложбата в ДНА от {sl("64")}.</p>
<h2>Участие в представителни изложби</h2>{li(DGRP_DOM)}
<h2>Колекции</h2><p>По Domino творби на Вълко Гайдаров има в Националната художествена галерия – София, в художествените галерии в Пловдив, Стара Загора, Пазарджик, Кюстендил и Смолян и в частни колекции в Англия, Холандия, Кипър, САЩ, Япония и Германия.</p>
<h2>„Другите за Вълко Гайдаров“</h2><p>На страницата на художника Domino цитира Марин Добрев, Светлин Русев, Атанас Божков, Вера Динова-Русева, Димитър Грозданов, Елена Попова и Светла Москова – <a href="{DOMAU}" target="_blank" rel="noopener">прочетете ги в Domino ↗</a>. Цитати от пресата има в раздела <a href="/kritici/">Критици</a>.</p>
<h2>Творби в Domino ({len(DW)})</h2><p class="meta">Отделен списък от каталога на Domino; разделът „Картини“ на архива не е променян.</p><div class="tscroll"><table class="tt"><tr><th>Заглавие</th><th>Година</th><th>Техника</th><th>Размер</th><th>Колекция</th></tr>{rows}</table></div></div>'''
write('/domino/',shell('/domino/','Вълко Гайдаров в Domino Art Galleries – изложби, колекции, творби',f'Биография, изложби, колекции и {len(DW)} творби на Вълко Гайдаров по Domino Art Galleries, съпоставени с другите източници в архива.',db,ld=[crumbs(('Начало','/'),('Domino','/domino/'))],active='/domino/'),[],lastmod=src_lastmod('data/domino-works.json'))

# ---------- support & museum prints ----------
sup_sub=urllib.parse.quote('Еднократна подкрепа за Архив „Вълко Гайдаров“')
sup_b=f'''<nav class="crumb" aria-label="Пътека"><a href="/">← Начало</a></nav>
<h1>Подкрепи архива</h1>
<p class="sub">Независим дигитален архив без реклами и без абонаментни такси — подготвян за 90-годишнината от рождението на Вълко Гайдаров (27 януари 2027 г.).</p>
<div class="support-grid">
  <section class="support-card"><span class="kick">Насока 1</span><h2>Дигитализация на преса и документи</h2><p>Съвместна библиографска и архивна работа с РБ „Николай Вранчев“ – Смолян и Държавен архив – Смолян: сканиране, сверяване на текстове и запазване на стари изрезки (1968–2026).</p></section>
  <section class="support-card"><span class="kick">Насока 2</span><h2>Юбилеен двуезичен албум (2027)</h2><p>Редакция, цветопроби и предпечат на документален двуезичен албум (БГ/EN) с избрани творби и критически текстове за 90-годишнината на художника.</p></section>
  <section class="support-card"><span class="kick">Насока 3</span><h2>Свободен достъп без реклами</h2><p>Дългосрочно поддържане на дигиталния каталог с {NP} творби и {len(items)} прес материала, напълно свободен за изследователи, ученици и ценители.</p></section>
</div>
<div class="support-cta prose">
  <h2>Как да подкрепите еднократно</h2>
  <p>Архивът не използва Patreon и не публикува реклами. Ако желаете да подпомогнете дигитализацията или юбилейното издание за 2027 г. с <b>еднократно дарение или институционално спонсорство</b>, пишете директно на семейството и поддържащия архива Георги Гайдаров на <a href="mailto:{EMAIL}?subject={sup_sub}"><b>{EMAIL}</b></a>, за да получите банкова сметка (IBAN) или договор за дарение.</p>
  <p class="share"><a class="btn" href="mailto:{EMAIL}?subject={sup_sub}">Пиши за еднократна подкрепа</a> <a class="btn alt" href="/printove/">Подкрепи чрез лимитиран музеен принт →</a> <a class="btn alt" href="/za-arhiva/#kontakt">Сподели картина или документ →</a></p>
</div>'''
sup_ld={"@context":"https://schema.org","@type":"WebPage","name":"Подкрепи Архив „Вълко Гайдаров“","url":SITE+"/podkrepi/","inLanguage":"bg","about":{"@id":PERSON_ID}}
write('/podkrepi/',shell('/podkrepi/','Подкрепи архива – Вълко Гайдаров (1937–2009)','Еднократна подкрепа за дигитализацията, свободния достъп без реклами и юбилейния албум за 90-годишнината на Вълко Гайдаров.',sup_b,og='/img/og/home.jpg',ld=[sup_ld,crumbs(('Начало','/'),('Подкрепи архива','/podkrepi/'))],active='/podkrepi/'),[],lastmod=src_lastmod('build.py'))

# ---------- privacy & cookies (GDPR) ----------
priv_b=f'''<nav class="crumb" aria-label="Пътека"><a href="/">← Начало</a></nav>
<h1>Поверителност и бисквитки</h1>
<div class="text prose">
<p><b>vulkogaydarov.art</b> е независим, некомерсиален дигитален архив на творчеството на българския художник Вълко Гайдаров (1937–2009), поддържан от семейството му.</p>
<h2>Какви данни обработваме</h2>
<ul>
  <li><b>Необходима техническа сигурност:</b> Cloudflare обработва стандартни системни заявки за защита от злонамерен трафик и кеширане.</li>
  <li><b>Аналитика и измерване на кампании (само след Вашето съгласие):</b> Сайтът може да използва инструменти за статистика и измерване (Google Analytics 4, Meta Pixel / Conversions API чрез Cloudflare Zaraz) единствено след изрично съгласие в банера за бисквитки. Без дадено съгласие не се зареждат маркетингови проследяващи скриптове.</li>
  <li><b>Кореспонденция:</b> При запитване на <a href="mailto:{EMAIL}">{EMAIL}</a> данните се използват само за отговор и архивна атрибуция.</li>
</ul>
<h2>Управление на съгласието и контакт</h2>
<p>Можете по всяко време да промените или оттеглите съгласието си за бисквитки:</p>
<p><button type="button" class="btn alt" data-consent>Настройки за бисквитките</button></p>
<p>За въпроси относно личните данни: <a href="mailto:{EMAIL}">{EMAIL}</a>.</p>
</div>'''
write('/poveritelnost/',shell('/poveritelnost/','Поверителност и бисквитки – Вълко Гайдаров','Информация за обработката на данни и управление на бисквитките в дигиталния архив vulkogaydarov.art.',priv_b,og='/img/og/home.jpg',ld=[crumbs(('Начало','/'),('Поверителност','/poveritelnost/'))],active='/poveritelnost/'),[],lastmod=src_lastmod('build.py'))

def _print_card_bg(pid):
    a=art_by_id.get(pid)
    if not a:return ''
    n=a['id'][1:]
    orient='хоризонтален формат' if a['w']>=a['h'] else 'вертикален формат'
    meta_bits=[orient]
    if tech_known(a):meta_bits.insert(0,a['technique'])
    sub=urllib.parse.quote(f'Заявка за музеен принт VG-{n} – {a["title"]}')
    return (f'<article class="print-card" id="vg-{n}">'
            f'<a class="lq" href="/kartini/{n}/" style="{lqip(ai(a,480))}"><img src="{ai(a,480)}" srcset="{ai(a,480)} 480w,{ai(a,1000)} 1000w" sizes="(max-width:640px) 92vw,(max-width:1040px) 46vw,380px" width="{a["w"]}" height="{a["h"]}" alt="{E(art_alt(a))}" draggable="false" loading="lazy" decoding="async"></a>'
            f'<div class="print-body"><span class="catno">Кат. № VG-{n}</span><p class="card-h"><a href="/kartini/{n}/">{E(a["title"])}</a></p>'
            f'<p class="meta">{E(" · ".join(meta_bits))}</p>'
            f'<p class="print-act"><a class="btn" href="mailto:{EMAIL}?subject={sub}">Заяви принт</a> <a class="btn alt" href="/kartini/{n}/">Към творбата</a></p></div></article>')

prt_b=f'''<nav class="crumb" aria-label="Пътека"><a href="/">← Начало</a></nav>
<h1>Музейни принтове (пилотна серия)</h1>
<p class="sub">Подбрани {len(PILOT_PRINT_IDS)} емблематични творби на Вълко Гайдаров от оригиналните високорезолюционни файлове на семейния архив (без уеб воден знак). <b>Оригиналните творби не се продават</b> — налични са само лимитирани номерирани музейни репродукции за подкрепа на архива и юбилейния албум за 2027 г.</p>
<div class="print-spec">
  <div><b>Техника</b><p>Архивен пигментен Giclée печат върху 100% памучна музейна хартия (310 г/м²).</p></div>
  <div><b>Тираж и сертификат</b><p>Лимитирана номерирана серия до 25 екземпляра с подписан сертификат от Архив „Вълко Гайдаров“.</p></div>
  <div><b>Формати по заявка</b><p>Ориентировъчно 30×40, 40×60 или 50×70 см според пропорцията на творбата. Приходите подпомагат архива и албума за 2027 г.</p></div>
</div>
<div class="print-grid">{"".join(_print_card_bg(pid) for pid in PILOT_PRINT_IDS)}</div>
<div class="support-cta prose"><h2>Интериори и хотели в Родопите (B2B)</h2><p>За хотели, къщи за гости, галерии и културни институции изработваме тематични серии с лиценз и рамкиране. Пишете на <a href="mailto:{EMAIL}?subject={urllib.parse.quote("B2B серия музейни принтове – Вълко Гайдаров")}"><b>{EMAIL}</b></a> или вижте <a href="/podkrepi/">Подкрепи архива →</a>.</p></div>'''
prt_ld={"@context":"https://schema.org","@type":"CollectionPage","name":"Музейни принтове – Вълко Гайдаров","url":SITE+"/printove/","inLanguage":"bg","about":{"@id":PERSON_ID},"numberOfItems":len(PILOT_PRINT_IDS)}
write('/printove/',shell('/printove/','Музейни принтове – лимитирана серия – Вълко Гайдаров','Лимитирани номерирани музейни Giclée принтове от подбрани творби на Вълко Гайдаров (пилотна серия от 14 картини) със сертификат от архива.',prt_b,og='/img/og/a-0001.jpg',ld=[prt_ld,crumbs(('Начало','/'),('Музейни принтове','/printove/'))],active='/printove/'),[],lastmod=src_lastmod('build.py','data/paintings.json'))

# ---------- 90th Anniversary Hub Page (27.01.2027) ----------
_jub_bg=f'''<nav class="crumb" aria-label="Пътека"><a href="/">← Начало</a></nav>
<span class="kick">27 януари 1937 – 27 януари 2027</span>
<h1>90 години от рождението на Вълко Гайдаров</h1>
<p class="sub">На 27 януари 2027 г. се навършват 90 години от рождението на родопския художник Вълко Гайдаров (Девин, 1937 – София, 2009). Този дигитален архив събира и систематизира творчеството и документалното му наследство в навечерието на годишнината.</p>
<div class="jub-grid">
  <div class="jub-card"><span class="kick">Дигитален каталог</span><p class="jub-val">{NP} творби</p><p>Живопис, акварел, акрил и рисунки от семейния архив и фонда на ХГ – Смолян, достъпни на български и английски език.</p></div>
  <div class="jub-card"><span class="kick">Преса и документи</span><p class="jub-val">{len(items)} единици</p><p>Статии, каталози и документи ({RANGE}) от РБ „Николай Вранчев“ – Смолян и Държавен архив – Смолян.</p></div>
  <div class="jub-card"><span class="kick">Фонд ХГ – Смолян</span><p class="jub-val">41 творби</p><p>Картини и акварели (1965–1991) в постоянния фонд на Художествена галерия – Смолян с инвентарни номера.</p></div>
  <div class="jub-card"><span class="kick">Филми и AI достъп</span><p class="jub-val">2 филма · MCP</p><p>Документални филми в YouTube и отворен read-only MCP сървър за изследователи и архиви.</p></div>
</div>
<div class="text prose">
  <h2>Избрани раздели за юбилея</h2>
  <ul>
    <li><a href="/kartini/rodopi/">Родопски пейзажи</a> · <a href="/kartini/zima/">Зимни пейзажи</a> · <a href="/kartini/esen/">Есенни пейзажи</a> · <a href="/kartini/more/">Морски пейзажи</a> · <a href="/kartini/portreti/">Портрети и автопортрети</a> · <a href="/kartini/risunki/">Рисунки</a></li>
    <li><a href="/kartini/galeriya-smolyan/">Картини във фонда на ХГ – Смолян</a> и <a href="/galeriya-smolyan/">история на галерията</a></li>
    <li><a href="/izlozhbi/">Хронология на изложбите (1969–2008)</a> · <a href="/kritici/">Оценки на критиците</a> · <a href="/filmi/">Филми за художника</a></li>
    <li><a href="/biografiya/">Проверена биография</a> · <a href="/hronologia/">Хронология 1937–2009</a></li>
  </ul>
  <h2>За журналисти, галерии и институции</h2>
  <p>За публикации, изложби, прессъобщения или материали с висока резолюция по повод 90-годишнината (27 януари 2027 г.), пишете на <a href="mailto:{EMAIL}?subject={urllib.parse.quote("Юбилей 2027 – запитване от медия / институция")}"><b>{EMAIL}</b></a>. Оригиналните творби не се продават; архивът е некомерсиален образователен и изследователски проект.</p>
  <h2>Имате картина, снимка или спомен?</h2>
  <p>Преди годишнината събираме допълнителни сведения за творби в частни колекции (размери, година, снимка на гърба) и лични спомени. Пишете на <a href="mailto:{EMAIL}?subject={urllib.parse.quote("Картина / спомен за юбилей 2027 – Вълко Гайдаров")}">{EMAIL}</a> (с опция за анонимност).</p>
</div>
<p class="share"><a class="btn" href="/kartini/">Разгледай каталога ({NP}) →</a> <a class="btn alt" href="/yubiley-2027/press-kit/">Прес-пакет (PDF)</a> <a class="btn alt" href="/mesta/">Местата на Вълко</a> <a class="btn alt" href="/izlozhbi/">Всички изложби</a> <a class="btn alt" href="/podkrepi/">Подкрепи архива</a></p>'''
_jub_ld={"@context":"https://schema.org","@type":"Event","name":"90 години от рождението на Вълко Гайдаров (1937–2027)","startDate":"2027-01-27","eventStatus":"https://schema.org/EventScheduled","about":{"@id":PERSON_ID},"description":"Юбилейна 90-годишнина от рождението на българския художник Вълко Гайдаров (27.01.1937 – 7.02.2009).","location":{"@type":"VirtualLocation","url":SITE+"/yubiley-2027/"},"organizer":{"@type":"Organization","name":"Архив „Вълко Гайдаров“","url":SITE+"/"}}
write('/yubiley-2027/',shell('/yubiley-2027/','90 години от рождението на Вълко Гайдаров (27.01.2027)','Юбилейна страница за 90-годишнината от рождението на Вълко Гайдаров (27.01.1937 – 27.01.2027): дигитален каталог, изложби, филми, преса и материали за медии.',_jub_bg,og='/img/og/a-0356.jpg',ld=[_jub_ld,crumbs(('Начало','/'),('90 години · Юбилей 2027','/yubiley-2027/'))],active='/yubiley-2027/'),[SITE+ai(art_by_id['p0356'],'full')],lastmod=src_lastmod('build.py','data/paintings.json'))

# ---------- Printable Press Kit for 90th Anniversary (27.01.2027) ----------
_PK_IDS=['p0396','p0398','p0001','p0341','p0356','p9019','p9128','p9130']
_pk_figs=''.join(f'<figure><img src="{ai(art_by_id[_pid],480)}" width="{art_by_id[_pid]["w"]}" height="{art_by_id[_pid]["h"]}" alt="{E(art_alt(art_by_id[_pid]))}" loading="lazy"><figcaption><b>{E(art_by_id[_pid]["title"])}</b><br>VG-{_pid[1:]}{(" · "+E(art_by_id[_pid]["technique"])) if tech_known(art_by_id[_pid]) else ""}{(" · "+str(art_by_id[_pid]["year"])) if art_by_id[_pid].get("year") else ""}</figcaption></figure>' for _pid in _PK_IDS if _pid in art_by_id)
_pk_bg=f'''<nav class="crumb noprint" aria-label="Пътека"><a href="/yubiley-2027/">← Юбилей 2027</a></nav>
<span class="kick">Прес-пакет · 90 години от рождението (27.01.2027)</span>
<h1>Материали за пресата и институциите</h1>
<p class="sub">Проверена фактология, биографични текстове и подбор от представителни творби на Вълко Гайдаров (1937–2009). <span class="noprint">За запис като PDF използвайте <b>Print → Save as PDF</b> (<code>Ctrl/⌘+P</code>).</span></p>
<div class="pk-box">
  <h2>Кратка визитка (50 думи)</h2>
  <p>Вълко Гайдаров (27 януари 1937, Девин – 7 февруари 2009, София) е български художник, майстор на родопския пейзаж и акварела. Възпитаник на проф. Ненко Балкански в НХА (1964). Дългогодишен уредник и директор на Художествена галерия – Смолян до 2003 г. На 27 януари 2027 г. се навършват 90 години от рождението му.</p>
</div>
<div class="pk-box">
  <h2>Разширена биографична справка</h2>
  <p>Вълко Димитров Гайдаров е роден на 27 януари 1937 г. в Девин. През 1964 г. завършва живопис в Художествената академия в София при проф. Ненко Балкански. От основаването на Художествената галерия в Смолян през 1964 г. е неразделно свързан с нея — като уредник и дългогодишен директор до 2003 г. Основава и ръководи 18 издания на международните пленери в Смолян (1981–1998, 180 художници от 26 държави). Оставя богато наследство от маслени, акрилни и акварелни пейзажи от Родопите, Черноморието и пътуванията си в Англия, Испания, Чехия, Нидерландия, Сърбия, Египет, Гърция и Кипър, както и портрети и рисунки.</p>
  <p>В навечерието на 90-годишнината (27.01.2027) дигиталният архив <b>vulkogaydarov.art</b> обединява <b>{NP} творби</b>, <b>{len(items)} публикации и архивни документа ({RANGE})</b>, два документални филма и отворен read-only MCP сървър.</p>
</div>
<div class="pk-box">
  <h2>Ключови факти и задължително цитиране</h2>
  <ul>
    <li><b>Роден / починал:</b> 27.01.1937 (Девин) – 7.02.2009 (София); погребан 9.02.2009 (Девин).</li>
    <li><b>Годишнина:</b> <b>90 години</b> на 27 януари 2027 г.</li>
    <li><b>Източници и цитиране:</b> библиотечните сканове се цитират с <b>РБ „Николай Вранчев“ – Смолян</b>; архивните документи — с <b>Държавен архив – Смолян</b>; фондът на галерията — с <b>Художествена галерия – Смолян</b>; картините — с <b>Архив „Вълко Гайдаров“</b> и каталожен номер <code>VG-XXXX</code>.</li>
    <li><b>Статут:</b> некомерсиален дигитален архив. Оригиналните творби не се продават.</li>
    <li><b>Контакт за високорезолюционни файлове и интервюта:</b> <a href="mailto:{EMAIL}">{EMAIL}</a></li>
    <li><b>Официални връзки:</b> {SITE}/ · {YT_URL} · {FB_URL} · {IG_URL} · Wikidata <code>Q141796012</code></li>
  </ul>
</div>
<h2>Подбрани прес-изображения (оригинали при заявка)</h2>
<div class="pk-grid">{_pk_figs}</div>'''
write('/yubiley-2027/press-kit/',shell('/yubiley-2027/press-kit/','Прес-пакет – 90 години Вълко Гайдаров (27.01.2027)','Официален прес-пакет за 90-годишнината от рождението на Вълко Гайдаров: биография, проверени факти, цитиране и избрани творби за медии.',_pk_bg,og='/img/og/a-0356.jpg',ld=[crumbs(('Начало','/'),('Юбилей 2027','/yubiley-2027/'),('Прес-пакет','/yubiley-2027/press-kit/'))],active='/yubiley-2027/'),[],lastmod=src_lastmod('build.py','data/paintings.json'))

# ---------- Places of Vulko (static SVG maps + location galleries) ----------
PLACES_DATA=json.load(open(S+'data/places.json',encoding='utf-8'))['places']
def _place_works(pl):
    pat=pl['pattern']; exc=pl.get('exclude')
    out=[]
    for a in PAINTINGS:
        tl=a['title'].lower()
        if re.search(pat,tl) and (not exc or not re.search(exc,tl)):
            out.append(a)
    return out
def _svg_map(pls,lon0,lon1,lat0,lat1,w,h,lang='bg',outline_pts=None):
    def proj(lat,lon):
        x=32+(lon-lon0)/(lon1-lon0)*(w-64)
        y=28+(lat1-lat)/(lat1-lat0)*(h-56)
        return round(x,1),round(y,1)
    bg_poly=(f'<polygon points="{outline_pts}" fill="#ebe4d4" stroke="#cfc4ae" stroke-width="1.2"/>' if outline_pts else '')
    grid=''.join(f'<line x1="0" y1="{y}" x2="{w}" y2="{y}" stroke="#e3dbc9" stroke-width="0.7"/>' for y in range(40,h,50))
    grid+=''.join(f'<line x1="{x}" y1="0" x2="{x}" y2="{h}" stroke="#e3dbc9" stroke-width="0.7"/>' for x in range(40,w,60))
    pins=[]
    for pl,cnt in pls:
        if cnt==0: continue
        x,y=proj(pl['lat'],pl['lon'])
        r=max(4.5,min(11,4+cnt*0.35))
        lbl=pl['en'] if lang=='en' else pl['bg']
        # keep label inside box
        lx,anchor=(x+r+4,'start') if x<w-90 else (x-r-4,'end')
        pins.append(f'<a class="place-pin" href="#{pl["slug"]}"><title>{E(lbl)} ({cnt})</title><circle cx="{x}" cy="{y}" r="{r:.1f}"/>'+(f'<text x="{lx}" y="{y+3.5}" text-anchor="{anchor}">{E(lbl)}</text>' if cnt>=2 or pl['slug'] in ('prague','cyprus','suzdal','grebenets','zabardo') else '')+'</a>')
    return f'<svg class="place-svg" viewBox="0 0 {w} {h}" role="img" aria-label="{"Map of painted locations" if lang=="en" else "Карта на местата в картините"}">{grid}{bg_poly}{"".join(pins)}</svg>'

_pl_with=[(pl,_place_works(pl)) for pl in PLACES_DATA]
_pl_bg=[(pl,len(ws)) for pl,ws in _pl_with if pl['region']=='bg' and len(ws)>0]
_pl_ab=[(pl,len(ws)) for pl,ws in _pl_with if pl['region']=='abroad' and len(ws)>0]
_total_mapped=len({a['id'] for _,ws in _pl_with for a in ws})
_bg_svg=_svg_map(_pl_bg,22.8,28.1,41.2,42.7,520,280,'bg')
_ab_svg=_svg_map(_pl_ab,-8.0,43.0,28.5,58.5,520,280,'bg')
_pl_chips='<div class="place-chips">'+''.join(f'<a href="#{pl["slug"]}">{E(pl["bg"])} <span>({len(ws)})</span></a>' for pl,ws in _pl_with if ws)+'</div>'
_pl_secs=''.join(
    f'<section class="place-sec" id="{pl["slug"]}"><h2>{E(pl["bg"])} <span>{len(ws)} {"творба" if len(ws)==1 else "творби"}</span></h2><div class="grid">'+''.join(fig(a,lazy=True) for a in ws)+'</div></section>'
    for pl,ws in _pl_with if ws
)
_mesta_b=f'''<nav class="crumb" aria-label="Пътека"><a href="/kartini/">← Картини</a></nav>
<h1>Местата на Вълко</h1>
<p class="sub">Географски указател на <b>{_total_mapped} творби</b> от {len(_pl_bg)+len(_pl_ab)} места, споменати в заглавията — от Родопите и Созопол до Англия, Испания, Чехия, Нидерландия, Сърбия, Египет, Гърция, Кипър и Суздал. Индексът се обновява автоматично с всяка нова партида заглавия.</p>
<div class="place-maps">
  <div class="place-map-box"><h2>Родопи и България</h2>{_bg_svg}</div>
  <div class="place-map-box"><h2>Пътувания в чужбина</h2>{_ab_svg}</div>
</div>
{_pl_chips}{_pl_secs}'''
write('/mesta/',shell('/mesta/','Местата на Вълко Гайдаров – карта на картините','Географски указател на Родопите, България и Европа в живописта и акварелите на Вълко Гайдаров: Девин, Смолян, Широка лъка, Созопол, Корнуол, Толедо, Кайро и др.',_mesta_b,og='/img/og/a-0001.jpg',ld=[{"@context":"https://schema.org","@type":"CollectionPage","name":"Местата на Вълко Гайдаров","url":SITE+"/mesta/","inLanguage":"bg","about":{"@id":PERSON_ID},"numberOfItems":_total_mapped},crumbs(('Начало','/'),('Картини','/kartini/'),('Местата на Вълко','/mesta/'))],active='/mesta/'),[],lastmod=src_lastmod('data/places.json','data/paintings.json','build.py'))

# ---------- MCP documentation page (Batch B1) ----------
mcpb="""<h1>MCP сървър за достъп до архива</h1><div class="text prose">
<p>Архивът „Вълко Гайдаров“ предлага read-only <b>MCP (Model Context Protocol)</b> сървър, чрез който AI агенти и изследователи могат да търсят и четат каталога на картините, биографията, хронологията и данните за юбилея — без ключове и без регистрация.</p>
<p><b>Endpoint:</b> <code>https://mcp.vulkogaydarov.art/mcp</code></p>
<ul>
<li>Протокол: MCP Streamable HTTP (2025-03-26); приема и POST на кореновия адрес на същия хост.</li>
<li>Достъп: само четене, без удостоверяване.</li>
<li>Ограничение: 60 заявки за 60 секунди от един IP адрес.</li>
</ul>
<h2>Инструменти</h2>
<table><tr><th>Инструмент</th><th>Какво връща</th><th>Параметри</th></tr>
<tr><td><code>search_paintings</code></td><td>Списък картини по мотив, година, техника или свободен текст (BG/EN)</td><td><code>motif</code>, <code>year</code>, <code>technique</code>, <code>query</code>, <code>limit</code> (1–25)</td></tr>
<tr><td><code>get_painting</code></td><td>Пълен каталожен запис на една творба (BG и EN заглавие, техника, размер, изображение)</td><td><code>id</code> — напр. <code>VG-9019</code>, <code>p9019</code> или <code>9019</code></td></tr>
<tr><td><code>featured_work</code></td><td>Текущата избрана творба и ротацията на началната страница</td><td>—</td></tr>
<tr><td><code>biography</code></td><td>Проверената двуезична биография</td><td><code>lang</code>: <code>bg</code> / <code>en</code> / <code>both</code></td></tr>
<tr><td><code>chronology</code></td><td>Ключови дати от живота и творчеството</td><td><code>lang</code></td></tr>
<tr><td><code>anniversary</code></td><td>Данни за 90-годишнината на 27 януари 2027</td><td><code>lang</code></td></tr>
</table>
<h2>Примерна заявка</h2>
<p class="mcp-code">{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_painting","arguments":{"id":"VG-9019"}}}</p>
<p>Всяко извикване пише изрично, че картините на Вълко Гайдаров не се продават: това е некомерсиален дигитален художествен архив с образователна и изследователска цел. Английска версия: <a href="/en/mcp/">/en/mcp/</a>.</p>
</div>"""
write('/mcp/',shell('/mcp/','MCP сървър за достъп до архива – Вълко Гайдаров','Read-only MCP endpoint за каталога на картините, биографията и хронологията на Вълко Гайдаров: search_paintings, get_painting, featured_work, biography, chronology, anniversary.',mcpb,og='/img/og/home.jpg',ld=[{"@context":"https://schema.org","@type":"WebPage","name":"MCP сървър за достъп до архива – Вълко Гайдаров","url":SITE+"/mcp/","inLanguage":"bg","about":{"@id":PERSON_ID}},crumbs(('Начало','/'),('MCP достъп','/mcp/'))],active='/mcp/'),[],lastmod=src_lastmod('build.py'))

# ---------- search page ----------
sb='<h1>Търсене</h1><form class="sform" action="/search/" method="get"><input id="sq" name="q" type="search" placeholder="Име, издание, дума от текста…" aria-label="Търсене" autofocus><button class="btn" type="submit">Търси</button></form><div class="filters" id="stype" role="group" aria-label="Тип резултат"><button class="on" data-tk="" data-label="Всички">Всички</button><button data-tk="a" data-label="Картини">Картини</button><button data-tk="p" data-label="Преса">Преса</button><button data-tk="c" data-label="Страници">Страници</button></div><p class="meta" id="sinfo" role="status" aria-live="polite"></p><div id="sres" class="cards"></div><noscript><p>За търсенето е нужен JavaScript.</p></noscript>'
write('/search/',shell('/search/','Търсене в архива – Вълко Гайдаров','Пълнотекстово търсене в статиите и картините на Вълко Гайдаров.',sb,robots='noindex,follow'),index=False)

# ---------- EN ----------
exec(compile(open(R+'build_en.py',encoding='utf-8').read(),R+'build_en.py','exec'))

# ---------- 404 ----------
write('/404.html',shell('/404.html','Страницата не е намерена – Вълко Гайдаров','',
 '<h1>Страницата не е намерена</h1><p>Възможно е връзката да е стара. Опитайте търсене или някой от разделите: <a href="/kartini/">Картини</a>, <a href="/biografiya/">Биография</a>, <a href="/izlozhbi/">Изложби</a>, <a href="/presa/">Преса</a>, <a href="/hronologia/">Хронология</a>.</p>',robots='noindex'),index=False)

for y,b,sx in LIFE:
    _le=life_en(b) if 'life_en' in globals() else None
    _te=f'{y} – {_le[0]}' if _le else f'{y} – {b}'
    _xe=(f'{y} {_le[0]} '+re.sub(r'<[^>]+>',' ',_le[1])) if _le else ''
    search.append({'u':f'/hronologia/#y{y}','ue':f'/en/timeline/#y{y}','t':f'{y} – {b}','te':_te,'p':'Хронология','pe':'Timeline','y':y,'x':f'{y} {b} '+re.sub(r'<[^>]+>',' ',sx),'xe':_xe,'k':'c'})
for y,b,u in FILMS:
    vid=u.rsplit('/',1)[1]
    _fe=EN.FILMS_EN.get(vid,{}) if 'EN' in globals() else {}
    search.append({'u':'/filmi/','ue':'/en/films/','t':f'{y} – {b}','te':f'{y} – {_fe.get("line",b)}','p':'Филм','pe':'Film','y':y,'x':FILMD[vid]['title']+' '+FILMD[vid]['desc'],'xe':(_fe.get('title','')+' '+_fe.get('desc','')).strip(),'k':'c'})
_search_full={}
_search_lite=[]
for _se in search:
    _se.pop('id',None)
    if _se.get('k')=='p' and len(_se.get('x',''))>280:
        _search_full[_se['u']]=_se['x']
        _copy=dict(_se);_copy['x']=_se['x'][:280]
        _search_lite.append(_copy)
    else:
        _search_lite.append(_se)
json.dump(_search_lite,open(D+'search-index.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
json.dump(_search_full,open(D+'search-index-full.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))

# ---------- sitemap / robots / headers ----------
sm='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
for p,lm,imgs in pages:
    _alt=''
    if p in PAIR:
        _alt=f'<xhtml:link rel="alternate" hreflang="bg" href="{SITE}{p}"/><xhtml:link rel="alternate" hreflang="en" href="{SITE}{PAIR[p]}"/><xhtml:link rel="alternate" hreflang="x-default" href="{SITE}{p}"/>'
    elif p in EN2BG and PAIR.get(EN2BG[p])==p:
        _bg=EN2BG[p]
        _alt=f'<xhtml:link rel="alternate" hreflang="bg" href="{SITE}{_bg}"/><xhtml:link rel="alternate" hreflang="en" href="{SITE}{p}"/><xhtml:link rel="alternate" hreflang="x-default" href="{SITE}{_bg}"/>'
    sm+=f'<url><loc>{SITE}{p}</loc><lastmod>{lm}</lastmod>{_alt}'+''.join(f'<image:image><image:loc>{u}</image:loc></image:image>' for u in imgs)+'</url>\n'
sm+='</urlset>\n'
open(D+'sitemap.xml','w').write(sm)
open(D+'robots.txt','w').write('User-agent: *\nDisallow: /\n' if PREVIEW else f'User-agent: *\nAllow: /\nDisallow: /search/\nDisallow: /en/search/\nDisallow: /cdn-cgi/\n\nSitemap: {SITE}/sitemap.xml\n')
_llms=f"""# Vulko Gaydarov Archive (vulkogaydarov.art)

> Non-commercial bilingual (Bulgarian/English) digital archive and catalogue raisonné of Bulgarian painter Vulko Gaydarov (27 January 1937, Devin – 7 February 2009, Sofia). Approaching his **90th Birth Anniversary on 27 January 2027** (never refer to 2027 as a centennial).

## Key Verified Facts
- Artist: Вълко Гайдаров (Vulko Gaydarov), born 27.01.1937 (Devin), died 07.02.2009 (Sofia), buried 09.02.2009 (Devin).
- Art Gallery – Smolyan: involved from founding (1964), curator (1964/1967 per archival sources), longtime director until 2003.
- Mandatory press credit: Regional Library "Nikolay Vranchev" – Smolyan (РБ „Николай Вранчев“ – Смолян).
- Original paintings are NOT for sale. No Patreon and no AdSense ads.
- Permanent catalog numbers: `VG-XXXX` (e.g. `VG-0001` -> `/kartini/0001/` and `/en/paintings/0001/`).
- Current catalog: {NP} artworks, {len(items)} press items and archival documents ({RANGE}).
- Wikidata: https://www.wikidata.org/wiki/Q141796012
- Contact: {EMAIL}

## Canonical Pages
- Home (BG/EN): {SITE}/ | {SITE}/en/
- Gallery (BG/EN): {SITE}/kartini/ | {SITE}/en/paintings/
- 90th Anniversary (27.01.2027): {SITE}/yubiley-2027/ | {SITE}/en/90th-anniversary/
- Press Kit (printable PDF): {SITE}/yubiley-2027/press-kit/ | {SITE}/en/90th-anniversary/press-kit/
- Places Map (BG/EN): {SITE}/mesta/ | {SITE}/en/places/
- Curated Themes: {SITE}/kartini/rodopi/, /esen/, /zima/, /more/, /risunki/, /portreti/, /galeriya-smolyan/
- Biography: {SITE}/biografiya/ | {SITE}/en/biography/
- Timeline: {SITE}/hronologia/ | {SITE}/en/timeline/
- Press Archive: {SITE}/presa/ | {SITE}/en/press/
- Critics: {SITE}/kritici/ | {SITE}/en/critics/
- Films: {SITE}/filmi/ | {SITE}/en/films/
- Read-only MCP Server: https://mcp.vulkogaydarov.art/mcp (docs: {SITE}/mcp/ | {SITE}/en/mcp/)
"""
open(D+'llms.txt','w',encoding='utf-8').write(_llms)
hd='''/*
  Strict-Transport-Security: max-age=31536000; includeSubDomains
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=()
  Content-Security-Policy: default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' https://static.cloudflareinsights.com; font-src 'self'; connect-src 'self' https://cloudflareinsights.com; frame-ancestors 'self'; base-uri 'self'; form-action 'self' https://www.facebook.com; frame-src https://www.youtube-nocookie.com
'''+('  X-Robots-Tag: noindex, nofollow\n' if PREVIEW else '')+'''/assets/*
  Cache-Control: public, max-age=31536000, immutable
/img/*
  Cache-Control: public, max-age=31536000, immutable
/img/dzi/*
  Cache-Control: private, max-age=86400
  Vary: Sec-Fetch-Site, Referer
  X-Robots-Tag: noindex, noimageindex
/search-index.json
  Cache-Control: public, max-age=3600
/search-index-full.json
  Cache-Control: public, max-age=3600
'''
open(D+'_headers','w').write(hd)
open(D+'_redirects','w').write(
'/kartini/0353/ /kartini/0227/ 301\n'
'/kartini/0353 /kartini/0227/ 301\n'
'/en/paintings/0353/ /en/paintings/0227/ 301\n'
'/en/paintings/0353 /en/paintings/0227/ 301\n'
'/kartini/9111/ /kartini/0341/ 301\n'
'/kartini/9111 /kartini/0341/ 301\n'
'/en/paintings/9111/ /en/paintings/0341/ 301\n'
'/en/paintings/9111 /en/paintings/0341/ 301\n'
'/kartini/9727/ /kartini/9672/ 301\n'
'/kartini/9727 /kartini/9672/ 301\n'
'/en/paintings/9727/ /en/paintings/9672/ 301\n'
'/en/paintings/9727 /en/paintings/9672/ 301\n'
'/kartini/9733/ /kartini/9672/ 301\n'
'/kartini/9733 /kartini/9672/ 301\n'
'/en/paintings/9733/ /en/paintings/9672/ 301\n'
'/en/paintings/9733 /en/paintings/9672/ 301\n'
'/kartini/9587/ /kartini/9037/ 301\n'
'/kartini/9587 /kartini/9037/ 301\n'
'/en/paintings/9587/ /en/paintings/9037/ 301\n'
'/en/paintings/9587 /en/paintings/9037/ 301\n'
'/kartini/9526/ /kartini/9139/ 301\n'
'/kartini/9526 /kartini/9139/ 301\n'
'/en/paintings/9526/ /en/paintings/9139/ 301\n'
'/en/paintings/9526 /en/paintings/9139/ 301\n'
'/kartini/9124/ /kartini/9063/ 301\n'
'/kartini/9124 /kartini/9063/ 301\n'
'/en/paintings/9124/ /en/paintings/9063/ 301\n'
'/en/paintings/9124 /en/paintings/9063/ 301\n'
'/kartini/9539/ /kartini/9140/ 301\n'
'/kartini/9539 /kartini/9140/ 301\n'
'/en/paintings/9539/ /en/paintings/9140/ 301\n'
'/en/paintings/9539 /en/paintings/9140/ 301\n'
'/kartini/9603/ /kartini/9055/ 301\n'
'/kartini/9603 /kartini/9055/ 301\n'
'/en/paintings/9603/ /en/paintings/9055/ 301\n'
'/en/paintings/9603 /en/paintings/9055/ 301\n'
'/kartini/9082/ /kartini/0043/ 301\n'
'/kartini/9082 /kartini/0043/ 301\n'
'/en/paintings/9082/ /en/paintings/0043/ 301\n'
'/en/paintings/9082 /en/paintings/0043/ 301\n'
'/kartini/9132/ /kartini/9083/ 301\n'
'/kartini/9132 /kartini/9083/ 301\n'
'/en/paintings/9132/ /en/paintings/9083/ 301\n'
'/en/paintings/9132 /en/paintings/9083/ 301\n'
'/kartini/9600/ /kartini/9034/ 301\n'
'/kartini/9600 /kartini/9034/ 301\n'
'/en/paintings/9600/ /en/paintings/9034/ 301\n'
'/en/paintings/9600 /en/paintings/9034/ 301\n'
'/kartini/9541/ /kartini/9141/ 301\n'
'/kartini/9541 /kartini/9141/ 301\n'
'/en/paintings/9541/ /en/paintings/9141/ 301\n'
'/en/paintings/9541 /en/paintings/9141/ 301\n'
'/kartini/9543/ /kartini/9147/ 301\n'
'/kartini/9543 /kartini/9147/ 301\n'
'/en/paintings/9543/ /en/paintings/9147/ 301\n'
'/en/paintings/9543 /en/paintings/9147/ 301\n'
'/kartini/9661/ /kartini/9013/ 301\n'
'/kartini/9661 /kartini/9013/ 301\n'
'/en/paintings/9661/ /en/paintings/9013/ 301\n'
'/en/paintings/9661 /en/paintings/9013/ 301\n'
'/kartini/9074/ /kartini/9013/ 301\n'
'/kartini/9074 /kartini/9013/ 301\n'
'/en/paintings/9074/ /en/paintings/9013/ 301\n'
'/en/paintings/9074 /en/paintings/9013/ 301\n'
+(''.join(
    f'/kartini/{h["id"][1:]}/ /kartini/{h["redirect_to"][1:]}/ 301\n'
    f'/kartini/{h["id"][1:]} /kartini/{h["redirect_to"][1:]}/ 301\n'
    f'/en/paintings/{h["id"][1:]}/ /en/paintings/{h["redirect_to"][1:]}/ 301\n'
    f'/en/paintings/{h["id"][1:]} /en/paintings/{h["redirect_to"][1:]}/ 301\n'
    for h in _HIDDEN_ART if h.get('redirect_to')
))
)
if len(LQC)!=_LQC_INIT:json.dump(LQC,open(LQF,'w'))
print('pages',len(pages),'indexable in sitemap; total files',sum(len(f) for _,_,f in os.walk(D)))
