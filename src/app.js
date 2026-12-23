(()=>{"use strict";
const EN=document.documentElement.lang==="en",L=(b,e)=>EN?e:b;
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];

/* Ken Burns + featured rotation via Web Animations API (CSS animation remains as no-JS fallback). */
(function(){
  const reduced=matchMedia("(prefers-reduced-motion: reduce)").matches;
  const F=(transform,offset)=>({transform,offset,easing:"ease-in-out"});
  const PORTRAIT=[F("translate(0%,0%) scale(1)",0),F("translate(11.6%,16%) scale(1.45)",0.35),F("translate(11.4%,15.6%) scale(1.42)",0.68),F("translate(0%,0%) scale(1)",1)];
  const TOUR=[F("translate(0%,0%) scale(1)",0),F("translate(-16%,6%) scale(2.15)",0.16),F("translate(-14%,5%) scale(2.08)",0.26),F("translate(36%,22%) scale(2.1)",0.38),F("translate(33%,20%) scale(2.02)",0.48),F("translate(-36%,-22%) scale(2.1)",0.62),F("translate(-33%,-20%) scale(2.02)",0.74),F("translate(0%,0%) scale(1)",0.88),F("translate(0%,0%) scale(1)",1)];
  function driveEl(el,frames,dur){
    if(!el||typeof el.animate!=="function")return null;
    el.style.animation="none";el.style.webkitAnimation="none";
    return el.animate(frames,{duration:dur,iterations:Infinity,easing:"ease-in-out",fill:"both"});
  }
  if(!reduced)driveEl(document.querySelector(".hf-zoom"),PORTRAIT,27000);
  const slides=[...document.querySelectorAll(".feat-slide")];
  if(!slides.length)return;
  const dots=[...document.querySelectorAll(".feat-dot")];
  const cnt=document.querySelector(".feat-count");
  let cur=0,timer=null,kbAnim=null;
  function startKB(i){
    if(kbAnim){kbAnim.cancel();kbAnim=null;}
    if(reduced)return;
    kbAnim=driveEl(slides[i].querySelector(".feat-zoom"),TOUR,36000);
  }
  function preloadSlide(idx){
    const s=slides[(idx+slides.length)%slides.length];
    const im=s&&s.querySelector("img");
    if(im&&im.loading==="lazy")im.loading="eager";
  }
  function show(i){
    cur=(i+slides.length)%slides.length;
    slides.forEach((s,j)=>s.classList.toggle("on",j===cur));
    dots.forEach((d,j)=>{d.classList.toggle("on",j===cur);d.setAttribute("aria-current",j===cur?"true":"false");});
    if(cnt)cnt.textContent=(cur+1)+" / "+slides.length;
    preloadSlide(cur);preloadSlide(cur+1);preloadSlide(cur-1);
    startKB(cur);
    if(timer)clearTimeout(timer);
    if(!reduced&&slides.length>1)timer=setTimeout(()=>show(cur+1),18000);
  }
  dots.forEach((d,j)=>d.addEventListener("click",()=>show(j)));
  const pv=document.querySelector("[data-feat-prev]"),nx=document.querySelector("[data-feat-next]");
  if(pv)pv.addEventListener("click",()=>show(cur-1));
  if(nx)nx.addEventListener("click",()=>show(cur+1));
  show(0);
})();

/* legacy hash URLs from the prototype -> real pages */
const h=location.hash;
if(h.startsWith("#/")){const p=h.slice(2).split("/"),m={timeline:"/hronologia/",gallery:"/kartini/",press:"/presa/",about:"/za-arhiva/",doc:"/presa/"+(p[1]||"")+"/",search:"/search/?q="+(p[1]||"")};if(m[p[0]]&&location.pathname==="/")location.replace(m[p[0]])}

/* mobile drawer & archive dropdown */
const nav=$("#site-nav"),menuBtn=$(".menu-btn");
if(menuBtn&&nav){
  const setMenu=open=>{nav.classList.toggle("open",open);menuBtn.setAttribute("aria-expanded",String(open))};
  menuBtn.addEventListener("click",()=>setMenu(!nav.classList.contains("open")));
  document.addEventListener("keydown",e=>{if(e.key==="Escape"&&nav.classList.contains("open")){setMenu(false);menuBtn.focus()}});
  document.addEventListener("click",e=>{if(nav.classList.contains("open")&&!e.target.closest("#site-nav")&&!e.target.closest(".menu-btn"))setMenu(false)});
}
const drop=$(".nav-drop"),dropBtn=$(".nav-more");
if(drop&&dropBtn){
  dropBtn.addEventListener("click",e=>{e.stopPropagation();const o=!drop.classList.contains("open");drop.classList.toggle("open",o);dropBtn.setAttribute("aria-expanded",String(o))});
  document.addEventListener("click",e=>{if(drop.classList.contains("open")&&!e.target.closest(".nav-drop")){drop.classList.remove("open");dropBtn.setAttribute("aria-expanded","false")}});
  document.addEventListener("keydown",e=>{if(e.key==="Escape"&&drop.classList.contains("open")){drop.classList.remove("open");dropBtn.setAttribute("aria-expanded","false");dropBtn.focus()}});
}

/* search modal */
const sm=$("#smodal"),sopen=$(".search-open"),sclose=$(".smodal-x"),smin=$("#smodal-q");
if(sm&&sopen){
  const toggleModal=open=>{sm.hidden=!open;if(open&&smin){smin.focus();smin.select()}else if(!open){sopen.focus()}};
  sopen.addEventListener("click",()=>toggleModal(true));
  if(sclose)sclose.addEventListener("click",()=>toggleModal(false));
  sm.addEventListener("click",e=>{if(e.target===sm)toggleModal(false)});
  document.addEventListener("keydown",e=>{
    if(e.key==="Escape"&&!sm.hidden){toggleModal(false)}
    else if(e.key==="/"&&sm.hidden&&!e.metaKey&&!e.ctrlKey&&!e.altKey&&!/INPUT|TEXTAREA|SELECT/.test((document.activeElement||{}).tagName||"")){e.preventDefault();toggleModal(true)}
  });
}

/* privacy-enhanced YouTube click-to-play facade (youtube-nocookie.com) */
document.addEventListener("click",e=>{
  const a=e.target.closest("a.yt[data-yt]");
  if(!a||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
  const vid=a.dataset.yt||"";
  if(!/^[A-Za-z0-9_-]{6,15}$/.test(vid))return;
  e.preventDefault();
  const f=document.createElement("iframe");
  f.src=`https://www.youtube-nocookie.com/embed/${vid}?autoplay=1&rel=0`;
  f.title=a.dataset.title||"YouTube video";
  f.allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture";
  f.allowFullscreen=true;
  f.loading="lazy";
  f.style.cssText="width:100%;aspect-ratio:16/9;border:0;display:block";
  a.replaceWith(f);
});

const esc=s=>String(s||"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const lat2cyr=s=>s.toLowerCase().replace(/sht/g,"щ").replace(/zh/g,"ж").replace(/ch/g,"ч").replace(/sh/g,"ш").replace(/ts/g,"ц").replace(/yu/g,"ю").replace(/ya/g,"я").replace(/[a-z]/g,c=>({a:"а",b:"б",v:"в",g:"г",d:"д",e:"е",z:"з",i:"и",y:"й",k:"к",l:"л",m:"м",n:"н",o:"о",p:"п",r:"р",s:"с",t:"т",u:"у",f:"ф",h:"х",c:"ц",q:"я",w:"в",x:"кс",j:"дж"}[c]||c));

/* gallery filters (genre x theme x technique + search + sort + URL sync + progressive load) */
const gfBar=$(".gf"),ggrid=$("#ggrid");
if(gfBar&&ggrid){
  const st={g:"",th:"",t:"",q:"",sort:"cat",limit:48};
  const cnt=$("#gcount"),moreBox=$("#gmore"),moreBtn=$("#gmore-btn"),allBtn=$("#gall-btn");
  const gq=$("#gq"),gsort=$("#gsort"),gtech=$("#gtech");
  if(gsort&&ggrid.dataset.sortDefault&&!new URLSearchParams(location.search).get("sort")){gsort.value=ggrid.dataset.sortDefault;st.sort=ggrid.dataset.sortDefault}
  let gData=null,gProm=null;
  const ensureData=()=>{
    if(gData)return Promise.resolve(gData);
    if(!gProm)gProm=fetch(ggrid.dataset.src).then(r=>{if(!r.ok)throw new Error(r.status);return r.json()}).then(d=>{gData=d;return d});
    return gProm;
  };
  const syncUrl=()=>{
    const sp=new URLSearchParams();
    if(st.g)sp.set("cat",st.g);
    if(st.th)sp.set("theme",st.th);
    if(st.t)sp.set("tech",st.t);
    if(st.sort&&st.sort!=="cat")sp.set("sort",st.sort);
    if(st.q.trim())sp.set("q",st.q.trim());
    const qs=sp.toString();
    const target=location.pathname+(qs?"?"+qs:"");
    if(target!==location.pathname+location.search)history.replaceState(null,"",target);
  };
  const markLq=root=>$$(".lq",root).forEach(a=>{const im=$("img",a);if(!im)return;const d=()=>a.classList.add("ld");if(im.complete&&im.naturalWidth)d();else{im.addEventListener("load",d,{once:true});im.addEventListener("error",d,{once:true})}});
  const figHtml=it=>{
    const title=EN?it.te:it.t,tech=EN?it.tce:it.tc,href=(EN?"/en/paintings/":"/kartini/")+it.n+"/";
    const parts=[];if(tech)parts.push(tech);if(it.yr)parts.push(it.yr);
    const numTag=EN?`(No. ${it.n})`:`(№ ${it.n})`;
    if(!parts.length&&!title.includes(numTag))parts.push((EN?"No. ":"№ ")+it.n);
    const sub=parts.length?`<i>${esc(parts.join(" · "))}</i>`:"";
    const alt=EN?(tech?`“${title}” – ${tech}, Vulko Gaydarov`:`“${title}”, Vulko Gaydarov`):(tech?`„${title}“ – ${tech}, Вълко Гайдаров`:`„${title}“, Вълко Гайдаров`);
    return `<figure data-t="${esc(it.tb)}" data-g="${esc(it.g)}" style="--ar:${(it.w/it.h).toFixed(3)}"><a class="lq" href="${href}"><img src="${it.s4}" srcset="${it.s4} 480w,${it.s1} 1000w" sizes="(max-width:600px) 90vw,(max-width:1100px) 33vw,300px" width="${it.w}" height="${it.h}" alt="${esc(alt)}" draggable="false" loading="lazy" decoding="async"></a><figcaption>${it.feat?`<span class="cat-badge feat">${EN?"Featured":"Избрана"}</span>`:""}${esc(title)}${sub}</figcaption></figure>`;
  };
  const renderG=()=>{
    syncUrl();
    ensureData().then(data=>{
      const q=st.q.trim().toLowerCase(),qAlt=q&&/[a-z]/i.test(q)?lat2cyr(q):"";
      let rows=data.map((it,idx)=>({it,idx})).filter(({it})=>{
        if(st.g&&it.g!==st.g)return false;
        if(st.th&&!(it.th||[]).includes(st.th))return false;
        if(st.t&&it.tb!==st.t)return false;
        if(q){
          const qn=q.replace(/^(?:vg[-\s]?|№\s*)/,"");
          const hay=(it.n+" vg-"+it.n+" "+it.t+" "+it.te+" "+(it.at||"")+" "+it.tc+" "+it.tce).toLowerCase();
          if(!hay.includes(q)&&(!qn||!hay.includes(qn))&&(!qAlt||!hay.includes(qAlt)))return false;
        }
        return true;
      });
      if(st.sort==="year")rows.sort((a,b)=>(((+a.it.yr)||9999)-((+b.it.yr)||9999))||(a.idx-b.idx));
      else if(st.sort==="conf")rows.sort((a,b)=>(b.it.st-a.it.st)||(a.idx-b.idx));
      else if(st.sort==="az")rows.sort((a,b)=>(EN?a.it.te:a.it.t).localeCompare(EN?b.it.te:b.it.t,EN?"en":"bg"));
      if(st.g==="landscape"&&st.sort==="cat")rows.sort((a,b)=>(b.it.feat-a.it.feat)||(a.idx-b.idx));
      const total=rows.length,shown=Math.min(total,st.limit);
      ggrid.innerHTML=total?rows.slice(0,shown).map(({it})=>figHtml(it)).join(""):`<p class="nores">${L("Няма намерени творби по избраните критерии.","No works match the selected filters.")}</p>`;
      markLq(ggrid);
      if(cnt)cnt.textContent=EN?`Showing ${shown} of ${total} works`:`Показани ${shown} от ${total} творби`;
      if(moreBox){
        moreBox.hidden=shown>=total;
        if(moreBtn)moreBtn.textContent=EN?`Load ${Math.min(48,total-shown)} more`:`Покажи още ${Math.min(48,total-shown)}`;
        if(allBtn)allBtn.textContent=EN?`Show all (${total})`:`Покажи всички (${total})`;
      }
    }).catch(()=>{});
  };
  document.addEventListener("click",e=>{
    const b=e.target.closest(".gf button[data-gg], .gf button[data-gth]");
    if(!b)return;
    $$("button",b.parentNode).forEach(x=>x.classList.toggle("on",x===b));
    if("gg"in b.dataset)st.g=b.dataset.gg;
    if("gth"in b.dataset)st.th=b.dataset.gth;
    st.limit=48;renderG();
  });
  if(gq){let tm;gq.addEventListener("input",()=>{clearTimeout(tm);tm=setTimeout(()=>{st.q=gq.value;st.limit=48;renderG()},140)})}
  if(gsort)gsort.addEventListener("change",()=>{st.sort=gsort.value;st.limit=48;renderG()});
  if(gtech)gtech.addEventListener("change",()=>{st.t=gtech.value;st.limit=48;renderG()});
  if(moreBtn)moreBtn.addEventListener("click",()=>{st.limit+=48;renderG()});
  if(allBtn)allBtn.addEventListener("click",()=>{st.limit=1e6;renderG()});

  /* restore filters from query params or legacy #cat= / #theme= hash */
  const sp0=new URLSearchParams(location.search);
  let needRender=false;
  const initCat=sp0.get("cat")||(location.hash.match(/cat=([a-z-]+)/)||[])[1]||"";
  const initTheme=sp0.get("theme")||(location.hash.match(/theme=([a-z-]+)/)||[])[1]||"";
  if(initCat){const b=$(`.gf button[data-gg="${CSS.escape(initCat)}"]`);if(b){$$("button",b.parentNode).forEach(x=>x.classList.toggle("on",x===b));st.g=initCat;needRender=true}}
  if(initTheme){const b=$(`.gf button[data-gth="${CSS.escape(initTheme)}"]`);if(b){$$("button",b.parentNode).forEach(x=>x.classList.toggle("on",x===b));st.th=initTheme;needRender=true}}
  if(sp0.get("tech")&&gtech){gtech.value=sp0.get("tech");st.t=gtech.value;if(st.t)needRender=true}
  if(sp0.get("sort")&&gsort){gsort.value=sp0.get("sort");st.sort=gsort.value;if(st.sort!=="cat")needRender=true}
  if(sp0.get("q")&&gq){gq.value=sp0.get("q");st.q=gq.value;if(st.q)needRender=true}
  if(needRender)renderG();
}

/* featured-work music toggle (off by default; user gesture only) */
document.addEventListener("click",e=>{
  const b=e.target.closest("[data-feat-music]");if(!b)return;
  const au=b.parentElement&&b.parentElement.querySelector("[data-feat-audio]");if(!au)return;
  const on=b.getAttribute("aria-pressed")==="true";
  if(on){au.pause();b.setAttribute("aria-pressed","false");b.textContent=EN?"\u266a Music: off":"\u266a Музика: изключена"}
  else{const p=au.play();if(p&&p.catch)p.catch(()=>{});b.setAttribute("aria-pressed","true");b.textContent=EN?"\u266a Music: on":"\u266a Музика: включена"}
});

/* timeline filters */
document.addEventListener("click",e=>{
  const b=e.target.closest(".filters:not(.gf):not(.pf) button[data-k]");
  if(!b)return;
  $$("button",b.parentNode).forEach(x=>x.classList.toggle("on",x===b));
  $$(".ev").forEach(f=>f.style.display=!b.dataset.k||f.dataset.k===b.dataset.k?"":"none");
});

/* text size + copy link */
let fs=1;try{fs=+(localStorage.fs||1)||1}catch{}
const setfs=()=>document.documentElement.style.setProperty("--fs",fs);setfs();
document.addEventListener("click",e=>{
  const b=e.target.closest("[data-fs]");
  if(b){fs=Math.min(1.6,Math.max(.85,fs+.12*(+b.dataset.fs)));try{localStorage.fs=fs}catch{}setfs()}
  const c=e.target.closest("[data-copy]");
  if(c)navigator.clipboard?.writeText(c.dataset.copy).then(()=>{const t=c.textContent;c.textContent=L("Копирано ✓","Copied ✓");setTimeout(()=>c.textContent=t,1500)});
});

/* zoom viewer (with cleanup on close, focus trap, and focus restoration) */
let V=null;
function openVZ(list,idx){
  const opener=document.activeElement;
  const st={s:1,x:0,y:0,i:idx};const o=document.createElement("div");o.className="vz";o.setAttribute("role","dialog");o.setAttribute("aria-modal","true");
  o.innerHTML='<div class="bar"><span class="cap"></span><button type="button" data-a="out" aria-label="'+L("Намали","Zoom out")+'">−</button><button type="button" data-a="in" aria-label="'+L("Увеличи","Zoom in")+'">+</button><button type="button" data-a="fit">'+L("Побери","Fit")+'</button><button type="button" data-a="one">100%</button><button type="button" data-a="x" aria-label="'+L("Затвори","Close")+'">✕</button></div><div class="stage"><img alt="" draggable="false"></div>'+(list.length>1?'<button type="button" class="nv l" data-a="prev" aria-label="'+L("Предишна","Previous")+'">‹</button><button type="button" class="nv r" data-a="next" aria-label="'+L("Следваща","Next")+'">›</button>':"")+'<div class="vz-foot" hidden></div>';
  document.body.append(o);document.body.style.overflow="hidden";const stg=$(".stage",o),img=$("img",o),cap=$(".cap",o),oneBtn=$('[data-a="one"]',o),foot=$(".vz-foot",o);let nw=1,nh=1,fit=1;
  const isArt=()=>(list[st.i]?.dataset?.full||"").includes("/img/a/");
  const maxScale=()=>isArt()?fit*1.55:8*fit+1;
  const apply=()=>img.style.transform=`translate(${st.x}px,${st.y}px) scale(${st.s})`;
  let atFit=true;
  const box=()=>{const bh=($(".bar",o)?.offsetHeight)||0,fh=(foot&&!foot.hidden)?foot.offsetHeight:0;const vh=(window.visualViewport&&visualViewport.height)?visualViewport.height:window.innerHeight;return [window.innerWidth,Math.max(50,vh-bh-fh)]};
  const clamp=()=>{const [W,H]=box(),w=nw*st.s,hh=nh*st.s;st.x=w<=W?(W-w)/2:Math.min(0,Math.max(W-w,st.x));st.y=hh<=H?(H-hh)/2:Math.min(0,Math.max(H-hh,st.y))};
  const zoomAt=(f,cx,cy)=>{atFit=false;const n=Math.min(maxScale(),Math.max(fit,st.s*f)),r=n/st.s;st.x=cx-(cx-st.x)*r;st.y=cy-(cy-st.y)*r;st.s=n;clamp();apply()};
  const doFit=()=>{if(nw<1||nh<1)return;const [W,H]=box();stg.style.height=H+"px";let f=Math.min(W/nw,H/nh);const sw=stg.clientWidth,sh=stg.clientHeight;if(sw>10&&sh>10)f=Math.min(f,sw/nw,sh/nh);fit=f;st.s=f;atFit=true;clamp();apply()};
  const load=i=>{st.i=(i+list.length)%list.length;const it=list[st.i],art=isArt();if(oneBtn)oneBtn.hidden=art;if(foot){foot.hidden=!art;if(art)foot.textContent=L("© Наследство на Вълко Гайдаров · vulkogaydarov.art · Преглед за екран; за печат и лиценз: archive@vulkogaydarov.art","© Estate of Vulko Gaydarov · vulkogaydarov.art · Screen preview; prints & licensing: archive@vulkogaydarov.art")}cap.textContent=(it.dataset.cap||"")+(list.length>1?`  (${st.i+1}/${list.length})`:"");img.style.visibility="hidden";img.onload=()=>{nw=img.naturalWidth;nh=img.naturalHeight;doFit();img.style.visibility="";requestAnimationFrame(()=>requestAnimationFrame(()=>doFit()))};img.src=it.dataset.full;if(img.decode)img.decode().then(()=>doFit()).catch(()=>{})};
  const onResize=()=>{if(V&&atFit)doFit()};addEventListener("orientationchange",onResize);if(window.visualViewport)visualViewport.addEventListener("resize",onResize);if(document.fonts&&document.fonts.ready)document.fonts.ready.then(()=>{if(V&&atFit)doFit()});const ro=("ResizeObserver"in window)?new ResizeObserver(()=>{if(atFit)doFit()}):null;if(ro){ro.observe($(".bar",o));ro.observe(stg)}
  const close=()=>{o.remove();if(ro)ro.disconnect();document.body.style.overflow="";document.removeEventListener("keydown",key);removeEventListener("resize",onResize);V=null;if(opener&&typeof opener.focus==="function")opener.focus()};
  const key=e=>{
    if(e.key==="Escape")close();
    else if(e.key==="Tab"){
      const btns=$$("button",o).filter(b=>!b.hidden);
      if(btns.length){
        const i=btns.indexOf(document.activeElement);
        if(e.shiftKey&&(i<=0)){e.preventDefault();btns[btns.length-1].focus()}
        else if(!e.shiftKey&&(i===btns.length-1||i<0)){e.preventDefault();btns[0].focus()}
      }
    }
    else if(e.key==="+"||e.key==="=")zoomAt(1.4,box()[0]/2,box()[1]/2);
    else if(e.key==="-")zoomAt(1/1.4,box()[0]/2,box()[1]/2);
    else if(e.key==="ArrowRight"&&list.length>1)load(st.i+1);
    else if(e.key==="ArrowLeft"&&list.length>1)load(st.i-1);
    else if(e.key==="0")doFit();
  };
  document.addEventListener("keydown",key);
  addEventListener("resize",onResize);
  o.addEventListener("contextmenu",e=>{if(isArt()&&(e.target.tagName==="IMG"||e.target.closest(".stage")))e.preventDefault()});
  o.addEventListener("click",e=>{const a=e.target.closest("[data-a]")?.dataset.a;if(!a)return;const _bx=box(),cx=_bx[0]/2,cy=_bx[1]/2;({x:close,in:()=>zoomAt(1.5,cx,cy),out:()=>zoomAt(1/1.5,cx,cy),fit:doFit,one:()=>{if(!isArt())zoomAt(1/st.s,cx,cy)},prev:()=>load(st.i-1),next:()=>load(st.i+1)})[a]()});
  stg.addEventListener("wheel",e=>{e.preventDefault();const r=stg.getBoundingClientRect();zoomAt(e.deltaY<0?1.2:1/1.2,e.clientX-r.left,e.clientY-r.top)},{passive:false});
  const P=new Map();let d0=0,last=0;
  stg.addEventListener("pointerdown",e=>{stg.setPointerCapture(e.pointerId);P.set(e.pointerId,[e.clientX,e.clientY]);stg.classList.add("drag");if(P.size===2){const[a,b]=[...P.values()];d0=Math.hypot(a[0]-b[0],a[1]-b[1])}const n=Date.now();if(n-last<300&&P.size===1){const r=stg.getBoundingClientRect();st.s>fit*1.05?doFit():zoomAt(isArt()?1.5:2.5,e.clientX-r.left,e.clientY-r.top)}last=n});
  stg.addEventListener("pointermove",e=>{if(!P.has(e.pointerId))return;const p=P.get(e.pointerId);if(P.size===1){st.x+=e.clientX-p[0];st.y+=e.clientY-p[1];clamp();apply()}P.set(e.pointerId,[e.clientX,e.clientY]);if(P.size===2){const[a,b]=[...P.values()],d=Math.hypot(a[0]-b[0],a[1]-b[1]),r=stg.getBoundingClientRect();if(d0)zoomAt(d/d0,(a[0]+b[0])/2-r.left,(a[1]+b[1])/2-r.top);d0=d}});
  const up=e=>{P.delete(e.pointerId);d0=0;if(!P.size)stg.classList.remove("drag")};stg.addEventListener("pointerup",up);stg.addEventListener("pointercancel",up);
  V=o;load(idx);$("[data-a=x]",o).focus();
}
document.addEventListener("click",e=>{const a=e.target.closest("[data-vz]");if(!a)return;e.preventDefault();const g=a.dataset.grp,list=g?$$(`[data-vz][data-grp="${g}"]`):[a];openVZ(list,list.indexOf(a))});

/* search page (BG + EN + Latin<->Cyrillic transliteration + safe highlight + split index hydration) */
const sres=$("#sres");
if(sres){
  const q0=new URLSearchParams(location.search).get("q")||"";const sq=$("#sq"),info=$("#sinfo");sq.value=q0;
  const rx=s=>s.replace(/[.*+?^${}()|[\]\\]/g,"\\$&");
  const SUG=EN?["Autumn Mist","Devin","Zlatograd"]:["Есенна мъгла","Девин","Златоград"];
  const sbase=EN?"/en/search/":"/search/";
  const help=EN
    ?`<p>Try for example: ${SUG.map(x=>`<a href="${sbase}?q=${encodeURIComponent(x)}">“${x}”</a>`).join(", ")}.</p><p><a class="btn" href="/en/paintings/">Browse paintings</a><a class="btn alt" href="/en/press/">Browse press</a><a class="btn alt" href="/en/timeline/">Timeline</a></p>`
    :`<p>Опитайте например: ${SUG.map(x=>`<a href="${sbase}?q=${encodeURIComponent(x)}">„${x}“</a>`).join(", ")}.</p><p><a class="btn" href="/kartini/">Разгледай картините</a><a class="btn alt" href="/presa/">Прегледай пресата</a><a class="btn alt" href="/hronologia/">Хронология</a></p>`;
  /* safe highlighter: match raw text first so HTML entities (&quot;, &amp;) are never corrupted */
  const makeHi=terms=>{
    const uniq=[...new Set(terms)].filter(Boolean).sort((a,b)=>b.length-a.length);
    if(!uniq.length)return s=>esc(s);
    const re=new RegExp(uniq.map(rx).join("|"),"gi");
    return s=>{
      const str=String(s||"");
      let out="",last=0,m;
      re.lastIndex=0;
      while((m=re.exec(str))!==null){
        out+=esc(str.slice(last,m.index))+`<mark>${esc(m[0])}</mark>`;
        last=m.index+m[0].length;
        if(!m[0].length)re.lastIndex++;
      }
      return out+esc(str.slice(last));
    };
  };
  if(!q0.trim()){
    sres.innerHTML=`<div class="nores"><p>${L("Въведете име, издание или дума от текста. Търсенето обхваща картините, статиите в пресата и хронологията.","Enter a title, publication, or keyword. Search covers paintings, press headlines, and the timeline.")}</p>${help}</div>`;
  }else{
    info.innerHTML='<span class="spin" aria-hidden="true"></span>'+L("Зареждане на търсенето…","Loading search index…");
    let hitsAll=[],renderHitsNow=null,curType=new URLSearchParams(location.search).get("type")||"";
    const runSearch=ix=>{
      const q=q0.trim().toLowerCase(),qAlt=/[a-z]/i.test(q)?lat2cyr(q):"";
      let terms=[q];if(qAlt&&qAlt!==q)terms.push(qAlt);
      const score=(d,ts,all)=>{
        const t=(d.t||"").toLowerCase(),te=(d.te||"").toLowerCase(),p=(d.p||"").toLowerCase(),pe=(d.pe||"").toLowerCase(),x=(d.x||"").toLowerCase(),xe=(d.xe||"").toLowerCase();
        let s=0;
        for(const w of ts){
          const a=(t.includes(w)||te.includes(w)?3:0)+(p.includes(w)||pe.includes(w)?1:0)+(x.includes(w)||xe.includes(w)?2:0);
          if(all&&!a)return 0;
          s+=a;
        }
        return s;
      };
      const qn=q.replace(/^(?:vg[-\s]?|p(?=\d{4}$)|№\s*)/,""),numHit=/^\d{3,4}$/.test(qn)?qn:null;
      let hits=ix.map(d=>({d,s:Math.max(score(d,[q],true),qAlt?score(d,[qAlt],true):0,numHit&&(d.u||"").includes("/"+numHit+"/")?6:0)})).filter(h=>h.s);
      if(!hits.length&&q.includes(" ")){
        const words=q.split(/\s+/).filter(w=>w.length>1);
        const wordsAlt=qAlt?qAlt.split(/\s+/).filter(w=>w.length>1):[];
        hits=ix.map(d=>({d,s:Math.max(score(d,words,true),wordsAlt.length?score(d,wordsAlt,true):0)})).filter(h=>h.s);
        if(hits.length)terms=[...words,...wordsAlt];
      }
      hits.sort((a,b)=>b.s-a.s);
      if(!hits.length){
        info.textContent=EN?`No results for “${q0}”.`:`Няма резултати за „${q0}“.`;
        sres.innerHTML=`<div class="nores"><p><b>${EN?`No matches found for “${esc(q0)}”.`:`Не намерихме „${esc(q0)}“.`}</b> ${L("Проверете правописа или опитайте по-кратка дума (например само корена на думата).","Check the spelling or try a shorter word or another name.")}</p>${help}</div>`;
        return 0;
      }
      const hi=makeHi(terms);
      hitsAll=hits;
      const renderHits=()=>{
        const byT={a:0,p:0,c:0};hitsAll.forEach(h=>{byT[h.d.k]=(byT[h.d.k]||0)+1});
        $$("#stype button").forEach(b=>{const tk=b.dataset.tk;b.classList.toggle("on",tk===curType);b.textContent=b.dataset.label+(hitsAll.length?` (${tk?(byT[tk]||0):hitsAll.length})`:"")});
        const vis=curType?hitsAll.filter(h=>h.d.k===curType):hitsAll;
        info.textContent=EN?`${vis.length} of ${hitsAll.length} results for “${q0}”`:`${vis.length} от ${hitsAll.length} резултата за „${q0}“`;
        sres.innerHTML=vis.length?vis.map(({d})=>{
          const url=(EN&&d.ue)?d.ue:d.u,title=(EN&&d.te)?d.te:d.t,pub=(EN&&d.pe)?d.pe:d.p;
          const body=(EN&&d.xe)?d.xe:(d.x||"");
          const lx=body.toLowerCase();
          const k=body?Math.min(...terms.map(w=>lx.indexOf(w)).filter(v=>v>=0).concat([1e9])):-1;
          const sn=body&&k<1e9?`<p class="meta">…${hi(body.slice(Math.max(0,k-80),k+140))}…</p>`:"";
          return `<a class="card" href="${url}">${d.i?`<img src="${d.i}" alt="" loading="lazy">`:""}<div><span class="meta">${esc(d.y)} ${esc(pub)}</span><h3>${hi(title)}</h3>${sn}</div></a>`;
        }).join(""):`<div class="nores"><p>${EN?`No results in this section for “${esc(q0)}”.`:`Няма резултати в този раздел за „${esc(q0)}“.`}</p></div>`;
      };
      renderHitsNow=renderHits;
      renderHits();
      return hits.length;
    };
    document.addEventListener("click",e=>{
      const b=e.target.closest("#stype button");if(!b)return;
      curType=b.dataset.tk;$$("#stype button").forEach(x=>x.classList.toggle("on",x===b));
      const sp=new URLSearchParams(location.search);if(curType)sp.set("type",curType);else sp.delete("type");
      const qs=sp.toString();history.replaceState(null,"",location.pathname+(qs?"?"+qs:""));
      if(renderHitsNow)renderHitsNow();
    });
    fetch("/search-index.json").then(r=>{if(!r.ok)throw new Error(r.status);return r.json()}).then(ix=>{
      runSearch(ix);
      /* hydrate full OCR press text asynchronously for deep full-text matches */
      fetch("/search-index-full.json").then(r=>r.ok?r.json():null).then(fullMap=>{
        if(!fullMap)return;
        ix.forEach(d=>{if(fullMap[d.u])d.x=fullMap[d.u];if(d.ue&&fullMap[d.ue])d.xe=fullMap[d.ue]});
        runSearch(ix);
      }).catch(()=>{});
    }).catch(()=>{info.textContent=L("Търсенето не можа да се зареди. Опитайте отново след малко.","Could not load search. Please try again shortly.");sres.innerHTML=`<div class="nores">${help}</div>`});
  }
}

/* lazy-load placeholders */
document.documentElement.classList.add("js");

/* museum-grade lazy-loaded OpenSeadragon Deep Zoom modal */
let osdPromise=null;
function loadOSD(){
  if(window.OpenSeadragon)return Promise.resolve(window.OpenSeadragon);
  if(!osdPromise)osdPromise=new Promise((res,rej)=>{
    const sc=document.createElement("script");
    sc.src="/assets/vendor/openseadragon.min.js";
    sc.onload=()=>res(window.OpenSeadragon);
    sc.onerror=()=>rej(new Error("OSD load failed"));
    document.head.appendChild(sc);
  });
  return osdPromise;
}
document.addEventListener("click",e=>{
  const btn=e.target.closest(".dz-open");
  if(!btn)return;
  const rawDz=btn.dataset.dz,title=btn.dataset.title||"";
  let dz=null;
  try{dz=rawDz?JSON.parse(rawDz):null}catch(_){dz=null}
  if(!dz||typeof dz.prefix!=="string"||!/^\/img\/dzi\/[A-Za-z0-9]+-[0-9a-f]{8}$/.test(dz.prefix)||!(dz.width>0&&dz.height>0))return;
  const tileSize=Number(dz.tileSize)||256,overlap=Math.max(0,Number(dz.overlap)||0);
  const maxLevel=Math.ceil(Math.log2(Math.max(dz.width,dz.height)));
  const opener=btn;
  const m=document.createElement("div");
  m.className="dz-modal";m.setAttribute("role","dialog");m.setAttribute("aria-modal","true");m.setAttribute("aria-label",title||"Deep Zoom");
  m.innerHTML=`<div class="dz-bar"><span class="dz-cap">${esc(title)}</span><button type="button" data-dza="out" aria-label="${L("Намали","Zoom out")}">−</button><button type="button" data-dza="in" aria-label="${L("Увеличи","Zoom in")}">+</button><button type="button" data-dza="fit">${L("Помести","Fit")}</button><button type="button" data-dza="close" aria-label="${L("Затвори","Close")}">✕</button></div><div class="dz-stage" id="dz-stage"><p class="dz-loading">${L("Зареждане на детайлния преглед…","Loading Deep Zoom…")}</p></div>`;
  const block=ev=>ev.preventDefault();
  m.addEventListener("contextmenu",block);
  m.addEventListener("dragstart",block);
  m.addEventListener("selectstart",block);
  document.body.appendChild(m);document.body.style.overflow="hidden";
  const closeBtn=m.querySelector('[data-dza="close"]');
  if(closeBtn)closeBtn.focus();
  let viewer=null;
  const close=()=>{
    if(viewer){try{viewer.destroy()}catch(_){}}
    m.remove();document.body.style.overflow="";
    document.removeEventListener("keydown",onKey);
    if(opener&&typeof opener.focus==="function")opener.focus();
  };
  const onKey=ev=>{
    if(ev.key==="Escape"){close();return}
    if(ev.key==="Tab"){
      const fs=[...m.querySelectorAll("button,[href],[tabindex]:not([tabindex='-1'])")].filter(el=>!el.disabled);
      if(!fs.length)return;
      const first=fs[0],last=fs[fs.length-1];
      if(ev.shiftKey&&document.activeElement===first){ev.preventDefault();last.focus()}
      else if(!ev.shiftKey&&document.activeElement===last){ev.preventDefault();first.focus()}
    }
  };
  document.addEventListener("keydown",onKey);
  m.addEventListener("click",ev=>{
    const a=ev.target.closest("[data-dza]");
    if(!a)return;
    const act=a.dataset.dza;
    if(act==="close")close();
    else if(viewer&&act==="in")viewer.viewport.zoomBy(1.5);
    else if(viewer&&act==="out")viewer.viewport.zoomBy(1/1.5);
    else if(viewer&&act==="fit")viewer.viewport.goHome();
  });
  loadOSD().then(OSD=>{
    if(!document.body.contains(m))return;
    const stg=m.querySelector("#dz-stage");stg.innerHTML="";
    viewer=OSD({
      element:stg,
      tileSources:{
        width:dz.width,
        height:dz.height,
        tileSize:tileSize,
        tileOverlap:overlap,
        minLevel:0,
        maxLevel:maxLevel,
        getTileUrl:(level,x,y)=>`${dz.prefix}/${level}/${x}_${y}.webp`
      },
      showNavigationControl:false,
      gestureSettingsMouse:{clickToZoom:true,dblClickToZoom:true,scrollToZoom:true},
      gestureSettingsTouch:{pinchToZoom:true,dblClickToZoom:true,dragToPan:false},
      animationTime:0.4,
      maxZoomPixelRatio:1.0,
      minZoomImageRatio:0.85,
      visibilityRatio:0.8
    });
    viewer.addHandler("zoom",()=>{
      const hz=viewer.viewport.getHomeZoom();
      viewer.gestureSettingsTouch.dragToPan=viewer.viewport.getZoom()>hz*1.02;
    });
  }).catch(()=>{
    const stg=m.querySelector("#dz-stage");
    if(stg)stg.innerHTML=`<p class="dz-loading">${L("Грешка при зареждане на прегледа.","Failed to load Deep Zoom viewer.")}</p>`;
  });
});
$$(".lq").forEach(a=>{const im=$("img",a);if(!im)return;const d=()=>a.classList.add("ld");if(im.complete&&im.naturalWidth)d();else{im.addEventListener("load",d,{once:true});im.addEventListener("error",d,{once:true})}});

/* press filters (type x decade x quick search) */
if($(".pf")){
  const st={t:"",d:"",q:""},cards=$$(".cards .card[data-type]"),cnt=$("#pcount"),pq=$("#pq");
  const up=()=>{
    const q=st.q.trim().toLowerCase(),qAlt=q&&/[a-z]/i.test(q)?lat2cyr(q):"";
    let n=0;
    cards.forEach(c=>{
      let ok=(!st.t||c.dataset.type===st.t)&&(!st.d||c.dataset.dec===st.d);
      if(ok&&q){const tx=c.textContent.toLowerCase();ok=tx.includes(q)||(qAlt&&tx.includes(qAlt))}
      c.style.display=ok?"":"none";if(ok)n++;
    });
    if(cnt)cnt.textContent=(st.t||st.d||q)?(EN?`${n} of ${cards.length} items`:`${n} от ${cards.length} материала`):"";
  };
  document.addEventListener("click",e=>{const b=e.target.closest(".pf button[data-g]");if(!b)return;$$("button",b.parentNode).forEach(x=>x.classList.toggle("on",x===b));st[b.dataset.g]=b.dataset.v;up()});
  if(pq){let tm;pq.addEventListener("input",()=>{clearTimeout(tm);tm=setTimeout(()=>{st.q=pq.value;up()},120)})}
}

/* painting contextmenu & drag protection */
document.addEventListener("contextmenu",e=>{const im=e.target.closest("img");if(im&&(im.currentSrc||im.src||"").includes("/img/a/"))e.preventDefault()});
document.addEventListener("dragstart",e=>{const im=e.target.closest("img");if(im&&(im.currentSrc||im.src||"").includes("/img/a/"))e.preventDefault()});

/* Zaraz analytics & consent hooks (no-op until Cloudflare Zaraz is enabled) */
const zTrack=(ev,props)=>{try{if(window.zaraz&&typeof window.zaraz.track==="function")window.zaraz.track(ev,props||{})}catch(_){}};
const artMatch=location.pathname.match(/^\/(?:kartini|en\/paintings)\/(\d+)\/$/);
if(artMatch)zTrack("ViewContent",{content_type:"artwork",content_ids:["VG-"+artMatch[1]],lang:EN?"en":"bg"});
document.addEventListener("click",e=>{
  const dzBtn=e.target.closest(".dz-open");
  if(dzBtn&&artMatch)zTrack("ViewContent",{content_type:"artwork",content_ids:["VG-"+artMatch[1]],method:"deep_zoom"});
  const mail=e.target.closest('a[href^="mailto:"]');
  if(mail)zTrack("Contact",{method:"mailto",href:mail.getAttribute("href"),page:location.pathname});
  const cta=e.target.closest('a[href*="/printove/"],a[href*="/en/prints/"],a[href*="/podkrepi/"],a[href*="/en/support/"]');
  if(cta)zTrack("SelectContent",{target:cta.getAttribute("href"),page:location.pathname});
  const cBtn=e.target.closest("[data-consent]");
  if(cBtn){
    if(window.zaraz&&window.zaraz.consent&&typeof window.zaraz.consent.setAll==="function")showConsentBanner(true);
    else alert(L("Бисквитките за статистика все още не са активирани на сайта.","Analytics cookies are not currently active on this site."));
  }
});
function hasZarazConsentCookie(){return /(?:^|;\s*)cf_consent=/.test(document.cookie)}
function showConsentBanner(force){
  if(!force&&hasZarazConsentCookie())return;
  if($(".cb"))return;
  const b=document.createElement("div");b.className="cb";b.setAttribute("role","region");b.setAttribute("aria-label",L("Съгласие за бисквитки","Cookie consent"));
  const txt=L(
    'Използваме бисквитки за статистика (GA4) и кампании (Meta) само с Ваше съгласие. <a href="/poveritelnost/">Поверителност</a>.',
    'We use analytics (GA4) and campaign (Meta) cookies only with your consent. <a href="/en/privacy/">Privacy</a>.'
  );
  b.innerHTML=`<p>${txt}</p><div class="cb-acts"><button type="button" class="cb-ok">${L("Приемам","Accept")}</button><button type="button" class="cb-no">${L("Отказвам","Decline")}</button></div>`;
  const decide=allow=>{
    try{
      if(window.zaraz&&window.zaraz.consent&&typeof window.zaraz.consent.setAll==="function"){
        window.zaraz.consent.setAll(allow);
        if(allow&&typeof window.zaraz.consent.sendQueuedEvents==="function")window.zaraz.consent.sendQueuedEvents();
      }
    }catch(_){}
    document.body.classList.remove("has-cb");
    b.remove();
  };
  $(".cb-ok",b).addEventListener("click",()=>decide(true));
  $(".cb-no",b).addEventListener("click",()=>decide(false));
  document.body.appendChild(b);
  document.body.classList.add("has-cb");
}
const initConsent=()=>{if(window.zaraz&&window.zaraz.consent&&typeof window.zaraz.consent.setAll==="function")showConsentBanner(false)};
if(window.zaraz&&window.zaraz.consent&&typeof window.zaraz.consent.setAll==="function")initConsent();
else{
  document.addEventListener("zarazConsentAPIReady",initConsent,{once:true});
  setTimeout(initConsent,1200);
}
})();
