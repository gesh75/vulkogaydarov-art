# English version of the archive. exec()'d from build.py (shares its globals) just before the sitemap.
import importlib.util as _ilu
_sp=_ilu.spec_from_file_location('en_data',R+'en_data.py');EN=_ilu.module_from_spec(_sp);_sp.loader.exec_module(EN)
MISSING=[]
_TR=dict(zip('абвгдежзийклмнопрстуфхцчшщъьюя',['a','b','v','g','d','e','zh','z','i','y','k','l','m','n','o','p','r','s','t','u','f','h','ts','ch','sh','sht','a','y','yu','ya']))
def translit(s):
    s=re.sub(r'ия\b','ia',s);s=re.sub(r'ИЯ\b','IA',s)
    s=s.replace('Вълко','Vulko').replace('ВЪЛКО','VULKO')
    o=''
    for ch in s:
        l=ch.lower()
        if l in _TR:
            t=_TR[l];o+=(t[:1].upper()+t[1:]) if ch!=l else t
        else:o+=ch
    return o
MON_EN={'януари':'January','февруари':'February','март':'March','април':'April','май':'May','юни':'June','юли':'July','август':'August','септември':'September','октомври':'October','ноември':'November','декември':'December'}
MON_ABBR={'ян.':'Jan.','февр.':'Feb.','апр.':'Apr.','авг.':'Aug.','септ.':'Sept.','окт.':'Oct.','ноем.':'Nov.','дек.':'Dec.'}
def months(s):
    for k,v in MON_ABBR.items():s=re.sub(r'\b'+re.escape(k),v,s)
    for k,v in MON_EN.items():s=re.sub(r'\b'+k+r'\b',v,s)
    return s
PUBN=[('Родопски устрем','Rodopski Ustrem'),('Народна младеж','Narodna Mladezh'),('Отечествен фронт','Otechestven Front'),('Родопски вести','Rodopski Vesti'),('Родопски преглед','Rodopski Pregled'),
('Родопи вест','Rodopi Vest'),('Родопи Смолян','Rodopi Smolyan'),('Отечествен глас','Otechestven Glas'),('Родопска победа','Rodopska Pobeda'),('Кооперативно село','Kooperativno Selo'),('Марица днес','Maritsa Dnes'),('Марица','Maritsa'),('24 часа','24 Chasa'),
('Здравец','Zdravets'),('Отзвук','Otzvuk'),('Култура','Kultura'),('Дума','Duma'),('Труд','Trud'),('Чар','Char'),('Диалог','Dialog'),('Родопи','Rodopi'),('Европа','Evropa'),('Проглед','Progled'),
('(Смолян)','(Smolyan)'),('(Пловдив)','(Plovdiv)'),('(Девин)','(Devin)'),('областен вестник','regional newspaper'),('(края на януари)','(late January)'),('(след 27 януари)','(after 27 January)')]
def pub_en(i):
    if i['id'] in EN.PUB_OVR:return EN.PUB_OVR[i['id']]
    s=i['publication']
    for a,b in PUBN:s=s.replace(a,b)
    s=re.sub(r'сп\. „([^“]+)“',r'“\1” magazine',s);s=re.sub(r'\bбр\.','no.',s);s=re.sub(r'\bкн\.','vol.',s);s=re.sub(r'(\d+) с\.',r'\1 pp.',s);s=re.sub(r'\bс\. (\d+)',r'p. \1',s)
    s=months(s)
    if re.search('[А-Яа-я]',s):MISSING.append('pub '+i['id']);s=translit(s)
    return s
AUTH=[('(събеседник: Вълко Гайдаров)','(interviewee: Vulko Gaydarov)'),('(интервю с Вълко Гайдаров)','(interview with Vulko Gaydarov)'),('(слово на проф. Светлин Русев)','(address by Prof. Svetlin Rusev)'),
('подписали:','signed by:'),
('(отговор на въпроса „Над какво работите?“)','(answer to the question “What are you working on?”)'),('(репродукция)','(reproduction)'),('(редакцията)','(the editors)'),
('без подпис','unsigned'),('без автор','no author'),('разговора води','interview by'),('разговаряла','interview by'),('разговаря','interview by'),('интервюто взе','interview by'),('интервю на','interview by'),
('(наш кор.)','(our correspondent)'),('наш кореспондент','our correspondent'),('(наша кореспондентка)','(our correspondent)'),('з. д. к. проф.','Honoured Cultural Worker Prof.'),('проф. д-р','Prof. Dr'),
('със слово на ','with an address by '),(' и др.',' et al.'),('(предговор)','(foreword)'),('сн. ','photo: '),('ред. ','ed. '),('(цитирана е ','(quoting '),('(по информация на вестника)','(per newspaper report)'),('(вестник „Девин Диалог“)','(“Devin Dialog” newspaper)'),('„Отзвук“','“Otzvuk”'),('екип на „РВ“','“RV” team'),('(пресцентър на общината)','(municipal press office)'),('(пресцентър на Община Смолян)','(Smolyan Municipality press office)'),('худож. ','art: '),
('текстове:','texts:'),('снимка','photo'),('Соб. инф.','staff report'),('„РВ“','“RV”'),('(РУ)','(RU)'),('(РП)','(RP)'),('Казанджиев','Kazandzhiev')]
def auth_en(s):
    s=s or 'без подпис'
    for a,b in AUTH:s=s.replace(a,b)
    return translit(s)
def date_en(s):
    s=months(s or '')
    for a,b in [('вероятно ','probably '),('документът е без дата; съставен не по-рано от','the document is undated; drawn up no earlier than'),('без година на изданието','no year of publication'),('годината на изданието не се вижда','the year of publication is not visible')]:s=s.replace(a,b)
    s=re.sub(r'(\d)\s*г\.',r'\1',s)
    if re.search('[А-Яа-я]',s):s=translit(s)
    return s
_COL={'Пред конгреса на българската култура':'Ahead of the Congress of Bulgarian Culture','Нашето интервю':'Our Interview','Срещи в сряда':'Wednesday Meetings','Регион':'Region','Профили':'Profiles','Гост':'Guest','Срещи':'Meetings','Изяви':'Appearances','Областта':'The Region'}
def page_en(p):
    p=(p or '').strip()
    m=re.match(r'с\.\s*(\d+)$',p)
    if m:return m.group(1)
    if p=='корица':return 'cover'
    def _col(m):
        t=_COL.get(m.group(2)) or translit(m.group(2))
        return m.group(1).replace(' и ',' and ')+' (column \u201c'+t+'\u201d)'
    p=re.sub(r'(\d+(?: и \d+)?) \(рубрика „([^“]+)“\)',_col,p)
    p=p.replace('по ръкописна бележка','from a handwritten note')
    if re.search('[А-Яа-я]',p):p=translit(p)
    return p
def title_en(a):
    t=a['title']
    if t in EN.TITLES:return EN.TITLES[t]
    m=re.match(r'(.*) \(([IVXLCDM]+)\)$',t)
    if m and m.group(1) in EN.TITLES:return EN.TITLES[m.group(1)]+' ('+m.group(2)+')'
    m=re.match(r'(.*) \(№ (\d+)\)$',t)
    if m and m.group(1) in EN.TITLES:return EN.TITLES[m.group(1)]+' (No. '+m.group(2)+')'
    MISSING.append('title '+a['id']+' '+t);return 'Untitled (title not yet translated)'
def tech_en(a):
    t=(a.get('technique') or '').strip()
    if not t:return ''
    if t in EN.TECH:return EN.TECH[t]
    MISSING.append('tech '+a['id']);return 'technique given in Bulgarian: '+t
def press_title_en(i):
    if i['id'] in EN.PRESS:return EN.PRESS[i['id']]
    MISSING.append('press '+i['id']);return 'Untitled article (headline not yet translated)'

LIB_EN='Regional Library “Nikolay Vranchev” – Smolyan'
ENSITE='Vulko Gaydarov Archive'
# page pairs bg <-> en
PAIR={
    '/':'/en/',
    '/zala/':'/en/viewing-room/',
    '/atelie/':'/en/kids-studio/',
    '/kartini/':'/en/paintings/',
    '/kartini/katalog/':'/en/paintings/catalogue/',
    '/kartini/rodopi/':'/en/paintings/rhodopes/',
    '/kartini/esen/':'/en/paintings/autumn/',
    '/kartini/zima/':'/en/paintings/winter/',
    '/kartini/more/':'/en/paintings/sea/',
    '/kartini/risunki/':'/en/paintings/drawings/',
    '/kartini/portreti/':'/en/paintings/portraits/',
    '/kartini/galeriya-smolyan/':'/en/paintings/smolyan-gallery/',
    '/mesta/':'/en/places/',
    '/yubiley-2027/':'/en/90th-anniversary/',
    '/yubiley-2027/press-kit/':'/en/90th-anniversary/press-kit/',
    '/biografiya/':'/en/biography/',
    '/galeriya-smolyan/':'/en/smolyan-gallery/',
    '/izlozhbi/':'/en/exhibitions/',
    '/hronologia/':'/en/timeline/',
    '/presa/':'/en/press/',
    '/filmi/':'/en/films/',
    '/printove/':'/en/prints/',
    '/podkrepi/':'/en/support/',
    '/za-arhiva/':'/en/about/',
    '/kontakt/':'/en/contact/',
    '/kritici/':'/en/critics/',
    '/poveritelnost/':'/en/privacy/',
    '/arhivni-snimki/':'/en/archive-photos/',
    '/kolekciya/':'/en/collection/',
    '/otlichiya/':'/en/awards/',
    '/search/':'/en/search/',
    '/mcp/':'/en/mcp/'
}
for a in art:PAIR[f'/kartini/{a["id"][1:]}/']=f'/en/paintings/{a["id"][1:]}/'
EN_PRESS_IDS=set()
for _i in items:
    if _i.get('text_file') and os.path.exists(S+'texts-en/'+os.path.basename(_i['text_file'])):
        PAIR[f"/presa/{_i['id']}/"]=f"/en/press/{_i['id']}/";EN_PRESS_IDS.add(_i['id'])
EN2BG={v:k for k,v in PAIR.items()}

NAV_EN=[('/en/paintings/','Paintings'),('/en/viewing-room/','Viewing Room'),('/en/paintings/smolyan-gallery/','Smolyan Gallery'),('/en/biography/','Biography'),('/en/exhibitions/','Exhibitions'),('/en/press/','Press')]
ARCH_NAV_EN=[('/en/90th-anniversary/','90th Anniversary 2027'),('/en/places/','Places Map'),('/en/timeline/','Timeline'),('/en/critics/','Critics'),('/en/films/','Films'),('/en/kids-studio/','Kids’ Studio'),('/en/smolyan-gallery/','Smolyan Gallery History'),('/en/awards/','Awards'),('/en/archive-photos/','Archive photos'),('/en/collection/','From Vulko’s Collection'),('/en/prints/','Museum Prints'),('/en/support/','Support the Archive'),('/en/about/','About the Archive'),('/en/contact/','Contact & Contribute')]
ARCH_GROUPS_EN=[
    ('Research & History',[('/en/90th-anniversary/','90th Anniversary · 2027'),('/en/places/','Places Map'),('/en/timeline/','Timeline'),('/en/critics/','Critics'),('/en/films/','Films'),('/en/kids-studio/','Kids’ Studio'),('/en/smolyan-gallery/','Smolyan Gallery History'),('/en/awards/','Awards'),('/en/archive-photos/','Archive photos'),('/en/collection/','From Vulko’s Collection')]),
    ('Prints & Partners',[('/en/prints/','Museum Prints')]),
    ('Support & Contact',[('/en/support/','Support the Archive'),('/en/about/','About the Archive'),('/en/contact/','Contact & Contribute')]),
]
ARCH_PATHS_EN={h for h,_ in ARCH_NAV_EN}

PERSON_EN={
    "@context":"https://schema.org","@type":"Person","@id":PERSON_ID,
    "name":"Vulko Gaydarov","alternateName":["Вълко Гайдаров","Vulko Gaidarov","Vulko Dimitrov Gaydarov"],
    "description":"Bulgarian painter from the Rhodope Mountains (Devin, 1937 – Sofia, 2009). Worked at the Art Gallery in Smolyan from its founding in 1964 — appointed curator on 1 July 1964 and director from 1971 to 2003. Member of the Union of Bulgarian Artists from 1973 (per the 1987 SBH catalogue and the SBH website).",
    "birthDate":"1937-01-27","birthPlace":{"@type":"Place","name":"Devin, Bulgaria"},
    "deathDate":"2009-02-07","deathPlace":{"@type":"Place","name":"Sofia, Bulgaria"},
    "jobTitle":"Painter",
    "alumniOf":{"@type":"CollegeOrUniversity","name":"National Academy of Art, Sofia"},
    "worksFor":{"@type":"Organization","name":"Art Gallery – Smolyan"},
    "nationality":{"@type":"Country","name":"Bulgaria"},
    "memberOf":{"@type":"Organization","name":"Union of Bulgarian Artists"},
    "url":SITE+"/en/","sameAs":[FB_URL,IG_URL,YT_URL,WD_URL]
}
if 'p0398' in art_by_id:PERSON_EN['image']=SITE+ai(art_by_id['p0398'],'full')
def crumbs_en(*c):return crumbs(*c)

def en_shell(path,title,desc,body,og='/img/og/home.jpg',ld=(),hero='',active=None,bodyclass='',robots=None,extra_scripts=()):
    if not hero and 'dark-page' not in bodyclass:body=_wrap_page_head(body)
    act=active or path
    bg=EN2BG.get(path)
    alt=''
    if bg and PAIR.get(bg)==path:
        alt=f'<link rel="alternate" hreflang="bg" href="{SITE}{bg}"><link rel="alternate" hreflang="en" href="{SITE}{path}"><link rel="alternate" hreflang="x-default" href="{SITE}{bg}">'
    h=head(title,desc,path,og,ld,robots,extra=alt,lang='en')
    nav=''.join(f'<a href="{u}"{" class=on aria-current=page" if (act.startswith(u) and not any(act.startswith(u2) and len(u2)>len(u) for u2,_ in NAV_EN)) else ""}>{t}</a>' for u,t in NAV_EN)
    arch_on=any(act.startswith(u) for u in ARCH_PATHS_EN)
    sub=''.join(f'<span class="nav-grp" role="presentation">{gl}</span>'+''.join(f'<a href="{u}" role="menuitem"{" class=on" if act.startswith(u) else ""}>{t}</a>' for u,t in glinks) for gl,glinks in ARCH_GROUPS_EN)
    _arch_st=' style="color:var(--accent)"' if (arch_on and 'dark-page' not in bodyclass) else ''
    nav+=f'<div class="nav-drop"><button type="button" class="nav-more" aria-expanded="false" aria-haspopup="true"{_arch_st}>Archive ▾</button><div class="nav-sub" role="menu">{sub}</div></div>'
    banner='<div class="draft">DRAFT · preview · not published</div>' if PREVIEW else ''
    bgl=bg or '/'
    smodal='''<div class="smodal" id="smodal" hidden role="dialog" aria-modal="true" aria-labelledby="smodal-title"><div class="smodal-box"><div class="smodal-hd"><b id="smodal-title">Search the Archive</b><button type="button" class="smodal-x" aria-label="Close">✕</button></div><form class="smodal-form" action="/en/search/" method="get" role="search"><input id="smodal-q" name="q" type="search" placeholder="Title, publication, year…" aria-label="Search the archive" autocomplete="off"><button class="btn" type="submit">Search</button></form><p class="smodal-tags">Try: <a href="/en/search/?q=Near+Devin">Near Devin</a><a href="/en/search/?q=Devin">Devin</a><a href="/en/search/?q=Zlatograd">Zlatograd</a><a href="/en/search/?q=Smolyan">Smolyan</a></p></div></div>'''
    ft_links=NAV_EN+ARCH_NAV_EN
    ft='''<footer><div class="ft-grid"><div><p class="ft-h">Vulko Gaydarov Archive</p><p>Created with the assistance of the <b>'''+LIB_EN+'''</b> (bibliographic reference No. 37/2026), materials from the <b>Art Gallery – Smolyan</b>, the <b>State Archives – Smolyan</b>, and the family archive.</p></div><div><p class="ft-h">Sections</p><ul>'''+''.join(f'<li><a href="{u}">{t}</a></li>' for u,t in ft_links)+f'''</ul></div><div><p class="ft-h">Access &amp; Contact</p><p><a href="mailto:{EMAIL}">{EMAIL}</a> · <a href="/en/contact/">Contact the archive</a> · <a href="/en/privacy/">Privacy &amp; Cookies</a></p><p><a href="{bgl}" hreflang="bg" lang="bg">Български</a> · <a href="{FB_URL}" rel="noopener" target="_blank">Facebook</a> · <a href="{IG_URL}" rel="noopener" target="_blank">Instagram</a> · <a href="{YT_URL}" rel="noopener" target="_blank">YouTube</a></p><p><button type="button" class="link-btn" data-consent>Cookie Settings</button></p></div></div><div class="ft-copy"><span>Digital archive of the work of Vulko Gaydarov (27.01.1937 – 7.02.2009)</span><span>© Vulko Gaydarov Archive</span></div></footer>'''
    xjs=''.join(f'<script src="{s}" defer></script>' for s in extra_scripts)
    return h+f'''<body class="{bodyclass}"><a class="skip" href="#main">Skip to content</a>{banner}
<header class="top"><a href="/en/" class="brand">Vulko Gaydarov <span>1937–2009</span></a><nav id="site-nav" aria-label="Main menu">{nav}</nav><div class="top-acts"><button type="button" class="icon-btn search-open" aria-label="Search the archive" title="Search (/)">⌕</button><a class="lang" href="{bgl}" hreflang="bg" lang="bg" title="Българска версия">BG</a><button type="button" class="icon-btn menu-btn" aria-expanded="false" aria-controls="site-nav" aria-label="Menu">☰</button></div></header>
{smodal}{hero}<main id="main">{body}</main>{ft}
<script src="/assets/app.js?v={JSV}" defer></script>{xjs}</body></html>'''

def flE(i,lbl='family archive'):return f'<a href="/en/press/{i}/">{lbl}</a>'
ARHE='<a href="/en/archive-photos/">Archive photographs</a>'
def slE(n):return f'<a href="/en/press/rb-smolyan-{n}/">No.&nbsp;{str(n).replace("_",".")}</a>'
GALE=f'<a href="{GALU}" target="_blank" rel="noopener">Smolyan Art Gallery, “History”&nbsp;↗</a>'
def NTE(t):
    plain_t=re.sub(r'<[^>]+>','',t).strip()
    if len(plain_t)>160:return f'<details class="tl-note"><summary>Sources &amp; versions</summary><p>{t}</p></details>'
    return ' <span class="note">'+t+'</span>'

_TH_ADJ_EN=[('rhodope','Rhodope'),('autumn','autumn'),('winter','winter'),('sea','coastal')]
def en_alt(a):
    if a.get('technique')=='снимка':return 'Archival portrait photograph of Bulgarian painter Vulko Gaydarov (1937–2009)'
    te=title_en(a);g=art_genre(a);tl=te.lower();th=set(art_themes(a));tb=tech_bucket(a);tcl=(a.get('technique') or '').lower()
    if tb=='графика':
        if 'матрица' in tcl:kind='printing plate'
        elif 'self-portrait' in tl:kind='self-portrait print'
        else:kind='print'
    elif g=='drawing':kind='drawing'
    elif g=='portrait':kind='self-portrait' if 'self-portrait' in tl else 'portrait painting'
    elif g=='still-life':kind='still life painting'
    else:
        adj=[lbl for k,lbl in _TH_ADJ_EN if k in th][:2]
        kind=(' '.join(adj)+' landscape painting') if adj else 'landscape painting'
    bits=[kind]
    if tech_known(a):bits.append(tech_en(a))
    if a.get('year'):bits.append(str(a['year']))
    return f'{_qen(te)} – {", ".join(bits)} by Bulgarian painter Vulko Gaydarov (1937–2009), Cat. No. VG-{a["id"][1:]}'

def fig_en(a,lazy=True,sizes='(max-width:600px) 90vw,(max-width:1100px) 33vw,300px',uniform_badge=False,feat=False):
    n=a['id'][1:]
    te=title_en(a)
    sub_parts=[]
    if tech_known(a):sub_parts.append(tech_en(a))
    if a['year']:sub_parts.append(str(a['year']))
    if feat:
        sub_html=f'<i><span class="cat-badge feat">Featured</span>{(" \u00b7 "+E(" \u00b7 ".join(sub_parts))) if sub_parts else ""}</i>'
    elif uniform_badge:
        badge=f'<span class="cat-badge">No. {n}</span>'
        sub_html=f'<i>{badge}{(" · "+E(" · ".join(sub_parts))) if sub_parts else ""}</i>'
    else:
        if not sub_parts and f'(No. {n})' not in te:sub_parts.append(f'No. {n}')
        sub_html=f'<i>{E(" · ".join(sub_parts))}</i>' if sub_parts else ''
    return f'<figure data-t="{E(tech_bucket(a))}" data-g="{art_genre(a)}" style="--ar:{a["w"]/a["h"]:.3f}"><a class="lq" href="/en/paintings/{n}/" style="{lqip(ai(a,480))}"><img src="{ai(a,480)}" srcset="{ai(a,480)} 480w,{ai(a,1000)} 1000w" sizes="{sizes}" width="{a["w"]}" height="{a["h"]}" alt="{E(en_alt(a))}" draggable="false"{" loading=lazy decoding=async" if lazy else ""}></a><figcaption>{E(te)}{sub_html}</figcaption></figure>'

def badge_en(i):return '' if i['status']=='verified' else '<span class="badge o">OCR, for correction</span>'
def card_en(i,aid=None):
    b=badge_en(i)
    bgt='' if i["id"] in EN_PRESS_IDS else '<span class="meta" lang="bg">„'+E(i["title"])+'“</span>'
    ida=f' id="{aid}"' if aid else ''
    return f'<a class="card"{ida} data-type="{ptype(i)}" data-dec="{dec(i)}" data-yr="{yr(i) or "nd"}" href="{("/en/press/"+i["id"]+"/") if i["id"] in EN_PRESS_IDS else ("/presa/"+i["id"]+"/")}"{"" if i["id"] in EN_PRESS_IDS else " hreflang=\"bg\""}><img style="{cardlq(i)}" src="{imgv("/img/s/"+i["id"]+"-card.webp")}" width="700" height="392" alt="Scan of {E(_qen(press_title_en(i)))}, {E(pub_en(i))}" loading="lazy" decoding="async"><div><span class="meta">{yr(i) or "undated"} · {E(pub_en(i))}</span><p class="card-h">{E(press_title_en(i))}</p><span class="meta">{E(auth_en(i["author"]))}</span> {bgt}{(" "+b) if b else ""} <span class="meta">{"" if i["id"] in EN_PRESS_IDS else "· full text in Bulgarian"}</span></div></a>'

# ---- Bozhkov quote (EN, with Bulgarian original) ----
def keyquote_en(h='h2'):
    return (f'<figure class="keyq" id="bozhkov-quote"><span class="keyq-mark" aria-hidden="true">“</span><blockquote cite="{SITE}/en/press/rb-smolyan-46/"><p>“{E(EN.BOZHKOV_EN[0])}</p><p class="gap">[…]</p><p>{E(EN.BOZHKOV_EN[1])}”</p></blockquote>'
      f'<figcaption>Prof. Dr Atanas Bozhkov, <a href="/en/press/rb-smolyan-46/">“With Emotional Colouring”</a>, Otechestven Glas, 17 March 1988 · <a class="kqs" href="/en/press/fam-1988-bozhkov-slovo-pazardzhik/">the full address</a> <span class="tr">English translation; Bulgarian original below.</span></figcaption>'
      f'<details class="orig" lang="bg"><summary><span lang="en">Bulgarian original</span></summary><p>„{E(BQ1)}</p><p class="gap">[…]</p><p>{E(BQ2)}“</p></details></figure>')

# ---------- EN home ----------
f=featured_a
hero_en=home_hero_html('en')

jub_bar_en=f'<div class="jub-bar"><div><span class="kick">Jubilee 2027 · 27 January 2027</span><b>90th Birth Anniversary of Vulko Gaydarov (1937–2009)</b></div><div class="jub-acts"><a class="btn" href="/en/90th-anniversary/">90th Anniversary 2027 →</a><a class="btn alt" href="/en/exhibitions/#jubilee-2027">Exhibitions</a></div></div>'
themes_en=('<div class="sec-head"><h2>Curated Themes</h2></div><div class="themes">'
    +theme_card('/en/paintings/rhodopes/','p0001','Album','Rhodopes','Devin, Smolyan, Shiroka Laka, Trigrad, Batak, Zlatograd, Dolen, and journeys in Spain and Cyprus.')
    +theme_card('/en/paintings/winter/','p0022','Album','Winter','Winter landscapes in the Rhodopes: snowy peaks, quiet villages, and cold light.')
    +theme_card('/en/paintings/portraits/','p0398','Genres','Portraits','Self-portraits, Academy studies, and intimate portraits from the family archive.')
    +theme_card('/en/90th-anniversary/','p0356','Jubilee 2027','90 Years','The 90th birth anniversary hub (27 January 2027): digital catalogue, exhibitions, films, and press resources.')
    +'</div>')

collectors_call_en=f'<aside class="collectors-call" aria-label="Open call for private collectors"><div><span class="kick">Private Collections</span><p>Own a painting by Vulko Gaydarov? Send a photograph and dimensions to <a href="mailto:{EMAIL}?subject={urllib.parse.quote("Painting in Private Collection – Vulko Gaydarov")}">{EMAIL}</a> to include it in the digital catalogue (with an option for anonymity).</p></div><a class="btn alt" href="mailto:{EMAIL}?subject={urllib.parse.quote("Painting in Private Collection – Vulko Gaydarov")}">Send photo →</a></aside>'
partners_strip_en=('<aside class="partners-strip" aria-label="Archival materials and institutional support">'
    '<span class="kick">Archival materials &amp; institutional support</span>'
    '<div class="ps-links">'
    '<a href="https://artgallery-smolyan.com/istoriya/" target="_blank" rel="noopener">Art Gallery – Smolyan&nbsp;↗</a>'
    '<a href="https://librarysm.com/" target="_blank" rel="noopener">Regional Library “Nikolay Vranchev” – Smolyan&nbsp;↗</a>'
    '<a href="https://archives.government.bg/57-%D0%A1%D0%BC%D0%BE%D0%BB%D1%8F%D0%BD" target="_blank" rel="noopener">State Archives – Smolyan&nbsp;↗</a>'
    '</div></aside>')
vr_banner_en=(f'<aside class="vr-banner" aria-label="Viewing Room">'
    f'<a class="vr-banner-media" href="/en/viewing-room/" tabindex="-1" aria-hidden="true">{_vr_pv_img}</a>'
    f'<div class="vr-banner-body"><span class="kick">Curated Exhibition · 4 Chapters · {_vr_cnt} Works</span>'
    f'<h2>Viewing Room</h2>'
    f'<p>A quiet full-screen tour with directed camera motion, archival quotes from art critics, and four classical guitar pieces.</p>'
    f'<a class="btn vr-banner-btn" href="/en/viewing-room/">Enter the Viewing Room →</a></div></aside>')
_ks_home_vis_en=(
    f'<a class="ks-home-vis" href="/en/kids-studio/" tabindex="-1" aria-hidden="true">'
    f'<img src="{ai(_ks_pv,480)}" width="{_ks_pv["w"]}" height="{_ks_pv["h"]}" alt="" loading="lazy" decoding="async" draggable="false">'
    f'<img src="{_ks_pv_lp}" width="{_ks_pv["w"]}" height="{_ks_pv["h"]}" alt="" loading="lazy" decoding="async" draggable="false">'
    f'</a>'
    if _ks_pv and _ks_pv_lp else ''
)
ks_home_en=(f'<aside class="ks-home-card" aria-label="Kids’ Studio">'
    f'{_ks_home_vis_en}'
    f'<div class="ks-home-body"><span class="kick">For children &amp; families · {_ks_cnt} paintings · A4 print</span>'
    f'<h2>Kids’ Studio</h2>'
    f'<p>Colour online with bucket fill, watercolour, or brush using Vulko’s palette — or print clean black-and-white A4 sheets to enjoy at home.</p>'
    f'<a class="btn" href="/en/kids-studio/">Open Kids’ Studio →</a></div></aside>')
body=(themes_en+vr_banner_en+ks_home_en+jub_bar_en+artist_quote_html('en')
 +f'<div class="sec-head"><h2>Selected Paintings</h2><p class="more"><a href="/en/paintings/">All {NP} paintings →</a></p></div><div class="grid">{"".join(fig_en(a,uniform_badge=True) for a in curated_art)}</div>'
 +f'<div class="sec-head"><h2>Selected Press</h2><p class="more"><a href="/en/press/">All {len(items)} items →</a></p></div><div class="cards featured">'+''.join(card_en(byid['rb-smolyan-'+n]) for n in('1','19','39','96','114','120'))+'</div>'
 +collectors_call_en+partners_strip_en)
ldn=dict(PERSON_EN)
web_en={"@context":"https://schema.org","@type":"WebSite","name":ENSITE,"url":SITE+"/en/","inLanguage":"en","about":{"@id":PERSON_ID},"potentialAction":{"@type":"SearchAction","target":SITE+"/en/search/?q={search_term_string}","query-input":"required name=search_term_string"}}
_home_simg_en=[SITE+imgv(str(FEAT_WORKS[0]['hero_img']))] if FEAT_WORKS and FEAT_WORKS[0].get('hero_img') else [SITE+ai(f,'full')]
write('/en/',en_shell('/en/','Vulko Gaydarov (1937–2009) – digital archive of paintings and press',f'Digital archive of the Bulgarian painter Vulko Gaydarov (Devin 1937 – Sofia 2009): paintings, press from {min(YRS)} to {max(YRS)}, biography and films.',body,og=FEAT_OG,ld=[ldn,web_en],hero=hero_en,active='/x'),_home_simg_en,lastmod=src_lastmod('build_en.py','data/paintings.json','data/items.json','data/featured.json'))

# ---------- EN gallery ----------
genre_labels_en=[('landscape','Landscapes'),('drawing','Drawings & Prints'),('portrait','Portraits'),('still-life','Still Lifes')]
theme_labels_en=[('hg-smolyan','Smolyan Gallery'),('rhodope','The Rhodopes'),('autumn','Autumn'),('winter','Winter'),('sea','Sea & Coast'),('houses','Houses & Villages')]
gsub=f'{NP} paintings and drawings by Vulko Gaydarov from the family archive and private collections. Click any work for full view and catalogue notes.'
tech_opts_en=''.join(f'<option value="{E(t)}">{E((lambda s:s[:1].upper()+s[1:])(EN.TECH.get(t,t)))} ({sum(1 for a in PAINTINGS if tech_bucket(a)==t)})</option>' for t in techs)+(f'<option value="unspecified">Technique unrecorded ({unspec_cnt})</option>' if unspec_cnt else '')
gb=(f'<div class="gal-head"><h1>Paintings</h1><p class="sub">{gsub}</p><p class="gal-vr-link">Quiet full-screen tour: <a href="/en/viewing-room/">Viewing Room ({_vr_cnt} curated paintings) →</a></p></div><div class="filter-bar gf">'
    f'<div class="filters" role="group" aria-label="Filter by genre"><button class="on" data-gg="">All ({NP})</button>'
    +''.join(f'<button data-gg="{gk}">{gl} ({g_counts[gk]})</button>' for gk,gl in genre_labels_en if g_counts[gk])+'</div>'
    f'<div class="filters" role="group" aria-label="Thematic albums"><button class="on" data-gth="">All themes</button>'
    +''.join(f'<button data-gth="{tk}">{tl} ({th_counts[tk]})</button>' for tk,tl in theme_labels_en if th_counts[tk])+'</div>'
    f'<div class="gtools"><input id="gq" type="search" placeholder="Filter by title or No." aria-label="Filter gallery" autocomplete="off">'
    f'<select id="gsort" aria-label="Sort order"><option value="cat">By catalogue No.</option><option value="conf">Confirmed titles first</option><option value="az">Alphabetical (A–Z)</option></select>'
    f'<select id="gtech" aria-label="Technique"><option value="">All techniques</option>{tech_opts_en}</select></div>'
    f'</div><p class="meta" id="gcount" role="status" aria-live="polite">Showing {min(48,NP)} of {NP} works</p>'
    +f'<div class="grid" id="ggrid" data-src="/assets/gallery-data.json?v={GDV}" data-total="{NP}">'+''.join(fig_en(a,lazy=(k>7)) for k,a in enumerate(PAINTINGS[:48]))+'</div>'
    +f'<div class="gmore" id="gmore"><button type="button" class="btn" id="gmore-btn">Load 48 more</button><button type="button" class="btn alt" id="gall-btn">Show all ({NP})</button></div>'
    +f'<p class="meta" style="text-align:center;margin-top:8px"><a href="/en/paintings/catalogue/">Complete HTML index of all {NP} works (no JavaScript required) →</a></p>'
    +'<p class="more">Curated pages: <a href="/en/paintings/smolyan-gallery/">Art Gallery – Smolyan Collection</a> · <a href="/en/paintings/rhodopes/">The Rhodopes</a> · <a href="/en/paintings/autumn/">Autumn</a> · <a href="/en/paintings/winter/">Winter</a> · <a href="/en/paintings/sea/">Sea &amp; Coast</a> · <a href="/en/paintings/drawings/">Drawings &amp; Prints</a> · <a href="/en/paintings/portraits/">Portraits</a> · <a href="/en/places/">Places Map</a></p>'
    +'<p class="more">More in the archive: <a href="/en/archive-photos/">Archive photographs</a> – works preserved only in photographs · <a href="/en/collection/">From Vulko’s Collection</a> – works by other artists</p>')
_kat_en=''.join(f'<li><a href="/en/paintings/{a["id"][1:]}/"><b>{E(title_en(a))}</b></a> <span class="meta">No. {a["id"][1:]}{(" · "+E(tech_en(a))) if tech_known(a) and tech_en(a) else ""}{(" · "+str(a["year"])) if a.get("year") else ""}</span></li>' for a in PAINTINGS)
write('/en/paintings/catalogue/',en_shell('/en/paintings/catalogue/',f'Complete Catalogue of Paintings ({NP}) – Vulko Gaydarov',f'Complete static HTML list with direct links to all {NP} paintings and drawings by Vulko Gaydarov.',f'<nav class="crumb" aria-label="Breadcrumb"><a href="/en/paintings/">← Paintings</a></nav><h1>Complete Catalogue ({NP} works)</h1><p class="sub">Direct links to all {NP} works in the archive.</p><ol class="prose">{_kat_en}</ol>',og='/img/og/a-0001.jpg',ld=[crumbs_en(('Home','/en/'),('Paintings','/en/paintings/'),('Complete Catalogue','/en/paintings/catalogue/'))],active='/en/paintings/'),[],lastmod=src_lastmod('data/paintings.json','build_en.py','en_data.py'))
write('/en/paintings/',en_shell('/en/paintings/','Paintings – Vulko Gaydarov',f'Gallery of {NP} paintings and drawings by Vulko Gaydarov: Rhodope landscapes, drawings, still lifes and portraits.',gb,og='/img/og/a-0001.jpg',ld=[crumbs_en(('Home','/en/'),('Paintings','/en/paintings/'))],active='/en/paintings/'),[],lastmod=src_lastmod('data/paintings.json','build_en.py'))

# ---------- Curated static EN SEO theme pages ----------
SEO_THEMES_EN=[
    ('/en/paintings/rhodopes/','Rhodope Landscapes','Rhodope Landscapes – Vulko Gaydarov','Devin, Smolyan, Shiroka Laka, Trigrad, Batak, Zlatograd, and Dolen stand at the heart of Vulko Gaydarov’s oils and watercolours. Explore his Rhodope works alongside his <a href="/en/biography/">biography</a> and <a href="/en/smolyan-gallery/">Art Gallery – Smolyan</a> history.','/en/paintings/#theme=rhodope','/img/og/a-0001.jpg',lambda a:'rhodope' in art_themes(a)),
    ('/en/paintings/autumn/','Autumn Landscapes','Autumn Landscapes – Vulko Gaydarov','Autumn in the Rhodope Mountains is a signature motif in Vulko Gaydarov’s paintings and watercolours, marked by rich ochre, russet, and gold tones. Selected autumn works from the family archive and private collections.','/en/paintings/#theme=autumn','/img/og/a-0552.jpg',lambda a:'autumn' in art_themes(a)),
    ('/en/paintings/winter/','Winter Landscapes','Winter Landscapes – Vulko Gaydarov','Snow-covered Rhodope villages, quiet streets, peaks, and winter light in Vulko Gaydarov’s watercolours and oils (Shiroka Laka, Dolen, Smolyan, Devin, and Zabardo).','/en/paintings/#theme=winter','/img/og/a-0356.jpg',lambda a:'winter' in art_themes(a)),
    ('/en/paintings/sea/','Seascapes &amp; Coast','Seascapes & Coast – Vulko Gaydarov','Watercolours and oils depicting coastal horizons, boats, harbours, and seascapes from Bulgaria and Cyprus. Selected marine studies from Vulko Gaydarov’s digital archive.','/en/paintings/#theme=sea','/img/og/a-0044.jpg',lambda a:'sea' in art_themes(a)),
    ('/en/paintings/drawings/','Drawings &amp; Prints','Drawings & Prints – Vulko Gaydarov','Portrait studies, architectural sketches, landscape drawings, and engravings from Vulko Gaydarov’s family archive. Independent and preparatory graphic works captured in sparse, expressive line.','/en/paintings/#cat=drawing','/img/og/a-9700.jpg',lambda a:art_genre(a)=='drawing' or tech_bucket(a) in ('рисунка','графика')),
    ('/en/paintings/portraits/','Portraits &amp; Self-Portraits','Portraits & Self-Portraits – Vulko Gaydarov','Self-portrait (No. 0398), “Portrait of Simo” (No. 0149), “Portrait of Simo 2” (No. 0341), Academy studies, and intimate portraits from the family archive. Browse Vulko Gaydarov’s portrait and figural paintings.','/en/paintings/#cat=portrait','/img/og/a-0341.jpg',lambda a:art_genre(a)=='portrait'),
    ('/en/paintings/smolyan-gallery/','Art Gallery – Smolyan Collection','Works by Vulko Gaydarov in the Art Gallery – Smolyan Collection','Paintings and watercolours by Vulko Gaydarov (1965–1991) held in the permanent collection of the Art Gallery – Smolyan, with official inventory numbers, years, techniques, and dimensions provided by the gallery. See also <a href="/en/smolyan-gallery/">Art Gallery – Smolyan history</a> · <a href="https://artgallery-smolyan.com/istoriya/" target="_blank" rel="noopener">Official website of Art Gallery – Smolyan&nbsp;↗</a>.','/en/paintings/','/img/og/a-0156.jpg',lambda a:a.get('collection')=='hg-smolyan'),
]
for _tp,_th1,_tt,_tdesc_html,_thash,_tog,_tfn in SEO_THEMES_EN:
    _tworks=[a for a in PAINTINGS if _tfn(a)]
    _tworks=sorted(_tworks,key=lambda a:0 if (feat_a is not None and a['id']==feat_a['id']) else 1)
    _tplain=re.sub(r'<[^>]+>','',_tdesc_html)
    _tog_ok=_tog if os.path.exists(D+_tog.lstrip('/')) else '/img/og/a-0001.jpg'
    _xnav=' · '.join(f'<a href="{x[0]}">{x[1]}</a>' for x in SEO_THEMES_EN if x[0]!=_tp)
    _tcta=(f'<p class="gmore"><a class="btn" href="{_thash}">Browse all {len(_tworks)} works in full gallery →</a></p>' if len(_tworks)>48 else f'<p class="gmore"><a class="btn alt" href="/en/paintings/">To full gallery ({NP} works) →</a></p>')
    if _tp=='/en/paintings/smolyan-gallery/':
        _tworks=sorted(_tworks,key=lambda a:(a.get('year') or 9999,a['id']))
        _genl_en={'landscape':'Landscapes','drawing':'Drawings & Prints','portrait':'Portraits','still-life':'Still Lifes'}
        _gc={gk:sum(1 for a in _tworks if art_genre(a)==gk) for gk in _genl_en}
        _gbtns='<button class="on" data-gg="">All (%d)</button>'%len(_tworks)+''.join(f'<button data-gg="{gk}">{gl} ({_gc[gk]})</button>' for gk,gl in _genl_en.items() if _gc[gk])
        _tbody=(f'<div class="gal-head"><p class="crumb"><a href="/en/paintings/">← All paintings</a></p>'
            f'<h1>{_th1}</h1><p class="sub">{_tdesc_html} ({len(_tworks)} works in the archive)</p>'
            f'<p class="meta">Curated pages: {_xnav}</p></div>'
            f'<div class="filter-bar gf compact"><div class="filters" role="group" aria-label="Filter by genre">{_gbtns}</div>'
            f'<div class="gtools"><input id="gq" type="search" placeholder="Filter by title or No." aria-label="Filter gallery" autocomplete="off">'
            f'<select id="gsort" aria-label="Sort"><option value="year">By year (chronological)</option><option value="cat">By catalogue No.</option><option value="conf">Confirmed titles first</option><option value="az">By title (A–Z)</option></select></div></div>'
            f'<p class="meta" id="gcount" role="status" aria-live="polite">Showing {len(_tworks)} of {len(_tworks)} works</p>'
            f'<div class="grid" id="ggrid" data-src="/assets/gallery-smolyan-data.json?v={GSV}" data-sort-default="year" data-total="{len(_tworks)}">{"".join(fig_en(a,lazy=(k>7)) for k,a in enumerate(_tworks))}</div>')
    else:
        _tbody=(f'<div class="gal-head"><p class="crumb"><a href="/en/paintings/">← All paintings</a></p>'
            f'<h1>{_th1}</h1><p class="sub">{_tdesc_html} ({len(_tworks)} works in the archive)</p>'
            f'<p class="meta">Curated pages: {_xnav}</p></div>'
            f'<div class="grid">{"".join(fig_en(a,lazy=(k>7),feat=(feat_a is not None and a['id']==feat_a['id'])) for k,a in enumerate(_tworks[:48]))}</div>{_tcta}')
    _th1_plain=html.unescape(_th1)
    _tld=[{"@context":"https://schema.org","@type":"CollectionPage","name":_th1_plain,"description":_tplain,"url":SITE+_tp,"inLanguage":"en","about":{"@id":PERSON_ID},"numberOfItems":len(_tworks)},crumbs_en(('Home','/en/'),('Paintings','/en/paintings/'),(_th1_plain,_tp))]
    _timgs=[SITE+ai(_tworks[0],'full')] if _tworks else ()
    write(_tp,en_shell(_tp,_tt,_tplain,_tbody,og=_tog_ok,ld=_tld,active=(_tp if _tp=='/en/paintings/smolyan-gallery/' else '/en/paintings/')),_timgs,lastmod=src_lastmod('data/paintings.json','build_en.py'))

NEN=0
_EN_TITLE_CNT=_Ctr(re.sub(r'\s+',' ',title_en(a_)).strip().lower() for a_ in PAINTINGS)
for a in art:
    n=a['id'][1:];photo=a['technique']=='снимка';te=title_en(a)
    if photo:
        prev,nxt=PAINTINGS[-1],PAINTINGS[0]
    else:
        idx_p=PAINTINGS.index(a)
        prev,nxt=PAINTINGS[idx_p-1],PAINTINGS[(idx_p+1)%len(PAINTINGS)]
    te_tech=tech_en(a)
    if photo:desc='Photograph of the painter Vulko Gaydarov from the family archive.'
    elif a.get('portrait') or a.get('origin')=='private':desc=f'“{te}” (Cat. No. VG-{n}) by Vulko Gaydarov.'
    else:
        tech_bit=f' – {te_tech}' if te_tech else ''
        yr_bit=f', {a["year"]}' if a.get('year') else ''
        desc=f'“{te}”{tech_bit} by Vulko Gaydarov{yr_bit} (Cat. No. VG-{n}). A painting from the artist’s archive (1937–2009), Devin – Smolyan.'
    if photo:
        ldx={"@context":"https://schema.org","@type":"ImageObject","name":"Vulko Gaydarov","contentUrl":SITE+ai(a,'full'),"about":{"@id":PERSON_ID}}
    else:
        ldx={"@context":"https://schema.org","@type":"VisualArtwork","name":te,"identifier":f'VG-{n}',"creator":{"@type":"Person","@id":PERSON_ID,"name":"Vulko Gaydarov"},"copyrightHolder":{"@type":"Person","@id":PERSON_ID,"name":"Vulko Gaydarov"},"artform":artform_of(a,True),"image":SITE+ai(a,'full'),"thumbnailUrl":SITE+ai(a,480),"url":SITE+f'/en/paintings/{n}/',"mainEntityOfPage":SITE+f'/en/paintings/{n}/',"inLanguage":"en"}
        if a.get('portrait'):ldx['about']={"@type":"Person","@id":PERSON_ID,"name":"Vulko Gaydarov"}
        if tech_known(a) and a['technique'] in EN.TECH:ldx['artMedium']=EN.TECH[a['technique']]
        if a['year']:ldx['dateCreated']=str(a['year'])
        _sf_en=art_surface_of(a,True)
        if _sf_en:ldx['artSurface']=_sf_en
        _dm_en=art_dims_of(a)
        if _dm_en:ldx['width'],ldx['height']=_dm_en
        if a.get('edition'):ldx['artEdition']=a['edition']
    def nt(x):
        if not x:return ''
        if x in EN.NOTES:return EN.NOTES[x]
        MISSING.append('note '+a['id']);return ''
    if a.get('note') and nt(a.get('note')) and not (a.get('portrait') or a.get('origin')=='private' or photo):
        desc=desc.rstrip()+' '+nt(a.get('note'))
    artnote=f'<p class="artnote">{nt(a.get("note"))}</p>' if a.get('note') and nt(a.get('note')) else ''
    if a['id']=='p0396':artnote+='<p class="artnote">Self-timer portrait by Vulko Gaydarov. Released under CC BY-SA 4.0.</p>'
    if a.get('collection')=='hg-smolyan':
        sz_en=(a.get('size_cm') or '').replace(',','.').replace('см','cm')
        inv_en=a.get('inv_no') or ''
        srcnote_str=f'Permanent collection of the Art Gallery – Smolyan, inv. no. {E(inv_en)}'+(f', {E(sz_en)}' if sz_en else '')+'.'
        if a['id']=='p0227':srcnote_str=f'Permanent collection of the Art Gallery – Smolyan, inv. no. {E(inv_en)} (listed in the gallery inventory as “Window”), {E(sz_en)}.'
    else:
        srcnote_str=nt(a.get('source_note')) if a.get('source_note') else ''
    sz=f'<p class="meta">{EN.PX_EN[a["id"]]}</p>' if a['id'] in EN.PX_EN else ''
    if a['id'] in PX and a['id'] not in EN.PX_EN:MISSING.append('size '+a['id'])

    confirmed_bits=[]
    if tech_known(a):confirmed_bits.append(te_tech)
    if a.get('edition'):confirmed_bits.append(f'edition {a["edition"]}')
    if a.get('size_cm'):confirmed_bits.append(a['size_cm'].replace(',','.').replace('см','cm'))
    if a['year']:confirmed_bits.append(str(a['year']))
    if a['title_status']=='потвърдено' and not photo:confirmed_bits.append('confirmed title')
    spec_line=f'<p class="meta">{" · ".join(E(x) for x in confirmed_bits)}</p>' if confirmed_bits else ''
    if a.get('collection')=='hg-smolyan':
        inv_s=f' · Inv. No. {E(a["inv_no"])}' if a.get('inv_no') else ''
        spec_line+=f'<p class="meta">Collection: <a href="/en/paintings/smolyan-gallery/">Art Gallery – Smolyan</a>{inv_s}</p>'

    arch_notes=[]
    if photo:arch_notes.append('Photograph of the artist from the family archive.')
    else:
        if not tech_known(a):arch_notes.append('Technique and dimensions are not established from documents or inscriptions.')
        if not a['year']:arch_notes.append('Year of creation has not yet been established.')
        if a['title_status']!='потвърдено':arch_notes.append('Working title describing the motif, to be confirmed.')
    arch_box='<details class="arch-meta"><summary>Catalogue &amp; Archival Notes (No. VG-'+n+')</summary>'+''.join(f'<p>{E(x)}</p>' for x in arch_notes)+(f'<p>{srcnote_str}</p>' if srcnote_str else '')+'<p>Do you have documentation, provenance, or dimensions for this work? <a href="/en/about/#contact">Contact the archive →</a></p></details>'

    insc=''
    if a.get('inscription_img'):
        iw,ih=a.get('inscription_w') or '',a.get('inscription_h') or '';wh=(f' width="{iw}" height="{ih}"' if iw and ih else '')
        insc=f'<figure class="insc"><img src="{E(imgv(a["inscription_img"]))}" alt="Inscription on the back of “{E(te)}”"{wh} loading="lazy" decoding="async"><figcaption>Inscription on the back.</figcaption></figure>'
    bgt=re.sub(r' \((?:[IVXLCDM]+|№ \d+)\)$','',a['title'])
    cite_str=f'Vulko Gaydarov, “{te}”, Cat. No. VG-{n}, Vulko Gaydarov Archive, {SITE}/en/paintings/{n}/'

    rel_html=''
    if not photo:
        rel=related_works(a,4)
        rel_html='<section class="related"><h2>Related Works</h2><div class="rel-grid">'+''.join(f'<a class="rel-card" href="/en/paintings/{r["id"][1:]}/"><img src="{ai(r,480)}" width="{r["w"]}" height="{r["h"]}" alt="{E(en_alt(r))}" loading="lazy" decoding="async"><span>{E(title_en(r))}</span></a>' for r in rel)+'</div></section>'
    inq_btn='' if photo else f'<a class="btn" href="mailto:{EMAIL}?subject={urllib.parse.quote(f"Inquiry about work VG-{n} – {te}")}">Inquire about this work</a> '
    prt_btn=f' <a class="btn alt" href="/en/prints/#vg-{n}">Museum print →</a>' if a['id'] in PILOT_PRINT_SET else ''
    dz=_dz_meta(a)
    dz_attr=E(json.dumps(dz,separators=(',',':'))) if dz else ''
    dz_btn=f'<p class="dz-cta"><button type="button" class="btn dz-open" data-dz="{dz_attr}" data-title="{E(te)}">🔍 Inspect Brushwork (Deep Zoom)</button></p>' if dz else ''
    wall_btn=(f'<button class="zoom dz-open" type="button" data-dz="{dz_attr}" data-title="{E(te)}" aria-label="Inspect Brushwork: {E(te)}"><img src="{ai(a,1000)}" srcset="{ai(a,1000)} 1000w,{ai(a,"full")} 1200w" sizes="(max-width:1100px) 96vw,1000px" width="{a["w"]}" height="{a["h"]}" alt="{E(en_alt(a))}" draggable="false" fetchpriority="high"><span class="hint-min" aria-hidden="true">⤢</span></button>'
              if dz else
              f'<button class="zoom" type="button" data-vz data-full="{ai(a,"full")}" data-cap="{E(te)}" aria-label="Enlarge: {E(te)}"><img src="{ai(a,1000)}" srcset="{ai(a,1000)} 1000w,{ai(a,"full")} 1200w" sizes="(max-width:1100px) 96vw,1000px" width="{a["w"]}" height="{a["h"]}" alt="{E(en_alt(a))}" draggable="false" fetchpriority="high"><span class="hint">⤢ Enlarge</span></button>')

    _tk_en=re.sub(r'\s+',' ',te).strip().lower()
    if not photo and _EN_TITLE_CNT.get(_tk_en,0)>1:
        _seo_qual_en=f'{te_tech}, VG-{n}' if te_tech else f'VG-{n}'
        _seo_title_en=f'{te} ({_seo_qual_en}) – Vulko Gaydarov'
    else:
        _seo_title_en=f'{te} – Vulko Gaydarov'
    pair_html_en=plate_pair_html(a,en=True)
    pos_str_en='' if photo else f'{idx_p+1} / {NP}'
    prev_ue=f'/en/paintings/{prev["id"][1:]}/';nxt_ue=f'/en/paintings/{nxt["id"][1:]}/'
    body=f'''<div class="crumb-row"><nav class="crumb" aria-label="Breadcrumb"><a href="/en/paintings/" data-back-link>← Paintings</a></nav><nav class="art-top-nav" aria-label="Artwork navigation"><a class="art-nav-btn" href="{prev_ue}" rel="prev" data-nav-prev>&#8249; Previous</a><span class="art-pos" data-nav-pos>{pos_str_en}</span><a class="art-nav-btn" href="{nxt_ue}" rel="next" data-nav-next>Next &#8250;</a></nav><button type="button" class="wall-toggle" data-wall-toggle aria-pressed="false" title="Toggle light or dark gallery wall">☀ Light wall</button></div><div class="wall-stage" data-art-id="{n}"><a class="wall-arrow prev" href="{prev_ue}" data-nav-prev aria-label="Previous work: {E(title_en(prev))}">&#8249;</a><section class="wall">{wall_btn}</section><a class="wall-arrow next" href="{nxt_ue}" data-nav-next aria-label="Next work: {E(title_en(nxt))}">&#8250;</a></div>{dz_btn}
<span class="catno">Catalogue No. VG-{n}</span><h1>{E(te)}</h1>{spec_line}{"" if photo else f'<p class="meta">Bulgarian title: <span lang="bg">„{E(bgt)}“</span></p>'}{sz}{artnote}<p class="byline">Vulko Gaydarov (1937–2009)</p>
{pair_html_en}{arch_box}{insc}
<p class="share">{inq_btn}<a class="btn alt" rel="noopener" target="_blank" href="https://www.facebook.com/sharer/sharer.php?u={SITE}/en/paintings/{n}/">Share on Facebook</a> <button class="btn alt" type="button" data-copy="{SITE}/en/paintings/{n}/">Copy link</button> <button class="btn alt" type="button" data-copy="{E(cite_str)}">Cite work</button>{prt_btn} <a class="btn alt" href="/kartini/{n}/" hreflang="bg" lang="bg">Български</a></p>
{rel_html}
<div class="pn"><a href="{prev_ue}" rel="prev" data-nav-prev-foot>← {E(title_en(prev))} (VG-{prev["id"][1:]})</a><a href="{nxt_ue}" rel="next" data-nav-next-foot>{E(title_en(nxt))} (VG-{nxt["id"][1:]}) →</a></div>'''
    write(f'/en/paintings/{n}/',en_shell(f'/en/paintings/{n}/',_seo_title_en,desc,body,og=f'/img/og/a-{n}.jpg',ld=[ldx,crumbs_en(('Home','/en/'),('Paintings','/en/paintings/'),(te,f'/en/paintings/{n}/'))],active='/en/paintings/',bodyclass='dark-page'),[SITE+ai(a,'full')],lastmod=src_lastmod('data/paintings.json','data/paintings-extra.json','en_data.py'))
    NEN+=1

# Enrich search index with English metadata
_en_art_map={a['id']:title_en(a) for a in PAINTINGS}
_en_press_map={i['id']:(press_title_en(i),pub_en(i)) for i in ITEMS}
for _se in search:
    _sid=_se.pop('id',None)
    if _se.get('k')=='a' and _sid in _en_art_map:
        _se['te']=_en_art_map[_sid]
        _se['x']=(_se.get('x','')+' '+_en_art_map[_sid]).strip()
    elif _se.get('k')=='p' and _sid in _en_press_map:
        _et,_ep=_en_press_map[_sid]
        _se['te']=_et;_se['pe']=_ep
        _se['x']=(_se.get('x','')+' '+_et).strip()

# ---------- EN press ----------
TL_EN={'press':'Newspapers and magazines','catalog':'Catalogues','book':'Book','doc':'Documents'}
_py_counts_en={}
for _i in ITEMS:
    _y=yr(_i) or 'nd'
    _py_counts_en[_y]=_py_counts_en.get(_y,0)+1
_py_opts_en=''.join(f'<option value="{_y}">{_y} ({_py_counts_en[_y]})</option>' for _y in sorted((k for k in _py_counts_en if k!='nd'),key=int))
if 'nd' in _py_counts_en:_py_opts_en+=f'<option value="nd">Undated ({_py_counts_en["nd"]})</option>'
_nd_cnt_en=sum(1 for i in items if dec(i)=='nd')
PF_EN=('<div class="filters pf" role="group" aria-label="Filter by type"><button class="on" data-g="t" data-v="">All types</button>'
    +''.join(f'<button data-g="t" data-v="{k}">{v} ({sum(1 for i in items if ptype(i)==k)})</button>' for k,v in TL_EN.items() if any(ptype(i)==k for i in items))
    +'</div><div class="filters pf" role="group" aria-label="Filter by decade"><button class="on" data-g="d" data-v="">All decades</button>'
    +''.join(f'<button data-g="d" data-v="{d}">{d}s ({sum(1 for i in items if dec(i)==d)})</button>' for d in sorted({dec(i) for i in items if dec(i)!='nd'}))
    +(f'<button data-g="d" data-v="nd">Undated ({_nd_cnt_en})</button>' if _nd_cnt_en else '')
    +'</div><div class="ptools"><input id="pq" type="search" placeholder="Headline, author, publication…" aria-label="Filter press" autocomplete="off">'
    +f'<select id="pyear" aria-label="Filter by year"><option value="">All years</option>{_py_opts_en}</select></div>')
_pc_en='';_seen_en=set()
for _i in ITEMS:
    _y=yr(_i)
    _cid=(f'py{_y}' if _y and _y not in _seen_en else None)
    _pc_en+=card_en(_i,aid=_cid)
    if _y:_seen_en.add(_y)
pb=(f'<h1>Press</h1><p class="sub">{len(items)} publications about Vulko Gaydarov from {min(YRS)} to {max(YRS)} – newspapers, magazines and catalogues. All {len(items)} texts are transcribed and checked against the large-format scans.</p>'
 f'<p class="edit">All {len(items)} items are translated into English and link to their English pages, with large-format scans and transcribed text. Scans: {LIB_EN} and the family archive.</p><div class="press-controls">'+PF_EN+'</div><p class="meta" id="pcount" role="status" aria-live="polite"></p><div class="cards">'+_pc_en+'</div>')
write('/en/press/',en_shell('/en/press/',f'Press about Vulko Gaydarov {RANGE} – articles, reviews, catalogues',f'Newspaper and magazine articles about the painter Vulko Gaydarov, {RANGE}: English headlines; translated items link to their English pages, the rest to the Bulgarian scans and full texts.',pb,og='/img/og/s-rb-smolyan-120-1.jpg',ld=[crumbs_en(('Home','/en/'),('Press','/en/press/'))],active='/en/press/'),[],lastmod=src_lastmod('data/items.json','build_en.py','en_data.py'))

# ---------- EN press details (Batch 1: texts-en/) ----------
def parse_text_en(i):
    fn=S+'texts-en/'+os.path.basename(i['text_file'])
    md=open(fn,encoding='utf-8').read()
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
def credit_en(i,meta):
    if i.get('collection')=='family':return '<p class="credit">Source of the material: <b>Family archive</b>.</p>'
    src=meta.get('Source') or LIB_EN
    s2=f' Additional scan: <b>Family archive</b> (photograph of the clipping).' if i.get('source2') else ''
    return f'<p class="credit">Source of the material: <b>{E(src)}</b>.{s2} The archive is created with the assistance of {LIB_EN}.</p>'
def pn_en(k):
    prev=ITEMS[k-1] if k>0 else None;nxt=ITEMS[k+1] if k<len(ITEMS)-1 else None
    def _card(nb,cls,lbl):
        if not nb:return f'<a class="press-pn-card {cls}" data-pnav-{cls}-card href="#" rel="{cls}" hidden><span class="kick">{lbl}</span><span class="meta" data-pnav-meta></span><b data-pnav-title></b></a>'
        t=press_title_en(nb);in_en=nb['id'] in EN_PRESS_IDS
        href=f'/en/press/{nb["id"]}/' if in_en else f'/presa/{nb["id"]}/'
        hl='' if in_en else ' hreflang="bg"'
        suf='' if in_en else ' (in Bulgarian)'
        return f'<a class="press-pn-card {cls}" data-pnav-{cls}-card href="{href}" rel="{cls}"{hl}><span class="kick">{lbl}</span><span class="meta" data-pnav-meta>{yr(nb) or "undated"} · {E(pub_en(nb))}</span><b data-pnav-title>{E(t)}{suf}</b></a>'
    return '<nav class="press-pn" aria-label="Adjacent publications">'+_card(prev,'prev','← Previous publication')+_card(nxt,'next','Next publication →')+'</nav>'
for _k,_i in enumerate(ITEMS):
    if _i['id'] not in EN_PRESS_IDS:continue
    meta,html_body,plain=parse_text_en(_i)
    n=len(_i['images']);Y=yr(_i)
    sc=''.join(f'<a class="pg lq" {pglq(_i["id"],j)} href="{imgv("/img/s/"+_i["id"]+"-"+str(j)+"-full.webp")}" data-vz data-grp="{_i["id"]}" data-full="{imgv("/img/s/"+_i["id"]+"-"+str(j)+"-full.webp")}" data-cap="{E(pub_en(_i)+" · page "+str(j)+" of "+str(n))}"><img {pgwh(_i["id"],j)} src="{imgv("/img/s/"+_i["id"]+"-"+str(j)+"-1400.webp")}" srcset="{imgv("/img/s/"+_i["id"]+"-"+str(j)+"-700.webp")} 700w,{imgv("/img/s/"+_i["id"]+"-"+str(j)+"-1400.webp")} 1400w" sizes="(max-width:1100px) 96vw,1100px" alt="{E("Scan of "+_qen(press_title_en(_i))+", "+pub_en(_i)+", page "+str(j)+" of "+str(n))}" {"fetchpriority=high" if j==1 else "loading=lazy"} decoding="async"><span class="hint">⤢ {j}/{n}</span></a>' for j in range(1,n+1))
    ocr=_i['status']!='verified'
    note='<p class="warn">This text was obtained by machine reading (OCR) and has not yet been fully checked against the scan – errors are possible. The scan above is the authoritative source.</p>' if ocr else ''
    ed=''.join(f'<p class="edit">Archive note: {_an}</p>' for _an in (EN.AN_EN.get(_i['id'],[]) if hasattr(EN,'AN_EN') else []))
    mt=''.join(f'<tr><th>{E(a)}</th><td>{E(b)}</td></tr>' for a,b in meta.items() if a not in ('Status',))
    metah=f'<details class="src"><summary>Source details</summary><table>{mt}</table></details>' if mt else ''
    qn=EN.QN_EN.get(_i['id'],'') if hasattr(EN,'QN_EN') else ''
    qnote=f'<details class="src qnote-box"><summary>Technical note on the scan</summary><p>{E(qn)}</p></details>' if qn else ''
    _de_en=date_en(_i['date']) if _i['date'] else ''
    line=' · '.join(x for x in [E(pub_en(_i)),(('date: '+E(_de_en)) if (_de_en and not _date_in_pub(pub_en(_i),_de_en)) else ''),(('p. '+E(page_en(_i['page']))) if _i.get('page') else ''),'author: '+E(auth_en(_i['author']))] if x)
    prev_e=ITEMS[_k-1] if _k>0 else None;nxt_e=ITEMS[_k+1] if _k<len(ITEMS)-1 else None
    p_top_e=(f'<a class="art-nav-btn" href="{("/en/press/" if prev_e["id"] in EN_PRESS_IDS else "/presa/")+prev_e["id"]}/" rel="prev" data-pnav-prev>‹ Previous</a>' if prev_e else '<span class="art-nav-btn is-dis" data-pnav-prev aria-disabled="true">‹ Previous</span>')
    n_top_e=(f'<a class="art-nav-btn" href="{("/en/press/" if nxt_e["id"] in EN_PRESS_IDS else "/presa/")+nxt_e["id"]}/" rel="next" data-pnav-next>Next ›</a>' if nxt_e else '<span class="art-nav-btn is-dis" data-pnav-next aria-disabled="true">Next ›</span>')
    orig_rel=f'img/s/{_i["id"]}-1-original.jpg'
    orig_l=f'<a class="btn alt" href="{imgv("/"+orig_rel)}" target="_blank" rel="noopener">Original scan (unprocessed)</a>' if os.path.exists(D+orig_rel) else ''
    full_l=f'<a class="btn alt" href="{imgv("/img/s/"+_i["id"]+"-1-full.webp")}" target="_blank" rel="noopener">Full size (processed)</a>'
    pdf_l=f' <a class="btn alt" href="/docs/{E(_i["pdf"])}" target="_blank" rel="noopener">Download PDF</a>' if _i.get('pdf') and os.path.exists(D+'docs/'+_i['pdf']) else ''
    scanlinks=f'<p class="scanlinks">{full_l} {orig_l}{pdf_l}</p>'
    origb=f'<details class="orig" lang="bg"><summary><span lang="en">Bulgarian original</span></summary><p>„{E(_i["title"])}“ — <a href="/presa/{_i["id"]}/" hreflang="bg">the full text and the scan on the Bulgarian page</a>.</p></details>'
    body_en=f'''<div class="page-head"><div class="crumb-row" data-press-id="{_i["id"]}"><nav class="crumb" aria-label="Breadcrumb"><a href="/en/press/" data-press-back>← Press</a></nav><nav class="art-top-nav press-top-nav" aria-label="Publication navigation">{p_top_e}<span class="art-pos" data-pnav-pos>{_k+1} / {len(ITEMS)}</span>{n_top_e}</nav></div><h1 class="doc">{E(press_title_en(_i))}</h1><p class="meta">{line}</p></div>
<p class="tools2"><a class="btn" href="#text">To the text ↓</a> <span class="hintline">Click a page for large size; in the viewer – wheel/pinch to zoom, drag to move.</span></p>
<div class="scans">{sc}</div>{scanlinks}{credit_en(_i,meta)}{origb}<article class="text" id="text"><div class="tbar"><b>Text</b><span><button type="button" data-fs="-1" aria-label="A−, smaller font">A−</button><button type="button" data-fs="1" aria-label="A+, larger font">A+</button></span></div>{note}{ed}{html_body}{metah}{qnote}</article>
<p class="share"><a class="btn alt" rel="noopener" target="_blank" href="https://www.facebook.com/sharer/sharer.php?u={SITE}/en/press/{_i["id"]}/">Share on Facebook</a> <button class="btn alt" type="button" data-copy="{SITE}/en/press/{_i["id"]}/">Copy link</button></p>{pn_en(_k)}'''
    desc=f'{pub_en(_i)}: {re.sub(r"\\s+"," ",plain)[:190]}'[:300]
    ldx={"@context":"https://schema.org","@type":"CreativeWork","name":press_title_en(_i),"inLanguage":"en","about":{"@type":"Person","@id":PERSON_ID,"name":NAME},"isPartOf":{"@type":"CreativeWork","name":pub_en(_i)},"image":[SITE+imgv(f'/img/s/{_i["id"]}-{j}-full.webp') for j in range(1,n+1)][:5],"url":SITE+f'/en/press/{_i["id"]}/',"provider":{"@type":"Organization","name":LIB_EN if _i.get('collection')!='family' else 'Family archive'}}
    if Y:ldx['datePublished']=Y
    if _i['author'] and 'без подпис' not in _i['author']:ldx['author']={"@type":"Person","name":auth_en(_i['author'])}
    robots='noindex,follow' if ocr else None
    _tf='texts-en/'+os.path.basename(_i['text_file'])
    write(f'/en/press/{_i["id"]}/',en_shell(f'/en/press/{_i["id"]}/',f'{press_title_en(_i)} – {pub_en(_i)} | Vulko Gaydarov',desc,body_en,og=f'/img/og/s-{_i["id"]}-1.jpg',ld=[ldx,crumbs_en(('Home','/en/'),('Press','/en/press/'),(press_title_en(_i),f'/en/press/{_i["id"]}/'))],robots=robots,active='/en/press/',bodyclass='doc-page'),[SITE+imgv(f'/img/s/{_i["id"]}-1-full.webp')] if not ocr else [],index=not ocr,lastmod=src_lastmod(_tf,'data/items.json','build_en.py','en_data.py'))
    for _se in search:
        if _se.get('u')==f'/presa/{_i["id"]}/':_se['ue']=f'/en/press/{_i["id"]}/';_se['x']=(_se.get('x','')+' '+plain[:30000]).strip();break

# ---------- EN timeline ----------
V64E='The archive presents Vulko Gaydarov as curator of the gallery from 1 July 1964 and director from 1971 to 2003.'
N83=' For the numbering, see the note at 1983.'
LIFE_EN={
'Роден на 27 януари в Девин':('Born on 27 January in Devin',slE("120")),
'Завършва Художествената академия':('Graduates from the Academy of Fine Arts in Sofia in the class of Prof. Nenko Balkanski',", ".join(slE(x) for x in("36","71","96","44_1","46_1"))),
'По решение на Окръжния комитет':('By decision of the District Committee in Smolyan a “Permanent Art Gallery” is established – part of the exhibition of the History Museum, in the new building of the “Hristo Botev” community centre. Vulko Gaydarov works at the gallery from its founding',GALE+NTE('Curator from 1 July 1964, director from 1971 to 2003 (gallery history).')+NTE(V64E)),
'Първа изложба на смолянската':('First exhibition of the Smolyan gallery, May 1964, at the “Hristo Botev” community centre',slE("30")+", "+slE("50")+NTE('According to '+slE("30")+' (Gaydarov, 1986) the exhibition began with 25 canvases in the foyer of the “Hristo Botev” theatre and community centre. According to '+slE("50")+' (Gaydarov, 1989) the first exhibition was in May 1964 at the “Hristo Botev” community centre, with about 35 works – painting, graphic art and sculpture, some of them from the National Art Gallery. The archive does not choose between the two versions.')),
'След 1964 г. започват':('After 1964 the general “Rodopa” art exhibitions begin, held every five years',slE("31")),
'Първа самостоятелна изложба – Смолян':('First solo exhibition – Smolyan. On 25 May 1969 the exhibition was visited by Zlatyo Boyadzhiev — autograph in the guest book.','reference 37/2026 '+slE("2")+"; "+slE("120")),
'Открита на 24 май 1969':('Opened on 24 May 1969 in the hall of the art gallery in Smolyan by Todor Guginski, chairman of the District Council for Art and Culture; a congratulatory telegram from Prof. Nenko Balkanski is read out',slE("2")+"; "+flE("fam-1969-telegrama-balkanski","telegram, family archive")+NTE("A congratulatory telegram from Nenko Balkanski is kept in the family archive; it bears no legible date, and it is not certain that it is the same one.")),
'Композиция „Хайдути“':('“Haiduks” – a figure composition, preserved only in a black-and-white photograph inscribed on the back “Composition ‘Haiduks’ V. Gaydarov 1969”',ARHE+" (family archive)"),
'Участва в първата голяма обща изложба „Родопа“':('Takes part in the first large general exhibition “Rodopa” in Smolyan, 27 November – 12 December 1965, in the halls of the Trade Unions’ House of Culture (over 250 works)',slE('104')),
'Сред учредителите на групата на художниците':('Among the founders of the artists’ group (Union of Bulgarian Artists) in Smolyan – first organisational meeting on 23 December 1965; Petar Staykov is elected creative secretary',slE('104')+NTE('According to '+slE('104')+' he is listed in the group as curator of the District Art Gallery. He was curator from 1 July 1964.')),
'Списание „Изкуство“, бр. 3, 1966':('The magazine “Izkustvo”, no. 3, 1966, notes Vulko Gaydarov’s “labour still lifes”, his thematic painting “Builders” and “Rhodope Landscape”',slE('104')+NTE('As retold in '+slE('104')+'; the magazine itself is not in the archive.')),
'На 4 юни тържествено':('On 4 June the District Art Gallery in Smolyan is ceremonially opened – 35 paintings and 2 sculptures are shown in its single hall for the time being; the address is given by Ivan Teofilov, chairman of the District People’s Council. The curator of the gallery is Vulko Gaydarov',GALE+'; verified documents from the family archive'+NTE('The gallery’s history: “Its curator – the painter Vulko Gaydarov – gives information about it.” He states then that a more suitable building is needed, as the remaining 124 works in the collection cannot be exhibited.')),
'Става директор на Художествената':('Becomes director of the Art Gallery – Smolyan (until 2003); the same year the gallery becomes an independent institution',", ".join(slE(x) for x in("71","137","16","20"))+", "+GALE+NTE('List of directors in the gallery’s history: “Vulko Gaydarov – 1971 – 2003.” He was curator from 1 July 1964.')),
'Участва в представителна изложба на българско изкуство в Чехословакия':('Takes part in a representative exhibition of Bulgarian art in Czechoslovakia',slE("120")),
'Участва в представителна изложба на българско изкуство в Полша':('Takes part in a representative exhibition of Bulgarian art in Poland',slE("120")),
'Окръжната художествена галерия издава':('The District Art Gallery publishes a catalogue in an edition of 5,000 – 23 colour and 95 black-and-white reproductions, with a text by Vulko Gaydarov, director of the gallery, in Bulgarian, Russian and English',GALE),
'Приет за член на Съюза':('Admitted as a member of the Union of Bulgarian Artists',slE("36")+", "+slE("44_1")+' <span class="note">'+SBH_EN+'</span>'),
'Награден с орден „Кирил и Методий“ III':('Awarded the Order of Saints Cyril and Methodius, 3rd class',slE("36")+", "+slE("44_1")+", "+flE("fam-1985-harakteristika","service reference, family archive")),
'Отличник на Комитета за култура':('“Distinguished Worker” of the Committee for Culture',flE("fam-1985-harakteristika","service reference, family archive")),
'Самостоятелна изложба в София, бул. „Руски“':('Solo exhibition in Sofia, 6 Ruski Blvd, opened on 14 January 1980 by People’s Artist Prof. Nayden Petkov; more than 30 landscapes. According to Anton Kafezchiev this is the first solo exhibition of a Smolyan artist in the capital (January–February 1980)',", ".join(slE(x) for x in("8","15","42"))+", "+flE("fam-1980-belezhka-ruski-6","note, family archive")+", "+flE("fam-1980-ralcheva-zhivopisen-svyat","Ana Ralcheva, 1980")+", "+flE("fam-1980-kurdov-cvyat","Nikifor Kurdov, 1980")),
'Участва в международния пленер за акварел':('Takes part in the “Nikola Marinov” international watercolour plein-air in Targovishte and in the exhibition that followed it',flE("fam-1980-ralcheva-zhivopisen-svyat","Ana Ralcheva, 25 December 1980")),
'Изложба в Девин на 28 март':('Exhibition in Devin on 28 March 1980, in the hall of “Hidrostroy”, about thirty landscapes; opened by Stefan Ashikov',slE("14")),
'„Втора самостоятелна изложба“':('“Second solo exhibition” at the District Art Gallery in Smolyan, opened before 4 March 1980',slE("12")+NTE('The 1983 articles call the 1983 Smolyan exhibition the “third”, those of 1987 call the 1987 exhibition the “fifth”, and in 1990 an “eighth” is mentioned. The archive gives each source’s numbering and does not standardise it.')),
'От 1981 г. Художествената':('From 1981 the Art Gallery – Smolyan organises traditional autumn international painting plein-airs. In 1981–1998, 18 plein-airs were held with 180 participants from 26 countries; each participant leaves at least two works in the gallery’s collection',GALE+", "+slE("50")+", "+slE("30")+NTE('The year 1981 follows the gallery’s history and '+slE("50")+' (Gaydarov, 1989). In '+slE("30")+' (1986) the artist says the plein-airs have been held for 5–6 years. The archive gives both sources.')),
'Трета самостоятелна изложба-живопис':('Third solo painting exhibition, opened on the eve of 24 May 1983 in the hall of the Club of Cultural Workers in Smolyan; more than 30 canvases from the last two years',", ".join(slE(x) for x in("21","22","23"))+NTE('Later articles call the 1987 exhibition the “fifth” and the 1990 one the “eighth”. The archive does not standardise the numbering.')),
'Награда на Окръжния съвет':('Award of the District Council for Culture for fine art for the period 1982–1983 (together with Aleksandar Haytov); announced in connection with 24 May',slE("20")),
'Нова сграда на Окръжната':('New building of the District Art Gallery in Smolyan: seven halls, about 1,000 sq m. General art exhibition “Rodopa ’83” – more than 600 works and 50,000 visitors',", ".join(slE(x) for x in("30","50","20"))+NTE('In '+slE("20")+' (24 May 1983) the move to the new cultural complex is still “forthcoming”; in '+slE("30")+' and '+slE("50")+' the new premises date from 1983.')+", "+GALE+NTE('According to the gallery’s history, in 1983 it moves into the new building (built 1978–1984) with seven exhibition halls with a total area of about 1,300 sq m; according to '+slE("30")+' and '+slE("50")+' – about 1,000 sq m. The archive gives both.')),
'Първа самостоятелна изложба в Златоград':('First solo exhibition in Zlatograd; a Zlatograd cycle of nine paintings',slE("27")),
'Награден с орден „Кирил и Методий“ I ст':('Awarded the Order of Saints Cyril and Methodius, 1st class',slE("36")+", "+slE("44_1")+", "+flE("fam-1985-harakteristika","service reference, family archive")),
'Медал „40 години 9.IX.1944“':('Medal “40 Years, 9.IX.1944”',flE("fam-1985-harakteristika","service reference, family archive")+NTE('A medal inscribed “40 years” and “Socialist Bulgaria” is preserved in the family archive – see <a href="/en/awards/">Awards</a>.')),
'Председател на Художествения съвет':('Chairman of the Art Council of the Smolyan group of the Union of Bulgarian Artists',flE("fam-1985-harakteristika","service reference, family archive")+NTE('According to the service reference, which is undated and was written no earlier than 1985; the year he took up the post is not given.')),
'Изложба с избрани творби':('Exhibition of selected works from the collection of the District Art Gallery – Smolyan at the “Otechestvo” gallery, 18 Vitosha Blvd, Sofia, opened on 19 November 1984 at 5 p.m.',slE("29")),
'Участва в представителна изложба на българско изкуство в Германия':('Takes part in a representative exhibition of Bulgarian art in Germany',slE("120")),
'Самостоятелни изложби в Смолян (Худ':('Solo exhibitions in Smolyan (Art Gallery) and in Stara Zagora (Art Gallery)',slE("120")+NTE('According to the list of solo exhibitions in No. 120.')),
'Първа самостоятелна акварелна':('First solo watercolour exhibition, opened on 18 June 1986 in Madan; about 40 works',", ".join(slE(x) for x in("32","33","35"))),
'Изложба „Акварел“':('Exhibition “Watercolour” at the District Art Gallery – Smolyan, 10 July – 10 August 1986',flE("fam-1986-bagri-narodna-kultura","Narodna Kultura, 15 August 1986")+", "+slE("34")),
'Награден с орден „Червено знаме':('Awarded the Order of the Red Banner of Labour',slE("44_1")),
'Самостоятелна изложба в София, ул. „Раковски“':('Solo exhibition in Sofia, 125 Rakovski St, June 1987; according to the catalogue foreword by Elena Popova – 50 paintings',", ".join(slE(x) for x in("41","42","44","44_1"))),
'Пета самостоятелна живописна':('Fifth solo painting exhibition, opened on 31 July 1987 at the District Art Gallery in Smolyan, after the showing in Sofia',slE("44")+", "+slE("44_1")+NTE('According to '+slE("44")+' the exhibition has 50 oil paintings and 5 watercolours; according to '+slE("44_1")+' – 50 oil paintings and 12 watercolours. The archive does not choose between the two versions. For the numbering “fifth”, see the note at 1983.')),
'Самостоятелна изложба в галерия „Киклос“':('Solo exhibition at the “Kyklos” gallery, Paphos, Cyprus',", ".join(slE(x) for x in("48","120","49"))),
'Първа самостоятелна изложба в Кипър':('First solo exhibition in Cyprus – Paphos, opened by the mayor Andreas Ataliotis at the invitation of the municipality, about 30 canvases; given the wording “at the end of last year” in the issue of 18 January 1989, this took place at the end of 1988',slE("49")+NTE('The gallery name “Kyklos” is from '+slE("48")+' and '+slE("120")+'; it is not given in '+slE("49")+'.')),
'Самостоятелна изложба в Пазарджик':('Solo exhibition in Pazardzhik – oil paintings, watercolours and drawings, some of them painted in Amsterdam and Toledo; review by Prof. Dr Atanas Bozhkov (“Otechestven Glas”, 17 March 1988)',slE("46")+", "+slE("46_1")+", "+flE("fam-1988-bozhkov-slovo-pazardzhik","Bozhkov’s address, family archive")),
'25 години от първата изложба':('25 years since the first exhibition of the Smolyan gallery: a collection of more than 1,500 works; 90 donations from Bulgarian artists, 104 from foreign artists and 10 from private individuals; about 200,000 visitors in five years and 60 exhibitions in the new building (1983–1989)',slE("50")+", "+slE("30")+NTE('In May 1983 ('+slE("20")+') the collection is given as more than 800 works – the state at that earlier date, not a contradiction.')),
'Осма поред изложба-живопис':('Eighth painting exhibition in the hall of the Club of Cultural Workers in Smolyan (the cycle “Insomnias” and others). The review mentions that some works will take part in an exhibition in Great Britain',slE("53")+", "+slE("54")+NTE('According to '+slE("53")+' the exhibition comprises 45 paintings from the last two or three years, including landscapes from a working trip to England, Greece and Cyprus. The numbering “eighth” is the source’s; see the note at 1983. The report about Great Britain is given as in the article, without other confirmation in this archive.')),
'Галерия „Джон Кембъл“':('The John Campbell gallery presents ten of Gaydarov’s canvases (English cycle) at the international contemporary art fair “Art ’91” at Olympia, London, 18–21 April 1991; the artist does not travel',slE("57")+NTE(slE("81")+' (1997) speaks of “solo” exhibitions in Madrid, Cyprus and London; according to '+slE("57")+', in London the works were shown by a gallery at an international fair. The archive gives both.')),
'Изложби в Хетафе':('Exhibitions in Getafe (catalogue, October 1991) and Madrid, Spain',", ".join(slE(x) for x in("56","60","120"))+NTE('According to catalogue '+slE("56")+', Getafe is a town near Madrid, not the name of a gallery.')),
'Участва в представителна изложба на българско изкуство в Испания':('Takes part in a representative exhibition of Bulgarian art in Spain',slE("120")),
'Участва в представителна изложба на българско изкуство в Англия':('Takes part in a representative exhibition of Bulgarian art in England',slE("120")),
'Участва в представителна изложба на българско изкуство в Гърция':('Takes part in a representative exhibition of Bulgarian art in Greece',slE("120")),
'Изложба в сградата на ДНА':('Exhibition in the DNA building (House of the People’s Army) in Sofia, opened on 6 July 1993 by Prof. Dr Atanas Bozhkov – 18 oil paintings and 15 watercolours; representatives of the British Council and diplomats attend',slE("64")),
'Участва в изложбата „50 български':('Takes part in the exhibition “50 Bulgarian Artists” in Tokyo',slE("120")),
'Самостоятелна изложба в Пловдив, Държавна':('Solo exhibition in Plovdiv, State Art Gallery',slE("66")),
'Самостоятелна изложба в София, галерия „Леседра“':('Solo exhibition in Sofia, “Lessedra” gallery',slE("68")+", "+slE("82")+NTE('According to '+slE("68")+' (May 1995) the exhibition is “in the Lessedra gallery – United Bulgarian Bank, Doverie branch” and is his eleventh solo exhibition; according to '+slE("82")+' it is “organised by the Lessedra gallery” and is in a bank hall.')),
'Юбилейна изложба за 60-годишнината':('Jubilee exhibition for his 60th birthday in Smolyan, November – 7 December 1997: 31 canvases of the planned 50; opened with an address by Dr Marin Dobrev, director of the Art Gallery – Stara Zagora; a congratulatory address from the mayor of Smolyan, Kostadin Chatalbashev',slE("80_1")+", "+slE("81")+NTE('According to '+slE("81")+' the exhibition is in the exhibition hall of the Club of Cultural Workers (KDK) – Smolyan and is his “15th solo” exhibition; according to '+slE("80_1")+' it is in the “Petar Staykov” hall. The archive does not choose between the two.'+N83)),
'Юбилейна изложба в галерията на СБХ':('Jubilee exhibition at the gallery of the Union of Bulgarian Artists at 6 Shipka St in Sofia, opened the evening before the issue of “Duma” of 11 February 1998 (“last night”); according to No.&nbsp;84 it is presented by his friend Svetlin Rusev. Landscapes from the Rhodopes, from his travels abroad and from the sea',", ".join(slE(x) for x in("82","82_1","84"))),
'Самостоятелна изложба в София, галерия „Татиарт“':('Solo exhibition in Sofia, “Tatiart” gallery',slE("120")),
'22 платна в галерия „Дисонанс“':('22 canvases at the “Dissonance” gallery, 24 March 1998 – landscapes from the Rhodope region, Greece and England',slE("84")),
'Участва в национален пленер':('Takes part in a national painting plein-air in Montana',slE("86")),
'Последният, 18-и есенен':('The last, 18th autumn international painting plein-air of the gallery in the period 1981–1998',GALE),
'Самостоятелна изложба в Кипър – Ларнака, галерия „Киприаки Гоня“':('Solo exhibition in Cyprus – Larnaca, “Kypriaki Gonia” gallery',slE("120")+", "+slE("88")),
'35 години от създаването':('35 years since the founding of the Art Gallery – Smolyan',GALE+", "+flE("fam-1999-galeriya-35-godini","Otzvuk, 13 December 1999")),
'Втора самостоятелна изложба в Кипър':('Second solo exhibition in Cyprus – Paphos, “Kypriaki Gonia” gallery, 1–15 April 2000: 30 watercolours with landscapes of Cyprus',slE('88')+', '+slE('89')+NTE('According to '+slE('89')+' the “Kypriaki Gonia” gallery is in Paphos. '+slE('88')+' and '+slE('89')+' call it his second exhibition in Cyprus, after the one “last year”; according to '+slE('48')+', '+slE('49')+' and '+slE('120')+' he already exhibited in Paphos in 1988. The archive does not choose between the versions.')),
'Самостоятелна изложба в Пловдив, галерия „Дяков“':('Solo exhibition in Plovdiv, “Dyakov” gallery',slE('100')+NTE('According to '+slE('100')+' (21 November 2001), “in the past year” he had shown at the “Dyakov” art salon in Plovdiv.')),
'Участва в коледната изложба „Малък формат“':('Takes part in the Christmas exhibition “Small Format” at the “Aleksandar” gallery, Sofia, 19 December 2000 – 14 January 2001',slE('90')+', '+slE('91')+NTE('According to '+slE('90')+' 38 artists take part; according to '+slE('91')+' 40 artists with more than 70 works.')),
'Самостоятелна изложба в зала „Петър Стайков“ (КДК)':('Solo exhibition in the “Petar Staykov” hall (House of Culture), Smolyan, February 2001: 28 paintings – landscapes of England, Cyprus and other countries, and still lifes; address by the art critic Svetla Moskova',slE('92')+', '+slE('93')+', '+slE('94')+NTE('According to '+slE('94')+' there are “about thirty” canvases.')),
'Самостоятелна изложба в София, галерия „Александър“':('Solo exhibition in Sofia, “Aleksandar” gallery',slE('95')+', '+slE('97')+NTE('According to '+slE('95')+' it opened on 16 May 2001 with 40 canvases – oils and watercolours; according to '+slE('97')+' it was presented by Prof. Svetlin Rusev.')),
'Самостоятелна изложба в Градската художествена галерия – Пловдив':('Solo exhibition at the City Art Gallery – Plovdiv, November 2001',slE('100')+', '+slE('101')),
'Самостоятелна изложба в София, галерия „Аполон и Меркурий“':('Solo exhibition in Sofia, “Apollo and Mercury” gallery',slE("120")),
'Оттегля се от ръководството':('Steps down from the management of the gallery',slE("120")+", "+slE("128")+", "+GALE+NTE('According to '+slE("128")+' he was director until September 2003; in the list of directors he is followed by Dicho Kapushev (2003–2005).')),
'Самостоятелни изложби в Пловдив (галерия „Ромфея“)':('Solo exhibitions in Plovdiv (“Romfeya” gallery) and in Sofia (National Assembly)',flE("fam-2008-katalog-tekstove","catalogue “Vulko Gaydarov”, family archive")+", "+flE("fam-2005-katalog-orfey","“Orfey” catalogue, 2005")+', '+slE('103')+', '+slE('108')+NTE('The 2005 catalogue lists only the exhibition in the National Assembly. According to '+slE('103')+' it opened on 29 September 2005 with 30 works, for 15 days; according to '+slE('108')+' in 2005 he exhibited in the National Assembly, in Devin and in Plovdiv.')),
'Колекция от негови картини в СПА хотел':('A collection of his paintings in the Orfey spa hotel in Devin; catalogue “Selected Works” with 10 reproductions',flE("fam-2005-katalog-orfey","catalogue, family archive")+', '+slE('103')+', '+slE('108')+NTE('According to '+slE('103')+' the exhibition of 55 works at the spa hotel in Devin was opened on 7 October 2005 by Assoc. Prof. Dr Marin Dobrev; in the interview '+slE('108')+' the artist says that one of the buildings is entirely hung with his works.')),
'40 години от учредяването на групата':('40 years since the founding of the Smolyan artists’ group; Vulko Gaydarov’s recollection in “Otzvuk”',slE('104')),
'Изложба в галерия „MAXIM“':('Exhibition at the “MAXIM” gallery in Sofia, February 2006 – about thirty landscapes, including paintings from Cyprus',flE("fam-2006-duma-maxim","Duma, 7 February 2006")+', '+slE('108')+NTE('City and month are according to '+slE('108')+' (“In February this year the Maxim Gallery in Sofia opened its doors to him”); the Duma article does not give them.')),
'Самостоятелна изложба в галерия „Петър Стайков“':('Solo exhibition at the “Petar Staykov” gallery, Smolyan',flE("fam-2008-katalog-tekstove","catalogue “Vulko Gaydarov”, family archive")+', '+slE('106')+', '+slE('107_1')+', '+slE('108')+NTE('According to '+slE('106')+' and '+slE('107_1')+' the exhibition is in the “Petar Staykov” hall (House of Culture), opened at the end of March 2006 as a vernissage “over a glass of wine”, without an official address; oils and acrylics from the past year; until 14 April.')),
'Публикува в „Отзвук“ (26–28 юни 2006)':('Publishes in “Otzvuk” (26–28 June 2006) the article “The Art Gallery in Smolyan – a Temple of Art and Spirituality”, a reply to a report about an audit of the gallery',slE('109')),
'Самостоятелни изложби в Художествената галерия – Смолян и в Градската':('Solo exhibitions at the Art Gallery – Smolyan and at the Town Gallery – Devin',flE("fam-2008-katalog-tekstove","catalogue “Vulko Gaydarov”, family archive")+', '+slE('111')+NTE('According to '+slE('111')+' the exhibition at the Art Gallery – Smolyan is his 25th solo show, a jubilee exhibition for his 70th birthday, presented by the art critic Marin Dobrev. According to '+slE('110')+' he had had 24 solo exhibitions by then.')),
'Златен плакет на Община Смолян':('Gold plaque of the Municipality of Smolyan – decision of the Municipal Council of 27 April 2007, presented on 24 May 2007 at the Rhodope Drama Theatre, Smolyan',slE('110')+', '+slE('111')+', '+slE('113')),
'Самостоятелна изложба в Националния център':('Solo exhibition at the National Centre for Fine Arts, 6 Shipka St, Sofia',flE("fam-2008-katalog-tekstove","catalogue “Vulko Gaydarov”, family archive")),
'Умира на 7 февруари в София':('Dies on 7 February in Sofia',slE("121")+", "+slE("120")),
'Погребение на 9 февруари в Девин':('Funeral on 9 February in Devin','according to the family; '+slE("121")),
}
def life_en(b):
    hits=[k for k in LIFE_EN if b.startswith(k)]
    if not hits:MISSING.append('timeline '+b[:50]);return None
    return LIFE_EN[max(hits,key=len)]
eve={}
def adde(y,h,k):
    if y:eve.setdefault(y,[]).append((k,h))
for y,b,s in LIFE:
    t=life_en(b)
    adde(y,(f'<b>{E(t[0])}</b> <span class="meta">{t[1]}</span>' if t else f'<b>Entry not yet translated</b> <span class="meta"><a href="/hronologia/#y{y}" hreflang="bg">see the Bulgarian timeline</a></span>'),'life')
adde('1964',fotfig('vulko-mlad-shal','Young years. Family archive.','The young Vulko Gaydarov with a scarf – photograph from the family archive',1319,2256),'life')
adde('1964',fotfig('vulko-mlada-ulica','Student years. Family archive.','The young Vulko Gaydarov in the street – photograph from the family archive',1532,2048),'life')
adde('1969',fotfig('avtograf-boyadzhiev-1969','Autograph of Zlatyo Boyadzhiev, 25 May 1969. Guest book from the first solo exhibition.','Autograph of Zlatyo Boyadzhiev dated 25 May 1969 in the guest book',2400,1196),'life')
for i in ITEMS:
    if yr(i):adde(yr(i),f'<div class="ev-row"><img src="{imgv("/img/s/"+i["id"]+"-1-700.webp")}" width="64" height="64" alt="Scan: {E(press_title_en(i))}" loading="lazy"><div class="ev-txt"><a href="/en/press/{i["id"]}/">{E(press_title_en(i))}</a> <span class="meta">{E(pub_en(i))}</span></div></div>','press')
for y,b,u in FILMS:
    vid=u.rsplit('/',1)[1]
    fl_t=EN.FILMS_EN.get(vid,{}).get("line","Film")
    adde(y,f'<div class="tl-film"><a class="tl-film-thumb" href="{u}" target="_blank" rel="noopener" aria-label="Watch on YouTube: {E(fl_t)}"><img src="{imgv("/img/films/"+vid+".webp")}" width="192" height="108" alt="Still from {E(_qen(fl_t))}" loading="lazy" decoding="async"><span class="tl-play" aria-hidden="true">▶</span></a><div class="tl-film-body"><b>{E(fl_t)}</b><p class="meta"><a href="{u}" target="_blank" rel="noopener">Watch on YouTube&nbsp;↗</a> · <a href="/en/films/">Embedded player on Films →</a></p></div></div>','film')
for a in PAINTINGS:
    if a['year']:adde(str(a['year']),f'<div class="ev-row"><img src="{ai(a,480)}" width="64" height="64" alt="Painting: {E(title_en(a))}" loading="lazy"><div class="ev-txt"><a href="/en/paintings/{a["id"][1:]}/">{E(title_en(a))}</a> <span class="meta">{E(tech_en(a) or "catalogue")}</span></div></div>','art')
LBL_EN={'life':'Life','press':'Press','art':'Paintings','film':'Film'}
_decnav_en='<div class="filters tl-dec" role="group" aria-label="Filter by decade"><button class="on" data-tl-dec="">All decades</button>'+''.join(f'<button data-tl-dec="{_d}">{_d}s</button>' for _d in sorted({int(y)//10*10 for y in eve}))+'</div>'
_tl_note_en=f'<p class="tl-art-note" id="tl-art-note" hidden>Showing only works with a documented year. <a href="/en/paintings/">Browse the complete catalogue of {NP} works →</a></p>'
tbe=('<h1>Timeline 1937–2009</h1><p class="sub">Biographical milestones (with numbers from reference 37/2026), press publications and films. New facts from the scans of the '+LIB_EN+' have been added with a link to the corresponding press page. For his SBH membership and gallery positions the archive follows the 1987 SBH catalogue and the gallery’s history (see 1964). Orders and medals are collected on the <a href="/en/awards/">Awards</a> page.</p><p class="edit">Translated from the Bulgarian timeline. Quotations are translated from Bulgarian; the numbered source links (No.) lead to the English press pages with full scans.</p>'
 '<div class="filters tl-filters" role="group" aria-label="Filter"><button class="on" data-k="">All</button>'+''.join(f'<button data-k="{k}">{v}</button>' for k,v in LBL_EN.items())+'</div>'+_decnav_en+_tl_note_en+'<div class="tl">'+''.join(f'<div class="yr" id="y{y}" data-dec="{int(y)//10*10}"><em>{y}</em>'+''.join(f'<div class="ev" data-k="{k}"><span class="t">{LBL_EN[k]}</span><div>{h}</div></div>' for k,h in eve[y])+'</div>' for y in sorted(eve))+'</div>')
write('/en/timeline/',en_shell('/en/timeline/','Timeline of Vulko Gaydarov 1937–2009','Chronology of Vulko Gaydarov (1937–2009): Devin, Academy of Fine Arts (1964), Art Gallery – Smolyan (curator from 1964, director 1971–2003), exhibitions and press.',tbe,ld=[PERSON_EN,crumbs_en(('Home','/en/'),('Timeline','/en/timeline/'))],active='/en/timeline/'),[],lastmod=src_lastmod('build_en.py','data/items.json'))

# ---------- EN biography ----------
FBA_='https://www.facebook.com/media/set/?set=a.3221739204587144&amp;type=3'
p396_fig_en=(f'<figure><a href="/en/paintings/0396/"><img src="{ai(p396,1000)}" width="{p396["w"]}" height="{p396["h"]}" alt="Portrait photograph of Vulko Gaydarov (family archive)"></a><figcaption>Vulko Gaydarov (1937–2009) · photograph from the family archive</figcaption></figure>' if p396 else '')
feat_bio_en=(f'<p><b>Featured work:</b> <a href="/en/paintings/{feat_a["id"][1:]}/">\u201c{E((FEAT.get("display_title") or {}).get("en") or title_en(feat_a))}\u201d</a> \u2014 view it up close with the detailed (deep zoom) viewer on the work page.</p>' if feat_a is not None else '')
bio=f'''<h1>Biography</h1><div class="bio-hero"><div class="text prose">
<h2>Devin &amp; Academy of Fine Arts (1937–1964)</h2>
<p>Vulko Dimitrov Gaydarov was born on 27 January 1937 in Devin. In 1964 he graduated from the Academy of Fine Arts in Sofia in the class of Prof. Nenko Balkanski ({slE("36")}, {slE("71")}, {slE("96")}).</p>
<h2 id="smolyan-gallery">Art Gallery – Smolyan (1964–2003)</h2>
<p>A painter from the Rhodope Mountains, he worked at the Art Gallery in Smolyan from its founding in 1964 — appointed curator on 1 July 1964 and director from 1971 until 22 September 2003, organising 18 international autumn painting plein-airs (1981–1998) with 180 artists from 26 countries. <a href="/en/smolyan-gallery/">Read the full Smolyan Art Gallery history (1964–2003) →</a></p>
<p class="edit">{SBH_EN} For his exhibitions, awards and the press year by year, see the <a href="/en/timeline/">Timeline</a>.</p>
{fotfig("avtograf-boyadzhiev-1969","Autograph of Zlatyo Boyadzhiev, 25 May 1969. Guest book from the first solo exhibition.","Autograph of Zlatyo Boyadzhiev dated 25 May 1969 in the guest book",2400,1196)}
{fotfig("vulko-s-kitarata","With the guitar. Family archive.","Vulko Gaydarov with a guitar – photograph from the family archive",1352,2186,cls="arhf arhf-c")}
<h2>Where to See the Works in Person</h2><div class="visit"><p>Original paintings by Vulko Gaydarov are on view in two places:</p><ul><li><b>Art Gallery – Smolyan</b> — one work is exhibited, “Night Through the Window with a Guitar” (see <a href="/en/smolyan-gallery/">the gallery’s history</a> and <a href="/en/paintings/smolyan-gallery/">its holdings in the catalogue</a>); the gallery’s other works are in storage.</li><li><b>Spa Hotel Orfey</b>, Devin — around 30 works (the 2005 exhibition; <a href="/en/press/fam-2005-katalog-orfey/">2005 catalogue</a>).</li></ul></div>
<h2>Later Years &amp; Recognition</h2>
<p>Recipient of the Order of Saints Cyril and Methodius 3rd and 1st class (1976, 1984), the Order of the Red Banner of Labour (1987), the Gold Plaque of the Municipality of Smolyan (2007), and posthumously named Honorary Citizen of Devin (2012) — see <a href="/en/awards/">Awards</a>. Vulko Gaydarov died on 7 February 2009 in Sofia and was buried on 9 February in Devin ({slE("120")}, {slE("121")}).</p>
{fotfig("vulko-atelie-platno","In the studio, before the blank canvas. Family archive.","Vulko Gaydarov in his studio before the blank canvas – photograph from the family archive",2400,1800)}
<h2>External references</h2>
<ul class="ext-links">
  <li><a href="https://sbh.bg/bg/member/4085/vylko-gajdarov" target="_blank" rel="noopener">Union of Bulgarian Artists (SBH) — artist profile&nbsp;↗</a></li>
  <li><a href="https://artgallery-smolyan.com/istoriya/" target="_blank" rel="noopener">Art Gallery – Smolyan — History&nbsp;↗</a></li>
  <li><a href="https://artgallery-smolyan.com/galeria/zhivopis.html" target="_blank" rel="noopener">Art Gallery – Smolyan — Painting Collection&nbsp;↗</a></li>
  <li><a href="https://galeriapagane.com/authors.php?lg=2" target="_blank" rel="noopener">Pagane Gallery — Artists&nbsp;↗</a></li>
  <li><a href="https://art.domino.bg/artists.php?artID=201&amp;lang=en" target="_blank" rel="noopener">Domino Art Galleries — artist page&nbsp;↗</a></li>
  <li><a href="https://www.wikidata.org/wiki/Q141796012" target="_blank" rel="noopener">Wikidata — item Q141796012&nbsp;↗</a></li>
</ul>
<p>See also: <a href="/en/timeline/">Full Timeline 1937–2009 →</a> · <a href="/en/exhibitions/">Exhibitions &amp; 2027 Jubilee →</a> · <a href="/en/critics/">Critics →</a></p>
</div>{p396_fig_en}</div>'''
write('/en/biography/',en_shell('/en/biography/','Biography – Vulko Gaydarov (1937–2009)','Vulko Gaydarov (Devin 1937 – Sofia 2009): Academy of Fine Arts 1964; the Art Gallery – Smolyan from its founding in 1964, curator from 1964, director 1971–2003 – with sources.',bio,og='/img/og/a-0396.jpg',ld=[PERSON_EN,crumbs_en(('Home','/en/'),('Biography','/en/biography/'))],active='/en/biography/'),[],lastmod=src_lastmod('build_en.py'))

# ---------- EN Smolyan Art Gallery ----------
sm_en=f'''<h1>Art Gallery – Smolyan</h1><p class="sub">The gallery with which Vulko Gaydarov’s whole life was connected – from its founding in 1964 to 2003. The text follows the gallery’s history on its website; quotations are translated from Bulgarian.</p><div class="text prose">
<h2>Founding – 1964</h2><p>According to the gallery’s history, in 1964 “by decision of the District Committee (the District Committee of the Party) a new cultural institute was opened in the district, which at that time was a ‘Permanent Art Gallery’ – part of the general exhibition of the History Museum”. The gallery was housed in the new building of the “Hristo Botev” community centre in Smolyan; the first exhibition took place the same year. Vulko Gaydarov, who graduated from the Academy of Fine Arts in 1964, worked at the gallery from its founding. <span class="meta">{GALE}</span></p>
<h2>District Art Gallery – 1967</h2><p>“A dream is now reality – on 4 June the District Art Gallery was ceremonially opened. Its curator – the painter Vulko Gaydarov – gives information about it.” 35 paintings and 2 sculptures were shown in its single hall. Even then the curator said that a more suitable building was needed, because the remaining 124 works in the collection could not be shown. <span class="meta">{GALE}</span></p>
<h2>Director – 1971–2003</h2><p>In the gallery’s list of directors: “Vulko Gaydarov – 1971 – 2003”; he was followed by Dicho Kapushev (2003–2005), Zdravko Palazov (2005–2012) and Ivan Peev (from 2012). In 1971 the gallery became an independent institution. In 1975 it published a catalogue in an edition of 5,000 with a text by Vulko Gaydarov, director of the gallery. <span class="meta">{GALE}, {slE("71")}, {slE("137")}, {slE("16")}, {slE("20")}</span></p>
<h2>New building – 1983</h2><p>The cultural complex in the new centre of Smolyan was built in 1978–1984 (architects Stoycho Velkovski and Antoaneta Brambarova). In 1983 the gallery moved into the new building – according to the gallery’s history, seven exhibition halls with a total area of about 1,300 sq m; according to {slE("30")} and {slE("50")}, about 1,000 sq m. <span class="meta">{GALE}, {slE("30")}, {slE("50")}, {slE("20")}</span></p>
<h2>International plein-airs – 1981–1998</h2><p>“From 1981 the Art Gallery – Smolyan has organised traditional autumn international painting plein-airs. In the period 1981–1998, 18 plein-airs were held with 180 participants from 26 countries.” Each participant leaves at least two works in the collection. And in {slE("30")} (1986) he says that the plein-airs have been held for 5–6 years. <span class="meta">{GALE}, {slE("50")}, {slE("30")}</span></p>
<h2>35 years – 1999</h2><p>In his anniversary text about the gallery ({slE("87")}), Vulko Gaydarov writes: “Imperceptibly, 35 years have passed since the first exhibition, organised with a few dozen canvases.” According to the same text, the gallery’s foreign department holds more than 250 works, mainly from the international plein-air.</p>
<h2>The dates as presented by the archive</h2><table><tr><th>Source</th><th>What it confirms</th></tr>
<tr><td>{GALE}</td><td>1964 – founding of the gallery; in the list of directors: “Vulko Gaydarov – 1971 – 2003”</td></tr>
<tr><td>Personnel file excerpt (Municipality of Smolyan, provided by Art Gallery – Smolyan)</td><td><b>1 July 1964</b> – appointed curator, Fine Art Dept., Rhodope National Museum</td></tr>
<tr><td>{slE("71")} (1995), {slE("137")}</td><td>curator from 1964; director from 1971</td></tr>
<tr><td>SBH catalogue, 1987 ({slE("36")})</td><td>1973 – admitted as a member of the Union of Bulgarian Artists</td></tr>
</table>
<p>The archive presents Vulko Gaydarov as curator of the gallery from 1 July 1964 and director from 1971 to 2003; he has been a member of the Union of Bulgarian Artists since 1973.</p>
<h2>Works in the Gallery Collection &amp; Visual Archive</h2><p>The Art Gallery – Smolyan holds an extensive permanent collection of oils and watercolours by Vulko Gaydarov (1965–1991). <a class="btn" href="/en/paintings/smolyan-gallery/">Browse 41 works in the Smolyan Gallery collection →</a></p><p>Historical photographs, exhibition invitations, catalogues, and posters are in <a href="/en/archive-photos/">Archive photographs</a> and the Facebook album <a href="{FBA_}" target="_blank" rel="noopener">“Art Gallery – Smolyan”&nbsp;↗</a>.</p>
<h2 id="da-smolyan">Documents from the State Archives – Smolyan (22 folios)</h2><p>Digital copies from the <b>State Archives – Smolyan, Fund 1489 (“Art Gallery – Smolyan”), Inventory 1</b>: official letters and anniversary speeches by Vulko Gaydarov (Archival Units 8 and 15). The pencil manuscript draft for the 35th anniversary (AU 8, fols. 18–27) is presented as images with brief legible notes rather than a full transcription. Click any folio to view it at large size.</p></div><div class="arhg">'''+''.join(arhfig(k,c,a,lazy=True,grp='da-gal') for k,c,a in [
('da-f1489-ae8-l1','<b>Letter to the State Commission for Fine and Applied Arts, 11 Jan. 1989</b> – commissioning Prof. Dimitar Serezliev for the gallery’s anniversary plaque, poster, and badges. Signed: V. Gaydarov. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 8, fol. 1.</i>','Letter of 11 January 1989 signed V. Gaydarov – State Archives – Smolyan, f. 1489, inv. 1, AU 8, fol. 1'),
('da-f1489-ae8-l8','<b>25th Anniversary text on the gallery (1989, p. 1)</b> – typescript: first exhibition May 1964 at “Hr. Botev” community centre (~35 works), collection over 1,500 works. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 8, fol. 8.</i>','Typescript text on the 25th anniversary of Art Gallery – Smolyan, p. 1 – State Archives – Smolyan, f. 1489, inv. 1, AU 8, fol. 8'),
('da-f1489-ae8-l9','<b>25th Anniversary text (p. 2)</b> – international plein-airs from 1981, new building 1983 (~1,000 sq m), “Rodopa ’83” exhibition (over 600 works, over 50,000 visitors), exhibitions 1984–1988. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 8, fol. 9.</i>','Typescript text on the 25th anniversary of Art Gallery – Smolyan, p. 2 – State Archives – Smolyan, f. 1489, inv. 1, AU 8, fol. 9'),
('da-f1489-ae8-l10','<b>25th Anniversary text (p. 3, end)</b> – touring exhibitions in Sofia, Plovdiv, Stara Zagora, and Pazardzhik. Signed: “Vulko Gaydarov – Director of Art Gallery – Smolyan”. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 8, fol. 10.</i>','Typescript text on the 25th anniversary of Art Gallery – Smolyan, p. 3 – State Archives – Smolyan, f. 1489, inv. 1, AU 8, fol. 10'),
('da-f1489-ae8-l14','<b>Letter to Mayor Kostadin Chatalbashev (1999)</b> – 35th anniversary programme (roof repair, 18th International Plein-Air “Smolyan ’99”, catalogue, etc.). Signed: V. Gaydarov. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 8, fol. 14.</i>','Letter to the Mayor of Smolyan with 35th anniversary programme, 1999 – State Archives – Smolyan, f. 1489, inv. 1, AU 8, fol. 14'),
('da-f1489-ae8-l15','<b>Letter to Minister of Culture Emma Moskova, 26 Nov. 1999</b> – marking the 35th anniversary (~2,000 works, 1,000 sq m exhibition space; requesting a computer for the gallery). Signed: V. Gaydarov. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 8, fol. 15.</i>','Letter of 26 November 1999 to Minister Emma Moskova – State Archives – Smolyan, f. 1489, inv. 1, AU 8, fol. 15'),
('da-f1489-ae8-l18','<b>Manuscript draft (pencil, p. 1/10)</b> – 35th anniversary speech (1999), addressed to Minister Moskova, the Mayor, and colleagues. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 8, fol. 18.</i>','Pencil manuscript draft of 35th anniversary speech, p. 1 – State Archives – Smolyan, f. 1489, inv. 1, AU 8, fol. 18'),
('da-f1489-ae8-l19','<b>Manuscript draft (p. 2/10)</b> – 1964 (first gallery exhibition) and 1965 (first exhibition of the Smolyan Artists’ Society). <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 8, fol. 19.</i>','Pencil manuscript draft of 35th anniversary speech, p. 2 – State Archives – Smolyan, f. 1489, inv. 1, AU 8, fol. 19'),
('da-f1489-ae8-l20','<b>Manuscript draft (p. 3/10)</b> – Bulgarian classics in the collection: Vladimir Dimitrov – the Master, Boris Denev, Zlatyu Boyadzhiev, Vasil Barakov, David Peretz, Nenko Balkanski, and others. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 8, fol. 20.</i>','Pencil manuscript draft of 35th anniversary speech, p. 3 – State Archives – Smolyan, f. 1489, inv. 1, AU 8, fol. 20'),
('da-f1489-ae8-l21','<b>Manuscript draft (p. 4/10)</b> – Bulgarian and Rhodope artists in the collection (left edge partially cropped in scan). <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 8, fol. 21.</i>','Pencil manuscript draft of 35th anniversary speech, p. 4 – State Archives – Smolyan, f. 1489, inv. 1, AU 8, fol. 21'),
('da-f1489-ae8-l22','<b>Manuscript draft (p. 5/10)</b> – Orpheus collection; international plein-airs (17 years – 175 participants from 25 countries, 384 works). <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 8, fol. 22.</i>','Pencil manuscript draft of 35th anniversary speech, p. 5 – State Archives – Smolyan, f. 1489, inv. 1, AU 8, fol. 22'),
('da-f1489-ae8-l23','<b>Manuscript draft (p. 6/10)</b> – collection of nearly 2,000 works; gallery specialists (working sheet with crossings-out). <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 8, fol. 23.</i>','Pencil manuscript draft of 35th anniversary speech, p. 6 – State Archives – Smolyan, f. 1489, inv. 1, AU 8, fol. 23'),
('da-f1489-ae8-l24','<b>Manuscript draft (p. 7/10)</b> – “hundreds” of exhibitions and hundreds of thousands of visitors over the years (working sheet with crossings-out). <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 8, fol. 24.</i>','Pencil manuscript draft of 35th anniversary speech, p. 7 – State Archives – Smolyan, f. 1489, inv. 1, AU 8, fol. 24'),
('da-f1489-ae8-l25','<b>Manuscript draft (p. 8/10)</b> – tribute to deceased colleagues (among the legible names: Assoc. Prof. Nikola Gelov, Petar Staykov). <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 8, fol. 25.</i>','Pencil manuscript draft of 35th anniversary speech, p. 8 – State Archives – Smolyan, f. 1489, inv. 1, AU 8, fol. 25'),
('da-f1489-ae8-l26','<b>Manuscript draft (p. 9/10)</b> – thanks to the Ministry of Culture, Minister Moskova, and regional/municipal authorities. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 8, fol. 26.</i>','Pencil manuscript draft of 35th anniversary speech, p. 9 – State Archives – Smolyan, f. 1489, inv. 1, AU 8, fol. 26'),
('da-f1489-ae8-l27','<b>Manuscript draft (p. 10/10, end)</b> – thanks to Georgi Mihovski for the catalogue and roof repair. Signed: “V. Gaydarov”. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 8, fol. 27.</i>','Pencil manuscript draft of 35th anniversary speech, p. 10 signed V. Gaydarov – State Archives – Smolyan, f. 1489, inv. 1, AU 8, fol. 27'),
('da-f1489-ae15-l1','<b>Exhibition opening speech (April 1976, p. 1)</b> – typescript with handwritten note “IV, 1976”: gallery founded in 1964 with a few dozen canvases, collection nearly 400 works. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 15, fol. 1.</i>','Typescript speech by Vulko Gaydarov, April 1976, p. 1 – State Archives – Smolyan, f. 1489, inv. 1, AU 15, fol. 1'),
('da-f1489-ae15-l2','<b>Exhibition opening speech (April 1976, p. 2, end)</b> – touring exhibition in the twin district of Ústí nad Labem (Czechoslovakia), Duchcov Castle (8,000 visitors). Signed: “V. Gaydarov”. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 15, fol. 2.</i>','Typescript speech by Vulko Gaydarov, April 1976, p. 2 – State Archives – Smolyan, f. 1489, inv. 1, AU 15, fol. 2'),
('da-f1489-ae15-l4','<b>Speech at the opening of the Momchilovtsi art collection (p. 1, undated)</b> – “Almost all works in the collection are gifts from artists and institutions.” <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 15, fol. 4.</i>','Typescript speech by Vulko Gaydarov for Momchilovtsi art collection, p. 1 – State Archives – Smolyan, f. 1489, inv. 1, AU 15, fol. 4'),
('da-f1489-ae15-l5','<b>Speech for the Momchilovtsi art collection (p. 2, undated)</b> – agreement with the Union of Bulgarian Artists and the five-yearly “Rodopa” exhibitions. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 15, fol. 5.</i>','Typescript speech by Vulko Gaydarov for Momchilovtsi art collection, p. 2 – State Archives – Smolyan, f. 1489, inv. 1, AU 15, fol. 5'),
('da-f1489-ae15-l6','<b>Speech for the Momchilovtsi art collection (p. 3, undated)</b> – collection of over 800 works, new building, featured artists (Mrkvička, Zlatyu Boyadzhiev, David Peretz, Vasil Barakov, Iliya Petrov, Bencho Obreshkov). <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 15, fol. 6.</i>','Typescript speech by Vulko Gaydarov for Momchilovtsi art collection, p. 3 – State Archives – Smolyan, f. 1489, inv. 1, AU 15, fol. 6'),
('da-f1489-ae15-l7','<b>Speech for the Momchilovtsi art collection (p. 4, end, undated)</b> – closing reflection on suffering as a creative force. Signed: “Vulko Gaydarov”. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 15, fol. 7.</i>','Typescript speech by Vulko Gaydarov for Momchilovtsi art collection, p. 4 – State Archives – Smolyan, f. 1489, inv. 1, AU 15, fol. 7'),
])+f'''</div><div class="text prose">
<h2>Related publications</h2><p>{" · ".join(slE(x) for x in ("16","20","29","30","31","50","86"))} · <a href="/en/timeline/">Timeline</a></p></div>'''
write('/en/smolyan-gallery/',en_shell('/en/smolyan-gallery/','Art Gallery – Smolyan and Vulko Gaydarov (1964–2003)','History of the Art Gallery in Smolyan and Vulko Gaydarov’s role: founding 1964, curator from 1964, director 1971–2003, international plein-airs 1981–1998 – with sources.',sm_en,ld=[crumbs_en(('Home','/en/'),('Art Gallery – Smolyan','/en/smolyan-gallery/'))],active='/en/smolyan-gallery/'),[],lastmod=src_lastmod('build_en.py'))

# ---------- EN exhibitions & 90th anniversary 2027 ----------
DSOLO_EN=[
('1969','Smolyan, Art Gallery',slE("2")),
('1980','Sofia, 6 Ruski Blvd (January–February)',slE("8")+', '+slE("15")),
('1980','Smolyan, District Art Gallery (“Second solo exhibition”)',slE("12")),
('1980','Devin, “Hidrostroy” Hall (28 March)',slE("14")),
('1983','Smolyan, House of Cultural Workers (“Third solo”) · Zlatograd',slE("21")+', '+slE("27")),
('1986','Smolyan (Art Gallery) & Stara Zagora (Art Gallery); Madan (watercolours, June)',slE("32")+', '+slE("120")),
('1986','Smolyan, District Art Gallery – “Watercolour” (July–August)',slE("34")),
('1987','Sofia, 125 Rakovski St (June) · Smolyan, District Art Gallery (July)',slE("36")+', '+slE("44")),
('1988','Pazardzhik, Art Gallery · Paphos (Cyprus), “Kyklos” gallery',slE("46")+', '+slE("48")),
('1990','Smolyan, House of Cultural Workers (“Eighth exhibition” / “Insomnias” cycle)',slE("53")+', '+slE("54")),
('1991','Getafe (near Madrid) & Madrid, Spain',slE("56")+', '+slE("60")),
('1993','Sofia, DNA building (July)',slE("64")),
('1994','Plovdiv, State Art Gallery',slE("66")),
('1995','Sofia, “Lessedra” gallery (May)',slE("68")),
('1997','Smolyan, 60th-birthday jubilee exhibition (November–December)',slE("80_1")+', '+slE("81")),
('1998','Sofia, Union of Bulgarian Artists, 6 Shipka St · “Tatiart” · “Dissonance” gallery',slE("82")+', '+slE("84")+', '+slE("120")),
('1999','Larnaca (“Kypriaki Gonia” gallery), Cyprus',slE("120")+', '+slE("88")),
('2000','Paphos (Cyprus), “Kypriaki Gonia” gallery (30 watercolours) · Plovdiv, “Dyakov” gallery',slE("88")+', '+slE("100")),
('2001','Smolyan, “Petar Staykov” hall (February) · Sofia, “Aleksandar” gallery (May) · Plovdiv, City Gallery (November)',slE("92")+', '+slE("95")+', '+slE("100")),
('2003','Sofia, “Apollo and Mercury” gallery',slE("120")),
('2005','Sofia (National Assembly) · Plovdiv (“Romfeya”) · Devin (Orfey spa hotel)',slE("103")+', '+flE("fam-2005-katalog-orfey","2005 catalogue")),
('2006','Sofia, “MAXIM” gallery (February) · Smolyan, “Petar Staykov” hall (March–April)',flE("fam-2006-duma-maxim","Duma 2006")+', '+slE("106")),
('2007','Smolyan, Art Gallery (70th-birthday jubilee) · Devin, Town Gallery',slE("111")+', '+flE("fam-2008-katalog-tekstove","2008 catalogue")),
('2008','Sofia, National Centre for Fine Arts, 6 Shipka St',flE("fam-2008-katalog-tekstove","2008 catalogue"))
]
DGRP_EN=[
('1974','Czechoslovakia – representative exhibition of Bulgarian art',slE("120")),
('1975','Poland – representative exhibition of Bulgarian art',slE("120")),
('1980','Targovishte – “Nikola Marinov” International Watercolour Plein-Air',flE("fam-1980-ralcheva-zhivopisen-svyat","1980 publication")),
('1985','Germany – representative exhibition of Bulgarian art',slE("120")),
('1990','England and Greece – representative exhibitions',slE("120")),
('1991','London, Olympia – “Art ’91” International Contemporary Art Fair (John Campbell Gallery)',slE("57")),
('1992','Spain – representative exhibition of Bulgarian art',slE("120")),
('1993','Tokyo, Japan – “50 Bulgarian Artists”',slE("120")),
('1998','Montana – national painting plein-air',slE("86"))
]
exb_en=f'''<h1>Exhibitions &amp; 2027 Jubilee</h1>
<section class="jubilee" id="jubilee-2027"><span class="kick">Upcoming 90th Anniversary · 27 January 2027</span><h2>90th Birth Anniversary of Vulko Gaydarov (1937–2009)</h2><p>27 January 2027 marks the 90th anniversary of the birth of Vulko Gaydarov. This digital archive brings together his preserved paintings, press coverage from {min(YRS)} to {max(YRS)}, and documentary films ahead of the anniversary year. Curators, galleries, researchers, and collectors are warmly invited to write to <a href="mailto:{EMAIL}">{EMAIL}</a> regarding commemorative initiatives, exhibition loans, or archival documentation.</p><a class="btn" href="/en/paintings/">Browse {NP} paintings</a><a class="btn alt" href="mailto:{EMAIL}?subject={urllib.parse.quote('2027 Jubilee Inquiry – Vulko Gaydarov')}">Email the archive</a><a class="btn alt" href="/en/about/#contact">Contact details</a></section>
<div class="text prose">
<h2>Solo Exhibitions (1969–2008)</h2>
<p class="meta">This list brings together documented solo exhibitions from press reviews and catalogues. Where sources differ on venues or numbering, both versions are preserved in the <a href="/en/timeline/">timeline</a>.</p>
<ul class="exh-list">'''+''.join(f'<li><b><a href="/en/timeline/#y{y}">{y}</a></b><span>{E(t)} <span class="meta">({src})</span></span></li>' for y,t,src in DSOLO_EN)+'''</ul>
<h2>Representative &amp; International Exhibitions</h2>
<ul class="exh-list">'''+''.join(f'<li><b><a href="/en/timeline/#y{y}">{y}</a></b><span>{E(t)} <span class="meta">({src})</span></span></li>' for y,t,src in DGRP_EN)+'''</ul>
<h2>Museum &amp; Private Collections</h2>
<p>According to press sources (No. 120), works by Vulko Gaydarov are held in the National Art Gallery in Sofia, the municipal art galleries of Smolyan, Plovdiv, Stara Zagora, Pazardzhik and Kyustendil, and in private collections in Bulgaria, the United Kingdom, the Netherlands, Cyprus, the United States, Japan and Germany.</p>
</div>'''
write('/en/exhibitions/',en_shell('/en/exhibitions/','Exhibitions & 2027 Jubilee – Vulko Gaydarov','Solo and international exhibitions of Vulko Gaydarov (1969–2008), museum collections, and the upcoming 90th anniversary of his birth (27 January 2027).',exb_en,og='/img/og/home.jpg',ld=[crumbs_en(('Home','/en/'),('Exhibitions','/en/exhibitions/'))],active='/en/exhibitions/'),[],lastmod=src_lastmod('build_en.py'))

# ---------- EN films ----------
fce='';flde=[crumbs_en(('Home','/en/'),('Films','/en/films/'))]
for y,b,u in FILMS:
    vid=u.rsplit('/',1)[1];fd=FILMD[vid];fe=EN.FILMS_EN.get(vid)
    if not fe:MISSING.append('film '+vid);continue
    fce+=f'<article class="film"><div class="meta">{y} · duration {fdur(fd["dur"])}</div><h2>{E(fe["title"])}</h2><div class="ytw"><a class="yt" href="{u}" data-yt="{vid}" data-title="{E(fe["title"])}" target="_blank" rel="noopener"><img src="{imgv("/img/films/"+vid+".webp")}" width="480" height="270" alt="Still from the video {E(_qen(fe["title"]))}" loading="lazy" decoding="async"><span class="play" aria-hidden="true">▶</span><span class="sr">Play the video (YouTube, no cookies until you click)</span></a></div><p>{E(fe["desc"])}</p><p class="meta">{E(fe["line"])} · <a href="{u}" target="_blank" rel="noopener">Open on YouTube&nbsp;↗</a></p></article>'
    flde.append({"@context":"https://schema.org","@type":"VideoObject","name":fe["title"],"description":fe["desc"],"thumbnailUrl":SITE+imgv(f'/img/films/{vid}.webp'),"uploadDate":fd["up"]+"T00:00:00+03:00","duration":f'PT{fd["dur"]//60}M{fd["dur"]%60}S',"embedUrl":f'https://www.youtube-nocookie.com/embed/{vid}',"about":{"@id":PERSON_ID}})
fbe='<h1>Films</h1><p class="sub">The video loads from YouTube (youtube-nocookie.com) only after you click the picture.</p><div class="films">'+fce+'</div>'
write('/en/films/',en_shell('/en/films/','Films about Vulko Gaydarov – documentary and interview','“Rhodope Mountain and the Painter” (2006) and a conversation with Vulko Gaydarov in his studio in Smolyan – TV Evrocom Bulgaria, 2008.',fbe,ld=flde,active='/en/films/'),[],lastmod=src_lastmod('build_en.py'))

# ---------- EN about & contact ----------
abe=f'''<h1>About the Archive</h1><p class="sub">An independent, non-commercial digital archive of the work of Bulgarian painter Vulko Gaydarov (1937–2009), maintained by his family in cooperation with the cultural institutions of Smolyan.</p>
<section class="about-sec">
  <h2>Sources &amp; Institutional Partners</h2>
  <div class="partner-grid">
    <article class="partner-card">
      <span class="kick">Collection &amp; History</span>
      <h3>Art Gallery – Smolyan</h3>
      <p>Provides records for {len([a for a in PAINTINGS if a.get("collection")=="hg-smolyan"])} works in the permanent collection, archival photographs, invitations, posters, and documentation covering 1964–2003.</p>
      <p class="partner-links"><a href="/en/paintings/smolyan-gallery/">Collection works →</a> · <a href="/en/smolyan-gallery/">History →</a> · <a href="https://artgallery-smolyan.com/istoriya/" target="_blank" rel="noopener">Official website&nbsp;↗</a></p>
    </article>
    <article class="partner-card">
      <span class="kick">Press &amp; Bibliography</span>
      <h3>Regional Library “Nikolay Vranchev” – Smolyan</h3>
      <p>Scanned newspapers, magazines, and catalogues under bibliographic reference No. 37/2026 “The Painter Vulko Gaydarov” ({RANGE}).</p>
      <p class="partner-links"><a href="/en/press/">Press ({len(items)} items) →</a> · <a href="https://librarysm.com/" target="_blank" rel="noopener">Official website&nbsp;↗</a></p>
    </article>
    <article class="partner-card">
      <span class="kick">Archival Records</span>
      <h3>State Archives – Smolyan</h3>
      <p>Digital copies of official letters, catalogues, invitations, and anniversary speeches from Funds 1489 and 1528.</p>
      <p class="partner-links"><a href="/en/smolyan-gallery/#da-smolyan">22 documents (f. 1489) →</a> · <a href="/en/archive-photos/#arh-da">Archive photos →</a> · <a href="https://archives.government.bg/57-%D0%A1%D0%BC%D0%BE%D0%BB%D1%8F%D0%BD" target="_blank" rel="noopener">Official website&nbsp;↗</a></p>
    </article>
  </div>
  <p class="meta" style="margin-top:10px">Most paintings and personal photographs come from the family archive. “Melnik Rocks” comes from a listing on Bazar.bg (private property), November 2026.</p>
</section>
<section class="mcp-callout" aria-label="MCP access">
  <div>
    <span class="kick">Open Data · Read-only API</span>
    <h2>MCP Access for AI Agents &amp; Researchers</h2>
    <p>The catalogue ({NP} works), biography, chronology, and 2027 anniversary details are accessible with no registration or API keys via the Model Context Protocol (Streamable HTTP).</p>
    <p class="mcp-url"><code>https://mcp.vulkogaydarov.art/mcp</code></p>
  </div>
  <a class="btn" href="/en/mcp/">MCP Documentation →</a>
</section>
<div class="text prose about-compact">
  <h2>Methodology &amp; Notes</h2>
  <details class="about-det"><summary>How to read the texts</summary><p>Each text is accompanied by the scanned pages at large size. All {len(items)} press items have been transcribed and checked against the scans; in case of doubt, the original scan remains authoritative. Full texts are available in English translation on this section; each page links back to the Bulgarian original.</p></details>
  <details class="about-det"><summary>A note on dates and positions</summary><p>Vulko Gaydarov died on 7 February 2009 in Sofia; the funeral was on 9 February in Devin. {SBH_EN} At the Art Gallery – Smolyan he worked from its founding in 1964 — appointed curator on 1 July 1964 (per the Municipality of Smolyan personnel file excerpt) and director from 1971 until 22 September 2003. The sources are collected under 1964 in the <a href="/en/timeline/#y1964">timeline</a> and on the <a href="/en/smolyan-gallery/">Smolyan Art Gallery</a> page. <b>Original paintings are not for sale</b>; the <a href="/en/prints/">Museum Prints</a> page lists only limited numbered reproductions supporting the archive.</p></details>
  <h2>Archive Sections</h2>
  <ul>
    <li><a href="/en/paintings/">Paintings</a> ({NP} works) and <a href="/en/archive-photos/">Archive photographs</a></li>
    <li><a href="/en/biography/">Biography</a> · <a href="/en/timeline/">Timeline 1937–2009</a> · <a href="/en/exhibitions/">Exhibitions &amp; 2027 Jubilee</a></li>
    <li><a href="/en/press/">Press ({len(items)} items)</a> · <a href="/en/critics/">Critics</a> · <a href="/en/films/">Films</a></li>
    <li><a href="/en/awards/">Awards</a> · <a href="/en/collection/">From Vulko’s Collection</a></li>
  </ul>
</div>
<section class="collectors-call" id="contact" aria-label="Contact and contributions">
  <div>
    <span class="kick">Contact &amp; Contributing to the Archive</span>
    <p>Own a painting, exhibition photo, catalogue, or recollection, or preparing a study or exhibition? Write directly to <a href="mailto:{EMAIL}"><b>{EMAIL}</b></a> or use the form on the Contact page.</p>
  </div>
  <div class="jub-acts"><button type="button" class="btn alt" data-copy="{EMAIL}">Copy email</button><a class="btn" href="/en/contact/">Contact &amp; form →</a></div>
</section>'''
write('/en/about/',en_shell('/en/about/','About the archive – Vulko Gaydarov','The Vulko Gaydarov archive: institutional partners (Art Gallery – Smolyan, Regional Library “Nikolay Vranchev”, State Archives – Smolyan), MCP access, and methodology.',abe,ld=[crumbs_en(('Home','/en/'),('About','/en/about/'))],active='/en/about/'),[],lastmod=src_lastmod('build_en.py'))

# ---------- EN contact page ----------
contact_en=f'''<h1>Contact &amp; Contribute</h1><p class="sub">For research inquiries, media requests ahead of the 90th anniversary (27 January 2027), or adding a work from a private collection to the catalogue.</p>
<div class="contact-grid">
  <form class="contact-form" data-contact-form data-email="{EMAIL}" aria-label="Contact form">
    <div class="cf-row">
      <label for="cf-name">Name *</label>
      <input id="cf-name" name="name" type="text" required autocomplete="name" placeholder="Your name">
    </div>
    <div class="cf-row">
      <label for="cf-email">Email *</label>
      <input id="cf-email" name="email" type="email" required autocomplete="email" placeholder="name@example.com">
    </div>
    <div class="cf-row">
      <label for="cf-topic">Topic</label>
      <select id="cf-topic" name="topic">
        <option value="Painting in a private collection">Painting in a private collection</option>
        <option value="Research / archival document">Research / archival document</option>
        <option value="2027 Jubilee / exhibition / media">2027 Jubilee / exhibition / media</option>
        <option value="Museum print / support">Museum print / support</option>
        <option value="Other inquiry">Other inquiry</option>
      </select>
    </div>
    <div class="cf-row">
      <label for="cf-msg">Message *</label>
      <textarea id="cf-msg" name="message" rows="5" required placeholder="Describe the painting (dimensions, year, inscription on the back) or your inquiry…"></textarea>
    </div>
    <div class="cf-acts">
      <button type="submit" class="btn">Open in email app →</button>
      <button type="button" class="btn alt" data-cf-copy>Copy message</button>
    </div>
    <p class="meta cf-note">This form works locally with no third-party tracking: submitting prepares a message in your email app (or copy the formatted text for webmail).</p>
    <p class="meta cf-status" id="cf-status" role="status" aria-live="polite"></p>
  </form>
  <aside class="contact-side">
    <div class="contact-box">
      <span class="kick">Direct Email</span>
      <p class="cf-mail"><a href="mailto:{EMAIL}"><b>{EMAIL}</b></a></p>
      <button type="button" class="btn alt" data-copy="{EMAIL}">Copy email</button>
    </div>
    <div class="contact-box">
      <span class="kick">Contributing from a Private Collection</span>
      <p>If you own a painting by Vulko Gaydarov, an exhibition photograph, catalogue, or recollection, please share a photo and details (dimensions, year, inscriptions on the back). Additions are credited explicitly or kept anonymous at your request.</p>
    </div>
    <div class="contact-box">
      <span class="kick">Official Channels</span>
      <p><a href="{FB_URL}" target="_blank" rel="noopener">Facebook (vulkoart)&nbsp;↗</a><br><a href="{IG_URL}" target="_blank" rel="noopener">Instagram (@art_vulko)&nbsp;↗</a><br><a href="{YT_URL}" target="_blank" rel="noopener">YouTube&nbsp;↗</a></p>
      <p class="meta" style="margin-top:8px">See also: <a href="/en/about/">About the archive &amp; partners →</a></p>
    </div>
  </aside>
</div>'''
contact_ld_en={"@context":"https://schema.org","@type":"ContactPage","name":"Contact & Contribute – Vulko Gaydarov Archive","url":SITE+"/en/contact/","inLanguage":"en","about":{"@id":PERSON_ID}}
write('/en/contact/',en_shell('/en/contact/','Contact & Contribute – Vulko Gaydarov','Contact the Vulko Gaydarov Archive for research, media inquiries, the 2027 90th anniversary, or contributing a work from a private collection.',contact_en,og='/img/og/home.jpg',ld=[contact_ld_en,crumbs_en(('Home','/en/'),('Contact','/en/contact/'))],active='/en/contact/'),[],lastmod=src_lastmod('build_en.py'))

# ---------- EN archive photos ----------
ARH_EN=[('haiduti-1969','<b>“Haiduks”</b> <span lang="bg">(„Хайдути“)</span>, 1969. Figure composition. It survives only in this black-and-white photograph from the family archive; technique and size are unknown.','“Haiduks”, a composition by Vulko Gaydarov, 1969 – black-and-white photograph from the family archive'),
('haiduti-1969-grab','The back of the photograph: <span lang="bg">„Композиция „Хайдути“ В. Гайдаров 1969 г.“</span> (“Composition ‘Haiduks’ V. Gaydarov 1969”). The numbers added in pen and pencil have not been read as a date and are not used.','The back of the photograph, inscribed “Composition ‘Haiduks’ V. Gaydarov 1969”'),
('vulko-pred-kompoziciya','Vulko Gaydarov, brush in hand, in front of a large figure composition with haiduks. Photograph from the family archive; the year is not recorded, and it has not been established whether this is the same composition.','Vulko Gaydarov, brush in hand, in front of a figure composition with haiduks – photograph from the family archive'),
('hg-old-gallery','<b>Exhibition at the old gallery – Smolyan.</b> Vulko Gaydarov reading opening remarks. Source: Art Gallery – Smolyan.','Vulko Gaydarov speaking at an exhibition opening in the old Art Gallery – Smolyan'),
('hg-opening-group','Vulko Gaydarov (second from left) at an exhibition opening at the Art Gallery – Smolyan. Source: Art Gallery – Smolyan.','Vulko Gaydarov at an exhibition opening in the Art Gallery – Smolyan'),
('hg-opening-students','Vulko Gaydarov speaking with students in the exhibition hall. Source: Art Gallery – Smolyan.','Vulko Gaydarov speaking with students at the Art Gallery – Smolyan'),
('hg-invite-1987','<b>Solo exhibition invitation</b> – Painting by Vulko Gaydarov, opening 31 July 1987, 18:00, District Art Gallery – Smolyan. Source: Art Gallery – Smolyan.','Invitation to solo painting exhibition by Vulko Gaydarov, 31 July 1987, Smolyan'),
('hg-poster-2006-a','<b>Exhibition poster (variant I)</b> – Painting exhibition, Vulko Gaydarov, 28 March – 14 April 2006, “Petar Staykov” Hall, Smolyan. Source: Art Gallery – Smolyan.','Poster for Vulko Gaydarov solo painting exhibition, 28 March – 14 April 2006, Smolyan'),
('hg-poster-2006-b','<b>Exhibition poster (variant II)</b> – Painting exhibition, Vulko Gaydarov, 28 March – 14 April 2006, “Petar Staykov” Hall, Smolyan. Source: Art Gallery – Smolyan.','Second poster for Vulko Gaydarov solo painting exhibition, 28 March – 14 April 2006, Smolyan'),
('hg-poster-2017','<b>Jubilee poster “80th Anniversary of the Artist’s Birth”</b> – opening 9 November 2017, Hall 6, Art Gallery – Smolyan. Source: Art Gallery – Smolyan.','Poster for the 80th Anniversary exhibition of Vulko Gaydarov, 9 November 2017, Art Gallery – Smolyan'),
('hg-smolyan-suzdal-broshura','<b>District Art Gallery – Smolyan leaflet</b> featuring “Suzdal” (<a href="/en/paintings/0270/">No. 0270</a>) and a German text signed by Vulko Gaydarov. Source: Nikolai Vranchev Regional Library – Smolyan.','Smolyan District Art Gallery leaflet featuring Suzdal and text by Vulko Gaydarov'),
('da-f1489-ae17-l1-1','<b>Catalogue “RODOPA ’83” (cover)</b> – 5th General Art Exhibition. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 17, fol. 1.</i>','Cover of the 5th General Art Exhibition “RODOPA ’83” catalogue – State Archives – Smolyan, f. 1489, inv. 1, AU 17, fol. 1'),
('da-f1489-ae17-l1-2','<b>Catalogue “RODOPA ’83” (title page)</b> – 5th General Art Exhibition, opening 15 July 1983, District Art Gallery – Smolyan. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 17, fol. 1.</i>','Title page of “RODOPA ’83” catalogue, 15 July 1983 – State Archives – Smolyan, f. 1489, inv. 1, AU 17, fol. 1'),
('da-f1489-ae17-l1-3','<b>Jury of “RODOPA ’83”</b> – chaired by Prof. Svetlin Rusev; Vulko Gaydarov as jury member. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 17, fol. 1.</i>','Jury of “RODOPA ’83” including Vulko Gaydarov – State Archives – Smolyan, f. 1489, inv. 1, AU 17, fol. 1'),
('da-f1489-ae17-l1-4','<b>Catalogue “RODOPA ’83”, p. 7</b> – Vulko Gaydarov: “Winter in Smolyan”, “Rhodope Landscape”, “Rhodope Girl”. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 17, fol. 1.</i>','“RODOPA ’83” catalogue, p. 7 listing Vulko Gaydarov’s works – State Archives – Smolyan, f. 1489, inv. 1, AU 17, fol. 1'),
('da-f1489-ae17-l1-5','<b>Catalogue “RODOPA ’83”</b> – additional catalogue page. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 17, fol. 1.</i>','Additional page from “RODOPA ’83” catalogue – State Archives – Smolyan, f. 1489, inv. 1, AU 17, fol. 1'),
('da-f1489-ae17-l6','<b>Invitation: 4th International Plein-Air “Smolyan ’84”</b> – 20 October 1984, 18:00. Participant No. 4: Vulko Gaydarov (Bulgaria) among 16 painters. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 17, fol. 6.</i>','Invitation to 4th International Plein-Air “Smolyan ’84” exhibition, 20 October 1984 – State Archives – Smolyan, f. 1489, inv. 1, AU 17, fol. 6'),
('da-f1489-ae17-l21','<b>Catalogue “Selected Works” of District Art Gallery – Smolyan</b> – cover and list of paintings Nos. 35–60 and sculptures Nos. 1–9. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 17, fol. 21.</i>','Catalogue “Selected Works” of District Art Gallery – Smolyan, cover – State Archives – Smolyan, f. 1489, inv. 1, AU 17, fol. 21'),
('da-f1489-ae17-l22','<b>Catalogue “Selected Works” of District Art Gallery – Smolyan</b> – introduction (gallery founded 1964, new building 1983, 1,000 sq m) and paintings Nos. 1–34, incl. No. 17 Vulko Gaydarov – “Suzdal” (oil on canvas, 100×100). <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 17, fol. 22.</i>','Catalogue “Selected Works” of District Art Gallery – Smolyan, intro and list – State Archives – Smolyan, f. 1489, inv. 1, AU 17, fol. 22'),
('da-f1489-ae30-l1','<b>Leaflet / catalogue sheet “Winter in Smolyan”</b> – District Art Gallery – Smolyan, colour reproduction of “Winter in Smolyan” (<a href="/en/paintings/9107/">No. 9107</a>), oil (price 0.25 BGN, No. 616086 A; undated). <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 30, fol. 1.</i>','Smolyan Gallery leaflet reproducing “Winter in Smolyan” by Vulko Gaydarov – State Archives – Smolyan, f. 1489, inv. 1, AU 30, fol. 1'),
('da-f1489-ae33-l2','<b>English-language poster “PAINTINGS BY VALKO GAIDAROV”</b> featuring a mountain landscape reproduction (undated and without venue on the poster). <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 33, fol. 2.</i>','Poster “PAINTINGS BY VALKO GAIDAROV” – State Archives – Smolyan, f. 1489, inv. 1, AU 33, fol. 2'),
('da-f1489-ae35-l4','<b>Warehouse receipt, 17 Nov. 1967</b> – supplier Union of Bulgarian Artists via Vulko Gaydarov (invoice No. 2023 of 12 Nov. 1967): 4 paintings acquired for the gallery, including “Female Portrait” by V. Gaydarov (300 BGN). <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 35, fol. 4.</i>','Warehouse receipt of 17 November 1967 for 4 paintings acquired via Vulko Gaydarov – State Archives – Smolyan, f. 1489, inv. 1, AU 35, fol. 4'),
('da-f1489-ae35-l5','<b>Warehouse receipt</b> (undated; supplier Vulko Gaydarov, invoice No. 697): “Poster for solo exhibition — 1964”. <i>State Archives – Smolyan, Fund 1489, Inv. 1, AU 35, fol. 5.</i>','Warehouse receipt for 1964 solo exhibition poster, supplier Vulko Gaydarov – State Archives – Smolyan, f. 1489, inv. 1, AU 35, fol. 5'),
('da-f1528-ae15-l53','<b>Speech by Vulko Gaydarov on Petar Staykov (p. 1)</b> – typescript, opening of a retrospective exhibition on 4 December 1996 at “Petar Staykov” Hall, Smolyan (34 works). <i>State Archives – Smolyan, Fund 1528, Inv. 1, AU 15, fol. 53.</i>','Typescript speech by Vulko Gaydarov on Petar Staykov, 4 December 1996, p. 1 – State Archives – Smolyan, f. 1528, inv. 1, AU 15, fol. 53'),
('da-f1528-ae15-l54','<b>Speech by Vulko Gaydarov on Petar Staykov (p. 2, end)</b> – typed signature block “Vulko Gaydarov / Director of Art Gallery / Smolyan”. <i>State Archives – Smolyan, Fund 1528, Inv. 1, AU 15, fol. 54.</i>','Typescript speech by Vulko Gaydarov on Petar Staykov, 4 December 1996, p. 2 – State Archives – Smolyan, f. 1528, inv. 1, AU 15, fol. 54')]
p396_arhf_en=(f'<figure class="arhf"><a class="pg" href="{ai(p396,"full")}" data-vz data-grp="arh" data-full="{ai(p396,"full")}" data-cap="Vulko Gaydarov – portrait photograph"><img src="{ai(p396,1000)}" width="{p396["w"]}" height="{p396["h"]}" alt="Photograph of the painter Vulko Gaydarov from the family archive" loading="lazy" decoding="async"></a><figcaption>Portrait photograph of Vulko Gaydarov. Family archive (<a href="/en/paintings/0396/">photo page</a>).</figcaption></figure>' if p396 else '')
_arh_groups_en=[('arh-fam','Family archive',[e for e in ARH_EN if not e[0].startswith(('hg-','da-'))]),('arh-hg','Art Gallery – Smolyan',[e for e in ARH_EN if e[0].startswith('hg-')]),('arh-da','State Archives – Smolyan',[e for e in ARH_EN if e[0].startswith('da-')])]
_arhnav_en='<nav class="jumps" aria-label="Groups by source">'+''.join(f'<a href="#{_gid}">{E(_gn)} ({len(_ge)+(1 if _gid=="arh-fam" and p396 else 0)})</a>' for _gid,_gn,_ge in _arh_groups_en if _ge)+'</nav>'
_arb_en=''
for _gid,_gn,_ge in _arh_groups_en:
    if not _ge:continue
    _arb_en+=f'<h2 id="{_gid}">{E(_gn)}</h2><div class="arhg">'+''.join(arhfig(k,c,a,lazy=True) for k,c,a in _ge)
    if _gid=='arh-fam':_arb_en+=p396_arhf_en
    _arb_en+='</div>'
are='<h1>Archive photographs, invitations &amp; posters</h1><p class="sub">Portrait photographs, exhibition invitations, catalogues, posters, and archival documents from the family archive, the Art Gallery – Smolyan, and the State Archives – Smolyan. Click any image to view it at large size.</p>'+_arhnav_en+_arb_en+'<p class="credit">Sources: <b>family archive</b>, <b>Art Gallery – Smolyan</b>, <b>State Archives – Smolyan</b>, and <b>Nikolai Vranchev Regional Library – Smolyan</b>. See also <a href="/en/smolyan-gallery/#da-smolyan">22 documents from the State Archives – Smolyan on the gallery’s history →</a></p>'
write('/en/archive-photos/',en_shell('/en/archive-photos/','Archive photographs – works by Vulko Gaydarov preserved only in photographs','Black-and-white photographs from the family archive of works by Vulko Gaydarov that are not otherwise preserved: the composition “Haiduks” (1969) and portrait photograph.',are,ld=[crumbs_en(('Home','/en/'),('Archive photographs','/en/archive-photos/'))],active='/en/archive-photos/'),[SITE+imgv('/img/arh/haiduti-1969-full.webp')],lastmod=src_lastmod('build_en.py'))

# ---------- EN from Vulko's collection ----------
KOLCAP_EN='<p><b>Vl. Rilski</b> <span lang="bg">(Вл. Рилски)</span>, an artist from Devin.</p><p>Landscape: houses with red roofs at the foot of a mountain slope, a wooden structure on posts and a bridge over a stony riverbed. Photograph of the framed painting.</p><p>Signed lower right: “Vl. Rilski” <span lang="bg">(„Вл. Рилски“)</span>. Title, year, technique and size are not known.</p><p><b>This work is not by Vulko Gaydarov</b> – it is from his collection.</p><p class="meta">Source: family archive</p>'
KOLALT_EN='Landscape with red-roofed houses below a mountain slope and a bridge over a stony riverbed – framed painting by Vl. Rilski from Vulko Gaydarov’s collection'
kole='<h1>From Vulko’s Collection</h1><p class="sub">Works by other artists that Vulko Gaydarov owned. They are not his own work and are not included in the gallery of his paintings.</p>'+kolfig(KOLCAP_EN,KOLALT_EN)+'<p class="more"><a href="/en/paintings/">Paintings by Vulko Gaydarov →</a></p>'
write('/en/collection/',en_shell('/en/collection/','From Vulko’s Collection – works by other artists','Works by other artists from Vulko Gaydarov’s collection: a landscape by Vl. Rilski, an artist from Devin. Family archive.',kole,og='/img/og/kol-rilski-1.jpg',ld=[crumbs_en(('Home','/en/'),('From Vulko’s Collection','/en/collection/'))],active='/en/collection/'),[SITE+imgv('/img/kol/rilski-1-full.webp')],lastmod=src_lastmod('build_en.py'))

# ---------- EN awards ----------
OTL_EN=[('05','Medal inscribed <b>“40 years”</b> and <b>“Socialist Bulgaria”</b> <span lang="bg">(„40 години“, „Социалистическа България“)</span>, with a ribbon in the national colours.','Medal inscribed “40 years” and “Socialist Bulgaria” with a tricolour ribbon, in its case'),
('06','Medal inscribed <b>“For achievements in artistic creation”</b> <span lang="bg">(„За постигнати успехи в художественото творчество“)</span>. Only this side was photographed.','Medal inscribed “For achievements in artistic creation”, in its case'),
('07','Medal inscribed <b>“District Council for Culture, Smolyan”</b> <span lang="bg">(„Окръжен съвет за култура Смолян“)</span>.','Medal inscribed “District Council for Culture, Smolyan”'),
('09','Medal inscribed <b>“District Council for Culture, Smolyan”</b> – a second example, in a pink case.','Medal inscribed “District Council for Culture, Smolyan” in a pink case'),
('12','Medal inscribed <b>“District Council for Art and Culture, Smolyan”</b> <span lang="bg">(„Окръжен съвет за изкуство и култура Смолян“)</span>.','Medal inscribed “District Council for Art and Culture, Smolyan”'),
('08','Medal <b>“1100 years since the death of Methodius 885–1985”</b> <span lang="bg">(„1100 години от смъртта на Методий 885–1985“)</span>, with the image of St Methodius.','Medal “1100 years since the death of Methodius 885–1985” with the image of St Methodius, in its case'),
('11','Medal <b>“Nikola Marinov 1879–1948”</b> <span lang="bg">(„Никола Маринов 1879–1948“)</span>.','Medal “Nikola Marinov 1879–1948” in a red case'),
('10','Gilt plaquette with an emblem and a green ribbon. The inscription is partly hidden by the ribbon and has not been read.','Gilt plaquette with an emblem and a green ribbon, in its case')]
ote='<h1>Awards</h1><p class="sub">Vulko Gaydarov’s awards according to the documents in the archive, and the medals and plaquettes preserved in the family archive. Each medal is named only by its inscription; a year is given only where it is documented.</p>'
ote+='<div class="text prose"><h2>According to the documents</h2><ul>'
ote+='<li><b>“Distinguished Worker” of the Committee for Culture</b> – 1974 · '+flE("fam-1985-harakteristika","service reference")+'</li>'
ote+='<li><b>Order of Saints Cyril and Methodius, 3rd class</b> – 1976 · '+slE("36")+' · '+slE("44_1")+' · '+flE("fam-1985-harakteristika","service reference")+'</li>'
ote+='<li><b>Award of the District Council for Culture for fine art</b> for 1982–1983 (together with Aleksandar Haytov) · '+slE("20")+'</li>'
ote+='<li><b>Order of Saints Cyril and Methodius, 1st class</b> – 1984 · '+slE("36")+' · '+slE("44_1")+' · '+flE("fam-1985-harakteristika","service reference")+'</li>'
ote+='<li><b>Medal “40 Years, 9.IX.1944”</b> – 1984 · '+flE("fam-1985-harakteristika","service reference")+'</li>'
ote+='<li><b>Order of the Red Banner of Labour</b> – 1987 · '+slE("44_1")+'</li>'
ote+='<li><b>Gold plaque of the Municipality of Smolyan</b> – 2007 · decision of the Municipal Council of 27 April 2007, presented on 24 May 2007 · '+slE('110')+', '+slE('111')+', '+slE('113')+'</li>'
ote+='<li><b>Honorary citizen of Devin</b> (posthumously) – 2012 · per reference No. 37/2026 (Nos. 130–132; not yet scanned)</li></ul>'
ote+='<h2>Medals and plaquettes in the family archive</h2><p>The years and occasions of the awards are not marked on them and are not given here.</p></div><div class="arhg">'+''.join(otlfig(k,c,a) for k,c,a in OTL_EN)+'</div>'
ote+='<p class="credit">Photographs: <b>family archive</b>.</p>'
write('/en/awards/',en_shell('/en/awards/','Awards – orders, medals and plaquettes of Vulko Gaydarov','Vulko Gaydarov’s awards according to the documents – the Order of Saints Cyril and Methodius (3rd and 1st class), the Order of the Red Banner of Labour, the medal “40 Years, 9.IX.1944” – and the medals in the family archive.',ote,og='/img/og/otlichiya.jpg',ld=[crumbs_en(('Home','/en/'),('Biography','/en/biography/'),('Awards','/en/awards/'))],active='/en/awards/'),[SITE+imgv('/img/otl/medal-08-full.webp')],lastmod=src_lastmod('data/otl-dims.json','build_en.py'))

# ---------- EN critics ----------
ce=f'<h1>Critics</h1><p class="sub">Assessments of Vulko Gaydarov’s work – verbatim quotations from signed texts in the press, transcribed and checked against the scans from the {LIB_EN}. Each quotation links to the full text in English translation and the scan on the press page.</p>'
ce+=f'<section class="crit-first" id="bozhkov"><h2>Prof. Dr Atanas Bozhkov</h2>{keyquote_en()}'
bq=[q for q in KQ if q['author']==BOZ]
for q in sorted(bq,key=lambda q:datekey(byid[q['id']])):
    if q['id'] in ('rb-smolyan-46','rb-smolyan-46_1'):continue
    it=byid[q['id']];te_=next((v for (i_,p_),v in EN.KQ_EN.items() if i_==q['id'] and q['quote'].startswith(p_)),None)
    if te_:ce+=f'<blockquote>“{E(te_)}”</blockquote><p class="meta">English translation · original: <span lang="bg">„{E(q["quote"])}“</span><br>{E(pub_en(it))} · <a href="/en/press/{it["id"]}/">{E(press_title_en(it))}</a></p>'
ce+='<h3>Document from the family archive</h3><p><a href="/en/press/fam-1988-bozhkov-slovo-pazardzhik/"><b>“Address at the opening of the solo exhibition in Pazardzhik, 1988”</b></a> <span lang="bg">(„Слово при откриването на самостоятелната изложба в Пазарджик, 1988“)</span> – typescript of 2 pages with a handwritten note; full text in English translation (with the Bulgarian original) and scan. Parts of the address were published in Otechestven Glas (17 March 1988) and Rodopski Ustrem (6 May 1988).</p>'
ce+='<h3>His texts in the archive</h3><ul>'+''.join(f'<li><a href="/en/press/{x}/">“{E(press_title_en(byid[x]))}”</a> – {E(pub_en(byid[x]))} · scan and full text</li>' for x in BOZ_TEXTS if x in byid)+'</ul></section>'
ce+='<h2>Other critics</h2><p class="meta">Authors in alphabetical order of surname; texts of each author by date.</p><div class="text prose">'
_cle={}
for _a in sorted([a_ for a_ in _ga if a_!=BOZ],key=lambda a:(_sur(a),a)):_cle.setdefault(translit(_sur(_a))[0].upper(),_a)
ce+='<nav class="jumps" aria-label="Critics by letter">'+''.join(f'<a href="#crit-{E(translit(_a)).replace(chr(32),chr(45))}">{E(_l)}</a>' for _l,_a in sorted(_cle.items()))+'</nav>'
def _role_links_en(role):
    s=E(EN.ROLES.get(role) or translit(role))
    s=re.sub(r'No\.\s*(\d+(?:_\d+)?)',lambda m:f'<a href="/en/press/rb-smolyan-{m.group(1)}/">No.&nbsp;{m.group(1)}</a>',s)
    return re.sub(r'№(\d+(?:_\d+)?)',lambda m:f'<a href="/en/press/rb-smolyan-{m.group(1)}/">No.&nbsp;{m.group(1)}</a>',s)
for au in sorted([a_ for a_ in _ga if a_!=BOZ],key=lambda a:(_sur(a),a)):
    qs=sorted(_ga[au],key=lambda q:datekey(byid[q['id']]));role=next((q['role'] for q in qs if q.get('role')),'')
    ce+=f'<h3 id="crit-{E(translit(au)).replace(chr(32),chr(45))}">{E(translit(au))}</h3>'+(f'<p class="meta">{_role_links_en(role)}</p>' if role else '')
    for q in qs:
        it=byid[q['id']];te_=next((v for (i_,p_),v in EN.KQ_EN.items() if i_==q['id'] and q['quote'].startswith(p_)),None)
        if te_:ce+=f'<blockquote>“{E(te_)}”</blockquote><p class="meta">English translation · original: <span lang="bg">„{E(q["quote"])}“</span><br>{E(pub_en(it))} · <a href="/en/press/{it["id"]}/">{E(press_title_en(it))}</a></p>'
        else:ce+=f'<blockquote lang="bg">„{E(q["quote"])}“</blockquote><p class="meta">{E(pub_en(it))} · <a href="/en/press/{it["id"]}/">{E(press_title_en(it))}</a></p>'
ce+='</div>'
write('/en/critics/',en_shell('/en/critics/','Critics on Vulko Gaydarov – quotations from the press','What critics wrote about Vulko Gaydarov’s painting, quotations in English translation, with the Bulgarian originals shown and links to the scanned publications.',ce,ld=[crumbs_en(('Home','/en/'),('Critics','/en/critics/'))],active='/en/critics/'),[],lastmod=src_lastmod('data/kritici.json','build_en.py'))

# ---------- EN support & museum prints ----------
sup_sub_en=urllib.parse.quote('One-time support for Vulko Gaydarov Archive')
sup_e=f'''<nav class="crumb" aria-label="Breadcrumb"><a href="/en/">← Home</a></nav>
<h1>Support the Archive</h1>
<p class="sub">An independent, ad-free digital archive with no recurring subscriptions — being prepared ahead of the 90th Anniversary of Vulko Gaydarov’s birth (27 January 2027).</p>
<div class="support-grid">
  <section class="support-card"><span class="kick">Focus 1</span><h2>Press &amp; Document Digitisation</h2><p>Ongoing archival collaboration with the Regional Library “Nikolay Vranchev” – Smolyan and the State Archives – Smolyan to scan, transcribe, and preserve press items (1968–2024).</p></section>
  <section class="support-card"><span class="kick">Focus 2</span><h2>2027 Bilingual Jubilee Album</h2><p>Editorial work, colour proofing, and prepress for a documented Bulgarian/English monograph celebrating the painter’s 90th anniversary.</p></section>
  <section class="support-card"><span class="kick">Focus 3</span><h2>Open Access Without Ads</h2><p>Long-term stewardship and hosting of {NP} works and {len(items)} press documents, freely accessible to researchers, students, and collectors.</p></section>
</div>
<div class="support-cta prose">
  <h2>How to make a one-time contribution</h2>
  <p>This archive does not use Patreon and carries no third-party advertising. To support digitisation or the 2027 Jubilee album via a <b>one-time bank transfer (IBAN) or institutional sponsorship</b>, write directly to archive maintainer Georgi Gaydarov at <a href="mailto:{EMAIL}?subject={sup_sub_en}"><b>{EMAIL}</b></a> for transfer details.</p>
  <p class="share"><a class="btn" href="mailto:{EMAIL}?subject={sup_sub_en}">Email for one-time support</a> <a class="btn alt" href="/en/prints/">Support via a limited museum print →</a> <a class="btn alt" href="/en/about/#contact">Share a work or document →</a></p>
</div>'''
sup_ld_en={"@context":"https://schema.org","@type":"WebPage","name":"Support the Vulko Gaydarov Archive","url":SITE+"/en/support/","inLanguage":"en","about":{"@id":PERSON_ID}}
write('/en/support/',en_shell('/en/support/','Support the Archive – Vulko Gaydarov (1937–2009)','One-time support for archival digitisation, ad-free open access, and the 2027 90th-anniversary bilingual album of Vulko Gaydarov.',sup_e,og='/img/og/home.jpg',ld=[sup_ld_en,crumbs_en(('Home','/en/'),('Support the Archive','/en/support/'))],active='/en/support/'),[],lastmod=src_lastmod('build_en.py'))

# ---------- EN privacy & cookies (GDPR) ----------
priv_e=f'''<nav class="crumb" aria-label="Breadcrumb"><a href="/en/">← Home</a></nav>
<h1>Privacy &amp; Cookies</h1>
<div class="text prose">
<p><b>vulkogaydarov.art</b> is an independent, non-commercial digital archive of the Bulgarian painter Vulko Gaydarov (1937–2009), maintained by his family.</p>
<h2>What data is processed</h2>
<ul>
  <li><b>Essential technical security:</b> Cloudflare processes standard network requests for caching and security protection.</li>
  <li><b>Analytics &amp; campaign measurement (consent only):</b> Analytics and attribution tools (Google Analytics 4, Meta Pixel / Conversions API via Cloudflare Zaraz) run only after explicit consent via the cookie banner. No marketing trackers load prior to consent.</li>
  <li><b>Correspondence:</b> Emails sent to <a href="mailto:{EMAIL}">{EMAIL}</a> are used solely to reply and attribute archival contributions.</li>
</ul>
<h2>Manage consent &amp; contact</h2>
<p>You may update or withdraw your cookie consent at any time:</p>
<p><button type="button" class="btn alt" data-consent>Cookie Settings</button></p>
<p>Privacy questions: <a href="mailto:{EMAIL}">{EMAIL}</a>.</p>
</div>'''
write('/en/privacy/',en_shell('/en/privacy/','Privacy & Cookies – Vulko Gaydarov','Data processing notice and cookie consent settings for the Vulko Gaydarov digital archive.',priv_e,og='/img/og/home.jpg',ld=[crumbs_en(('Home','/en/'),('Privacy & Cookies','/en/privacy/'))],active='/en/privacy/'),[],lastmod=src_lastmod('build_en.py'))

def _print_card_en(pid):
    a=art_by_id.get(pid)
    if not a:return ''
    n=a['id'][1:];te=title_en(a)
    orient='landscape orientation' if a['w']>=a['h'] else 'portrait orientation'
    meta_bits=[orient]
    if tech_known(a):meta_bits.insert(0,tech_en(a))
    sub=urllib.parse.quote(f'Museum print inquiry VG-{n} – {te}')
    return (f'<article class="print-card" id="vg-{n}">'
            f'<a class="lq" href="/en/paintings/{n}/" style="{lqip(ai(a,480))}"><img src="{ai(a,480)}" srcset="{ai(a,480)} 480w,{ai(a,1000)} 1000w" sizes="(max-width:640px) 92vw,(max-width:1040px) 46vw,380px" width="{a["w"]}" height="{a["h"]}" alt="{E(en_alt(a))}" draggable="false" loading="lazy" decoding="async"></a>'
            f'<div class="print-body"><span class="catno">Cat. No. VG-{n}</span><p class="card-h"><a href="/en/paintings/{n}/">{E(te)}</a></p>'
            f'<p class="meta">{E(" · ".join(meta_bits))}</p>'
            f'<p class="print-act"><a class="btn" href="mailto:{EMAIL}?subject={sub}">Reserve print</a> <a class="btn alt" href="/en/paintings/{n}/">View artwork</a></p></div></article>')

prt_e=f'''<nav class="crumb" aria-label="Breadcrumb"><a href="/en/">← Home</a></nav>
<h1>Museum Prints (Pilot Edition)</h1>
<p class="sub">{len(PILOT_PRINT_IDS)} curated works by Vulko Gaydarov produced directly from the family archive’s unwatermarked high-resolution master files. <b>Original paintings are not for sale</b> — only limited numbered museum reproductions supporting the archive and 2027 anniversary album.</p>
<div class="print-spec">
  <div><b>Medium</b><p>Archival pigment Giclée print on 100% cotton rag museum paper (310 gsm).</p></div>
  <div><b>Edition &amp; Certificate</b><p>Limited numbered edition of up to 25 prints per work, accompanied by a signed certificate from the Vulko Gaydarov Archive.</p></div>
  <div><b>Sizes to order</b><p>Indicatively 30×40, 40×60, or 50×70 cm matching each work’s aspect ratio. Net proceeds support the archive and 2027 Jubilee album.</p></div>
</div>
<div class="print-grid">{"".join(_print_card_en(pid) for pid in PILOT_PRINT_IDS)}</div>
<div class="support-cta prose"><h2>Interiors &amp; Hospitality Licensing (B2B)</h2><p>Curated framed sets for Rhodope hotels, guesthouses, and cultural venues are available by arrangement. Email <a href="mailto:{EMAIL}?subject={urllib.parse.quote("Hospitality print inquiry – Vulko Gaydarov")}"><b>{EMAIL}</b></a> or visit <a href="/en/support/">Support the Archive →</a>.</p></div>'''
prt_ld_en={"@context":"https://schema.org","@type":"CollectionPage","name":"Museum Prints – Vulko Gaydarov","url":SITE+"/en/prints/","inLanguage":"en","about":{"@id":PERSON_ID},"numberOfItems":len(PILOT_PRINT_IDS)}
write('/en/prints/',en_shell('/en/prints/','Museum Prints – Limited Edition – Vulko Gaydarov','Limited numbered archival Giclée museum prints from 14 curated paintings by Vulko Gaydarov, printed from master archive files with a signed certificate.',prt_e,og='/img/og/a-0001.jpg',ld=[prt_ld_en,crumbs_en(('Home','/en/'),('Museum Prints','/en/prints/'))],active='/en/prints/'),[],lastmod=src_lastmod('build_en.py','data/paintings.json'))

# ---------- EN 90th Anniversary Hub Page (27.01.2027) ----------
_jub_en=f'''<nav class="crumb" aria-label="Breadcrumb"><a href="/en/">← Home</a></nav>
<span class="kick">27 January 1937 – 27 January 2027</span>
<h1>90th Birth Anniversary of Vulko Gaydarov</h1>
<p class="sub">On 27 January 2027 we mark 90 years since the birth of the Bulgarian painter Vulko Gaydarov (Devin, 1937 – Sofia, 2009). This digital archive preserves and organizes his paintings, drawings, and press record ahead of the anniversary.</p>
{fotfig("vulko-atelie","In the studio. Family archive.","Vulko Gaydarov in his studio – photograph from the family archive",2400,1800)}
<div class="jub-grid">
  <div class="jub-card"><span class="kick">Digital Catalogue</span><p class="jub-val">{NP} works</p><p>Oils, watercolours, acrylics, and drawings from the family archive and Art Gallery – Smolyan, in Bulgarian and English.</p></div>
  <div class="jub-card"><span class="kick">Press &amp; Documents</span><p class="jub-val">{len(items)} items</p><p>Articles, catalogues, and archival records ({RANGE}) from Regional Library “Nikolay Vranchev” – Smolyan and State Archives – Smolyan.</p></div>
  <div class="jub-card"><span class="kick">Smolyan Gallery</span><p class="jub-val">41 works</p><p>Paintings and watercolours (1965–1991) held in the permanent collection of the Art Gallery – Smolyan with inventory numbers.</p></div>
  <div class="jub-card"><span class="kick">Films &amp; AI Access</span><p class="jub-val">2 films · MCP</p><p>Documentary films on YouTube and an open read-only MCP server for researchers and AI assistants.</p></div>
</div>
<div class="text prose">
  <h2>Curated highlights</h2>
  <ul>
    <li><a href="/en/paintings/rhodopes/">Rhodope Landscapes</a> · <a href="/en/paintings/winter/">Winter Landscapes</a> · <a href="/en/paintings/autumn/">Autumn Landscapes</a> · <a href="/en/paintings/sea/">Seascapes</a> · <a href="/en/paintings/portraits/">Portraits</a> · <a href="/en/paintings/drawings/">Drawings</a></li>
    <li><a href="/en/paintings/smolyan-gallery/">Art Gallery – Smolyan Collection</a> and <a href="/en/smolyan-gallery/">gallery history</a></li>
    <li><a href="/en/exhibitions/">Exhibition history (1969–2008)</a> · <a href="/en/critics/">Critics</a> · <a href="/en/films/">Documentary films</a></li>
    <li><a href="/en/biography/">Biography</a> · <a href="/en/timeline/">Timeline 1937–2009</a></li>
  </ul>
  <h2>Press, galleries &amp; institutions</h2>
  <p>For media inquiries, exhibition collaborations, or high-resolution press materials for the 90th anniversary (27 January 2027), email <a href="mailto:{EMAIL}?subject={urllib.parse.quote("2027 90th Anniversary – Press / Institutional Inquiry")}"><b>{EMAIL}</b></a>. Original paintings are not for sale; this is a non-commercial educational and research archive.</p>
  <h2>Own a painting or archival document?</h2>
  <p>Ahead of the anniversary we are documenting works in private collections (dimensions, year, inscriptions on the back) and personal memories. Write to <a href="mailto:{EMAIL}?subject={urllib.parse.quote("Work or memory for 2027 Anniversary – Vulko Gaydarov")}">{EMAIL}</a> (anonymity respected).</p>
</div>
<p class="share"><a class="btn" href="/en/paintings/">Browse catalogue ({NP}) →</a> <a class="btn alt" href="/en/90th-anniversary/press-kit/">Press Kit (PDF)</a> <a class="btn alt" href="/en/places/">Places Map</a> <a class="btn alt" href="/en/exhibitions/">Exhibitions</a> <a class="btn alt" href="/en/support/">Support the Archive</a></p>'''
_jub_ld_en={"@context":"https://schema.org","@type":"Event","name":"90th Birth Anniversary of Vulko Gaydarov (1937–2027)","startDate":"2027-01-27","eventStatus":"https://schema.org/EventScheduled","about":{"@id":PERSON_ID},"description":"90th birth anniversary of the Bulgarian painter Vulko Gaydarov (27 Jan 1937 – 7 Feb 2009).","location":{"@type":"VirtualLocation","url":SITE+"/en/90th-anniversary/"},"organizer":{"@type":"Organization","name":"Vulko Gaydarov Archive","url":SITE+"/"}}
write('/en/90th-anniversary/',en_shell('/en/90th-anniversary/','90th Birth Anniversary of Vulko Gaydarov (27 Jan 2027)','Dedicated hub for the 90th birth anniversary of Vulko Gaydarov (27 Jan 1937 – 27 Jan 2027): digital catalogue, exhibitions, films, press archive, and media inquiries.',_jub_en,og='/img/og/a-0356.jpg',ld=[_jub_ld_en,crumbs_en(('Home','/en/'),('90th Anniversary 2027','/en/90th-anniversary/'))],active='/en/90th-anniversary/'),[SITE+ai(art_by_id['p0356'],'full')],lastmod=src_lastmod('build_en.py','data/paintings.json'))

# ---------- EN Printable Press Kit (27.01.2027) ----------
_pk_figs_en=''.join(f'<figure><img src="{ai(art_by_id[_pid],480)}" width="{art_by_id[_pid]["w"]}" height="{art_by_id[_pid]["h"]}" alt="{E(en_alt(art_by_id[_pid]))}" loading="lazy"><figcaption><b>{E(title_en(art_by_id[_pid]))}</b><br>VG-{_pid[1:]}{(" · "+E(tech_en(art_by_id[_pid]))) if tech_known(art_by_id[_pid]) and tech_en(art_by_id[_pid]) else ""}{(" · "+str(art_by_id[_pid]["year"])) if art_by_id[_pid].get("year") else ""}</figcaption></figure>' for _pid in _PK_IDS if _pid in art_by_id)
_pk_en=f'''<nav class="crumb noprint" aria-label="Breadcrumb"><a href="/en/90th-anniversary/">← 90th Anniversary 2027</a></nav>
<span class="kick">Press Kit · 90th Birth Anniversary (27 Jan 2027)</span>
<h1>Media &amp; Institutional Press Kit</h1>
<p class="sub">Verified facts, ready-to-publish biographies, and curated artworks by Vulko Gaydarov (1937–2009). <span class="noprint">To save as PDF, use <b>Print → Save as PDF</b> (<code>Ctrl/⌘+P</code>).</span></p>
<div class="pk-box">
  <h2>Short bio (50 words)</h2>
  <p>Vulko Gaydarov (27 January 1937, Devin – 7 February 2009, Sofia) was a Bulgarian painter celebrated for his Rhodope landscapes and watercolours. Trained under Prof. Nenko Balkanski at the National Academy of Art (1964), he led the Art Gallery – Smolyan until 2003. January 27, 2027 marks his 90th birth anniversary.</p>
</div>
<div class="pk-box">
  <h2>Extended biography</h2>
  <p>Born in Devin on 27 January 1937, Vulko Gaydarov graduated in Painting at the Academy of Fine Arts in Sofia in 1964 under Prof. Nenko Balkanski. Associated with the Art Gallery – Smolyan from its founding in 1964, he served as curator and longtime director until 2003, leading 18 editions of the international plein-airs (1981–1998, 180 artists from 26 countries). His oeuvre spans oils, acrylics, watercolours, portraits, and drawings of the Rhodopes, the Black Sea coast, and journeys across England, Spain, Czechia, the Netherlands, Serbia, Egypt, Greece, and Cyprus.</p>
  <p>Ahead of his 90th anniversary (27 January 2027), the digital archive <b>vulkogaydarov.art</b> brings together <b>{NP} artworks</b>, <b>{len(items)} press items and archival documents ({RANGE})</b>, two documentary films, and a read-only MCP server.</p>
</div>
<div class="pk-box">
  <h2>Key facts &amp; mandatory credits</h2>
  <ul>
    <li><b>Born / died:</b> 27 Jan 1937 (Devin) – 7 Feb 2009 (Sofia); buried 9 Feb 2009 (Devin).</li>
    <li><b>Anniversary:</b> <b>90th Birth Anniversary</b> on 27 January 2027.</li>
    <li><b>Credits:</b> library press scans — <b>Regional Library “Nikolay Vranchev” – Smolyan</b>; archival records — <b>State Archives – Smolyan</b>; gallery collection — <b>Art Gallery – Smolyan</b>; paintings — <b>Vulko Gaydarov Archive</b> with catalogue number <code>VG-XXXX</code>.</li>
    <li><b>Status:</b> non-commercial digital archive. Original paintings are not for sale.</li>
    <li><b>Press &amp; high-res requests:</b> <a href="mailto:{EMAIL}">{EMAIL}</a></li>
    <li><b>Official links:</b> {SITE}/en/ · {YT_URL} · {FB_URL} · {IG_URL} · Wikidata <code>Q141796012</code></li>
  </ul>
</div>
<h2>Selected press images (high-res upon request)</h2>
<div class="pk-grid">{_pk_figs_en}</div>'''
write('/en/90th-anniversary/press-kit/',en_shell('/en/90th-anniversary/press-kit/','Press Kit – 90th Anniversary of Vulko Gaydarov (27 Jan 2027)','Official press kit for the 90th birth anniversary of Vulko Gaydarov: verified facts, ready-to-publish biographies, mandatory credits, and selected artworks.',_pk_en,og='/img/og/a-0356.jpg',ld=[crumbs_en(('Home','/en/'),('90th Anniversary 2027','/en/90th-anniversary/'),('Press Kit','/en/90th-anniversary/press-kit/'))],active='/en/90th-anniversary/'),[],lastmod=src_lastmod('build_en.py','data/paintings.json'))

# ---------- EN Places Map ----------
_bg_svg_en=_svg_map(_pl_bg,22.8,28.1,41.2,42.7,520,280,'en')
_ab_svg_en=_svg_map(_pl_ab,-8.0,43.0,28.5,58.5,520,280,'en')
_pl_chips_en='<div class="place-chips">'+''.join(f'<a href="#{pl["slug"]}">{E(pl["en"])} <span>({len(ws)})</span></a>' for pl,ws in _pl_with if ws)+'</div>'
_pl_secs_en=''.join(
    f'<section class="place-sec" id="{pl["slug"]}"><h2>{E(pl["en"])} <span>{len(ws)} {"work" if len(ws)==1 else "works"}</span></h2><div class="grid">'+''.join(fig_en(a,lazy=True) for a in ws)+'</div></section>'
    for pl,ws in _pl_with if ws
)
_mesta_en=f'''<nav class="crumb" aria-label="Breadcrumb"><a href="/en/paintings/">← Paintings</a></nav>
<h1>Places of Vulko Gaydarov</h1>
<p class="sub">Geographic index of <b>{_total_mapped} unique works</b> across {len(_pl_bg)+len(_pl_ab)} named locations — from the Rhodopes and Sozopol to England, Spain, Czechia, the Netherlands, Serbia, Egypt, Greece, Cyprus, and Suzdal. A few works name more than one location in their title, so the sum of location counts exceeds {_total_mapped}. Counts update automatically as new titles are confirmed.</p>
<div class="place-maps">
  <div class="place-map-box"><h2>The Rhodopes &amp; Bulgaria</h2>{_bg_svg_en}</div>
  <div class="place-map-box"><h2>Travels Abroad</h2>{_ab_svg_en}</div>
</div>
{_pl_chips_en}{_pl_secs_en}'''
write('/en/places/',en_shell('/en/places/','Places of Vulko Gaydarov – Map of Painted Locations','Geographic index of the Rhodope Mountains, Bulgaria, and Europe in Vulko Gaydarov’s paintings: Devin, Smolyan, Shiroka Laka, Sozopol, Cornwall, Toledo, Cairo, and more.',_mesta_en,og='/img/og/a-0001.jpg',ld=[{"@context":"https://schema.org","@type":"CollectionPage","name":"Places of Vulko Gaydarov","url":SITE+"/en/places/","inLanguage":"en","about":{"@id":PERSON_ID},"numberOfItems":_total_mapped},crumbs_en(('Home','/en/'),('Paintings','/en/paintings/'),('Places Map','/en/places/'))],active='/en/places/'),[],lastmod=src_lastmod('data/places.json','data/paintings.json','build_en.py'))

# ---------- EN search ----------
sbe='<h1>Search the Archive</h1><form class="sform" action="/en/search/" method="get"><input id="sq" name="q" type="search" placeholder="Title, publication, keyword…" aria-label="Search" autofocus><button class="btn" type="submit">Search</button></form><div class="filters" id="stype" role="group" aria-label="Result type"><button class="on" data-tk="" data-label="All">All</button><button data-tk="a" data-label="Paintings">Paintings</button><button data-tk="p" data-label="Press">Press</button><button data-tk="c" data-label="Pages">Pages</button></div><p class="meta" id="sinfo" role="status" aria-live="polite"></p><div id="sres" class="cards"></div><noscript><p>JavaScript is required for search.</p></noscript>'
# ---------- EN MCP page (Batch B1) ----------
mcpe="""<h1>MCP Server for Archive Access</h1><div class="text prose">
<p>The Vulko Gaydarov Archive offers a read-only <b>MCP (Model Context Protocol)</b> server through which AI agents and researchers can search and read the painting catalogue, biography, chronology, and anniversary data — with no keys and no registration.</p>
<p><b>Endpoint:</b> <code>https://mcp.vulkogaydarov.art/mcp</code></p>
<ul><li>Protocol: MCP Streamable HTTP (2025-03-26); also accepts POST at the host root.</li><li>Access: read-only, no authentication.</li><li>Limit: 60 requests per 60 seconds per IP address.</li></ul>
<h2>Tools</h2>
<table><tr><th>Tool</th><th>Returns</th><th>Parameters</th></tr>
<tr><td><code>search_paintings</code></td><td>Paintings by motif, year, technique, or free text (BG/EN)</td><td><code>motif</code>, <code>year</code>, <code>technique</code>, <code>query</code>, <code>limit</code> (1–25)</td></tr>
<tr><td><code>get_painting</code></td><td>Full catalogue record for one work (BG and EN title, technique, dimensions, image)</td><td><code>id</code> — e.g. <code>VG-9019</code>, <code>p9019</code>, or <code>9019</code></td></tr>
<tr><td><code>featured_work</code></td><td>The current featured work and homepage rotation</td><td>—</td></tr>
<tr><td><code>biography</code></td><td>The verified bilingual biography</td><td><code>lang</code>: <code>bg</code> / <code>en</code> / <code>both</code></td></tr>
<tr><td><code>chronology</code></td><td>Key dates of his life and career</td><td><code>lang</code></td></tr>
<tr><td><code>anniversary</code></td><td>Details of the 90th anniversary on 27 January 2027</td><td><code>lang</code></td></tr>
</table>
<h2>Example request</h2>
<p class="mcp-code">{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_painting","arguments":{"id":"VG-9019"}}}</p>
<p>Every call states explicitly that Vulko Gaydarov’s paintings are not for sale: this is a non-commercial digital archive for education and research. Bulgarian version: <a href="/mcp/" hreflang="bg">/mcp/</a>.</p>
</div>"""
write('/en/mcp/',en_shell('/en/mcp/','MCP Server for Archive Access – Vulko Gaydarov','Read-only MCP endpoint for the Vulko Gaydarov painting catalogue, biography, and chronology: search_paintings, get_painting, featured_work, biography, chronology, anniversary.',mcpe,og='/img/og/home.jpg',ld=[{"@context":"https://schema.org","@type":"WebPage","name":"MCP Server for Archive Access – Vulko Gaydarov","url":SITE+"/en/mcp/","inLanguage":"en","about":{"@id":PERSON_ID}},crumbs_en(('Home','/en/'),('MCP Access','/en/mcp/'))],active='/en/mcp/'),[],lastmod=src_lastmod('build_en.py'))

_vr_te,_vr_de,_vr_be,_vr_oge,_vr_lde,_vr_imgse=viewing_room_page('en')
write('/en/viewing-room/',en_shell('/en/viewing-room/',_vr_te,_vr_de,_vr_be,og=_vr_oge,ld=_vr_lde,active='/en/viewing-room/',extra_scripts=(f'/assets/viewing-room.js?v={VRV}',)),_vr_imgse,lastmod=src_lastmod('build_en.py','data/viewing-room.json','data/paintings.json','src/viewing-room.js'))

_ks_te,_ks_de,_ks_be,_ks_oge,_ks_lde,_ks_imgse=kids_studio_page('en')
write('/en/kids-studio/',en_shell('/en/kids-studio/',_ks_te,_ks_de,_ks_be,og=_ks_oge,ld=_ks_lde,active='/en/kids-studio/',extra_scripts=(f'/assets/kids-studio.js?v={KSV}',)),_ks_imgse,lastmod=src_lastmod('build_en.py','data/kids-studio.json','data/paintings.json','src/kids-studio.js'))

write('/en/search/',en_shell('/en/search/','Search the Archive – Vulko Gaydarov','Full-text search across paintings, press items, and the timeline of Vulko Gaydarov.',sbe,robots='noindex,follow'),index=False)

print('EN painting pages',NEN)
for m in MISSING:print('MISSING-EN',m)
