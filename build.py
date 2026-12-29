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

SBH_BG='Година на приемане в СБХ: 1973 – по каталога на СБХ от 1987 г. и по сайта на СБХ, които архивът следва.'
SBH_EN='SBH membership: 1973, per the 1987 SBH catalogue and the SBH website, which the archive follows.'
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
    s=re.sub(r'\s*([{}:;,>~])\s*',r'\1',s)
    return s.replace(';}','}').strip()
def _min_js(s):
    s=re.sub(r'/\*[^*]*\*+(?:[^/*][^*]*\*+)*/','',s)
    out=[]
    for ln in s.splitlines():
        st=ln.strip()
        if not st or st.startswith('//'):continue
        out.append(st)
    return '\n'.join(out)
css=_min_css(open(R+'src/fonts.css',encoding='utf-8').read()+'\n'+open(R+'src/style.css',encoding='utf-8').read())
open(D+'assets/style.css','w',encoding='utf-8').write(css)
open(D+'assets/app.js','w',encoding='utf-8').write(_min_js(open(R+'src/app.js',encoding='utf-8').read()))
open(D+'assets/viewing-room.js','w',encoding='utf-8').write(_min_js(open(R+'src/viewing-room.js',encoding='utf-8').read()))
open(D+'assets/kids-studio.js','w',encoding='utf-8').write(_min_js(open(R+'src/kids-studio.js',encoding='utf-8').read()))
def ver(f):return hashlib.md5(open(D+f,'rb').read()).hexdigest()[:8]
CSSV,JSV,VRV,KSV=ver('assets/style.css'),ver('assets/app.js'),ver('assets/viewing-room.js'),ver('assets/kids-studio.js')

# Crisp SVG favicon + vector-drawn PNG icons (apple-touch-icon & 32x32)
open(D+'favicon.svg','w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#235375"/><rect x="5" y="5" width="54" height="54" rx="8" fill="none" stroke="#BBD4E6" stroke-opacity=".45" stroke-width="1.5"/><text x="32" y="43" font-family="Georgia,serif" font-size="29" font-weight="700" text-anchor="middle" fill="#FCFBF9">ВГ</text></svg>')
def _save_png_icon(size,out_path):
    im=Image.new('RGB',(size,size),'#235375');dr=ImageDraw.Draw(im)
    m=max(2,round(size*0.09));sw=max(2,round(size*0.04))
    dr.rectangle([m,m,size-m-1,size-m-1],outline='#BBD4E6',width=max(1,sw//2))
    # Geometric "VG" monogram (works reliably across all platforms without TTF dependency)
    s=size/180.0
    # V
    dr.line([(36*s,52*s),(62*s,128*s),(88*s,52*s)],fill='#FCFBF9',width=max(2,round(10*s)),joint='curve')
    # G (arch + crossbar)
    dr.arc([94*s,50*s,148*s,130*s],start=40,end=325,fill='#D7E8F3',width=max(2,round(10*s)))
    dr.line([(122*s,92*s),(148*s,92*s),(148*s,122*s)],fill='#D7E8F3',width=max(2,round(10*s)),joint='curve')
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
    "background_color":"#FCFBF9",
    "theme_color":"#FCFBF9",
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
def _qbg(s):
    s=str(s or '').strip()
    if any(c in s for c in '„“”"'):return s
    return f'„{s}“'
def _qen(s):
    s=str(s or '').strip()
    if any(c in s for c in '„“”"'):return s
    return f'“{s}”'
def _date_in_pub(pub,dt):
    if not dt:return False
    p=(pub or '').lower();d=dt.lower().strip()
    return d in p or (re.fullmatch(r'\d{4}',d) is not None and re.search(rf'\b{re.escape(d)}\b',p) is not None)
def art_alt(a):
    if a['technique']=='снимка':return 'Архивна портретна снимка на българския художник Вълко Гайдаров (1937–2009)'
    g=art_genre(a);tl=a['title'].lower();th=set(art_themes(a));tb=tech_bucket(a);tcl=(a.get('technique') or '').lower()
    if tb=='графика':
        if 'матрица' in tcl:kind='графична матрица'
        elif 'автопортрет' in tl:kind='автопортрет (графика)'
        else:kind='графика'
    elif g=='drawing':kind='рисунка'
    elif g=='portrait':kind='автопортрет' if 'автопортрет' in tl else 'портрет'
    elif g=='still-life':kind='натюрморт'
    else:
        adj=[lbl for k,lbl in _TH_ADJ_BG if k in th][:2]
        kind=(' '.join(adj)+' пейзаж') if adj else 'пейзаж'
    bits=[kind]
    if tech_known(a):bits.append('смесена техника' if a['technique']=='смесена' else a['technique'])
    if a.get('year'):bits.append(f'{a["year"]} г.')
    return f'{_qbg(a["title"])} – {", ".join(bits)} от българския художник Вълко Гайдаров (1937–2009), Кат. № VG-{a["id"][1:]}'
def tech_display(a):
    t=(a.get('technique') or '').strip()
    return t if t else 'техника и размер не са известни'
def tech_known(a):
    t=(a.get('technique') or '').strip()
    return bool(t) and t!='снимка'
def tech_bucket(a):
    if not tech_known(a):return 'unspecified'
    t=a['technique'].strip()
    if t.startswith(('суха игла','гравюра','графика','офорт','линогравюра')):return 'графика'
    for b in ('масло','акрил','акварел','рисунка','смесена'):
        if t.startswith(b):return b
    return t
def art_genre(a):
    t=a['title'].lower()
    if t.startswith(('рисунка','скица')):return 'drawing'
    if a.get('portrait') or any(w in t for w in('портрет','жена в','старци','родопчанка','баба добра','девойка','мъж','плетачка','старец','академичен етюд','почивка','момиче','момче','фигурална')) or t=='пепа':return 'portrait'
    if tech_bucket(a) in ('рисунка','графика'):return 'drawing'
    if any(w in t for w in('цветя','лилии','ваза','кана','стомна','прозорец','натюрморт','букет')):return 'still-life'
    return 'landscape'
def artform_of(a,en=False):
    tcl=(a.get('technique') or '').lower()
    if 'матрица' in tcl:return 'Printing plate' if en else 'Графична матрица'
    if tech_bucket(a)=='графика':return 'Print' if en else 'Графика'
    if tech_bucket(a)=='рисунка' or art_genre(a)=='drawing':return 'Drawing' if en else 'Рисунка'
    return 'Painting' if en else 'Живопис'
def art_surface_of(a,en=False):
    tcl=(a.get('technique') or '').lower()
    for bg,eg in (('платно','canvas'),('картон','cardboard'),('фазер','hardboard')):
        if bg in tcl:return eg if en else bg
    return ''
def art_dims_of(a):
    raw=a.get('size_cm') or (PX.get(a['id']) or {}).get('size') or ''
    m=re.search(r'(\d+(?:[.,]\d+)?)\s*[×xX/]\s*(\d+(?:[.,]\d+)?)',str(raw))
    if not m:return None
    v1=float(m.group(1).replace(',','.'));v2=float(m.group(2).replace(',','.'))
    hi,lo=(v1,v2) if v1>=v2 else (v2,v1)
    w,h=(hi,lo) if a.get('w',1)>=a.get('h',1) else (lo,hi)
    return ({"@type":"QuantitativeValue","value":w,"unitCode":"CMT"},{"@type":"QuantitativeValue","value":h,"unitCode":"CMT"})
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
    m0=art_motif(a);g0=art_genre(a);t0=a.get('technique') or '';tb0=tech_bucket(a);pair0=a.get('pair_id')
    cands=[x for x in PAINTINGS if x['id']!=a['id']]
    key=lambda x:hashlib.sha256(f"{a['id']}:{x['id']}".encode()).hexdigest()
    if tb0=='графика':
        tiers=[
            [x for x in cands if tech_bucket(x)=='графика' and x['id']!=pair0],
            [x for x in cands if tech_bucket(x)=='графика'],
            [x for x in cands if tech_bucket(x)=='рисунка' or art_genre(x)=='drawing'],
            [x for x in cands if art_motif(x)==m0],
            cands,
        ]
    elif tb0=='рисунка' or g0=='drawing':
        tiers=[
            [x for x in cands if art_motif(x)==m0 and (tech_bucket(x) in ('рисунка','графика') or art_genre(x)=='drawing')],
            [x for x in cands if tech_bucket(x) in ('рисунка','графика') or art_genre(x)=='drawing'],
            [x for x in cands if art_motif(x)==m0],
            cands,
        ]
    else:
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
NAV=[('/kartini/','Картини'),('/zala/','Виртуална зала'),('/kartini/galeriya-smolyan/','Галерия Смолян'),('/biografiya/','Биография'),('/izlozhbi/','Изложби'),('/presa/','Преса')]
ARCH_NAV=[('/yubiley-2027/','Юбилей 2027'),('/mesta/','Местата на Вълко'),('/hronologia/','Хронология'),('/kritici/','Критици'),('/filmi/','Филми'),('/atelie/','Малко ателие'),('/galeriya-smolyan/','История на ХГ – Смолян'),('/otlichiya/','Отличия'),('/arhivni-snimki/','Архивни снимки'),('/kolekciya/','От колекцията на Вълко'),('/printove/','Музейни принтове'),('/podkrepi/','Подкрепи архива'),('/za-arhiva/','За архива'),('/kontakt/','Контакт и принос')]
ARCH_GROUPS=[
    ('Изследвания и история',[('/yubiley-2027/','90 години · Юбилей 2027'),('/mesta/','Местата на Вълко'),('/hronologia/','Хронология'),('/kritici/','Критици'),('/filmi/','Филми'),('/atelie/','Малко ателие'),('/galeriya-smolyan/','История на ХГ – Смолян'),('/otlichiya/','Отличия'),('/arhivni-snimki/','Архивни снимки'),('/kolekciya/','От колекцията на Вълко')]),
    ('Принтове и партньори',[('/printove/','Музейни принтове')]),
    ('Подкрепа и контакт',[('/podkrepi/','Подкрепи архива'),('/za-arhiva/','За архива'),('/kontakt/','Контакт и принос')]),
]
PILOT_PRINT_IDS=['p0001','p0005','p0009','p0010','p0014','p0017','p0050','p0051','p0295','p0044','p0138','p0301','p0013','p0227']
PILOT_PRINT_SET=set(PILOT_PRINT_IDS)
ARCH_PATHS={h for h,_ in ARCH_NAV}

_PRELOAD_BG=(
    '<link rel="preload" href="/assets/fonts/co3bmX5slCNuHLi8bLeY9MK7whWMhyjYrXtKky2F7i6C.woff2" as="font" type="font/woff2" crossorigin>'
    '<link rel="preload" href="/assets/fonts/vEFI2_tTDB4M7-auWDN0ahZJW1gf8te1Xb7GlMo.woff2" as="font" type="font/woff2" crossorigin>'
    '<link rel="preload" href="/assets/fonts/UcC73FwrK3iLTeHuS_nVMrMxCp50SjIa0ZL7SUc.woff2" as="font" type="font/woff2" crossorigin>'
)
_PRELOAD_EN=(
    '<link rel="preload" href="/assets/fonts/co3bmX5slCNuHLi8bLeY9MK7whWMhyjYqXtKky2F7g.woff2" as="font" type="font/woff2" crossorigin>'
    '<link rel="preload" href="/assets/fonts/vEFI2_tTDB4M7-auWDN0ahZJW1gb8te1Xb7G.woff2" as="font" type="font/woff2" crossorigin>'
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
<meta name="theme-color" content="#FCFBF9"><link rel="icon" href="/favicon.ico" sizes="any"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="icon" href="/favicon-32x32.png" sizes="32x32" type="image/png"><link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png"><link rel="manifest" href="/manifest.webmanifest">
<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="{"Vulko Gaydarov Archive" if lang=="en" else "Архив „Вълко Гайдаров“"}"><meta property="og:locale" content="{"en_GB" if lang=="en" else "bg_BG"}">{og_alt}<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{ogu}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{E(title)}"><meta name="twitter:description" content="{E(desc)}"><meta name="twitter:image" content="{ogu}">{extra}
{('<meta name="google-site-verification" content="'+E(A.gsc_token)+'">') if (A.gsc_token and not PREVIEW) else ''}
{pre}
<link rel="stylesheet" href="/assets/style.css?v={CSSV}">'''
    for l in ld:h+='<script type="application/ld+json">'+json.dumps(l,ensure_ascii=False,separators=(',',':'))+'</script>'
    return h+'</head>'

_PAGE_HEAD_RE=re.compile(r'^\s*((?:<(?:nav|p)\s+class="crumb[^"]*"[^>]*>.*?</(?:nav|p)>\s*)?(?:<span\s+class="kick"[^>]*>.*?</span>\s*)?<h1\b[^>]*>.*?</h1>(?:\s*<p\s+class="sub"[^>]*>.*?</p>)?)',re.S)
def _wrap_page_head(body):
    ls=body.lstrip()
    if ls.startswith(('<div class="gal-head">','<div class="page-head">')):return body
    m=_PAGE_HEAD_RE.match(body)
    if not m:return body
    return '<div class="page-head">'+m.group(1)+'</div>'+body[m.end():]

def shell(path,title,desc,body,og='/img/og/home.jpg',ld=(),hero='',robots=None,extra='',active=None,bodyclass='',og_type='website',extra_scripts=()):
    if not hero and 'dark-page' not in bodyclass:body=_wrap_page_head(body)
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
    ft='''<footer><div class="ft-grid"><div><p class="ft-h">Архив „Вълко Гайдаров“</p><p>Създава се със съдействието на <b>Регионална библиотека „Николай Вранчев“ – Смолян</b> (библиографска справка № 37/2026), материали от <b>Художествена галерия – Смолян</b>, <b>Държавен архив – Смолян</b> и семейния архив.</p></div><div><p class="ft-h">Раздели</p><ul>'''+''.join(f'<li><a href="{h}">{t}</a></li>' for h,t in ft_links)+f'''</ul></div><div><p class="ft-h">Достъп и контакти</p><p><a href="mailto:{EMAIL}">{EMAIL}</a> · <a href="/kontakt/">Връзка с архива</a> · <a href="/poveritelnost/">Поверителност</a></p><p><a href="{enp}" hreflang="en" lang="en">English version</a> · <a href="{FB_URL}" rel="noopener" target="_blank">Facebook</a> · <a href="{IG_URL}" rel="noopener" target="_blank">Instagram</a> · <a href="{YT_URL}" rel="noopener" target="_blank">YouTube</a></p><p><button type="button" class="link-btn" data-consent>Настройки за бисквитките</button></p></div></div><div class="ft-copy"><span>Дигитален архив на творчеството на Вълко Гайдаров (27.01.1937 – 7.02.2009)</span><span>{COPY}</span></div></footer>'''
    xjs=''.join(f'<script src="{s}" defer></script>' for s in extra_scripts)
    return head(title,desc,path,og,ld,robots,extra=extra,og_type=og_type)+f'''<body class="{bodyclass}"><a class="skip" href="#main">Към съдържанието</a>{banner}
<header class="top"><a href="/" class="brand">Вълко Гайдаров <span>1937–2009</span></a><nav id="site-nav" aria-label="Основно меню">{nav}</nav><div class="top-acts"><button type="button" class="icon-btn search-open" aria-label="Търсене в архива" title="Търсене (/)">⌕</button><a class="lang" href="{enp}" hreflang="en" lang="en" title="English version">EN</a><button type="button" class="icon-btn menu-btn" aria-expanded="false" aria-controls="site-nav" aria-label="Меню">☰</button></div></header>
{smodal}{hero}<main id="main">{body}</main>{ft}
<script src="/assets/app.js?v={JSV}" defer></script>{xjs}</body></html>'''

def write(path,content,images=(),index=True,lastmod=None):
    fp=D+path.lstrip('/')
    if path.endswith('/'):fp+='index.html'
    os.makedirs(os.path.dirname(fp),exist_ok=True);open(fp,'w').write(content)
    if index:pages.append((path,lastmod or TODAY,images))

PERSON={"@context":"https://schema.org","@type":"Person","@id":PERSON_ID,"name":NAME,"alternateName":["Vulko Gaydarov","Vulko Gaidarov","Вълко Димитров Гайдаров"],"description":"Български художник от Родопите (Девин, 1937 – София, 2009). Работи в Художествената галерия в Смолян от основаването ѝ през 1964 г. – уредник от 1 юли 1964 г. и директор от 1971 до 2003 г. Член на Съюза на българските художници от 1973 г. (по каталога на СБХ, 1987, и сайта на СБХ).","birthDate":"1937-01-27","birthPlace":{"@type":"Place","name":"Девин, България"},"deathDate":"2009-02-07","deathPlace":{"@type":"Place","name":"София, България"},"jobTitle":"Художник","alumniOf":{"@type":"CollegeOrUniversity","name":"Национална художествена академия – София"},"worksFor":{"@type":"Organization","name":"Художествена галерия – Смолян"},"nationality":{"@type":"Country","name":"България"},"memberOf":{"@type":"Organization","name":SBH},"url":SITE+"/","sameAs":[FB_URL,IG_URL,YT_URL,WD_URL]}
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
    return f'<a class="card"{ida} data-type="{ptype(i)}" data-dec="{dec(i)}" data-yr="{yr(i) or "nd"}" href="/presa/{i["id"]}/"><img style="{cardlq(i)}" src="{imgv("/img/s/"+i["id"]+"-card.webp")}" width="700" height="392" alt="Скан на {E(_qbg(i["title"]))}, {E(i["publication"])}" loading="lazy" decoding="async"><div><span class="meta">{yr(i) or "без дата"} · {E(i["publication"])}</span><p class="card-h">{E(i["title"])}</p><span class="meta">{E(i["author"] or "без подпис")}</span>{(" "+b) if b else ""}</div></a>'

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
if 'p0398' in art_by_id:PERSON['image']=SITE+ai(art_by_id['p0398'],'full')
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
try:
    VR=json.load(open(R+'data/viewing-room.json',encoding='utf-8'))
except Exception:
    VR={'chapters':[]}
try:
    KS=json.load(open(R+'data/kids-studio.json',encoding='utf-8'))
except Exception:
    KS={'palette':[],'works':[]}
_FEAT_BY_ID={str(_w.get('work_id','')):_w for _w in FEAT_WORKS if _w.get('work_id')}
def vr_stage_img(a):
    n=a['id'][1:]
    hp=f'/img/hero/{n}-hero.webp'
    fw=_FEAT_BY_ID.get(a['id'])
    if fw and os.path.exists(D+hp.lstrip('/')):
        return imgv(hp),int(fw.get('hero_width') or a['w']),int(fw.get('hero_height') or a['h'])
    if os.path.exists(D+hp.lstrip('/')):
        with Image.open(D+hp.lstrip('/')) as _him:
            _hw,_hh=_him.size
        return imgv(hp),_hw,_hh
    vp=f'/img/vr/{n}-vr.webp'
    if os.path.exists(D+vp.lstrip('/')):
        with Image.open(D+vp.lstrip('/')) as _vim:
            _vw,_vh=_vim.size
        return imgv(vp),_vw,_vh
    fp=D+f'img/a/{n}-full.webp'
    if os.path.exists(fp):
        with Image.open(fp) as _fim:
            _fw,_fh=_fim.size
        return ai(a,'full'),_fw,_fh
    return ai(a,'full'),a['w'],a['h']
def viewing_room_page(lang):
    en=(lang=='en')
    chs=VR.get('chapters') or []
    paces=VR.get('paces') or [8,12,18]
    def_pace=int(VR.get('default_pace') or 12)
    base_url='/en/paintings/' if en else '/kartini/'
    page_url='/en/viewing-room/' if en else '/zala/'
    all_works=[]
    ch_cards=[]
    ch_pills=[]
    list_items=[]
    first_credit=''
    gidx=0
    for cidx,ch in enumerate(chs):
        cid=str(ch.get('id') or f'ch-{cidx+1}')
        cnum=str(ch.get('num') or cidx+1)
        ctitle=(ch.get('title') or {}).get(lang,'')
        csub=(ch.get('subtitle') or {}).get(lang,'')
        qobj=ch.get('quote') or {}
        qtxt=(qobj.get('text') or {}).get(lang,'')
        qauth=(qobj.get('author') or {}).get(lang,'')
        qyr=str(qobj.get('year') or '')
        qsrc=str(qobj.get('source_id') or '')
        qhref=(f'/en/press/{qsrc}/' if en else f'/presa/{qsrc}/') if qsrc else ''
        raw_works=ch.get('works') or [{'id':wid} for wid in (ch.get('work_ids') or [])]
        wentries=[]
        for _rw in raw_works:
            _wid=_rw['id'] if isinstance(_rw,dict) else str(_rw)
            if _wid not in art_by_id:continue
            _cam=str(_rw.get('camera') or 'slow-push') if isinstance(_rw,dict) else 'slow-push'
            _foc=_rw.get('focus') if (isinstance(_rw,dict) and isinstance(_rw.get('focus'),list) and len(_rw['focus'])==2) else [0.5,0.5]
            _zoom=float(_rw['zoom']) if (isinstance(_rw,dict) and _rw.get('zoom')) else 0.0
            wentries.append((art_by_id[_wid],_cam,float(_foc[0]),float(_foc[1]),_zoom))
        if not wentries:continue
        thumbs=[]
        for a,_cam,_fx,_fy,_zoom in wentries:
            n=a['id'][1:]
            t=title_en(a) if en else a['title']
            tech=(tech_en(a) if en else (('смесена техника' if a.get('technique')=='смесена' else a.get('technique','')) if tech_known(a) else ''))
            yr_s=str(a['year']) if a.get('year') else ''
            alt=en_alt(a) if en else art_alt(a)
            full_u,fw,fh=vr_stage_img(a)
            href=f'{base_url}{n}/'
            _zattr=f' data-zoom="{_zoom:.2f}"' if _zoom>0 else ''
            _start_lbl=('Start tour from this painting' if en else 'Започни разходката от тази картина')
            _tmeta=(f'{tech} · VG-{n}' if tech else f'VG-{n}')
            thumbs.append(
                f'<button type="button" class="vr-thumb" data-vr-item data-idx="{gidx}" data-ch-idx="{cidx}" '
                f'data-id="VG-{n}" data-title="{E(t)}" data-tech="{E(tech)}" data-year="{E(yr_s)}" '
                f'data-href="{href}" data-full="{full_u}" data-w="{fw}" data-h="{fh}" data-alt="{E(alt)}" '
                f'data-cam="{E(_cam)}" data-fx="{_fx:.3f}" data-fy="{_fy:.3f}"{_zattr} '
                f'title="{E(_start_lbl)}" aria-label="{E(_start_lbl+": "+t)}">'
                f'<span class="vr-thumb-img" style="{lqip(ai(a,480))}"><img src="{ai(a,480)}" width="{a["w"]}" height="{a["h"]}" alt="{E(alt)}" loading="lazy" decoding="async" draggable="false"></span>'
                f'<span class="vr-thumb-cap">{E(t)}</span>'
                f'<span class="vr-thumb-meta">{E(_tmeta)}</span></button>'
            )
            list_items.append({
                "@type":"ListItem","position":gidx+1,
                "item":{
                    "@type":"VisualArtwork","name":t,"url":SITE+href,"image":SITE+full_u,
                    "creator":{"@type":"Person","@id":PERSON_ID,"name":"Vulko Gaydarov" if en else NAME},
                    **({"artMedium":tech} if tech else {}),
                    **({"dateCreated":yr_s} if yr_s else {})
                }
            })
            all_works.append((a,full_u))
            gidx+=1
        cnt_lbl=(f'{len(wentries)} paintings' if en else f'{len(wentries)} картини')
        start_lbl=(f'Begin Chapter {cnum}' if en else f'Започни от Глава {cnum}')
        q_cite=f'<a href="{qhref}">{E(qauth)}</a>' if (qhref and qauth) else E(qauth)
        q_html=(f'<blockquote class="vr-ch-quote"><p>{("“" if en else "„")+E(qtxt)+("”" if en else "“")}</p>'
                f'<footer>— {q_cite}{(" ("+E(qyr)+")") if qyr else ""}</footer></blockquote>') if qtxt else ''
        au_obj=ch.get('audio') or {}
        au_fn=os.path.basename(str(au_obj.get('file') or ''))
        au_url=f'/assets/audio/{au_fn}?v={ver("assets/audio/"+au_fn)}' if (au_fn and os.path.exists(D+'assets/audio/'+au_fn)) else ''
        au_cred=str((au_obj.get('credit') or {}).get(lang,''))
        if au_url and not first_credit:first_credit=au_cred
        ch_cards.append(
            f'<section class="vr-ch-card" id="chapter-{E(cid)}" data-vr-chapter data-ch-idx="{cidx}" '
            f'data-ch-id="{E(cid)}" data-ch-num="{E(cnum)}" data-ch-title="{E(ctitle)}" '
            f'data-ch-quote="{E(qtxt)}" data-ch-author="{E(qauth)}" data-ch-year="{E(qyr)}" '
            f'data-ch-audio="{E(au_url)}" data-ch-credit="{E(au_cred)}">'
            f'<div class="vr-ch-head"><div><span class="kick">{("Chapter " if en else "Глава ")}{E(cnum)} · {cnt_lbl}</span>'
            f'<h2>{E(ctitle)}</h2><p class="vr-ch-sub">{E(csub)}</p></div>'
            f'<button type="button" class="btn alt vr-ch-btn" data-vr-ch-start="{cidx}">{start_lbl} →</button></div>'
            f'{q_html}<div class="vr-ch-grid">{"".join(thumbs)}</div></section>'
        )
        ch_pills.append(f'<button type="button" class="vr-ch-pill" data-vr-ch-pill="{cidx}" aria-label="{E(cnum+". "+ctitle)}"><span class="vr-ch-num">{E(cnum)}</span><span class="vr-ch-name">. {E(ctitle)}</span></button>')
    total=len(all_works)
    kick='Curated digital exhibition · 4 chapters' if en else 'Курирана дигитална изложба · 4 глави'
    h1='Viewing Room' if en else 'Зала за съзерцание'
    intro=(f'A quiet, full-screen walk through {total} selected paintings and watercolours by Vulko Gaydarov, arranged in four thematic chapters with archival critical notes and four classical guitar pieces.'
           if en else
           f'Тиха пълноекранна разходка сред {total} подбрани картини и акварели на Вълко Гайдаров, подредени в четири кураторски глави с архивни цитати от критиката и четири класически китарни пиеси.')
    btn_start='Begin the walk' if en else 'Започни разходката'
    btn_fs='Full screen' if en else 'На цял екран'
    skip_lbl='Skip' if en else 'Пропусни'
    hint='Keyboard: ← / → change · Space pause · F full screen · Esc exit · Swipe on mobile.' if en else 'Клавиатура: ← / → смяна · Space пауза · F цял екран · Esc изход · Плъзгане на мобилен.'
    pace_opts=''.join(f'<option value="{p}"{" selected" if p==def_pace else ""}>{p} {"sec" if en else "сек."}</option>' for p in paces)
    music_lbl='\u266a Music: off' if en else '\u266a Музика: изкл.'
    next_trk_lbl='Next piece' if en else 'Следваща пиеса'
    audio_html=(f'<button type="button" class="vr-btn" data-vr-music aria-pressed="false">{music_lbl}</button>'
                f'<button type="button" class="vr-btn vr-track-next" data-vr-track-next aria-label="{next_trk_lbl}" title="{next_trk_lbl}">&#9197;</button>'
                f'<audio data-vr-audio="0" preload="none"></audio>'
                f'<audio data-vr-audio="1" preload="none"></audio>')
    credit_html=f'<p class="vr-credit" data-vr-credit hidden>{E(first_credit)}</p>'
    lobby=(f'<div class="vr-lobby" data-vr-root>'
           f'<div class="page-head"><p class="crumb"><a href="{"/en/" if en else "/"}">← {"Home" if en else "Начало"}</a></p>'
           f'<span class="kick">{E(kick)}</span><h1>{E(h1)}</h1><p class="sub">{E(intro)}</p>'
           f'<div class="vr-hero-acts">'
           f'<button type="button" class="btn" data-vr-start>{btn_start} →</button>'
           f'<button type="button" class="btn alt" data-vr-fs-start>&#x26F6; {btn_fs}</button>'
           f'</div><p class="meta vr-hint">{E(hint)}</p></div>'
           f'<div class="vr-chapters">{"".join(ch_cards)}</div>'
           f'<div class="vr-room dark-wall" id="vr-room" hidden role="dialog" aria-modal="true" aria-label="{E(h1)}" tabindex="-1">'
           f'<div class="vr-stage" data-vr-stage>'
           f'<div class="vr-layer" aria-hidden="false"><img class="vr-amb" alt="" aria-hidden="true" draggable="false"><div class="vr-frame"><img class="vr-img" alt="" draggable="false"></div></div>'
           f'<div class="vr-layer" aria-hidden="false"><img class="vr-amb" alt="" aria-hidden="true" draggable="false"><div class="vr-frame"><img class="vr-img" alt="" draggable="false"></div></div>'
           f'</div>'
           f'<div class="vr-curtain" data-vr-curtain role="status" aria-live="polite" hidden>'
           f'<div class="vr-curtain-inner">'
           f'<span class="kick" data-vr-il-kicker></span><p class="vr-il-title" data-vr-il-title></p>'
           f'<p class="vr-il-quote" data-vr-il-quote></p><p class="vr-il-meta" data-vr-il-meta></p>'
           f'<button type="button" class="vr-btn vr-curtain-skip" data-vr-curtain-skip>{skip_lbl} →</button>'
           f'</div></div>'
           f'<div class="vr-top">'
           f'<button type="button" class="vr-btn vr-exit" data-vr-exit>← {"Exit" if en else "Изход"}</button>'
           f'<div class="vr-ch-nav" role="tablist" aria-label="{"Chapters" if en else "Глави"}">{"".join(ch_pills)}</div>'
           f'<span class="vr-top-cnt" data-vr-count aria-live="polite">1 / {total}</span>'
           f'<div class="vr-progress" aria-hidden="true"><span data-vr-progress></span></div>'
           f'</div>'
           f'<div class="vr-bar">'
           f'<div class="vr-slide-prog" aria-hidden="true"><span data-vr-slide-prog></span></div>'
           f'<div class="vr-cap"><span class="vr-cap-ch" data-vr-cap-ch></span>'
           f'<a class="vr-cap-title" data-vr-cap-title href="{base_url}"></a>'
           f'<span class="vr-cap-meta" data-vr-cap-meta></span></div>'
           f'<div class="vr-ctrls">'
           f'<button type="button" class="vr-btn" data-vr-prev aria-label="{"Previous painting" if en else "Предишна картина"}">&#8249;</button>'
           f'<button type="button" class="vr-btn" data-vr-pause aria-pressed="false">&#10074;&#10074; {"Pause" if en else "Пауза"}</button>'
           f'<button type="button" class="vr-btn" data-vr-next aria-label="{"Next painting" if en else "Следваща картина"}">&#8250;</button>'
           f'<select class="vr-btn vr-pace" data-vr-pace aria-label="{"Slide pace" if en else "Темпо на смяна"}">{pace_opts}</select>'
           f'<button type="button" class="vr-btn" data-vr-motion aria-pressed="true">{"Motion: on" if en else "Движение: вкл."}</button>'
           f'<button type="button" class="vr-btn" data-vr-wall aria-pressed="false">{"Light wall" if en else "Светла стена"}</button>'
           f'<button type="button" class="vr-btn" data-vr-fit aria-pressed="false">{"Fill screen" if en else "Запълни екрана"}</button>'
           f'{audio_html}'
           f'<button type="button" class="vr-btn" data-vr-fs aria-pressed="false">{btn_fs}</button>'
           f'</div>{credit_html}</div>'
           f'</div></div>')
    og=str(VR.get('og_img') or '/img/og/hero-9892.jpg')
    if not os.path.exists(D+og.lstrip('/')):og='/img/og/a-9892.jpg' if os.path.exists(D+'img/og/a-9892.jpg') else FEAT_OG
    title='Viewing Room – Curated Exhibition – Vulko Gaydarov' if en else 'Зала за съзерцание – курирана изложба – Вълко Гайдаров'
    desc=intro
    ld=[
        {"@context":"https://schema.org","@type":"CollectionPage","name":h1,"description":desc,"url":SITE+page_url,"inLanguage":lang,"about":{"@id":PERSON_ID},"numberOfItems":total,"mainEntity":{"@type":"ItemList","numberOfItems":total,"itemListElement":list_items}},
        crumbs(('Home','/en/'),('Viewing Room',page_url)) if en else crumbs(('Начало','/'),('Зала за съзерцание',page_url))
    ]
    simgs=[SITE+all_works[0][1]] if all_works else []
    return title,desc,lobby,og,ld,simgs
def kids_studio_page(lang):
    en=(lang=='en')
    page_url='/en/kids-studio/' if en else '/atelie/'
    h1='Kids’ Studio' if en else 'Малко ателие'
    intro=(
        'Online colouring studio and printable A4 sheets inspired by 12 paintings of Vulko Gaydarov. Colour directly with a bucket fill, soft watercolour, or brush — or print a clean black-and-white outline for crayons and pencils.'
        if en else
        'Онлайн ателие за оцветяване и черно-бели листове за печат на A4 по 12 картини на Вълко Гайдаров. Оцветявайте с кофичка, мек акварел или четка — или принтирайте чист контур за моливи и пастели.'
    )
    kick='For children & families · Interactive studio' if en else 'За деца и семейства · Интерактивно ателие'
    diff_labels=(
        {'easy':'Easy','medium':'Medium','detailed':'Detailed'}
        if en else
        {'easy':'Лесна','medium':'Средна','detailed':'Детайлна'}
    )
    works_cfg=KS.get('works') or []
    valid=[]
    for w in works_cfg:
        a=art_by_id.get(str(w.get('id','')))
        if not a:continue
        n=a['id'][1:]
        lp=f'/img/atelie/{n}-line.png'
        if not os.path.exists(D+lp.lstrip('/')):continue
        lw,lh=a['w'],a['h']
        try:
            with Image.open(D+lp.lstrip('/')) as _lim:lw,lh=_lim.size
        except Exception:pass
        valid.append((w,a,n,imgv(lp),lw,lh))
    total=len(valid)
    cnt_e=sum(1 for w,_,_,_,_,_ in valid if w.get('difficulty')=='easy')
    cnt_m=sum(1 for w,_,_,_,_,_ in valid if w.get('difficulty')=='medium')
    cnt_d=sum(1 for w,_,_,_,_,_ in valid if w.get('difficulty')=='detailed')
    cards_html=[]
    list_items=[]
    for idx,(w,a,n,lurl,lw,lh) in enumerate(valid):
        t_bg=a['title']
        t_disp=title_en(a) if en else t_bg
        raw_tech=str(a.get('technique') or '').strip()
        tech_disp=(EN.TECH.get(raw_tech,raw_tech) if en else raw_tech) if raw_tech else ''
        prompt=str(w.get('prompt_en') if en else w.get('prompt_bg') or '')
        diff=str(w.get('difficulty') or 'medium')
        dlbl=diff_labels.get(diff,diff)
        cat_no=str(w.get('cat_no') or f'VG-{n}')
        art_url=str(w.get('en_url') if en else w.get('bg_url') or (f'/en/paintings/{n}/' if en else f'/kartini/{n}/'))
        thumb_url=ai(a,480)
        orig_url=ai(a,1000)
        btn_col='Colour here' if en else 'Оцвети тук'
        btn_pr='Print A4' if en else 'Принтирай A4'
        cards_html.append(
            f'<article class="ks-card" data-id="{a["id"]}" data-num="{n}" data-cat="{E(cat_no)}"'
            f' data-title="{E(t_disp)}" data-tech="{E(tech_disp)}" data-prompt="{E(prompt)}"'
            f' data-diff="{E(diff)}" data-url="{E(art_url)}" data-line="{E(lurl)}"'
            f' data-thumb="{E(thumb_url)}" data-orig="{E(orig_url)}" data-w="{lw}" data-h="{lh}">'
            f'<div class="ks-card-vis" data-ks-open="{a["id"]}" role="button" tabindex="0" aria-label="{E(btn_col+": "+t_disp)}">'
            f'<div class="ks-vis-half ks-vis-orig"><img src="{thumb_url}" width="{a["w"]}" height="{a["h"]}" alt="{E(t_disp)}" loading="lazy" decoding="async" draggable="false"></div>'
            f'<div class="ks-vis-half ks-vis-line"><img src="{lurl}" width="{lw}" height="{lh}" alt="" loading="lazy" decoding="async" draggable="false"></div>'
            f'</div>'
            f'<div class="ks-card-body">'
            f'<div class="ks-card-meta"><span class="ks-diff ks-diff-{E(diff)}">{E(dlbl)}</span><span class="ks-cat">{E(cat_no)}</span></div>'
            f'<h2>{E(t_disp)}</h2>'
            f'<p>{E(prompt)}</p>'
            f'<div class="ks-card-acts">'
            f'<button type="button" class="btn ks-btn-col" data-ks-open="{a["id"]}">{btn_col}</button>'
            f'<button type="button" class="btn alt ks-btn-pr" data-ks-print-card="{a["id"]}">{btn_pr}</button>'
            f'</div></div></article>'
        )
        list_items.append({"@type":"ListItem","position":idx+1,"name":t_disp,"url":SITE+art_url})
    swatches_html=''.join(
        f'<button type="button" class="ks-swatch" data-ks-color="{E(sw["hex"])}" data-ks-name="{E(sw["en"] if en else sw["bg"])}"'
        f' title="{E(sw["en"] if en else sw["bg"])}" aria-label="{E(sw["en"] if en else sw["bg"])}" aria-pressed="false"'
        f' style="background:{E(sw["hex"])}"></button>'
        for sw in (KS.get('palette') or [])
    )
    ic_bucket='<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M5 11l6-6 8 8-6 6-8-8z"/><path d="M19 15s2 2.4 2 3.8a2 2 0 1 1-4 0c0-1.4 2-3.8 2-3.8z"/><path d="M8 8L6 4"/></svg>'
    ic_wc='<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3c-3.8 4.6-6.5 8-6.5 11a6.5 6.5 0 0 0 13 0c0-3-2.7-6.4-6.5-11z"/></svg>'
    ic_brush='<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M18.4 3.6a2 2 0 0 1 2.8 2.8l-9.2 9.2-3.5.7.7-3.5 9.2-9.2z"/><path d="M5 19c0-2 1.2-3.3 3-3.3 1.4 0 2.5 1 2.5 2.4 0 1.8-1.8 2.9-5.5 2.9 0-.6 0-1.3 0-2z"/></svg>'
    ic_eraser='<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M20 20H7l-4-4 11-11 7 7-5 5"/><path d="M9.5 9.5l5 5"/></svg>'
    ic_dropper='<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19.5 4.5a2.1 2.1 0 0 0-3 0l-2.8 2.8-1.4-1.4-1.4 1.4 1.4 1.4-6.9 6.9a2 2 0 0 0-.5.9l-.8 3.2 3.2-.8a2 2 0 0 0 .9-.5l6.9-6.9 1.4 1.4 1.4-1.4-1.4-1.4 2.8-2.8a2.1 2.1 0 0 0 0-3z"/></svg>'
    first_lurl=valid[0][3] if valid else ''
    first_turl=ai(valid[0][1],480) if valid else ''
    first_ourl=ai(valid[0][1],1000) if valid else ''
    crumbs_html=(
        f'<nav class="crumb" aria-label="Breadcrumb"><a href="/en/">Home</a> › {h1}</nav>'
        if en else
        f'<nav class="crumb" aria-label="Навигация"><a href="/">Начало</a> › {h1}</nav>'
    )
    body=(
        f'<style id="ks-page-orient">@page{{size:A4 landscape;margin:10mm}}</style>'
        f'{crumbs_html}<span class="kick">{kick}</span><h1>{h1}</h1><p class="sub">{intro}</p>'
        f'<div class="ks-root" id="ks-root" data-lang="{lang}">'
        f'<section class="ks-picker" id="ks-picker" aria-label="{"Choose a painting" if en else "Избери картина"}">'
        f'<div class="ks-filter-row">'
        f'<div class="filters" role="group" aria-label="{"Filter by difficulty" if en else "Филтър по трудност"}">'
        f'<button type="button" class="on" data-ks-diff="" aria-pressed="true">{"All" if en else "Всички"} ({total})</button>'
        f'<button type="button" data-ks-diff="easy" aria-pressed="false">{"Easy" if en else "Лесни"} ({cnt_e})</button>'
        f'<button type="button" data-ks-diff="medium" aria-pressed="false">{"Medium" if en else "Средни"} ({cnt_m})</button>'
        f'<button type="button" data-ks-diff="detailed" aria-pressed="false">{"Detailed" if en else "Детайлни"} ({cnt_d})</button>'
        f'</div>'
        f'<p class="meta ks-count" id="ks-count" role="status" aria-live="polite">{"Showing "+str(total)+" of "+str(total)+" artworks" if en else "Показани "+str(total)+" от "+str(total)+" картини"}</p>'
        f'</div>'
        f'<div class="ks-grid">{"".join(cards_html)}</div>'
        f'</section>'
        f'<section class="ks-studio" id="ks-studio" hidden aria-label="{"Colouring workspace" if en else "Работно ателие"}">'
        f'<div class="ks-topbar">'
        f'<button type="button" class="btn alt ks-back" id="ks-back">← {"All 12 paintings" if en else "Всички 12 картини"}</button>'
        f'<div class="ks-st-head"><h2 id="ks-st-title"></h2><p id="ks-st-prompt"></p></div>'
        f'<div class="ks-top-acts">'
        f'<button type="button" class="ks-act-btn ks-orig-btn on" id="ks-orig-btn" aria-expanded="true" aria-controls="ks-orig-panel">{"Hide original" if en else "Сгъни оригинала"}</button>'
        f'<a class="ks-cat-link" id="ks-st-cat" href="/kartini/"></a>'
        f'</div>'
        f'</div>'
        f'<div class="ks-workspace">'
        f'<div class="ks-stage-area" id="ks-stage-area">'
        f'<div class="ks-stage">'
        f'<div class="ks-canvas-wrap" id="ks-canvas-wrap">'
        f'<canvas id="ks-paint" aria-label="{"Colouring canvas" if en else "Платно за оцветяване"}"></canvas>'
        f'<canvas id="ks-stroke" class="ks-stroke-layer" aria-hidden="true"></canvas>'
        f'<canvas id="ks-lines" class="ks-lines-layer" aria-hidden="true"></canvas>'
        f'<div class="ks-loading" id="ks-loading" hidden>{"Loading outline…" if en else "Зареждане на контура…"}</div>'
        f'</div></div>'
        f'<aside class="ks-orig-panel" id="ks-orig-panel" aria-label="{"Original" if en else "Оригинал"}">'
        f'<div class="ks-orig-hd">'
        f'<span class="ks-sec-lbl">{"Original" if en else "Оригинал"}</span>'
        f'<button type="button" class="ks-orig-close" id="ks-orig-close" aria-label="{"Hide original" if en else "Сгъни оригинала"}">{"Hide" if en else "Сгъни"}</button>'
        f'</div>'
        f'<div class="ks-orig-media">'
        f'<div class="ks-orig-img-wrap" id="ks-orig-img-wrap">'
        f'<img id="ks-orig-img" src="{first_turl}" alt="" decoding="sync">'
        f'<span class="ks-orig-dot" id="ks-orig-dot" hidden aria-hidden="true"></span>'
        f'</div>'
        f'<div class="ks-orig-info">'
        f'<div class="ks-orig-cap"><b id="ks-orig-title"></b><span id="ks-orig-meta"></span><a id="ks-orig-link" href="/kartini/">{"Open in catalogue →" if en else "Отвори в каталога →"}</a></div>'
        f'<div class="ks-compass" aria-label="{"Colour compass" if en else "Цветен компас"}">'
        f'<div class="ks-compass-hd">'
        f'<span class="ks-sec-lbl">{"Colour compass" if en else "Цветен компас"}</span>'
        f'<button type="button" class="ks-pick-btn" id="ks-pick-orig" aria-pressed="false">{ic_dropper}<span>{"Pick colour" if en else "Вземи цвят"}</span></button>'
        f'</div>'
        f'<p class="ks-pick-hint" id="ks-pick-hint" hidden>{"Tap anywhere on the original to pick its colour." if en else "Докосни място от оригинала, за да вземеш цвета."}</p>'
        f'<div class="ks-compass-swatches" id="ks-compass-swatches" role="group" aria-label="{"Colours from original" if en else "Цветове от оригинала"}"></div>'
        f'</div></div></div>'
        f'</aside>'
        f'</div>'
        f'<aside class="ks-tools" aria-label="{"Tools and palette" if en else "Инструменти и палитра"}">'
        f'<div class="ks-tool-sec"><span class="ks-sec-lbl">{"Tool" if en else "Инструмент"}</span>'
        f'<div class="ks-tool-grid">'
        f'<button type="button" class="ks-tool-btn on" data-ks-tool="bucket" aria-pressed="true">{ic_bucket}<span>{"Tap to fill" if en else "Запълни елемент"}</span></button>'
        f'<button type="button" class="ks-tool-btn" data-ks-tool="watercolour" aria-pressed="false">{ic_wc}<span>{"Watercolour" if en else "Акварел"}</span></button>'
        f'<button type="button" class="ks-tool-btn" data-ks-tool="brush" aria-pressed="false">{ic_brush}<span>{"Brush" if en else "Четка"}</span></button>'
        f'<button type="button" class="ks-tool-btn" data-ks-tool="eraser" aria-pressed="false">{ic_eraser}<span>{"Eraser" if en else "Гумичка"}</span></button>'
        f'</div></div>'
        f'<div class="ks-tool-sec"><span class="ks-sec-lbl">{"Brush size" if en else "Размер"}</span>'
        f'<div class="ks-sizes">'
        f'<button type="button" class="ks-sz-btn" data-ks-size="s" aria-pressed="false">S</button>'
        f'<button type="button" class="ks-sz-btn on" data-ks-size="m" aria-pressed="true">M</button>'
        f'<button type="button" class="ks-sz-btn" data-ks-size="l" aria-pressed="false">L</button>'
        f'</div></div>'
        f'<div class="ks-tool-sec"><div class="ks-pal-head"><span class="ks-sec-lbl">{"Vulko’s Palette" if en else "Палитрата на Вълко"}</span><span class="ks-color-name" id="ks-color-name"></span></div>'
        f'<div class="ks-palette">{swatches_html}'
        f'<label class="ks-swatch ks-custom" title="{"Custom colour" if en else "Собствен цвят"}" aria-label="{"Custom colour" if en else "Собствен цвят"}">'
        f'<input type="color" id="ks-custom-color" value="#235375"><span aria-hidden="true">+</span></label>'
        f'</div></div>'
        f'<div class="ks-tool-sec ks-hist-acts">'
        f'<button type="button" class="ks-act-btn" id="ks-undo" disabled>↶ {"Undo" if en else "Назад"}</button>'
        f'<button type="button" class="ks-act-btn" id="ks-redo" disabled>↷ {"Redo" if en else "Напред"}</button>'
        f'<button type="button" class="ks-act-btn ks-act-clear" id="ks-clear">{"Clear" if en else "Изчисти"}</button>'
        f'</div>'
        f'<div class="ks-clear-confirm" id="ks-clear-confirm" hidden role="alertdialog" aria-label="{"Clear canvas" if en else "Изчистване"}">'
        f'<span>{"Clear the whole drawing?" if en else "Да изчистя ли цялата рисунка?"}</span>'
        f'<div><button type="button" class="btn ks-yes" id="ks-clear-yes">{"Yes, clear" if en else "Да, изчисти"}</button>'
        f'<button type="button" class="btn alt ks-no" id="ks-clear-no">{"Cancel" if en else "Отказ"}</button></div></div>'
        f'</aside>'
        f'<div class="ks-export-area">'
        f'<div class="ks-bottom-bar">'
        f'<label class="ks-artist-lbl" for="ks-artist">{"Young artist’s name (optional)" if en else "Име на малкия художник (по избор)"}'
        f'<input id="ks-artist" type="text" maxlength="40" placeholder="{"e.g. Elena" if en else "напр. Елена"}" autocomplete="off"></label>'
        f'<div class="ks-export-acts">'
        f'<button type="button" class="btn" id="ks-save">{"Save artwork (PNG)" if en else "Запази рисунката (PNG)"}</button>'
        f'<button type="button" class="btn alt" id="ks-print">{"Print A4 sheet" if en else "Принтирай лист A4"}</button>'
        f'</div></div>'
        f'<p class="ks-privacy-note">{"Your drawing and name stay only inside your browser and are never uploaded anywhere." if en else "Рисунката и името остават само във вашия браузър и не се изпращат никъде."}</p>'
        f'</div>'
        f'</div></section></div>'
        f'<section class="ks-print-sheet" id="ks-print-sheet" aria-hidden="true">'
        f'<div class="ks-pr-head"><h2 id="ks-print-title"></h2><img id="ks-print-orig" src="{first_turl}" alt=""></div>'
        f'<div class="ks-pr-body"><img id="ks-print-line" src="{first_lurl}" alt=""></div>'
        f'<p class="ks-pr-foot" id="ks-print-foot">{"Kids’ Studio" if en else "Малко ателие"} · vulkogaydarov.art</p>'
        f'</section>'
    )
    og=str(KS.get('og_img') or '/img/og/a-9893.jpg')
    if not os.path.exists(D+og.lstrip('/')):og='/img/og/a-9893.jpg' if os.path.exists(D+'img/og/a-9893.jpg') else FEAT_OG
    title='Kids’ Studio – Online Colouring & A4 Print – Vulko Gaydarov' if en else 'Малко ателие – онлайн оцветяване и печат A4 – Вълко Гайдаров'
    ld=[
        {"@context":"https://schema.org","@type":"CollectionPage","name":h1,"description":intro,"url":SITE+page_url,"inLanguage":lang,"about":{"@id":PERSON_ID},"numberOfItems":total,"mainEntity":{"@type":"ItemList","numberOfItems":total,"itemListElement":list_items}},
        crumbs(('Home','/en/'),(h1,page_url)) if en else crumbs(('Начало','/'),(h1,page_url))
    ]
    simgs=[SITE+first_lurl] if first_lurl else []
    return title,intro,body,og,ld,simgs
def home_hero_html(lang):
    en=(lang=='en')
    works=[]
    for _w in FEAT_WORKS:
        _a=art_by_id.get(str(_w.get('work_id','')))
        if _a is not None and _w.get('hero_img'):works.append((_w,_a))
    medal_a=art_by_id.get('p0561') or art_by_id.get('p0398')
    medal_n=medal_a['id'][1:] if medal_a else '0561'
    medal_href=f'/en/paintings/{medal_n}/' if en else f'/kartini/{medal_n}/'
    medal_html=(f'<a class="wc-medal" href="{medal_href}" aria-label="{E("Self-Portrait 2 (VG-0561)" if en else "Автопортрет 2 (VG-0561)")}">'
                f'<img src="{ai(medal_a,480)}" width="{medal_a["w"]}" height="{medal_a["h"]}" alt="{E(en_alt(medal_a) if en else art_alt(medal_a))}" loading="eager" decoding="async" draggable="false"></a>'
                if medal_a else '')
    kick='Digital archive · 1937–2009' if en else 'Дигитален архив · 1937–2009'
    h1='Vulko Gaydarov' if en else 'Вълко Гайдаров'
    lede=('Master of the Rhodope landscape and watercolour, trained under Prof. Nenko Balkanski at the Academy of Fine Arts (1964), curator and longtime director of the Art Gallery – Smolyan (1964–2003).'
          if en else
          'Майстор на родопския пейзаж и акварела, възпитаник на проф. Ненко Балкански в Художествената академия (1964), уредник и дългогодишен директор на Художествената галерия – Смолян (1964–2003).')
    cta_p=('Browse the paintings','/en/paintings/') if en else ('Разгледай картините','/kartini/')
    cta_b=('Biography','/en/biography/') if en else ('Биография','/biografiya/')
    st_lbls=('paintings','articles and documents','publications') if en else ('картини','статии и документи','публикации')
    slides_html=[]
    first_title='';first_meta='';first_path=cta_p[1]
    _cam_by_id={
        'p9890':'reveal-pan','p9019':'slow-push','p9891':'tilt-drift','p9892':'wide-sweep',
        'p9893':'reveal-pan','p9894':'slow-push','p9007':'tilt-drift','p0356':'wide-sweep',
        'p9130':'reveal-pan','p9619':'tilt-drift','p9109':'tilt-rise',
    }
    _cams=('reveal-pan','slow-push','tilt-drift','wide-sweep')
    for i,(_w,a) in enumerate(works):
        n=a['id'][1:];path=f'/en/paintings/{n}/' if en else f'/kartini/{n}/'
        title=(_w.get('display_title') or {}).get(lang) or (title_en(a) if en else a['title'])
        tech=(tech_en(a) if en else (a.get('technique','') if tech_known(a) else ''))
        yr_s=str(a['year']) if a.get('year') else ''
        cat_s=f'Cat. No. VG-{n}' if en else f'Кат. № VG-{n}'
        meta_s=' · '.join(x for x in [tech,yr_s,cat_s] if x)
        alt=en_alt(a) if en else art_alt(a)
        _fw=int(_w.get('hero_width') or a['w']);_fh=int(_w.get('hero_height') or a['h'])
        _hero_u=imgv(str(_w['hero_img']))
        _u1000=ai(a,1000);_u480=ai(a,480)
        _cam=_cam_by_id.get(a['id'],_cams[i%len(_cams)])
        _fx=int(_w.get('focus_x_pct',50))
        _fy=int(_w.get('focus_y_pct',50))
        _amb=f'<img class="wc-amb" src="{_u480}" width="{a["w"]}" height="{a["h"]}" alt="" aria-hidden="true" draggable="false" loading="{"eager" if i==0 else "lazy"}" decoding="async">'
        if i==0:
            first_title=title;first_meta=meta_s;first_path=path
            _img=f'<img class="wc-fg" src="{_u1000}" srcset="{_u1000} 1000w,{_hero_u} {_fw}w" sizes="(max-width:960px) 95vw,1360px" width="{_fw}" height="{_fh}" alt="{E(alt)}" draggable="false" loading="eager" fetchpriority="high" decoding="async">'
        else:
            _img=f'<img class="wc-fg" src="{_u480}" data-src="{_u1000}" data-srcset="{_u1000} 1000w,{_hero_u} {_fw}w" sizes="(max-width:960px) 95vw,1360px" width="{_fw}" height="{_fh}" alt="{E(alt)}" draggable="false" loading="lazy" decoding="async">'
        slides_html.append(f'<a class="wc-slide{" on" if i==0 else ""}" href="{path}" data-title="{E(title)}" data-meta="{E(meta_s)}" data-href="{path}" data-cam="{_cam}" data-fx="{_fx}" data-fy="{_fy}" data-w="{_fw}" data-h="{_fh}" style="--fx:{_fx}%;--fy:{_fy}%">{_amb}<span class="wc-kb">{_img}</span></a>')
    prev_l='Previous painting' if en else 'Предишна картина'
    next_l='Next painting' if en else 'Следваща картина'
    pause_l='Pause slideshow' if en else 'Пауза на слайдшоуто'
    motion_lbl='Motion: on' if en else 'Движение: вкл.'
    fit_lbl='Full canvas' if en else 'Цяло платно'
    audio_html='';credit_html=''
    if _feat_audio_v:
        credit=str(FEAT.get('audio_credit_en' if en else 'audio_credit',''))
        btn_lbl='\u266a Music: off' if en else '\u266a Музика: изкл.'
        audio_html=(f'<button type="button" class="wc-btn wc-music" data-wc-music aria-pressed="false">{btn_lbl}</button>'
                    f'<audio data-wc-audio preload="none" loop src="/assets/audio/{_feat_audio_fn}?v={_feat_audio_v}"></audio>')
        if credit:credit_html=f'<p class="wc-credit" data-wc-credit hidden>{E(credit)}</p>'
    showcase=''
    if slides_html:
        showcase=(f'<div class="wc-showcase" data-wc-showcase>'
                  f'<div class="wc-stage">{"".join(slides_html)}</div>'
                  f'<div class="wc-bar">'
                  f'<div class="wc-info"><h2 class="wc-title"><a href="{first_path}" data-wc-link>{E(first_title)}</a></h2><p class="wc-meta" data-wc-meta>{E(first_meta)}</p></div>'
                  f'<div class="wc-ctrls">'
                  f'<button type="button" class="wc-btn" data-wc-prev aria-label="{prev_l}">&#8249;</button>'
                  f'<button type="button" class="wc-btn" data-wc-pause aria-pressed="false" aria-label="{pause_l}" title="{pause_l}">&#10074;&#10074;</button>'
                  f'<span class="wc-count" data-wc-count aria-live="polite">1 / {len(works)}</span>'
                  f'<button type="button" class="wc-btn" data-wc-next aria-label="{next_l}">&#8250;</button>'
                  f'<button type="button" class="wc-btn wc-motion" data-wc-motion aria-pressed="true">{motion_lbl}</button>'
                  f'<button type="button" class="wc-btn wc-fit" data-wc-fit aria-pressed="false">{fit_lbl}</button>'
                  f'{audio_html}'
                  f'</div></div>'
                  f'{credit_html}'
                  f'</div>')
    return (f'<section class="wc-hero">'
            f'<div class="wc-head">'
            f'<span class="kick">{E(kick)}</span>'
            f'<div class="wc-id">{medal_html}<h1>{E(h1)}</h1></div>'
            f'<p class="wc-lede">{E(lede)}</p>'
            f'<div class="wc-acts"><a class="btn" href="{cta_p[1]}">{E(cta_p[0])}</a><a class="btn alt" href="{cta_b[1]}">{E(cta_b[0])}</a></div>'
            f'<div class="stats wc-stats"><div><b>{NP}</b><span>{st_lbls[0]}</span></div><div><b>{len(items)}</b><span>{st_lbls[1]}</span></div><div><b>{RANGE}</b><span>{st_lbls[2]}</span></div></div>'
            f'{SOCIAL}'
            f'</div>'
            f'{showcase}'
            f'</section>')

def artist_quote_html(lang):
    en=(lang=='en')
    pids=['p0398','p0561']
    ps=[art_by_id[p] for p in pids if p in art_by_id]
    base_u='/en/paintings/' if en else '/kartini/'
    slides=[];caps=[]
    for i,p in enumerate(ps):
        n=p['id'][1:]
        t=title_en(p) if en else p['title']
        tc=tech_en(p) if en else (p.get('technique') or '')
        cap=f'{t} · {tc} · VG-{n}' if tc else f'{t} · VG-{n}'
        caps.append((cap,f'{base_u}{n}/'))
        alt=en_alt(p) if en else art_alt(p)
        slides.append(f'<a class="ap-slide{" on" if i==0 else ""}" href="{base_u}{n}/" data-cap="{E(cap)}" data-href="{base_u}{n}/"><img src="{ai(p,1000)}" srcset="{ai(p,480)} 480w,{ai(p,1000)} 1000w" sizes="(max-width:900px) 84vw,290px" width="{p["w"]}" height="{p["h"]}" alt="{E(alt)}" loading="lazy" decoding="async" draggable="false"></a>')
    prev_l='Previous self-portrait' if en else 'Предишен автопортрет'
    next_l='Next self-portrait' if en else 'Следващ автопортрет'
    kick='The Artist' if en else 'Художникът'
    h2='Vulko Gaydarov in Word and Memory' if en else 'Вълко Гайдаров в спомена и словото'
    q_html=keyquote_en() if en else keyquote_bg()
    first_cap,first_href=caps[0] if caps else ('','#')
    return (f'<section class="artist-card" id="artist">'
            f'<div class="artist-portrait-box" data-portrait-swap>'
            f'<div class="ap-stage">{"".join(slides)}</div>'
            f'<p class="ap-cap"><a href="{first_href}" data-ap-cap>{E(first_cap)}</a></p>'
            f'<div class="ap-ctrl">'
            f'<button type="button" class="ap-btn" data-ap-prev aria-label="{prev_l}">&#8249;</button>'
            f'<span class="ap-count" data-ap-count aria-live="polite">1 / {len(ps)}</span>'
            f'<button type="button" class="ap-btn" data-ap-next aria-label="{next_l}">&#8250;</button>'
            f'</div></div>'
            f'<div class="artist-quote-col"><span class="kick">{E(kick)}</span><h2 class="artist-h">{E(h2)}</h2>{q_html}</div>'
            f'</section>')

def feat_hero_html(lang):
    return home_hero_html(lang)
feat_bio_bg=(f'<p><b>Избрана творба:</b> <a href="/kartini/{feat_a["id"][1:]}/">\u201e{E((FEAT_WORKS[0].get("display_title") or {}).get("bg") or feat_a["title"])}\u201c</a> \u2014 разгледайте я отблизо с детайлен преглед (deep zoom) на страницата на творбата.</p>' if feat_a is not None else '')
NP=len(PAINTINGS)

# ---------- Bozhkov key quote (verbatim from rb-smolyan-46) ----------
BOZ='Атанас Божков';BOZ_TEXTS=['rb-smolyan-46','rb-smolyan-46_1','rb-smolyan-56']
_bt=byid['rb-smolyan-46']['ocr_text'];_a=_bt.index('Очевидно Вълко Гайдаров помни');_b=_bt.index('всред която живее.',_a)+len('всред която живее.')
BQ1=_bt[_a:_b];_c=_bt.index('Не ми се иска да си служа');_d=_bt.index('от своето поколение.',_c)+len('от своето поколение.');BQ2=_bt[_c:_d]
def keyquote_bg():
    return f'<figure class="keyq" id="bozhkov-quote"><span class="keyq-mark" aria-hidden="true">„</span><blockquote cite="{SITE}/presa/rb-smolyan-46/"><p>„{E(BQ1)}</p><p class="gap">[…]</p><p>{E(BQ2)}“</p></blockquote><figcaption><a href="/presa/rb-smolyan-46/">Проф. д-р Атанас Божков, „С емоционална обагреност“, Отечествен глас, 17 март 1988</a> · <a class="kqs" href="/presa/fam-1988-bozhkov-slovo-pazardzhik/">пълното слово</a></figcaption></figure>'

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
EN_EXACT={'/':'/en/','/zala/':'/en/viewing-room/','/atelie/':'/en/kids-studio/','/kartini/':'/en/paintings/','/kartini/katalog/':'/en/paintings/catalogue/','/kartini/rodopi/':'/en/paintings/rhodopes/','/kartini/esen/':'/en/paintings/autumn/','/kartini/zima/':'/en/paintings/winter/','/kartini/more/':'/en/paintings/sea/','/kartini/risunki/':'/en/paintings/drawings/','/kartini/portreti/':'/en/paintings/portraits/','/kartini/galeriya-smolyan/':'/en/paintings/smolyan-gallery/','/mesta/':'/en/places/','/yubiley-2027/':'/en/90th-anniversary/','/yubiley-2027/press-kit/':'/en/90th-anniversary/press-kit/','/biografiya/':'/en/biography/','/galeriya-smolyan/':'/en/smolyan-gallery/','/izlozhbi/':'/en/exhibitions/','/hronologia/':'/en/timeline/','/presa/':'/en/press/','/filmi/':'/en/films/','/printove/':'/en/prints/','/podkrepi/':'/en/support/','/za-arhiva/':'/en/about/','/kontakt/':'/en/contact/','/kritici/':'/en/critics/','/poveritelnost/':'/en/privacy/','/search/':'/en/search/','/mcp/':'/en/mcp/'}
EN_PRESS_IDS={i['id'] for i in items if i.get('text_file') and os.path.exists(S+'texts-en/'+os.path.basename(i['text_file']))}
def en_of(path):
    if path in EN_EXACT:return EN_EXACT[path],True
    m=re.match(r'^/kartini/(\d+)/$',path)
    if m:return f'/en/paintings/{m.group(1)}/',True
    _mp=re.match(r'^/presa/([^/]+)/$',path)
    if _mp and _mp.group(1) in EN_PRESS_IDS:return f'/en/press/{_mp.group(1)}/',True
    if path.startswith('/presa/'):return '/en/press/',False
    if path=='/arhivni-snimki/':return '/en/archive-photos/',True
    if path=='/kolekciya/':return '/en/collection/',True
    if path=='/otlichiya/':return '/en/awards/',True
    return '/en/',False

# ---------- home ----------
f=featured_a
CURATED_IDS=['p0001','p0356','p0060','p0013','p0500','p0514','p0552','p0301']
curated_art=[art_by_id[cid] for cid in CURATED_IDS if cid in art_by_id]
hero=home_hero_html('bg')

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
partners_strip_bg=('<aside class="partners-strip" aria-label="Архивни материали и съдействие">'
    '<span class="kick">Архивни материали и съдействие</span>'
    '<div class="ps-links">'
    '<a href="https://artgallery-smolyan.com/istoriya/" target="_blank" rel="noopener">Художествена галерия – Смолян&nbsp;↗</a>'
    '<a href="https://librarysm.com/" target="_blank" rel="noopener">Регионална библиотека „Николай Вранчев“ – Смолян&nbsp;↗</a>'
    '<a href="https://archives.government.bg/58-%D0%A1%D0%BC%D0%BE%D0%BB%D1%8F%D0%BD" target="_blank" rel="noopener">Държавен архив – Смолян&nbsp;↗</a>'
    '</div></aside>')
_vr_pv=art_by_id.get('p9892') or art_by_id.get('p9890')
_vr_pv_img=(f'<img src="{ai(_vr_pv,1000)}" srcset="{ai(_vr_pv,480)} 480w,{ai(_vr_pv,1000)} 1000w" sizes="(max-width:780px) 100vw,440px" width="{_vr_pv["w"]}" height="{_vr_pv["h"]}" alt="" loading="lazy" decoding="async" draggable="false">' if _vr_pv else '')
_vr_cnt=sum(len([(_w['id'] if isinstance(_w,dict) else _w) for _w in (c.get('works') or c.get('work_ids') or []) if (_w['id'] if isinstance(_w,dict) else _w) in art_by_id]) for c in (VR.get('chapters') or []))
vr_banner_bg=(f'<aside class="vr-banner" aria-label="Зала за съзерцание">'
    f'<a class="vr-banner-media" href="/zala/" tabindex="-1" aria-hidden="true">{_vr_pv_img}</a>'
    f'<div class="vr-banner-body"><span class="kick">Курирана изложба · 4 глави · {_vr_cnt} картини</span>'
    f'<h2>Зала за съзерцание</h2>'
    f'<p>Тиха пълноекранна разходка с режисирана камера, архивни цитати от критиката и четири класически китарни пиеси.</p>'
    f'<a class="btn vr-banner-btn" href="/zala/">Влез в Залата за съзерцание →</a></div></aside>')
_ks_pv=art_by_id.get('p9893') or art_by_id.get('p0356')
_ks_pv_n=_ks_pv['id'][1:] if _ks_pv else '9893'
_ks_pv_lp=imgv(f'/img/atelie/{_ks_pv_n}-line.png') if os.path.exists(D+f'img/atelie/{_ks_pv_n}-line.png') else ''
_ks_cnt=sum(1 for w in (KS.get('works') or []) if w.get('id') in art_by_id)
_ks_home_vis=(
    f'<a class="ks-home-vis" href="/atelie/" tabindex="-1" aria-hidden="true">'
    f'<img src="{ai(_ks_pv,480)}" width="{_ks_pv["w"]}" height="{_ks_pv["h"]}" alt="" loading="lazy" decoding="async" draggable="false">'
    f'<img src="{_ks_pv_lp}" width="{_ks_pv["w"]}" height="{_ks_pv["h"]}" alt="" loading="lazy" decoding="async" draggable="false">'
    f'</a>'
    if _ks_pv and _ks_pv_lp else ''
)
ks_home_bg=(f'<aside class="ks-home-card" aria-label="Малко ателие">'
    f'{_ks_home_vis}'
    f'<div class="ks-home-body"><span class="kick">За деца и семейства · {_ks_cnt} картини · Печат A4</span>'
    f'<h2>Малко ателие</h2>'
    f'<p>Оцветете онлайн с кофичка, акварел или четка в палитрата на Вълко — или принтирайте чисти черно-бели листове A4 за вкъщи.</p>'
    f'<a class="btn" href="/atelie/">Отвори Малкото ателие →</a></div></aside>')
feat=[byid['rb-smolyan-'+n] for n in('1','19','39','96','114','120')]
body=(themes_bg+vr_banner_bg+ks_home_bg+jub_bar+artist_quote_html('bg')
 +f'<div class="sec-head"><h2>Избрани картини</h2><p class="more"><a href="/kartini/">Всички {NP} картини →</a></p></div><div class="grid">{"".join(fig(a,uniform_badge=True) for a in curated_art)}</div>'
 +f'<div class="sec-head"><h2>Избрано от пресата</h2><p class="more"><a href="/presa/">Всички {len(items)} материала →</a></p></div><div class="cards featured">{"".join(card(i) for i in feat)}</div>'
 +collectors_call_bg+partners_strip_bg)
ld=[PERSON,{"@context":"https://schema.org","@type":"WebSite","name":"Архив „Вълко Гайдаров“","url":SITE+"/","inLanguage":"bg","about":{"@id":PERSON_ID},"potentialAction":{"@type":"SearchAction","target":SITE+"/search/?q={search_term_string}","query-input":"required name=search_term_string"}}]
_home_simg=[SITE+imgv(str(FEAT_WORKS[0]['hero_img']))] if FEAT_WORKS and FEAT_WORKS[0].get('hero_img') else [SITE+ai(f,'full')]
write('/',shell('/','Вълко Гайдаров (1937–2009) – дигитален архив на картини и публикации','Дигитален архив на художника Вълко Гайдаров от Девин и Смолян: картини, публикации във вестници и списания от '+RANGE_TO+' г., биография и филми.',body,og=FEAT_OG,ld=ld,hero=hero,active='/x',extra='<link rel="alternate" hreflang="bg" href="'+SITE+'/"><link rel="alternate" hreflang="en" href="'+SITE+'/en/"><link rel="alternate" hreflang="x-default" href="'+SITE+'/">'),_home_simg,lastmod=src_lastmod('build.py','data/paintings.json','data/items.json','data/featured.json'))

# ---------- gallery ----------
techs=sorted({tech_bucket(a) for a in PAINTINGS if tech_known(a)})
Npriv=sum(1 for a in PAINTINGS if a.get('origin')=='private')
Nnew=sum(1 for a in PAINTINGS if a.get('origin')=='added-2026-11')
unspec_cnt=sum(1 for a in PAINTINGS if not tech_known(a))
genre_labels=[('landscape','Пейзажи'),('drawing','Рисунки и графики'),('portrait','Портрети'),('still-life','Натюрморти')]
g_counts={gk:sum(1 for a in PAINTINGS if art_genre(a)==gk) for gk,_ in genre_labels}
gallery_sub=f'{NP} картини и рисунки на Вълко Гайдаров от семейния архив и частни колекции. Натиснете творба за голям мащаб и каталожни данни.'
tech_opts=''.join(f'<option value="{E(t)}">{E(t[:1].upper()+t[1:])} ({sum(1 for a in PAINTINGS if tech_bucket(a)==t)})</option>' for t in techs)+(f'<option value="unspecified">Неуточнена техника ({unspec_cnt})</option>' if unspec_cnt else '')
gb=(f'<div class="gal-head"><h1>Картини</h1><p class="sub">{gallery_sub}</p><p class="gal-vr-link">Тиха разходка на цял екран: <a href="/zala/">Зала за съзерцание ({_vr_cnt} подбрани картини) →</a></p></div><div class="filter-bar gf">'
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
    +'<p class="more">Тематични страници: <a href="/kartini/galeriya-smolyan/">Фонд на ХГ – Смолян</a> · <a href="/kartini/rodopi/">Родопите</a> · <a href="/kartini/esen/">Есен</a> · <a href="/kartini/zima/">Зима</a> · <a href="/kartini/more/">Море</a> · <a href="/kartini/risunki/">Рисунки и графики</a> · <a href="/kartini/portreti/">Портрети</a> · <a href="/mesta/">Местата на Вълко</a></p>'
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
    ('/kartini/risunki/','Рисунки и графики','Рисунки и графики – Вълко Гайдаров','Портретни етюди, архитектурни скици, пейзажни рисунки и гравюри от семейния архив на Вълко Гайдаров. Подготвителни и самостоятелни графични творби с пестелива и точна линия.','/kartini/#cat=drawing','/img/og/a-9700.jpg',lambda a:art_genre(a)=='drawing' or tech_bucket(a) in ('рисунка','графика')),
    ('/kartini/portreti/','Портрети и автопортрети','Портрети и автопортрети – Вълко Гайдаров','Автопортрет (№ 0398), „Портрет на Симо“ (№ 0149), „Портрет на Симо 2“ (№ 0341), студентски етюди от Художествената академия и камерни портрети от семейния архив. Преглед на фигуралните и портретните творби на Вълко Гайдаров.','/kartini/#cat=portrait','/img/og/a-0341.jpg',lambda a:art_genre(a)=='portrait'),
    ('/kartini/galeriya-smolyan/','Картини в Художествена галерия – Смолян','Картини на Вълко Гайдаров във фонда на Художествена галерия – Смолян','Творби на Вълко Гайдаров (1965–1991), съхранявани във фонда на Художествена галерия – Смолян, с официални инвентарни номера, години, техники и размери, предоставени от галерията. Вижте и историята на <a href="/galeriya-smolyan/">Художествена галерия – Смолян</a> · <a href="https://artgallery-smolyan.com/istoriya/" target="_blank" rel="noopener">Официален сайт на ХГ – Смолян&nbsp;↗</a>.','/kartini/','/img/og/a-0156.jpg',lambda a:a.get('collection')=='hg-smolyan'),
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
        _tbody=(f'<div class="gal-head"><p class="crumb"><a href="/kartini/">← Всички картини</a></p>'
            f'<h1>{E(_th1)}</h1><p class="sub">{_tdesc_html} ({len(_tworks)} творби в архива)</p>'
            f'<p class="meta">Тематични страници: {_xnav}</p></div>'
            f'<div class="filter-bar gf compact"><div class="filters" role="group" aria-label="Филтър по жанр">{_gbtns}</div>'
            f'<div class="gtools"><input id="gq" type="search" placeholder="Търси по заглавие или №…" aria-label="Филтър в галерията" autocomplete="off">'
            f'<select id="gsort" aria-label="Подредба"><option value="year">По година (хронологично)</option><option value="cat">По каталожен №</option><option value="conf">Потвърдени заглавия първи</option><option value="az">По заглавие (А–Я)</option></select></div></div>'
            f'<p class="meta" id="gcount" role="status" aria-live="polite">Показани {len(_tworks)} от {len(_tworks)} творби</p>'
            f'<div class="grid" id="ggrid" data-src="/assets/gallery-smolyan-data.json?v={GSV}" data-sort-default="year" data-total="{len(_tworks)}">{"".join(fig(a,lazy=(k>7)) for k,a in enumerate(_tworks))}</div>')
    else:
        _tbody=(f'<div class="gal-head"><p class="crumb"><a href="/kartini/">← Всички картини</a></p>'
            f'<h1>{E(_th1)}</h1><p class="sub">{_tdesc_html} ({len(_tworks)} творби в архива)</p>'
            f'<p class="meta">Тематични страници: {_xnav}</p></div>'
            f'<div class="grid">{"".join(fig(a,lazy=(k>7),feat=(feat_a is not None and a['id']==feat_a['id'])) for k,a in enumerate(_tworks[:48]))}</div>{_tcta}')
    _tld=[{"@context":"https://schema.org","@type":"CollectionPage","name":_th1,"description":_tplain,"url":SITE+_tp,"inLanguage":"bg","about":{"@id":PERSON_ID},"numberOfItems":len(_tworks)},crumbs(('Начало','/'),('Картини','/kartini/'),(_th1,_tp))]
    _timgs=[SITE+ai(_tworks[0],'full')] if _tworks else ()
    write(_tp,shell(_tp,_tt,_tplain,_tbody,og=_tog_ok,ld=_tld,active=(_tp if _tp=='/kartini/galeriya-smolyan/' else '/kartini/')),_timgs,lastmod=src_lastmod('data/paintings.json','build.py'))

def plate_pair_html(a,en=False):
    pid=a.get('pair_id')
    if not pid or pid not in art_by_id:return ''
    comp=art_by_id[pid]
    if a.get('pair_role')=='matrix':mat,prt=a,comp
    elif comp.get('pair_role')=='matrix':mat,prt=comp,a
    else:return ''
    mn,pn=mat['id'][1:],prt['id'][1:]
    base_url='/en/paintings/' if en else '/kartini/'
    mat_t=title_en(mat) if en else mat['title']
    prt_t=title_en(prt) if en else prt['title']
    mat_alt=en_alt(mat) if en else art_alt(mat)
    prt_alt=en_alt(prt) if en else art_alt(prt)
    cur_mat=(a['id']==mat['id'])
    cur_prt=(a['id']==prt['id'])
    h_txt='From Plate to Print' if en else 'От матрицата към отпечатъка'
    sub_txt=('In relief printing, the carved plate is mirrored relative to the finished print: recessed lines stay white on paper while the raised surface transfers the ink.'
             if en else
             'При високия печат изрязаната матрица е огледален образ на отпечатъка: издълбаните линии остават бели на хартията, а неизрязаният релеф пренася мастилото.')
    t_side='Side by side' if en else 'Едно до друго'
    t_slider='Mirror-aligned slider 1:1' if en else 'Огледален плъзгач 1:1'
    m_lbl='Mirror-align plate (as printed)' if en else 'Огледално изравняване на матрицата (като при печат)'
    rng_lbl='Compare plate and print' if en else 'Сравнение между матрица и отпечатък'
    cur_badge='This page' if en else 'Текущата страница'
    open_badge='Open work →' if en else 'Отвори творбата →'
    mat_tag=f'Matrix · VG-{mn}' if en else f'Матрица · VG-{mn}'
    prt_tag=f'Print · VG-{pn}' if en else f'Отпечатък · VG-{pn}'
    mat_card=(f'<div class="pp-card{" is-cur" if cur_mat else ""}"><a href="{base_url}{mn}/"><img src="{ai(mat,1000)}" srcset="{ai(mat,480)} 480w,{ai(mat,1000)} 1000w" sizes="(max-width:760px) 92vw,520px" width="{mat["w"]}" height="{mat["h"]}" alt="{E(mat_alt)}" draggable="false" loading="lazy" decoding="async"></a>'
              f'<div class="pp-cap"><span class="pp-badge">{mat_tag}</span><b>{E(mat_t)}</b><span class="meta">{cur_badge if cur_mat else f"<a href={base_url}{mn}/>{open_badge}</a>"}</span></div></div>')
    prt_card=(f'<div class="pp-card{" is-cur" if cur_prt else ""}"><a href="{base_url}{pn}/"><img src="{ai(prt,1000)}" srcset="{ai(prt,480)} 480w,{ai(prt,1000)} 1000w" sizes="(max-width:760px) 92vw,520px" width="{prt["w"]}" height="{prt["h"]}" alt="{E(prt_alt)}" draggable="false" loading="lazy" decoding="async"></a>'
              f'<div class="pp-cap"><span class="pp-badge">{prt_tag}</span><b>{E(prt_t)}</b><span class="meta">{cur_badge if cur_prt else f"<a href={base_url}{pn}/>{open_badge}</a>"}</span></div></div>')
    return (f'<section class="plate-pair" data-plate-pair aria-label="{E(h_txt)}">'
            f'<div class="pp-head"><div><span class="kick">VG-{mn} ↔ VG-{pn}</span><h2>{E(h_txt)}</h2><p class="pp-sub">{E(sub_txt)}</p></div>'
            f'<div class="pp-tabs" role="tablist"><button type="button" class="on" role="tab" aria-selected="true" data-pp-mode="side">{E(t_side)}</button>'
            f'<button type="button" role="tab" aria-selected="false" data-pp-mode="slider">{E(t_slider)}</button></div></div>'
            f'<div class="pp-side" data-pp-panel="side">{mat_card}{prt_card}</div>'
            f'<div class="pp-slider-wrap" data-pp-panel="slider" hidden>'
            f'<label class="pp-mirror"><input type="checkbox" data-pp-mirror checked> {E(m_lbl)}</label>'
            f'<div class="pp-stage" style="--pp-pos:50%;aspect-ratio:{prt["w"]}/{prt["h"]}">'
            f'<img class="pp-img pp-base" src="{ai(prt,1000)}" width="{prt["w"]}" height="{prt["h"]}" alt="{E(prt_alt)}" draggable="false" loading="lazy" decoding="async">'
            f'<div class="pp-top"><img class="pp-img pp-matrix mirrored" src="{ai(mat,1000)}" width="{mat["w"]}" height="{mat["h"]}" alt="{E(mat_alt)}" draggable="false" loading="lazy" decoding="async"></div>'
            f'<div class="pp-handle" aria-hidden="true"><span>↔</span></div>'
            f'<span class="pp-lbl l">{E(mat_tag)}</span><span class="pp-lbl r">{E(prt_tag)}</span>'
            f'</div>'
            f'<input type="range" class="pp-range" data-pp-range min="0" max="100" value="50" aria-label="{E(rng_lbl)}">'
            f'</div></section>')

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
        ldx={"@context":"https://schema.org","@type":"VisualArtwork","name":a['title'],"identifier":f'VG-{n}',"about":{"@type":"Person","@id":PERSON_ID,"name":NAME},"creator":{"@type":"Person","@id":PERSON_ID,"name":NAME},"copyrightHolder":{"@type":"Person","@id":PERSON_ID,"name":NAME},"artform":artform_of(a,False),"image":SITE+ai(a,'full'),"thumbnailUrl":SITE+ai(a,480),"url":SITE+f'/kartini/{n}/',"mainEntityOfPage":SITE+f'/kartini/{n}/',"inLanguage":"bg"}
        if tech_known(a):ldx['artMedium']=a['technique']
        if a['year']:ldx['dateCreated']=str(a['year'])
        _sf=art_surface_of(a,False)
        if _sf:ldx['artSurface']=_sf
        _dm=art_dims_of(a)
        if _dm:ldx['width'],ldx['height']=_dm
        if a.get('edition'):ldx['artEdition']=a['edition']
    else:
        ldx={"@context":"https://schema.org","@type":"VisualArtwork","name":a['title'],"identifier":f'VG-{n}',"creator":{"@type":"Person","@id":PERSON_ID,"name":NAME},"copyrightHolder":{"@type":"Person","@id":PERSON_ID,"name":NAME},"artform":artform_of(a,False),"image":SITE+ai(a,'full'),"thumbnailUrl":SITE+ai(a,480),"url":SITE+f'/kartini/{n}/',"mainEntityOfPage":SITE+f'/kartini/{n}/',"inLanguage":"bg"}
        if tech_known(a):ldx['artMedium']=a['technique']
        if a['year']:ldx['dateCreated']=str(a['year'])
        _sf=art_surface_of(a,False)
        if _sf:ldx['artSurface']=_sf
        _dm=art_dims_of(a)
        if _dm:ldx['width'],ldx['height']=_dm
        if a.get('edition'):ldx['artEdition']=a['edition']

    confirmed_bits=[]
    if tech_known(a):confirmed_bits.append(a['technique'])
    if a.get('edition'):confirmed_bits.append(f'тираж {a["edition"]}')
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
    pair_html=plate_pair_html(a,en=False)
    pos_str='' if photo else f'{idx_p+1} / {NP}'
    prev_u=f'/kartini/{prev["id"][1:]}/';nxt_u=f'/kartini/{nxt["id"][1:]}/'
    body=f'''<div class="crumb-row"><nav class="crumb" aria-label="Пътека"><a href="/kartini/" data-back-link>← Картини</a></nav><nav class="art-top-nav" aria-label="Навигация между творби"><a class="art-nav-btn" href="{prev_u}" rel="prev" data-nav-prev>&#8249; Предишна</a><span class="art-pos" data-nav-pos>{pos_str}</span><a class="art-nav-btn" href="{nxt_u}" rel="next" data-nav-next>Следваща &#8250;</a></nav><button type="button" class="wall-toggle" data-wall-toggle aria-pressed="false" title="Превключи светла / тъмна галерийна стена">☀ Светла стена</button></div><div class="wall-stage" data-art-id="{n}"><a class="wall-arrow prev" href="{prev_u}" data-nav-prev aria-label="Предишна творба: {E(prev["title"])}">&#8249;</a><section class="wall">{wall_btn}</section><a class="wall-arrow next" href="{nxt_u}" data-nav-next aria-label="Следваща творба: {E(nxt["title"])}">&#8250;</a></div>{dz_btn}
<span class="catno">Каталожен № VG-{n}</span><h1>{E(a["title"])}</h1>{spec_line}{sizeline(a)}{artnote}<p class="byline">Вълко Гайдаров (1937–2009)</p>
{pair_html}{arch_box}{insc}
<p class="share">{inq_btn}<a class="btn alt" rel="noopener" target="_blank" href="https://www.facebook.com/sharer/sharer.php?u={SITE}/kartini/{n}/">Сподели във Facebook</a> <button class="btn alt" type="button" data-copy="{SITE}/kartini/{n}/">Копирай връзката</button> <button class="btn alt" type="button" data-copy="{E(cite_str)}">Цитирай творбата</button>{prt_btn}</p>
{rel_html}
<div class="pn"><a href="{prev_u}" rel="prev" data-nav-prev-foot>← {E(prev["title"])} (VG-{prev["id"][1:]})</a><a href="{nxt_u}" rel="next" data-nav-next-foot>{E(nxt["title"])} (VG-{nxt["id"][1:]}) →</a></div>'''
    write(f'/kartini/{n}/',shell(f'/kartini/{n}/',_seo_title,desc,body,og=f'/img/og/a-{n}.jpg',ld=[ldx,crumbs(('Начало','/'),('Картини','/kartini/'),(a['title'],f'/kartini/{n}/'))],active='/kartini/',bodyclass='dark-page'),[SITE+ai(a,'full')],lastmod=src_lastmod('data/paintings.json','data/paintings-extra.json'))

# ---------- press list ----------
TL={'press':'Вестници и списания','catalog':'Каталози','book':'Книга','doc':'Документи'}
_py_counts={}
for _i in ITEMS:
    _y=yr(_i) or 'nd'
    _py_counts[_y]=_py_counts.get(_y,0)+1
_py_opts=''.join(f'<option value="{_y}">{_y} ({_py_counts[_y]})</option>' for _y in sorted((k for k in _py_counts if k!='nd'),key=int))
if 'nd' in _py_counts:_py_opts+=f'<option value="nd">Без дата ({_py_counts["nd"]})</option>'
_nd_cnt=sum(1 for i in items if dec(i)=='nd')
PFILT=('<div class="filters pf" role="group" aria-label="Филтър по вид"><button class="on" data-g="t" data-v="">Всички видове</button>'
    +''.join(f'<button data-g="t" data-v="{k}">{v} ({sum(1 for i in items if ptype(i)==k)})</button>' for k,v in TL.items() if any(ptype(i)==k for i in items))
    +'</div><div class="filters pf" role="group" aria-label="Филтър по десетилетие"><button class="on" data-g="d" data-v="">Всички десетилетия</button>'
    +''.join(f'<button data-g="d" data-v="{d}">{d}-те ({sum(1 for i in items if dec(i)==d)})</button>' for d in sorted({dec(i) for i in items if dec(i)!='nd'}))
    +(f'<button data-g="d" data-v="nd">Без дата ({_nd_cnt})</button>' if _nd_cnt else '')
    +'</div><div class="ptools"><input id="pq" type="search" placeholder="Заглавие, автор, издание…" aria-label="Филтър в пресата" autocomplete="off">'
    +f'<select id="pyear" aria-label="Филтър по година"><option value="">Всички години</option>{_py_opts}</select></div>')
_pc='';_seen=set()
for _i in ITEMS:
    _y=yr(_i)
    _cid=(f'py{_y}' if _y and _y not in _seen else None)
    _pc+=card(_i,aid=_cid)
    if _y:_seen.add(_y)
pb=f'<h1>Преса</h1><p class="sub">{len(items)} публикации за Вълко Гайдаров от {RANGE_TO} г. – вестници, списания и каталози. Всички {len(items)} текста са преписани и сверени със скановете в голям мащаб.</p><div class="press-controls">'+PFILT+'</div><p class="meta" id="pcount" role="status" aria-live="polite"></p><div class="cards">'+_pc+'</div>'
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
    sc=''.join(f'<a class="pg lq" {pglq(i["id"],j)} href="{imgv("/img/s/"+i["id"]+"-"+str(j)+"-full.webp")}" data-vz data-grp="{i["id"]}" data-full="{imgv("/img/s/"+i["id"]+"-"+str(j)+"-full.webp")}" data-cap="{E(scap(i,j) or i["publication"]+" · стр. "+str(j)+" от "+str(n))}"><img {pgwh(i["id"],j)} src="{imgv("/img/s/"+i["id"]+"-"+str(j)+"-1400.webp")}" srcset="{imgv("/img/s/"+i["id"]+"-"+str(j)+"-700.webp")} 700w,{imgv("/img/s/"+i["id"]+"-"+str(j)+"-1400.webp")} 1400w" sizes="(max-width:1100px) 96vw,1100px" alt="{E((scap(i,j)+" – "+_qbg(i["title"])) if scap(i,j) else "Скан на "+_qbg(i["title"])+", "+i["publication"]+", страница "+str(j)+" от "+str(n))}" {"fetchpriority=high" if j==1 else "loading=lazy"} decoding="async"><span class="hint">⤢ {j}/{n}</span></a>' for j in range(1,n+1))
    ocr=i['status']!='verified'
    note='<p class="warn">Този текст е получен чрез машинно разчитане (OCR) и все още не е сверен изцяло със сканирането – възможни са грешки. Сканът горе е авторитетният източник.</p>' if ocr else ''
    ed=''
    SBH71='годината на приемане в Съюза на българските художници е <b>1973</b> (каталог на СБХ, 1987).'
    DIR='директор на Художествена галерия – Смолян от <b>1971 до 2003 г.</b>; уредник е от <b>1 юли 1964 г.</b>'
    DEATH137='в края на текста се твърди, че Вълко Гайдаров „си отиде на 9 февруари 2009 година“. Според семейството (потвърдено) той почива на <b>7 февруари 2009 г. в София</b>, а на 9 февруари 2009 г. е погребан в Девин.'
    CUR137='в този текст Вълко Гайдаров разказва, че през <b>1964 г.</b> започва в галерията като <b>уредник</b>; като самостоятелна институция галерията се обособява през <b>1971</b> г., когато става и неин директор.'
    # (DIR unified per Georgi decision 22.12.2026)
    CUR64='уредник на галерията е от <b>1 юли 1964 г.</b>, а директор — от <b>1971 до 2003 г.</b>'
    W64='в галерията работи от основаването ѝ през <b>1964 г.</b> (уредник от 1 юли 1964 г., директор 1971–2003 г.).'
    NOTES={'rb-smolyan-71':[CUR64],'rb-smolyan-112':[DIR],'rb-smolyan-128':[DIR],'rb-smolyan-114':[SBH71,W64],'rb-smolyan-120':[SBH71,DIR],'rb-smolyan-96':[SBH71],'rb-smolyan-137':[SBH71,DEATH137,CUR137,CUR64],'rb-smolyan-121':[DIR],'fam-2006-duma-maxim':[W64],'rb-smolyan-110':[DIR],'rb-smolyan-111':[SBH71,DIR],'rb-smolyan-104':[CUR64],'fam-1997-diplyana-zhivopis':[SBH71,W64],'fam-2005-katalog-orfey':[SBH71,W64],'fam-2008-katalog-tekstove':[SBH71,W64]}
    for n_ in NOTES.get(i['id'],[])+i.get('archive_notes',[]):ed+=f'<p class="edit">Бележка на архива: {n_}</p>'
    mt=''.join(f'<tr><th>{E(a)}</th><td>{E(b)}</td></tr>' for a,b in meta.items() if a not in('Статус',))
    metah=f'<details class="src"><summary>Данни за източника</summary><table>{mt}</table></details>' if mt else ''
    qn=i.get('quality_note') or ''
    qnote=f'<details class="src qnote-box"><summary>Техническа бележка за сканирането</summary><p>{E(qn)}</p></details>' if qn else ''
    b_tag=badge(i)
    line=' · '.join(x for x in [E(i['publication']),(('дата: '+E(i['date'])) if (i['date'] and not _date_in_pub(i['publication'],i['date'])) else ''),(('стр. '+E(i['page'])) if i.get('page') else ''),'автор: '+E(i['author'] or 'без подпис')] if x)
    prev=ITEMS[k-1] if k>0 else None;nxt=ITEMS[k+1] if k<len(ITEMS)-1 else None
    p_top=(f'<a class="art-nav-btn" href="/presa/{prev["id"]}/" rel="prev" data-pnav-prev>‹ Предишна</a>' if prev else '<span class="art-nav-btn is-dis" data-pnav-prev aria-disabled="true">‹ Предишна</span>')
    n_top=(f'<a class="art-nav-btn" href="/presa/{nxt["id"]}/" rel="next" data-pnav-next>Следваща ›</a>' if nxt else '<span class="art-nav-btn is-dis" data-pnav-next aria-disabled="true">Следваща ›</span>')
    p_card=(f'<a class="press-pn-card prev" data-pnav-prev-card href="/presa/{prev["id"]}/" rel="prev"><span class="kick">← Предишна публикация</span><span class="meta" data-pnav-meta>{yr(prev) or "без дата"} · {E(prev["publication"])}</span><b data-pnav-title>{E(prev["title"])}</b></a>' if prev else '<a class="press-pn-card prev" data-pnav-prev-card href="#" rel="prev" hidden><span class="kick">← Предишна публикация</span><span class="meta" data-pnav-meta></span><b data-pnav-title></b></a>')
    n_card=(f'<a class="press-pn-card next" data-pnav-next-card href="/presa/{nxt["id"]}/" rel="next"><span class="kick">Следваща публикация →</span><span class="meta" data-pnav-meta>{yr(nxt) or "без дата"} · {E(nxt["publication"])}</span><b data-pnav-title>{E(nxt["title"])}</b></a>' if nxt else '<a class="press-pn-card next" data-pnav-next-card href="#" rel="next" hidden><span class="kick">Следваща публикация →</span><span class="meta" data-pnav-meta></span><b data-pnav-title></b></a>')
    pn=f'<nav class="press-pn" aria-label="Съседни публикации">{p_card}{n_card}</nav>'
    orig_rel=f'img/s/{i["id"]}-1-original.jpg'
    orig_l=f'<a class="btn alt" href="{imgv("/"+orig_rel)}" target="_blank" rel="noopener">Оригинален скан (необработен)</a>' if os.path.exists(D+orig_rel) else ''
    full_l=f'<a class="btn alt" href="{imgv("/img/s/"+i["id"]+"-1-full.webp")}" target="_blank" rel="noopener">Пълен размер (обработен)</a>'
    pdf_l=f' <a class="btn alt" href="/docs/{E(i["pdf"])}" target="_blank" rel="noopener">Свали PDF</a>' if i.get('pdf') and os.path.exists(D+'docs/'+i['pdf']) else ''
    scanlinks=f'<p class="scanlinks">{full_l} {orig_l}{pdf_l}</p>'
    body=f'''<div class="page-head"><div class="crumb-row" data-press-id="{i["id"]}"><nav class="crumb" aria-label="Пътека"><a href="/presa/" data-press-back>← Преса</a></nav><nav class="art-top-nav press-top-nav" aria-label="Навигация между публикациите">{p_top}<span class="art-pos" data-pnav-pos>{k+1} / {len(ITEMS)}</span>{n_top}</nav></div><h1 class="doc">{E(i["title"])}</h1><p class="meta">{line}{(" · "+b_tag) if b_tag else ""}</p></div>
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
    _se={'id':i['id'],'u':f'/presa/{i["id"]}/','t':i['title'],'p':i['publication'],'y':Y,'x':plain[:30000],'k':'p'}
    if i['id'] in EN_PRESS_IDS:
        _se['ue']=f'/en/press/{i["id"]}/'
        _ef=R+'texts-en/'+os.path.basename(i.get('text_file') or '')
        if os.path.exists(_ef):
            _et=open(_ef,encoding='utf-8').read()
            _et=_et.split('\n---\n',1)[-1] if '\n---\n' in _et else _et
            _xe=re.sub(r'\s+',' ',re.sub(r'[#*|`>]+',' ',_et)).strip()[:30000]
            if _xe:_se['xe']=_xe
    search.append(_se)
for a in PAINTINGS:
    search.append({'id':a['id'],'u':f'/kartini/{a["id"][1:]}/','ue':f'/en/paintings/{a["id"][1:]}/','t':a['title'],'p':a['technique'] or 'картина','y':'','x':' '.join(a.get('alt_titles',[])),'k':'a','i':ai(a,480)})

# ---------- timeline ----------
def sl(n):
    return f'<a href="/presa/rb-smolyan-{n}/">№{str(n).replace("_",".")}</a>'
GALU='https://artgallery-smolyan.com/istoriya/'
GAL=f'<a href="{GALU}" target="_blank" rel="noopener">Худ. галерия – Смолян, „История“&nbsp;↗</a>'
def NT(t):
    plain_t=re.sub(r'<[^>]+>','',t).strip()
    if len(plain_t)>160:return f'<details class="tl-note"><summary>Източници и версии</summary><p>{t}</p></details>'
    return ' <span class="note">'+t+'</span>'
def fl(i,lbl='семеен архив'):return f'<a href="/presa/{i}/">{lbl}</a>'
def fotfig(k,cap,alt,w,h,cls="arhf"):return f'<figure class="{cls}"><a class="pg" href="{imgv("/img/arh/"+k+"-full.webp")}" data-vz data-grp="fot" data-full="{imgv("/img/arh/"+k+"-full.webp")}" data-cap="{E(alt)}"><img src="{imgv("/img/arh/"+k+"-900.webp")}" width="{w}" height="{h}" alt="{E(alt)}" loading="lazy" decoding="async"></a><figcaption>{cap}</figcaption></figure>'
ARH='<a href="/arhivni-snimki/">Архивни снимки</a>'
V64='Архивът представя Вълко Гайдаров като уредник на галерията от 1 юли 1964 г. и директор от 1971 до 2003 г.'
LIFE=[
("1937","Роден на 27 януари в Девин",sl("120")),
("1964","Завършва Художествената академия в София в класа на проф. Ненко Балкански",sl("36")+", "+sl("71")+", "+sl("96")+", "+sl("44_1")+", "+sl("46_1")),
("1964","По решение на Окръжния комитет в Смолян е създадена „Постоянна художествена галерия“ – част от експозицията на Историческия музей, в новата сграда на читалище „Христо Ботев“. Вълко Гайдаров работи в галерията от основаването ѝ",GAL+NT('Уредник от 1 юли 1964 г., директор от 1971 до 2003 г. (история на галерията).')+NT(V64)),
("1964","Първа изложба на смолянската галерия, май 1964, в читалище „Христо Ботев“",sl("30")+", "+sl("50")+NT('По '+sl("30")+' (Гайдаров, 1986) изложбата започва с 25 платна във фоайето на театър-читалище „Христо Ботев“. По '+sl("50")+' (Гайдаров, 1989) първата изложба е през май 1964 в читалище „Христо Ботев“ и е от около 35 творби – живопис, графика, скулптура, част от тях от Националната художествена галерия. Архивът не избира между двете версии.')),
("1964","След 1964 г. започват на всеки пет години общите художествени изложби „Родопа“",sl("31")),
("1969","Първа самостоятелна изложба – Смолян. На 25 май 1969 г. изложбата е посетена от Златьо Бояджиев — автограф в книгата за впечатления.","справка 37/2026 "+sl("2")+"; "+sl("120")),
("1969","Открита на 24 май 1969 в залата на художествената галерия в Смолян от Тодор Гугински, председател на Окръжния съвет за изкуство и култура; прочетена е поздравителна телеграма от проф. Ненко Балкански",sl("2")+"; "+fl("fam-1969-telegrama-balkanski","телеграма, семеен архив")+NT("В семейния архив е запазена поздравителна телеграма от Ненко Балкански; тя няма четлива дата и не е сигурно, че е същата.")),
("1969","Композиция „Хайдути“ – фигурална композиция, запазена само на черно-бяла снимка с надпис на гърба „Композиция „Хайдути“ В. Гайдаров 1969 г.“",ARH+" (семеен архив)"),
("1965","Участва в първата голяма обща изложба „Родопа“ в Смолян, 27 ноември – 12 декември 1965, в салоните на Профсъюзния дом на културата (над 250 творби)",sl("104")),
("1965","Сред учредителите на групата на художниците (СБХ) в Смолян – първо организационно събрание на 23 декември 1965; за творчески секретар е избран Петър Стайков",sl("104")+NT("По "+sl("104")+" в състава на групата той е посочен като уредник на Окръжната художествена галерия. Уредник е от 1 юли 1964 г.")),
("1966","Списание „Изкуство“, бр. 3, 1966, отбелязва „трудовите натюрморти“ на Вълко Гайдаров, тематичната му картина „Строители“ и „Родопски пейзаж“",sl("104")+NT("По преразказа в "+sl("104")+"; самото списание не е в архива.")),
("1967","На 4 юни тържествено е открита Окръжната художествена галерия в Смолян – в единствения засега салон са изложени 35 живописни творби и 2 скулптури; слово произнася председателят на Окръжния народен съвет Иван Теофилов. Уредник на галерията е Вълко Гайдаров",GAL+"; проверени документи от семейния архив"+NT('Историята на галерията: „Нейният уредник - художникът Вълко Гайдаров дава сведения за нея.“ Тогава той заявява, че е нужна по-подходяща сграда, тъй като останалите 124 творби от фонда не могат да бъдат изложени.')),
("1971","Става директор на Художествената галерия – Смолян (до 2003); същата година галерията се обособява като самостоятелна институция",sl("71")+", "+sl("137")+", "+sl("16")+", "+sl("20")+", "+GAL+NT('Списък на директорите в историята на галерията: „Вълко Гайдаров – 1971 г. – 2003 г.“ Уредник е от 1 юли 1964 г.')),
("1974","Участва в представителна изложба на българско изкуство в Чехословакия",sl("120")),
("1974","Отличник на Комитета за култура",fl("fam-1985-harakteristika","характеристика, семеен архив")),
("1975","Участва в представителна изложба на българско изкуство в Полша",sl("120")),
("1975","Окръжната художествена галерия издава каталог в тираж 5000 – 23 цветни и 95 черно-бели репродукции, с текст от Вълко Гайдаров, директор на галерията, на български, руски и английски",GAL),
("1973","Приет за член на Съюза на българските художници",sl("36")+", "+sl("44_1")+' <span class="note">'+SBH_BG+'</span>'),
("1976","Награден с орден „Кирил и Методий“ III ст.",sl("36")+", "+sl("44_1")+", "+fl("fam-1985-harakteristika","характеристика, семеен архив")),
("1980","Самостоятелна изложба в София, бул. „Руски“ 6, открита на 14 януари 1980 от народния художник проф. Найден Петков; повече от 30 пейзажа. По Антон Кафезчиев това е първата самостоятелна изложба на смолянски художник в столицата (януари–февруари 1980)",sl("8")+", "+sl("15")+", "+sl("42")+", "+fl("fam-1980-belezhka-ruski-6","бележка, семеен архив")+", "+fl("fam-1980-ralcheva-zhivopisen-svyat","Ана Ралчева, 1980")+", "+fl("fam-1980-kurdov-cvyat","Никифор Курдов, 1980")),
("1980","Участва в международния пленер за акварел „Никола Маринов“ в Търговище и в изложбата след него",fl("fam-1980-ralcheva-zhivopisen-svyat","Ана Ралчева, 25 декември 1980")),
("1980","Изложба в Девин на 28 март 1980, в салона на „Хидрострой“, около тридесет пейзажа; открита от Стефан Ашиков",sl("14")),
("1980","„Втора самостоятелна изложба“ в Окръжната художествена галерия в Смолян, открита преди 4 март 1980",sl("12")+NT('Статиите от 1983 наричат смолянската изложба от 1983 „трета“, тези от 1987 – изложбата от 1987 „пета“, а през 1990 се говори за „осма“. Архивът предава номерацията на всеки източник и не я унифицира.')),
("1981","От 1981 г. Художествената галерия – Смолян урежда традиционни есенни международни пленери по живопис. В периода 1981–1998 г. са проведени 18 пленера със 180 участници от 26 страни; всеки участник оставя най-малко две творби във фонда на галерията",GAL+", "+sl("50")+", "+sl("30")+NT('Годината 1981 е по историята на галерията и по '+sl("50")+' (Гайдаров, 1989). В '+sl("30")+' (1986) художникът казва, че пленерите се провеждат от 5–6 години. Архивът предава и двата източника.')),
("1983","Трета самостоятелна изложба-живопис, открита в навечерието на 24 май 1983 в залата на Клуба на дейците на културата в Смолян; над 30 платна от последните две години",sl("21")+", "+sl("22")+", "+sl("23")+NT('По-късни статии наричат изложбата от 1987 „пета“, а тази от 1990 – „осма“. Архивът не унифицира номерацията.')),
("1983","Награда на Окръжния съвет за култура за изобразително изкуство за периода 1982–1983 (заедно с Александър Хайтов); обявена във връзка с 24 май",sl("20")),
("1983","Нова сграда на Окръжната художествена галерия в Смолян: седем зали, около 1000 кв. м. Обща художествена изложба „Родопа’83“ – над 600 творби и 50 000 посетители",sl("30")+", "+sl("50")+", "+sl("20")+NT('В '+sl("20")+' (24 май 1983) преместването в новия културен комплекс още е „предстоящо“; в '+sl("30")+' и '+sl("50")+' новата база е вече от 1983 г.')+", "+GAL+NT("По историята на галерията през 1983 г. тя се настанява в новата сграда (строена 1978–1984) със седем експозиционни зали с обща площ около 1300 кв. м; по "+sl("30")+" и "+sl("50")+" – около 1000 кв. м. Архивът предава и двете.")),
("1983","Първа самостоятелна изложба в Златоград; златоградски цикъл от девет картини",sl("27")),
("1984","Награден с орден „Кирил и Методий“ I ст.",sl("36")+", "+sl("44_1")+", "+fl("fam-1985-harakteristika","характеристика, семеен архив")),
("1984","Медал „40 години 9.IX.1944“",fl("fam-1985-harakteristika","характеристика, семеен архив")+NT('Медал с надписи „40 години“ и „Социалистическа България“ е запазен в семейния архив – вж. <a href="/otlichiya/">„Отличия“</a>.')),
("1984","Изложба с избрани творби от фонда на Окръжната художествена галерия – Смолян в галерия „Отечество“, бул. „Витоша“ 18, София, открита на 19 ноември 1984 от 17 часа",sl("29")),
("1985","Участва в представителна изложба на българско изкуство в Германия",sl("120")),
("1985","Председател на Художествения съвет при групата на СБХ – Смолян",fl("fam-1985-harakteristika","характеристика, семеен архив")+NT("По служебната характеристика, която е без дата и е съставена не по-рано от 1985 г.; от коя година заема поста, не е посочено.")),
("1986","Самостоятелни изложби в Смолян (Художествена галерия) и в Стара Загора (Художествена галерия)",sl("120")+NT("По списъка на самостоятелните изложби в №120.")),
("1986","Първа самостоятелна акварелна изложба, открита на 18 юни 1986 в Мадан; около 40 творби",sl("32")+", "+sl("33")+", "+sl("35")),
("1986","Изложба „Акварел“ в Окръжната художествена галерия – Смолян, 10 юли – 10 август 1986",fl("fam-1986-bagri-narodna-kultura","Народна култура, 15 август 1986")+", "+sl("34")),
("1987","Награден с орден „Червено знаме на труда“",sl("44_1")),
("1987","Самостоятелна изложба в София, ул. „Раковски“ 125, юни 1987; по каталожния предговор на Елена Попова – 50 живописни платна",sl("41")+", "+sl("42")+", "+sl("44")+", "+sl("44_1")),
("1987","Пета самостоятелна живописна изложба, открита на 31 юли 1987 в Окръжната художествена галерия в Смолян, след показа в София",sl("44")+", "+sl("44_1")+NT('По '+sl("44")+' изложбата е с 50 маслени и 5 акварелни платна; по '+sl("44_1")+' – с 50 маслени и 12 акварела. Архивът не избира между двете версии. За номерацията „пета“ вж. бележката при 1983.')),
("1988","Самостоятелна изложба в галерия „Киклос“, Пафос, Кипър",sl("48")+", "+sl("120")+", "+sl("49")),
("1988","Първа самостоятелна изложба в Кипър – Пафос, открита от кмета Андреас Аталиотис по покана на кметството, около 30 платна; по формулировката „в края на миналата година“ в броя от 18 януари 1989 това е станало в края на 1988 г.",sl("49")+NT('Името на галерията „Киклос“ е по '+sl("48")+' и '+sl("120")+'; в '+sl("49")+' то не е посочено.')),
("1988","Самостоятелна изложба в Пазарджик – маслени платна, акварели и рисунки, част от тях рисувани в Амстердам и Толедо; рецензия на проф. д-р Атанас Божков („Отечествен глас“, 17 март 1988)",sl("46")+", "+sl("46_1")+", "+fl("fam-1988-bozhkov-slovo-pazardzhik","словото на Божков, семеен архив")),
("1989","25 години от първата изложба на смолянската галерия: фонд над 1500 творби; 90 дарения от български автори, 104 от чужди автори и 10 от частни лица; около 200 000 посетители за пет години и 60 изложби в новата сграда (1983–1989)",sl("50")+", "+sl("30")+NT('През май 1983 ('+sl("20")+') фондът е посочен като над 800 произведения – състояние към тази по-ранна дата, не противоречие.')),
("1990","Осма поред изложба-живопис в залата на Клуба на дейците на културата в Смолян (цикъл „Безсъници“ и други). В рецензията се споменава, че някои творби ще участват в изложба във Великобритания",sl("53")+", "+sl("54")+NT('По '+sl("53")+' изложбата е от 45 картини от последните две-три години, с пейзажи и от творческа командировка в Англия, Гърция и Кипър. Номерацията „осма“ е на източника; вж. бележката при 1983. Съобщението за Великобритания е предадено по статията, без друго потвърждение в този архив.')),
("1990","Участва в представителна изложба на българско изкуство в Англия",sl("120")),
("1990","Участва в представителна изложба на българско изкуство в Гърция",sl("120")),
("1991","Галерия „Джон Кембъл“ представя десет платна на Гайдаров (английски цикъл) на международното изложение за съвременно изкуство „Арт’91“ в зала „Олимпия“, Лондон, 18–21 април 1991; художникът не заминава",sl("57")+NT('В '+sl("81")+' (1997) се говори за „самостоятелни“ изложби в Мадрид, Кипър и Лондон; по '+sl("57")+' в Лондон творбите са показани от галерия на международно изложение. Архивът предава и двете.')),
("1991","Изложби в Хетафе (каталог, октомври 1991) и Мадрид, Испания",sl("56")+", "+sl("60")+", "+sl("120")+NT("По каталога "+sl("56")+" Хетафе (Getafe) е град край Мадрид, а не име на галерия.")),
("1992","Участва в представителна изложба на българско изкуство в Испания",sl("120")),
("1993","Изложба в сградата на ДНА в София, открита на 6 юли 1993 от проф. д-р Атанас Божков – 18 маслени платна и 15 акварела; присъстват представители на Британския съвет и дипломати",sl("64")),
("1993","Участва в изложбата „50 български художници“ в Токио",sl("120")),
("1994","Самостоятелна изложба в Пловдив, Държавна художествена галерия",sl("66")),
("1995","Самостоятелна изложба в София, галерия „Леседра“",sl("68")+", "+sl("82")+NT("По "+sl("68")+" (май 1995) изложбата е „в галерия „Леседра“ — Обединена българска банка, клон „Доверие““ и е единадесета самостоятелна; по "+sl("82")+" е „устроена от галерия „Леседра““ и е в салона на банка.")),
("1997","Юбилейна изложба за 60-годишнината в Смолян, ноември – 7 декември 1997: 31 платна от предвидените 50; открита със слово на д-р Марин Добрев, директор на ХГ – Стара Загора; поздравителен адрес от кмета на Смолян Костадин Чаталбашев",sl("80_1")+", "+sl("81")+NT('По '+sl("81")+' изложбата е в изложбената зала в КДК – Смолян и е „15-та самостоятелна“; по '+sl("80_1")+' е в зала „Петър Стайков“. Архивът не избира между двете. За номерацията вж. бележката при 1983.')),
("1998","Юбилейна изложба в галерията на СБХ на ул. „Шипка“ 6 в София, открита вечерта преди броя на „Дума“ от 11 февруари 1998 („снощи“); по №84 я представя приятелят му Светлин Русев. Пейзажи от Родопите, от пътуванията в чужбина и от морето",sl("82")+", "+sl("82_1")+", "+sl("84")),
("1998","Самостоятелна изложба в София, галерия „Татиарт“",sl("120")),
("1998","22 платна в галерия „Дисонанс“, 24 март 1998 – пейзажи от родопския край, Гърция и Англия",sl("84")),
("1998","Участва в национален пленер по живопис в Монтана",sl("86")),
("1998","Последният, 18-и есенен международен пленер по живопис на галерията в периода 1981–1998",GAL),
("1999","Самостоятелна изложба в Кипър – Ларнака, галерия „Киприаки Гоня“",sl("120")+", "+sl("88")),
("1999","35 години от създаването на Художествената галерия – Смолян",GAL+", "+fl("fam-1999-galeriya-35-godini","Отзвук, 13 декември 1999")),
("2000","Втора самостоятелна изложба в Кипър – Пафос, галерия „Киприаки Гоня“, 1–15 април 2000: 30 акварела с пейзажи от Кипър",sl("88")+", "+sl("89")+NT("По "+sl("89")+" галерия „Киприаки Гоня“ е в Пафос. "+sl("88")+" и "+sl("89")+" наричат изложбата втора в Кипър, след тази от „миналата година“; по "+sl("48")+", "+sl("49")+" и "+sl("120")+" изложба в Пафос има още през 1988 г. Архивът не избира между версиите.")),
("2000","Самостоятелна изложба в Пловдив, галерия „Дяков“",sl("100")+NT("По "+sl("100")+" (21 ноември 2001) „през последната година“ е гостувал в пловдивския артсалон „Дяков“.")),
("2000","Участва в коледната изложба „Малък формат“ в галерия „Александър“ – София, 19 декември 2000 – 14 януари 2001",sl("90")+", "+sl("91")+NT("По "+sl("90")+" участват 38 автори; по "+sl("91")+" – 40 автори с над 70 творби.")),
("2001","Самостоятелна изложба в зала „Петър Стайков“ (КДК) – Смолян, февруари 2001: 28 картини – пейзажи от Англия, Кипър и други страни и натюрморти; слово на изкуствоведката Светла Москова",sl("92")+", "+sl("93")+", "+sl("94")+NT("По "+sl("94")+" платната са „около тридесет“.")),
("2001","Самостоятелна изложба в София, галерия „Александър“",sl("95")+", "+sl("97")+NT("По "+sl("95")+" е открита на 16 май 2001 с 40 платна – маслени бои и акварел; по "+sl("97")+" я представя проф. Светлин Русев.")),
("2001","Самостоятелна изложба в Градската художествена галерия – Пловдив, ноември 2001",sl("100")+", "+sl("101")),
("2003","Самостоятелна изложба в София, галерия „Аполон и Меркурий“",sl("120")),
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
os.makedirs(D+'img/films',exist_ok=True)
for f_ in os.listdir(R+'src/films'):
    if f_.endswith('.webp'):shutil.copy(R+'src/films/'+f_,D+'img/films/'+f_)
ev={}
def add(y,h,k):
    if y:ev.setdefault(y,[]).append((k,h))
for y,b,s in LIFE:add(y,f'<b>{E(b)}</b> <span class="meta">{s}</span>','life')
add('1964',fotfig('vulko-mlad-shal','Млади години. Семеен архив.','Младият Вълко Гайдаров с шал – снимка от семейния архив',1319,2256),'life')
add('1964',fotfig('vulko-mlada-ulica','Студентски години. Семеен архив.','Младият Вълко Гайдаров на улицата – снимка от семейния архив',1532,2048),'life')
add('1969',fotfig('avtograf-boyadzhiev-1969','Автограф на Златьо Бояджиев, 25 май 1969 г. Книга за впечатления от първата самостоятелна изложба.','Автограф на Златьо Бояджиев от 25 май 1969 г. в книгата за впечатления',2400,1196),'life')
TL_SKIP=set()
for i in ITEMS:
    if yr(i) and i['id'] not in TL_SKIP:add(yr(i),f'<div class="ev-row"><img src="{imgv("/img/s/"+i["id"]+"-1-700.webp")}" width="64" height="64" alt="Скан: {E(i["title"])}" loading="lazy"><div class="ev-txt"><a href="/presa/{i["id"]}/">{E(i["title"])}</a> <span class="meta">{E(i["publication"])}</span></div></div>','press')
for y,b,u in FILMS:
    vid=u.rsplit('/',1)[1]
    add(y,f'<div class="tl-film"><a class="tl-film-thumb" href="{u}" target="_blank" rel="noopener" aria-label="Гледай в YouTube: {E(b)}"><img src="{imgv("/img/films/"+vid+".webp")}" width="192" height="108" alt="Кадър от {E(_qbg(b))}" loading="lazy" decoding="async"><span class="tl-play" aria-hidden="true">▶</span></a><div class="tl-film-body"><b>{E(b)}</b><p class="meta"><a href="{u}" target="_blank" rel="noopener">Гледай в YouTube&nbsp;↗</a> · <a href="/filmi/">Вграден плейър във „Филми“ →</a></p></div></div>','film')
for a in PAINTINGS:
    if a['year']:add(str(a['year']),f'<div class="ev-row"><img src="{ai(a,480)}" width="64" height="64" alt="Картина: {E(a["title"])}" loading="lazy"><div class="ev-txt"><a href="/kartini/{a["id"][1:]}/">{E(a["title"])}</a> <span class="meta">{E(tech_display(a))}</span></div></div>','art')
LBL={'life':'Живот','press':'Преса','art':'Картини','film':'Филм'}
_decnav='<div class="filters tl-dec" role="group" aria-label="Филтър по десетилетие"><button class="on" data-tl-dec="">Всички десетилетия</button>'+''.join(f'<button data-tl-dec="{_d}">{_d}–те</button>' for _d in sorted({int(y)//10*10 for y in ev}))+'</div>'
_tl_note=f'<p class="tl-art-note" id="tl-art-note" hidden>Показани са само творбите с документирана година. <a href="/kartini/">Вижте пълния каталог от {NP} творби →</a></p>'
tb='<h1>Хронология 1937–2009</h1><p class="sub">Биографични етапи (с № от справка 37/2026), публикации в пресата и филми. Новите факти от скановете на Регионална библиотека „Николай Вранчев“ – Смолян са добавени със връзка към съответната пресстраница. За членството в СБХ и длъжностите в галерията архивът следва каталога на СБХ от 1987 г. и историята на галерията (вж. 1964). Ордените и медалите са събрани на страница <a href="/otlichiya/">„Отличия“</a>.</p><div class="filters tl-filters" role="group" aria-label="Филтър"><button class="on" data-k="">Всички</button>'+''.join(f'<button data-k="{k}">{v}</button>' for k,v in LBL.items())+'</div>'+_decnav+_tl_note+'<div class="tl">'+''.join(f'<div class="yr" id="y{y}" data-dec="{int(y)//10*10}"><em>{y}</em>'+''.join(f'<div class="ev" data-k="{k}"><span class="t">{LBL[k]}</span><div>{h}</div></div>' for k,h in ev[y])+'</div>' for y in sorted(ev))+'</div>'
write('/hronologia/',shell('/hronologia/','Хронология на Вълко Гайдаров 1937–2009','Живот и творчество на Вълко Гайдаров по години: Девин (1937), Художествена академия (1964), ХГ – Смолян (уредник 1967, директор 1971–2003), изложби, 1937–2009.',tb,og='/img/og/home.jpg',ld=[PERSON,crumbs(('Начало','/'),('Хронология','/hronologia/'))],active='/hronologia/'),lastmod=src_lastmod('build.py','data/items.json'))

# ---------- biography (NEW BG) ----------
p396=art_by_id.get('p0396')
p396_fig=(f'<figure><a href="/kartini/0396/"><img src="{ai(p396,1000)}" width="{p396["w"]}" height="{p396["h"]}" alt="Портретна фотография на Вълко Гайдаров (семеен архив)"></a><figcaption>Вълко Гайдаров (1937–2009) · фотография от семейния архив</figcaption></figure>' if p396 else '')
biob=f'''<h1>Биография</h1><div class="bio-hero"><div class="text prose">
<h2>Девин и Художествената академия (1937–1964)</h2>
<p>Вълко Димитров Гайдаров е роден на 27 януари 1937 г. в Девин ({sl("120")}). През 1964 г. завършва специалност „Живопис“ във Висшия институт за изобразително изкуство „Николай Павлович“ (днес Национална художествена академия) в София, в класа на проф. Ненко Балкански ({sl("36")}, {sl("71")}, {sl("96")}, {sl("44_1")}, {sl("46_1")}).</p>
<h2>Художествена галерия – Смолян (1964–2003)</h2>
<p>След дипломирането си се завръща в Родопите и на 1 юли 1964 г. постъпва като уредник в отдел „Художествен“ на Родопския народен музей — основата на Художествената галерия в Смолян, чийто директор е от 1971 г. до 22 септември 2003 г. ({GAL}, {sl("71")}, {sl("128")}, {sl("137")}). Под негово ръководство галерията се настанява в новата си сграда през 1983 г. и организира 18 международни есенни пленера по живопис (1981–1998) с участието на 180 художници от 26 страни.</p>
<p class="edit">{SBH_BG} Длъжностите му в галерията са представени на страницата <a href="/galeriya-smolyan/">„Галерия Смолян“</a> и при 1964 г. в <a href="/hronologia/#y1964">хронологията</a>.</p>
{fotfig("avtograf-boyadzhiev-1969","Автограф на Златьо Бояджиев, 25 май 1969 г. Книга за впечатления от първата самостоятелна изложба.","Автограф на Златьо Бояджиев от 25 май 1969 г. в книгата за впечатления",2400,1196)}
<h2>Творчески свят: Родопите, акварелът и живописта</h2>
<p>Вълко Гайдаров е сред най-изявените майстори на родопския пейзаж в българската живопис. Наред с пейзажите от Родопите (Девин, Смолян, Широка лъка, Триград, Батак, Долен), той създава натюрморти, портрети и цикли от пътуванията си в Испания, Англия, Гърция и Кипър, като работи с еднаква сила в маслената живопис, акрила и акварела ({sl("46")}, {sl("53")}, {sl("88")}).</p>
{fotfig("vulko-s-kitarata","С китарата. Семеен архив.","Вълко Гайдаров с китарата – снимка от семейния архив",1352,2186,cls="arhf arhf-c")}
<h2>Къде да видите творбите на живо</h2><div class="visit"><p>Оригинали на Вълко Гайдаров се показват на две места:</p><ul><li><b>Художествена галерия – Смолян</b> — изложена е една творба, „Нощ през прозореца с китара“ (вж. <a href="/galeriya-smolyan/">историята на галерията</a> и <a href="/kartini/galeriya-smolyan/">творбите от фонда ѝ в каталога</a>); останалите творби от фонда са в архив.</li><li><b>СПА хотел „Орфей“</b>, Девин — около 30 творби (изложбата през 2005 г., <a href="/presa/fam-2005-katalog-orfey/">каталог 2005</a>).</li></ul></div>
<h2>Последни години и признание</h2>
<p>Носител е на ордените „Кирил и Методий“ III и I ст. (1976, 1984), „Червено знаме на труда“ (1987), Златен плакет на Община Смолян (2007) и е обявен посмъртно за почетен гражданин на Девин (2012) — вж. <a href="/otlichiya/">„Отличия“</a>. Вълко Гайдаров умира на 7 февруари 2009 г. в София и е погребан на 9 февруари в родния си Девин ({sl("120")}, {sl("121")}).</p>
{fotfig("vulko-atelie-platno","В ателието, пред бялото платно. Семеен архив.","Вълко Гайдаров в ателието пред бялото платно – снимка от семейния архив",2400,1800)}
<h2>Външни препратки</h2>
<ul class="ext-links">
  <li><a href="https://sbh.bg/bg/member/4085/vylko-gajdarov" target="_blank" rel="noopener">Съюз на българските художници (СБХ) — профил на члена&nbsp;↗</a></li>
  <li><a href="https://artgallery-smolyan.com/istoriya/" target="_blank" rel="noopener">Художествена галерия – Смолян — История&nbsp;↗</a></li>
  <li><a href="https://artgallery-smolyan.com/galeria/zhivopis.html" target="_blank" rel="noopener">Художествена галерия – Смолян — Живопис&nbsp;↗</a></li>
  <li><a href="https://galeriapagane.com/authors.php?lg=2" target="_blank" rel="noopener">Галерия „Пагане“ — Автори&nbsp;↗</a></li>
  <li><a href="https://art.domino.bg/artists.php?artID=201&amp;lang=bg" target="_blank" rel="noopener">Domino Art Galleries — страница за художника&nbsp;↗</a></li>
  <li><a href="https://www.wikidata.org/wiki/Q141796012" target="_blank" rel="noopener">Wikidata — запис Q141796012&nbsp;↗</a></li>
</ul>
<p>Вижте още: <a href="/hronologia/">Пълна хронология 1937–2009 →</a> · <a href="/izlozhbi/">Изложби и колекции →</a> · <a href="/kritici/">Оценки на критиците →</a></p>
</div>{p396_fig}</div>'''
write('/biografiya/',shell('/biografiya/','Биография – Вълко Гайдаров (1937–2009)','Живот и творчески път на Вълко Гайдаров (Девин 1937 – София 2009): НХА при проф. Ненко Балкански (1964), ХГ – Смолян (1964–2003), изложби и отличия.',biob,og='/img/og/a-0396.jpg',ld=[PERSON,crumbs(('Начало','/'),('Биография','/biografiya/'))],active='/biografiya/'),[],lastmod=src_lastmod('build.py'))

# ---------- exhibitions & 90th anniversary 2027 (NEW BG) ----------
DSOLO=[('1969','Смолян, Художествена галерия',sl("2")),('1980','София, бул. „Руски“ 6 (януари–февруари)',sl("8")+', '+sl("15")),('1980','Смолян, Окръжна художествена галерия („Втора самостоятелна“)',sl("12")),('1980','Девин, салон на „Хидрострой“ (28 март)',sl("14")),('1983','Смолян, КДК („Трета самостоятелна“) · Златоград',sl("21")+', '+sl("27")),('1986','Смолян (ХГ) и Стара Загора (ХГ); Мадан (акварел, юни)',sl("32")+', '+sl("120")),('1986','Смолян, ОХГ – изложба „Акварел“ (юли–август)',sl("34")),('1987','София, ул. „Раковски“ 125 (юни) · Смолян, ОХГ (юли)',sl("36")+', '+sl("44")),('1988','Пазарджик, ХГ · Пафос (Кипър), галерия „Киклос“',sl("46")+', '+sl("48")),('1990','Смолян, КДК („Осма изложба“ / цикъл „Безсъници“)',sl("53")+', '+sl("54")),('1991','Хетафе (край Мадрид) и Мадрид, Испания',sl("56")+', '+sl("60")),('1993','София, сграда на ДНА (юли)',sl("64")),('1994','Пловдив, Държавна художествена галерия',sl("66")),('1995','София, галерия „Леседра“ (май)',sl("68")),('1997','Смолян, юбилейна изложба за 60-годишнината (ноември–декември)',sl("80_1")+', '+sl("81")),('1998','София, СБХ на ул. „Шипка“ 6 · галерия „Татиарт“ · галерия „Дисонанс“',sl("82")+', '+sl("84")+', '+sl("120")),('1999','Ларнака (галерия „Киприаки Гоня“), Кипър',sl("120")+', '+sl("88")),('2000','Пафос (Кипър), галерия „Киприаки Гоня“ (30 акварела) · Пловдив, галерия „Дяков“',sl("88")+', '+sl("100")),('2001','Смолян, зала „Петър Стайков“ (февруари) · София, галерия „Александър“ (май) · Пловдив, ГХГ (ноември)',sl("92")+', '+sl("95")+', '+sl("100")),('2003','София, галерия „Аполон и Меркурий“',sl("120")),('2005','София (Народно събрание) · Пловдив („Ромфея“) · Девин (СПА хотел „Орфей“)',sl("103")+', '+fl("fam-2005-katalog-orfey","каталог 2005")),('2006','София, галерия „MAXIM“ (февруари) · Смолян, зала „Петър Стайков“ (март–април)',fl("fam-2006-duma-maxim","Дума 2006")+', '+sl("106")),('2007','Смолян, ХГ (юбилейна за 70-годишнината) · Девин, Градска галерия',sl("111")+', '+fl("fam-2008-katalog-tekstove","каталог 2008")),('2008','София, НЦИ „Шипка“ 6',fl("fam-2008-katalog-tekstove","каталог 2008"))]
DGRP=[('1974','Чехословакия – представителна изложба на българско изкуство',sl("120")),('1975','Полша – представителна изложба на българско изкуство',sl("120")),('1980','Търговище – Международен пленер за акварел „Никола Маринов“',fl("fam-1980-ralcheva-zhivopisen-svyat","публикация 1980")),('1985','Германия – представителна изложба на българско изкуство',sl("120")),('1990','Англия и Гърция – представителни изложби',sl("120")),('1991','Лондон, зала „Олимпия“ – международен панаир „Арт’91“ (галерия „Джон Кембъл“)',sl("57")),('1992','Испания – представителна изложба на българско изкуство',sl("120")),('1993','Токио, Япония – „50 български художници“',sl("120")),('1998','Монтана – национален пленер по живопис',sl("86"))]
exb=f'''<h1>Изложби и юбилей 2027</h1>
<section class="jubilee" id="jubilee-2027"><span class="kick">Предстояща годишнина · 27 януари 2027</span><h2>90 години от рождението на Вълко Гайдаров (1937–2009)</h2><p>На 27 януари 2027 г. се навършват 90 години от рождението на Вълко Гайдаров. Този дигитален архив събира на едно място запазените творби, пресата от {RANGE_TO} г. и документалните филми в подготовка за юбилейната година. Куратори, галерии, изследователи и притежатели на картини могат да пишат на <a href="mailto:{EMAIL}">{EMAIL}</a> за съвместни инициативи, уточняване на произведения и архивни материали.</p><a class="btn" href="/kartini/">Разгледай {NP} картини</a><a class="btn alt" href="mailto:{EMAIL}?subject={urllib.parse.quote('Запитване за юбилей 2027 – Вълко Гайдаров')}">Пиши на {EMAIL}</a><a class="btn alt" href="/za-arhiva/#kontakt">Контакти</a></section>
<div class="text prose">
<h2>Самостоятелни изложби (1969–2008)</h2>
<p class="meta">Списъкът обединява документираните самостоятелни изложби от пресата и каталозите. Където има разминаване в зали или номерация, двете версии са запазени в <a href="/hronologia/">хронологията</a>.</p>
<ul class="exh-list">'''+''.join(f'<li><b><a href="/hronologia/#y{y}">{y}</a></b><span>{E(t)} <span class="meta">({src})</span></span></li>' for y,t,src in DSOLO)+'''</ul>
<h2>Представителни и международни изложби</h2>
<ul class="exh-list">'''+''.join(f'<li><b><a href="/hronologia/#y{y}">{y}</a></b><span>{E(t)} <span class="meta">({src})</span></span></li>' for y,t,src in DGRP)+f'''</ul>
<h2>Музейни и частни колекции</h2>
<p>По данни от пресата ({sl("120")}) творби на Вълко Гайдаров се съхраняват в Националната художествена галерия – София, художествените галерии в Смолян, Пловдив, Стара Загора, Пазарджик и Кюстендил, както и в частни колекции в България, Англия, Нидерландия, Кипър, САЩ, Япония и Германия.</p>
</div>'''
write('/izlozhbi/',shell('/izlozhbi/','Изложби и 90-годишен юбилей (2027) – Вълко Гайдаров','Самостоятелни и международни изложби на Вълко Гайдаров (1969–2008), музейни колекции и подготовка за 90-годишнината от рождението му (27 януари 2027).',exb,og='/img/og/home.jpg',ld=[crumbs(('Начало','/'),('Изложби','/izlozhbi/'))],active='/izlozhbi/'),[],lastmod=src_lastmod('build.py'))

# ---------- films ----------
FILMD={"43bSoKUvy8g":{"title":"„Родопа планина и художникът“ – документален филм","dur":1553,"up":"2026-10-11","desc":"Документален филм за родопския художник Вълко Гайдаров (1937–2009), роден в Девин. В него художникът разказва за Родопите, занаята и любовта към зрителя. (По описанието на видеото в YouTube.)"},
"CXpR4arbDiI":{"title":"Вълко Гайдаров – художникът от Родопите (ТВ Евроком България)","dur":1370,"up":"2026-10-16","desc":"Телевизионен разговор с Вълко Гайдаров в ателието му в Смолян: за това какво прави художника, за вдъхновението, за Испания и за годините му в галерията; накрая художникът свири на китара и пее. Режисьор: Симона Маджарова. (По описанието на видеото в YouTube.)"}}
def fdur(sec):return f'{sec//60}:{sec%60:02d}'
fcards='';fld=[crumbs(('Начало','/'),('Филми','/filmi/'))]
for y,b,u in FILMS:
    vid=u.rsplit('/',1)[1];fd=FILMD[vid]
    fcards+=f'<article class="film"><div class="meta">{y} · продължителност {fdur(fd["dur"])}</div><h2>{E(fd["title"])}</h2><div class="ytw"><a class="yt" href="{u}" data-yt="{vid}" data-title="{E(fd["title"])}" target="_blank" rel="noopener"><img src="{imgv("/img/films/"+vid+".webp")}" width="480" height="270" alt="Кадър от видеото {E(_qbg(fd["title"]))}" loading="lazy" decoding="async"><span class="play" aria-hidden="true">▶</span><span class="sr">Пусни видеото (YouTube, без бисквитки до натискане)</span></a></div><p>{E(fd["desc"])}</p><p class="meta">{E(b)} · <a href="{u}" target="_blank" rel="noopener">Отвори в YouTube&nbsp;↗</a></p></article>'
    fld.append({"@context":"https://schema.org","@type":"VideoObject","name":fd["title"],"description":fd["desc"],"thumbnailUrl":SITE+imgv(f'/img/films/{vid}.webp'),"uploadDate":fd["up"]+"T00:00:00+03:00","duration":f'PT{fd["dur"]//60}M{fd["dur"]%60}S',"embedUrl":f'https://www.youtube-nocookie.com/embed/{vid}',"inLanguage":"bg","about":{"@id":PERSON_ID}})
fb='<h1>Филми</h1><p class="sub">Видеото се зарежда от YouTube (youtube-nocookie.com) едва след като натиснете картинката.</p><div class="films">'+fcards+'</div>'
write('/filmi/',shell('/filmi/','Филми за Вълко Гайдаров – документален филм и интервю','„Родопа планина и художникът“ (2006) и разговор с Вълко Гайдаров в ателието му в Смолян – ТВ Евроком България, 2008 – със вграден плейър.',fb,ld=fld,active='/filmi/'),[],lastmod=src_lastmod('build.py'))

# ---------- about + contact ----------
ab=f'''<h1>За архива</h1><p class="sub">Независим, некомерсиален дигитален архив на творчеството на Вълко Гайдаров (1937–2009), създаван от семейството му в сътрудничество с културните институции на Смолян.</p>
<section class="about-sec">
  <h2>Източници и институционални партньори</h2>
  <div class="partner-grid">
    <article class="partner-card">
      <span class="kick">Фонд и история</span>
      <h3>Художествена галерия – Смолян</h3>
      <p>Предоставя данни за {len([a for a in PAINTINGS if a.get("collection")=="hg-smolyan"])} творби във фонда, архивни снимки, покани и плакати, както и справки за периода 1964–2003 г.</p>
      <p class="partner-links"><a href="/kartini/galeriya-smolyan/">Творби във фонда →</a> · <a href="/galeriya-smolyan/">История →</a> · <a href="https://artgallery-smolyan.com/istoriya/" target="_blank" rel="noopener">Официален сайт&nbsp;↗</a></p>
    </article>
    <article class="partner-card">
      <span class="kick">Преса и библиография</span>
      <h3>Регионална библиотека „Николай Вранчев“ – Смолян</h3>
      <p>Сканирани вестници, списания и каталози по библиографска справка № 37/2026 „Художникът Вълко Гайдаров“ ({RANGE}).</p>
      <p class="partner-links"><a href="/presa/">Преса ({len(items)} материала) →</a> · <a href="https://librarysm.com/" target="_blank" rel="noopener">Официален сайт&nbsp;↗</a></p>
    </article>
    <article class="partner-card">
      <span class="kick">Архивни документи</span>
      <h3>Държавен архив – Смолян</h3>
      <p>Дигитални копия на официални писма, каталози, покани и юбилейни слова от фондове 1489 и 1528.</p>
      <p class="partner-links"><a href="/galeriya-smolyan/#da-smolyan">22 документа (ф. 1489) →</a> · <a href="/arhivni-snimki/#arh-da">Архивни снимки →</a> · <a href="https://archives.government.bg/58-%D0%A1%D0%BC%D0%BE%D0%BB%D1%8F%D0%BD" target="_blank" rel="noopener">Официален сайт&nbsp;↗</a></p>
    </article>
  </div>
  <p class="meta" style="margin-top:10px">Повечето картини и лични фотографии са от семейния архив. „Мелнишки скали“ е от обява в Bazar.bg (частна собственост), ноември 2026.</p>
</section>
<section class="mcp-callout" aria-label="MCP достъп">
  <div>
    <span class="kick">Отворени данни · Read-only API</span>
    <h2>MCP достъп за AI агенти и изследователи</h2>
    <p>Каталогът ({NP} творби), биографията, хронологията и юбилейната информация за 2027 г. са достъпни без регистрация и ключове чрез протокола Model Context Protocol (Streamable HTTP).</p>
    <p class="mcp-url"><code>https://mcp.vulkogaydarov.art/mcp</code></p>
  </div>
  <a class="btn" href="/mcp/">Документация за MCP →</a>
</section>
<div class="text prose about-compact">
  <h2>Методология и бележки</h2>
  <details class="about-det"><summary>Как да четете текстовете</summary><p>До всеки текст стоят сканираните страници в голям мащаб. Всички {len(items)} текста в пресата са преписани и сверени със сканирането; при съмнение меродавен остава оригиналният скан.</p></details>
  <details class="about-det"><summary>Бележка за датите и длъжностите</summary><p>Вълко Гайдаров умира на 7 февруари 2009 г. в София; погребението е на 9 февруари в Девин. {SBH_BG} В Художествената галерия – Смолян той работи от основаването ѝ през 1964 г. — назначен е като уредник на 1 юли 1964 г. (по справка от личното досие, Община Смолян) и е директор от 1971 г. до 22 септември 2003 г. Източниците са събрани при 1964 г. в <a href="/hronologia/#y1964">хронологията</a> и на страницата <a href="/galeriya-smolyan/">Галерия Смолян</a>. <b>Оригиналните творби не се продават</b>; на страницата <a href="/printove/">Музейни принтове</a> са представени само лимитирани номерирани репродукции за поддръжка на архива.</p></details>
  <h2>Раздели на архива</h2>
  <ul>
    <li><a href="/kartini/">Картини</a> ({NP} творби) и <a href="/arhivni-snimki/">Архивни снимки</a></li>
    <li><a href="/biografiya/">Биография</a> · <a href="/hronologia/">Хронология 1937–2009</a> · <a href="/izlozhbi/">Изложби и юбилей 2027</a></li>
    <li><a href="/presa/">Преса ({len(items)} материала)</a> · <a href="/kritici/">Критици</a> · <a href="/filmi/">Филми</a></li>
    <li><a href="/galeriya-smolyan/">Художествена галерия – Смолян</a> · <a href="/otlichiya/">Отличия</a> · <a href="/kolekciya/">От колекцията на Вълко</a></li>
  </ul>
</div>
<section class="collectors-call" id="kontakt" aria-label="Контакт и принос">
  <div>
    <span class="kick">Контакт и принос към архива</span>
    <p>Притежавате картина, снимка, каталог или спомен, или подготвяте изследване / изложба? Пишете директно на <a href="mailto:{EMAIL}"><b>{EMAIL}</b></a> или използвайте формата на страница „Контакт“.</p>
  </div>
  <div class="jub-acts"><button type="button" class="btn alt" data-copy="{EMAIL}">Копирай имейла</button><a class="btn" href="/kontakt/">Контакт и форма →</a></div>
</section>'''
write('/za-arhiva/',shell('/za-arhiva/','За архива – Вълко Гайдаров','Архивът на Вълко Гайдаров: институционални партньори (ХГ – Смолян, РБ „Николай Вранчев“, Държавен архив – Смолян), MCP достъп и методология.',ab,ld=[crumbs(('Начало','/'),('За архива','/za-arhiva/'))],active='/za-arhiva/'),[],lastmod=src_lastmod('build.py'))

# ---------- contact page ----------
kontakt_b=f'''<h1>Контакт и принос</h1><p class="sub">За въпроси, изследвания, медийни запитвания за 90-годишнината (27 януари 2027) или добавяне на творба от частна колекция в каталога.</p>
<div class="contact-grid">
  <form class="contact-form" data-contact-form data-email="{EMAIL}" aria-label="Форма за връзка с архива">
    <div class="cf-row">
      <label for="cf-name">Име *</label>
      <input id="cf-name" name="name" type="text" required autocomplete="name" placeholder="Вашето име">
    </div>
    <div class="cf-row">
      <label for="cf-email">Имейл *</label>
      <input id="cf-email" name="email" type="email" required autocomplete="email" placeholder="name@example.com">
    </div>
    <div class="cf-row">
      <label for="cf-topic">Тема</label>
      <select id="cf-topic" name="topic">
        <option value="Картина в частна колекция">Картина в частна колекция</option>
        <option value="Изследване / архивен документ">Изследване / архивен документ</option>
        <option value="Юбилей 2027 / изложба / медии">Юбилей 2027 / изложба / медии</option>
        <option value="Музеен принт / подкрепа">Музеен принт / подкрепа</option>
        <option value="Друго запитване">Друго запитване</option>
      </select>
    </div>
    <div class="cf-row">
      <label for="cf-msg">Съобщение *</label>
      <textarea id="cf-msg" name="message" rows="5" required placeholder="Опишете картината (размери, година, надпис на гърба) или Вашето запитване…"></textarea>
    </div>
    <div class="cf-acts">
      <button type="submit" class="btn">Отвори в имейл клиента →</button>
      <button type="button" class="btn alt" data-cf-copy>Копирай съобщението</button>
    </div>
    <p class="meta cf-note">Формата работи локално без външни проследяващи услуги: бутонът подготвя писмо в имейл клиента Ви (или можете да копирате готовия текст за уеб поща).</p>
    <p class="meta cf-status" id="cf-status" role="status" aria-live="polite"></p>
  </form>
  <aside class="contact-side">
    <div class="contact-box">
      <span class="kick">Директна връзка</span>
      <p class="cf-mail"><a href="mailto:{EMAIL}"><b>{EMAIL}</b></a></p>
      <button type="button" class="btn alt" data-copy="{EMAIL}">Копирай имейла</button>
    </div>
    <div class="contact-box">
      <span class="kick">Принос от частна колекция</span>
      <p>Ако притежавате картина на Вълко Гайдаров, снимка от изложба, каталог или спомен, изпратете снимка и данни (размери, година, надписи на гърба). Всяко допълнение се включва с изрична атрибуция или анонимно по Ваше желание.</p>
    </div>
    <div class="contact-box">
      <span class="kick">Официални канали</span>
      <p><a href="{FB_URL}" target="_blank" rel="noopener">Facebook (vulkoart)&nbsp;↗</a><br><a href="{IG_URL}" target="_blank" rel="noopener">Instagram (@art_vulko)&nbsp;↗</a><br><a href="{YT_URL}" target="_blank" rel="noopener">YouTube&nbsp;↗</a></p>
      <p class="meta" style="margin-top:8px">Вижте още: <a href="/za-arhiva/">За архива и партньорите →</a></p>
    </div>
  </aside>
</div>'''
kontakt_ld={"@context":"https://schema.org","@type":"ContactPage","name":"Контакт и принос – Архив „Вълко Гайдаров“","url":SITE+"/kontakt/","inLanguage":"bg","about":{"@id":PERSON_ID}}
write('/kontakt/',shell('/kontakt/','Контакт и принос – Вълко Гайдаров','Свържете се с Архив „Вълко Гайдаров“ за изследвания, медии, юбилей 2027 или добавяне на творба от частна колекция.',kontakt_b,og='/img/og/home.jpg',ld=[kontakt_ld,crumbs(('Начало','/'),('Контакт','/kontakt/'))],active='/kontakt/'),[],lastmod=src_lastmod('build.py'))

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
def _role_links_bg(role):
    return re.sub(r'№(\d+(?:_\d+)?)',lambda m:f'<a href="/presa/rb-smolyan-{m.group(1)}/">№{m.group(1)}</a>',E(role))
kb+=f'<section class="crit-first" id="bozhkov"><h2>Проф. д-р Атанас Божков</h2>{keyquote_bg()}'
for q in sorted(_ga.get(BOZ,[]),key=lambda q:datekey(byid[q['id']])):
    if q['id']=='rb-smolyan-46_1':continue
    it=byid[q['id']];nq+=1
    _dt_b=f' · {E(q["date"])}' if (q.get("date") and not _date_in_pub(q["publication"],q["date"])) else ''
    kb+=f'<blockquote>„{E(q["quote"])}“</blockquote><p class="meta">{E(q["publication"])}{_dt_b} · <a href="/presa/{it["id"]}/">{E(it["title"])}</a> · {kq_src(it)}</p>'
kb+='<h3>Документ от семейния архив</h3><p><a href="/presa/fam-1988-bozhkov-slovo-pazardzhik/"><b>„Слово при откриването на самостоятелната изложба в Пазарджик, 1988“</b></a> – напечатан текст на 2 страници с ръкописна бележка, пълен препис и скан. Части от словото са публикувани в „Отечествен глас“ (17.03.1988) и в „Родопски устрем“ (6.05.1988).</p>'
kb+='<h3>Текстовете му в архива</h3><ul>'+''.join(f'<li><a href="/presa/{x}/">„{E(byid[x]["title"])}“</a> – {E(byid[x]["publication"])} · пълен текст и скан</li>' for x in BOZ_TEXTS if x in byid)+'</ul></section><h2 class="crit-rest">Критици по азбучен ред</h2>'
_cl={}
for _a in sorted([a_ for a_ in _ga if a_!=BOZ],key=lambda a:(_sur(a),a)):_cl.setdefault(_sur(_a)[0].upper(),_a)
kb+='<nav class="jumps" aria-label="Критици по букви">'+''.join(f'<a href="#{_kslug(_a)}">{E(_l)}</a>' for _l,_a in sorted(_cl.items()))+'</nav>'
for au in sorted([a_ for a_ in _ga if a_!=BOZ],key=lambda a:(_sur(a),a)):
    qs=sorted(_ga[au],key=lambda q:datekey(byid[q['id']]))
    role=next((q['role'] for q in qs if q.get('role')),'')
    kb+=f'<h2 id="{_kslug(au)}">{E(au)}</h2>'+(f'<p class="meta">{_role_links_bg(role)}</p>' if role else '')
    for q in qs:
        it=byid[q['id']];nq+=1
        _dt_b=f' · {E(q["date"])}' if (q.get("date") and not _date_in_pub(q["publication"],q["date"])) else ''
        kb+=f'<blockquote>„{E(q["quote"])}“</blockquote><p class="meta">{E(q["publication"])}{_dt_b} · <a href="/presa/{it["id"]}/">{E(it["title"])}</a> · {kq_src(it)}</p>'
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
_arhnav='<nav class="jumps" aria-label="Групи по източник">'+''.join(f'<a href="#{_gid}">{E(_gn)} ({len(_ge)+(1 if _gid=="arh-fam" and p396 else 0)})</a>' for _gid,_gn,_ge in _arh_groups if _ge)+'</nav>'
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
gb=f'''<h1>Художествена галерия – Смолян</h1><p class="sub">Галерията, с която е свързан целият живот на Вълко Гайдаров – от основаването ѝ през 1964 г. до 2003 г. Текстът следва историята на галерията на нейния сайт; цитатите са дословни.</p><div class="text prose">
<h2>Основаване – 1964</h2><p>По историята на галерията през 1964 г. „по решение на ОК – (Окръжен комитет на партията) е открит нов културен институт в окръга, който за това време е „Постоянна художествена галерия“ – част от общата експозиция на Историческия музей“. Галерията се помещава в новата постройка на читалище „Христо Ботев“ в Смолян; първата изложба е същата година. Вълко Гайдаров, завършил Художествената академия през 1964 г., работи в галерията от основаването ѝ. <span class="meta">{GAL}</span></p>
<h2>Окръжна художествена галерия – 1967</h2><p>„Една мечта е вече реалност – на 4 юни при тържествена обстановка бе открита Окръжна художествена галерия. Нейният уредник - художникът Вълко Гайдаров дава сведения за нея.“ В единствения салон са изложени 35 живописни творби и 2 скулптури. Още тогава уредникът казва, че е нужна по-подходяща сграда, защото останалите 124 творби от фонда не могат да бъдат показани. <span class="meta">{GAL}</span></p>
<h2>Директор – 1971–2003</h2><p>В списъка на директорите на галерията: „Вълко Гайдаров – 1971 г. – 2003 г.“; след него са Дичо Капушев (2003–2005), Здравко Палазов (2005–2012) и Иван Пеев (от 2012). През 1971 г. галерията се обособява като самостоятелна институция. През 1975 г. тя издава каталог в тираж 5000 с текст от Вълко Гайдаров, директор на галерията. <span class="meta">{GAL}, {sl("71")}, {sl("137")}, {sl("16")}, {sl("20")}</span></p>
<h2>Нова сграда – 1983</h2><p>Културният комплекс в новия център на Смолян е строен през 1978–1984 г. (архитекти Стойчо Велковски и Антоанета Бръмбарова). През 1983 г. галерията се настанява в новата сграда – по историята на галерията седем експозиционни зали с обща площ около 1300 кв. м; по {sl("30")} и {sl("50")} – около 1000 кв. м. <span class="meta">{GAL}, {sl("30")}, {sl("50")}, {sl("20")}</span></p>
<h2>Международни пленери – 1981–1998</h2><p>„От 1981 г. Художествена галерия – Смолян урежда традиционни есенни международни пленери по живопис. В периода 1981-1998 г. са проведени 18 пленера със 180 участници от 26 страни.“ Всеки участник оставя най-малко две творби във фонда. А в {sl("30")} (1986) той казва, че пленерите се провеждат от 5–6 години. <span class="meta">{GAL}, {sl("50")}, {sl("30")}</span></p>
<h2>35 години – 1999</h2><p>В юбилейния си текст за галерията ({sl("87")}) Вълко Гайдаров пише: „Неусетно са изминали 35 години от първата изложба, уредена с няколко десетки платна.“ По същия текст в чуждестранния отдел на галерията се съхраняват над 250 произведения, главно от международния пленер.</p>
<h2>Датите, както ги представя архивът</h2><table><tr><th>Източник</th><th>Какво потвърждава</th></tr>
<tr><td>{GAL}</td><td>1964 – създаване на галерията; в списъка на директорите: „Вълко Гайдаров – 1971 – 2003“</td></tr>
<tr><td>Справка от личното досие (Община Смолян, предоставена от ХГ – Смолян)</td><td><b>1.07.1964</b> – назначен за уредник в отдел „Художествен“ на Родопския народен музей</td></tr>
<tr><td>{sl("71")} (1995), {sl("137")}</td><td>уредник от 1964; директор от 1971</td></tr>
<tr><td>Каталог на СБХ, 1987 ({sl("36")})</td><td>1973 – приет за член на Съюза на българските художници</td></tr>
</table>
<p>Архивът представя Вълко Гайдаров като уредник на галерията от 1 юли 1964 г. и директор от 1971 до 2003 г.; член на Съюза на българските художници е от 1973 г.</p>
<h2>Картини във фонда на галерията и визуален архив</h2><p>Във фонда на Художествена галерия – Смолян се съхраняват десетки живописни и акварелни творби на Вълко Гайдаров (1965–1991). <a class="btn" href="/kartini/galeriya-smolyan/">Разгледай 41 творби от фонда на ХГ – Смолян →</a></p><p>Исторически снимки от галерията, покани, каталози и плакати са публикувани в <a href="/arhivni-snimki/">„Архивни снимки“</a> и в албума <a href="{FBA}" target="_blank" rel="noopener">„Художествена галерия – Смолян“ във Facebook&nbsp;↗</a>.</p>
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
<h2>Свързани публикации</h2><p>{sl("16")} · {sl("20")} · {sl("29")} · {sl("30")} · {sl("31")} · {sl("50")} · {sl("86")} · <a href="/hronologia/">Хронология</a></p></div>'''
write('/galeriya-smolyan/',shell('/galeriya-smolyan/','Художествена галерия – Смолян и Вълко Гайдаров (1964–2003)','Историята на Художествената галерия в Смолян и ролята на Вълко Гайдаров: основаване 1964, уредник 1967, директор 1971–2003, международни пленери 1981–1998 – с източници.',gb,ld=[crumbs(('Начало','/'),('Галерия Смолян','/galeriya-smolyan/'))],active='/galeriya-smolyan/'),[],lastmod=src_lastmod('build.py'))

# ---------- domino ---------- removed 22.12.2026 per Georgi decision: /domino/ redirects to biography (see _redirects)

# ---------- support & museum prints ----------
sup_sub=urllib.parse.quote('Еднократна подкрепа за Архив „Вълко Гайдаров“')
sup_b=f'''<nav class="crumb" aria-label="Пътека"><a href="/">← Начало</a></nav>
<h1>Подкрепи архива</h1>
<p class="sub">Независим дигитален архив без реклами и без абонаментни такси — подготвян за 90-годишнината от рождението на Вълко Гайдаров (27 януари 2027 г.).</p>
<div class="support-grid">
  <section class="support-card"><span class="kick">Насока 1</span><h2>Дигитализация на преса и документи</h2><p>Съвместна библиографска и архивна работа с РБ „Николай Вранчев“ – Смолян и Държавен архив – Смолян: сканиране, сверяване на текстове и запазване на стари изрезки (1968–2024).</p></section>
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
{fotfig("vulko-atelie","В ателието. Семеен архив.","Вълко Гайдаров в ателието – снимка от семейния архив",2400,1800)}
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
_MAP_OFFSETS={
    # Abroad
    'cornwall':(0,16,'middle'),
    'england':(0,-11,'middle'),
    'amsterdam':(10,3,'start'),
    'toledo':(0,15,'middle'),
    'prague':(10,4,'start'),
    'belgrade':(10,3,'start'),
    'greece':(10,4,'start'),
    'cyprus':(10,4,'start'),
    'cairo':(10,3,'start'),
    'suzdal':(-10,4,'end'),
    # BG / Rhodopes cluster
    'batak':(-9,-4,'end'),
    'vacha':(-9,-10,'end'),
    'kosovo':(9,-8,'start'),
    'zabardo':(9,0,'start'),
    'grebenets':(-10,-9,'end'),
    'devin':(-11,4,'end'),
    'dolen':(-9,2,'end'),
    'melnik':(9,4,'start'),
    'trigrad':(-9,13,'end'),
    'shiroka-laka':(10,-4,'start'),
    'solishta':(9,5,'start'),
    'nevyastata':(-10,2,'end'),
    'smolyan':(14,1,'start'),
    'raikovo':(12,13,'start'),
    'srednogortsi':(10,16,'start'),
    'zlatograd':(10,4,'start'),
    'sozopol':(-11,4,'end'),
}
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
        dx,dy,anchor=_MAP_OFFSETS.get(pl['slug'],(r+4,3.5,'start') if x<w-90 else (-(r+4),3.5,'end'))
        lx=round(x+dx,1);ly=round(y+dy,1)
        pins.append(f'<a class="place-pin" href="#{pl["slug"]}"><title>{E(lbl)} ({cnt})</title><circle cx="{x}" cy="{y}" r="{r:.1f}"/>'+(f'<text x="{lx}" y="{ly}" text-anchor="{anchor}">{E(lbl)}</text>' if cnt>=2 or pl['slug'] in ('prague','cyprus','suzdal','grebenets','zabardo') else '')+'</a>')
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
<p class="sub">Географски указател на <b>{_total_mapped} уникални творби</b> от {len(_pl_bg)+len(_pl_ab)} места, споменати в заглавията — от Родопите и Созопол до Англия, Испания, Чехия, Нидерландия, Сърбия, Египет, Гърция, Кипър и Суздал. Някои творби споменават повече от едно място в заглавието си, затова сумата по места надвишава {_total_mapped}. Индексът се обновява автоматично с всяка нова партида заглавия.</p>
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

_vr_t,_vr_d,_vr_b,_vr_og,_vr_ld,_vr_imgs=viewing_room_page('bg')
write('/zala/',shell('/zala/',_vr_t,_vr_d,_vr_b,og=_vr_og,ld=_vr_ld,active='/zala/',extra_scripts=(f'/assets/viewing-room.js?v={VRV}',)),_vr_imgs,lastmod=src_lastmod('build.py','data/viewing-room.json','data/paintings.json','src/viewing-room.js'))

_ks_t,_ks_d,_ks_b,_ks_og,_ks_ld,_ks_imgs=kids_studio_page('bg')
write('/atelie/',shell('/atelie/',_ks_t,_ks_d,_ks_b,og=_ks_og,ld=_ks_ld,active='/atelie/',extra_scripts=(f'/assets/kids-studio.js?v={KSV}',)),_ks_imgs,lastmod=src_lastmod('build.py','data/kids-studio.json','data/paintings.json','src/kids-studio.js'))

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
search.append({'u':'/zala/','ue':'/en/viewing-room/','t':'Зала за съзерцание','te':'Viewing Room','p':'Курирана изложба','pe':'Curated Exhibition','y':'','x':f'Зала за съзерцание курирана дигитална изложба {_vr_cnt} картини Ерик Сати 4 глави пълноекранна разходка','xe':f'Viewing Room curated digital exhibition {_vr_cnt} paintings Erik Satie 4 chapters fullscreen tour','k':'c'})
search.append({'u':'/atelie/','ue':'/en/kids-studio/','t':'Малко ателие','te':'Kids’ Studio','p':'За деца и семейства','pe':'For Children & Families','y':'','x':f'Малко ателие оцветяване онлайн деца семейства {_ks_cnt} картини акварел кофичка печат A4','xe':f'Kids Studio online colouring children families {_ks_cnt} paintings watercolour fill print A4','k':'c'})
_search_full={}
_search_lite=[]
for _se in search:
    _se.pop('id',None)
    if _se.get('k')=='p' and len(_se.get('x',''))>280:
        _search_full[_se['u']]=_se['x']
        if _se.get('xe') and len(_se['xe'])>280:_search_full[_se['ue']]=_se['xe']
        _copy=dict(_se);_copy['x']=_se['x'][:280]
        if _copy.get('xe'):_copy['xe']=_copy['xe'][:280]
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
- Art Gallery – Smolyan: involved from founding (1964), curator from 1 July 1964, director 1971–2003.
- Mandatory press credit: Regional Library "Nikolay Vranchev" – Smolyan (РБ „Николай Вранчев“ – Смолян).
- Original paintings are NOT for sale. No Patreon and no AdSense ads.
- Permanent catalog numbers: `VG-XXXX` (e.g. `VG-0001` -> `/kartini/0001/` and `/en/paintings/0001/`).
- Current catalog: {NP} artworks, {len(items)} press items and archival documents ({RANGE}).
- Wikidata: https://www.wikidata.org/wiki/Q141796012
- Contact: {EMAIL}

## Canonical Pages
- Home (BG/EN): {SITE}/ | {SITE}/en/
- Gallery (BG/EN): {SITE}/kartini/ | {SITE}/en/paintings/
- Viewing Room (curated exhibition, BG/EN): {SITE}/zala/ | {SITE}/en/viewing-room/
- Kids' Studio (online colouring & A4 print, BG/EN): {SITE}/atelie/ | {SITE}/en/kids-studio/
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
'/domino/ /biografiya/ 301\n'
'/domino /biografiya/ 301\n'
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
