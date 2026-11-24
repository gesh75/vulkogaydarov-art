(()=>{"use strict";
const EN=document.documentElement.lang==="en",L=(b,e)=>EN?e:b;
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
/* legacy hash URLs from the prototype -> real pages */
const h=location.hash;if(h.startsWith("#/")){const p=h.slice(2).split("/"),m={timeline:"/hronologia/",gallery:"/kartini/",press:"/presa/",about:"/za-arhiva/",doc:"/presa/"+(p[1]||"")+"/",search:"/search/?q="+(p[1]||"")};if(m[p[0]]&&location.pathname==="/")location.replace(m[p[0]])}
/* filters */
document.addEventListener("click",e=>{const b=e.target.closest(".filters button");if(!b)return;$$("button",b.parentNode).forEach(x=>x.classList.toggle("on",x===b));
if("f"in b.dataset)$$(".grid figure").forEach(f=>f.style.display=!b.dataset.f||f.dataset.t===b.dataset.f?"":"none");
if("k"in b.dataset)$$(".ev").forEach(f=>f.style.display=!b.dataset.k||f.dataset.k===b.dataset.k?"":"none")});
/* text size + copy link */
let fs=+(localStorage.fs||1);const setfs=()=>document.documentElement.style.setProperty("--fs",fs);setfs();
document.addEventListener("click",e=>{const b=e.target.closest("[data-fs]");if(b){fs=Math.min(1.6,Math.max(.85,fs+.12*(+b.dataset.fs)));localStorage.fs=fs;setfs()}
const c=e.target.closest("[data-copy]");if(c)navigator.clipboard?.writeText(c.dataset.copy).then(()=>{const t=c.textContent;c.textContent=L("Копирано ✓","Copied ✓");setTimeout(()=>c.textContent=t,1500)})});
/* zoom viewer */
let V=null;
function openVZ(list,idx){const st={s:1,x:0,y:0,i:idx};const o=document.createElement("div");o.className="vz";o.setAttribute("role","dialog");o.setAttribute("aria-modal","true");
o.innerHTML='<div class="bar"><span class="cap"></span><button data-a="out" aria-label="'+L("Намали","Zoom out")+'">−</button><button data-a="in" aria-label="'+L("Увеличи","Zoom in")+'">+</button><button data-a="fit">'+L("Побери","Fit")+'</button><button data-a="one">100%</button><button data-a="x" aria-label="'+L("Затвори","Close")+'">✕</button></div><div class="stage"><img alt=""></div>'+(list.length>1?'<button class="nv l" data-a="prev" aria-label="'+L("Предишна","Previous")+'">‹</button><button class="nv r" data-a="next" aria-label="'+L("Следваща","Next")+'">›</button>':"");
document.body.append(o);document.body.style.overflow="hidden";const stg=$(".stage",o),img=$("img",o),cap=$(".cap",o);let nw=1,nh=1,fit=1;
const apply=()=>img.style.transform=`translate(${st.x}px,${st.y}px) scale(${st.s})`;
const clamp=()=>{const W=stg.clientWidth,H=stg.clientHeight,w=nw*st.s,hh=nh*st.s;st.x=w<=W?(W-w)/2:Math.min(0,Math.max(W-w,st.x));st.y=hh<=H?(H-hh)/2:Math.min(0,Math.max(H-hh,st.y))};
const zoomAt=(f,cx,cy)=>{const n=Math.min(8*fit+1,Math.max(fit,st.s*f)),r=n/st.s;st.x=cx-(cx-st.x)*r;st.y=cy-(cy-st.y)*r;st.s=n;clamp();apply()};
const doFit=()=>{fit=Math.min(stg.clientWidth/nw,stg.clientHeight/nh);st.s=fit;clamp();apply()};
const load=i=>{st.i=(i+list.length)%list.length;const it=list[st.i];cap.textContent=(it.dataset.cap||"")+(list.length>1?`  (${st.i+1}/${list.length})`:"");img.style.visibility="hidden";img.onload=()=>{nw=img.naturalWidth;nh=img.naturalHeight;doFit();img.style.visibility=""};img.src=it.dataset.full};
const close=()=>{o.remove();document.body.style.overflow="";document.removeEventListener("keydown",key);V=null};
const key=e=>{if(e.key==="Escape")close();else if(e.key==="+"||e.key==="=")zoomAt(1.4,stg.clientWidth/2,stg.clientHeight/2);else if(e.key==="-")zoomAt(1/1.4,stg.clientWidth/2,stg.clientHeight/2);else if(e.key==="ArrowRight"&&list.length>1)load(st.i+1);else if(e.key==="ArrowLeft"&&list.length>1)load(st.i-1);else if(e.key==="0")doFit()};document.addEventListener("keydown",key);
o.addEventListener("click",e=>{const a=e.target.closest("[data-a]")?.dataset.a;if(!a)return;const cx=stg.clientWidth/2,cy=stg.clientHeight/2;({x:close,in:()=>zoomAt(1.5,cx,cy),out:()=>zoomAt(1/1.5,cx,cy),fit:doFit,one:()=>zoomAt(1/st.s,cx,cy),prev:()=>load(st.i-1),next:()=>load(st.i+1)})[a]()});
stg.addEventListener("wheel",e=>{e.preventDefault();const r=stg.getBoundingClientRect();zoomAt(e.deltaY<0?1.2:1/1.2,e.clientX-r.left,e.clientY-r.top)},{passive:false});
const P=new Map();let d0=0,last=0;
stg.addEventListener("pointerdown",e=>{stg.setPointerCapture(e.pointerId);P.set(e.pointerId,[e.clientX,e.clientY]);stg.classList.add("drag");if(P.size===2){const[a,b]=[...P.values()];d0=Math.hypot(a[0]-b[0],a[1]-b[1])}const n=Date.now();if(n-last<300&&P.size===1){const r=stg.getBoundingClientRect();st.s>fit*1.05?doFit():zoomAt(2.5,e.clientX-r.left,e.clientY-r.top)}last=n});
stg.addEventListener("pointermove",e=>{if(!P.has(e.pointerId))return;const p=P.get(e.pointerId);if(P.size===1){st.x+=e.clientX-p[0];st.y+=e.clientY-p[1];clamp();apply()}P.set(e.pointerId,[e.clientX,e.clientY]);if(P.size===2){const[a,b]=[...P.values()],d=Math.hypot(a[0]-b[0],a[1]-b[1]),r=stg.getBoundingClientRect();if(d0)zoomAt(d/d0,(a[0]+b[0])/2-r.left,(a[1]+b[1])/2-r.top);d0=d}});
const up=e=>{P.delete(e.pointerId);d0=0;if(!P.size)stg.classList.remove("drag")};stg.addEventListener("pointerup",up);stg.addEventListener("pointercancel",up);addEventListener("resize",()=>{if(V)doFit()});
V=o;load(idx);$("[data-a=x]",o).focus()}
document.addEventListener("click",e=>{const a=e.target.closest("[data-vz]");if(!a)return;e.preventDefault();const g=a.dataset.grp,list=g?$$(`[data-vz][data-grp="${g}"]`):[a];openVZ(list,list.indexOf(a))});
/* search page */
const sres=$("#sres");if(sres){const q0=new URLSearchParams(location.search).get("q")||"";const sq=$("#sq"),info=$("#sinfo");sq.value=q0;
const esc=s=>s.replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));const rx=s=>s.replace(/[.*+?^${}()|[\]\\]/g,"\\$&");
const SUG=["Есенна мъгла","Девин","Златоград"];
const help=`<p>Опитайте например: ${SUG.map(x=>`<a href="/search/?q=${encodeURIComponent(x)}">„${x}“</a>`).join(", ")}.</p><p><a class="btn" href="/kartini/">Разгледай картините</a><a class="btn alt" href="/presa/">Прегледай пресата</a><a class="btn alt" href="/hronologia/">Хронология</a></p>`;
if(!q0.trim()){sres.innerHTML=`<div class="nores"><p>Въведете име, издание или дума от текста. Търсенето обхваща картините, статиите в пресата и хронологията.</p>${help}</div>`}
else{info.innerHTML='<span class="spin" aria-hidden="true"></span>Зареждане на търсенето…';
fetch("/search-index.json").then(r=>{if(!r.ok)throw new Error(r.status);return r.json()}).then(ix=>{
const q=q0.trim().toLowerCase();let terms=[q];const score=(d,ts)=>{const t=d.t.toLowerCase(),p=d.p.toLowerCase(),x=(d.x||"").toLowerCase();let s=0;for(const w of ts){const a=(t.includes(w)?3:0)+(p.includes(w)?1:0)+(x.includes(w)?2:0);if(!a)return 0;s+=a}return s};
let hits=ix.map(d=>({d,s:score(d,terms)})).filter(h=>h.s);
if(!hits.length&&q.includes(" ")){terms=q.split(/\s+/).filter(w=>w.length>1);hits=ix.map(d=>({d,s:score(d,terms)})).filter(h=>h.s)}
hits.sort((a,b)=>b.s-a.s);
if(!hits.length){info.textContent=`Няма резултати за „${q0}“.`;sres.innerHTML=`<div class="nores"><p><b>Не намерихме „${esc(q0)}“.</b> Проверете правописа или опитайте по-кратка дума (например само корена на думата) или друго име.</p>${help}</div>`;return}
const re=new RegExp(terms.map(rx).join("|"),"gi"),hi=s=>esc(s).replace(re,m=>`<mark>${m}</mark>`);
info.textContent=`${hits.length} резултата за „${q0}“`;
sres.innerHTML=hits.map(({d})=>{const lx=(d.x||"").toLowerCase();const k=d.x?Math.min(...terms.map(w=>lx.indexOf(w)).filter(v=>v>=0).concat([1e9])):-1;const sn=d.x&&k<1e9?`<p class="meta">…${hi(d.x.slice(Math.max(0,k-80),k+140))}…</p>`:"";return `<a class="card" href="${d.u}">${d.i?`<img src="${d.i}" alt="" loading="lazy">`:""}<div><span class="meta">${esc(d.y)} ${esc(d.p)}</span><h3>${hi(d.t)}</h3>${sn}</div></a>`}).join("")
}).catch(()=>{info.textContent="Търсенето не можа да се зареди. Опитайте отново след малко.";sres.innerHTML=`<div class="nores">${help}</div>`})}}
/* lazy-load placeholders: shimmer only until the image has loaded */
document.documentElement.classList.add("js");
$$(".lq").forEach(a=>{const im=$("img",a);if(!im)return;const d=()=>a.classList.add("ld");if(im.complete&&im.naturalWidth)d();else{im.addEventListener("load",d,{once:true});im.addEventListener("error",d,{once:true})}});
/* press filters (type x decade) */
if($(".pf")){const st={t:"",d:""},cards=$$(".cards .card[data-type]"),cnt=$("#pcount");
const up=()=>{let n=0;cards.forEach(c=>{const ok=(!st.t||c.dataset.type===st.t)&&(!st.d||c.dataset.dec===st.d);c.style.display=ok?"":"none";if(ok)n++});if(cnt)cnt.textContent=(st.t||st.d)?(EN?`${n} of ${cards.length} items`:`${n} от ${cards.length} материала`):""};
document.addEventListener("click",e=>{const b=e.target.closest(".pf button[data-g]");if(!b)return;st[b.dataset.g]=b.dataset.v;up()})}
/* YouTube lite embed (youtube-nocookie): iframe is created only after click */
document.addEventListener("click",e=>{const y=e.target.closest("a[data-yt]");if(!y||e.metaKey||e.ctrlKey||e.shiftKey)return;e.preventDefault();const f=document.createElement("iframe");f.src="https://www.youtube-nocookie.com/embed/"+encodeURIComponent(y.dataset.yt)+"?autoplay=1&rel=0";f.title=y.dataset.title||L("Видео","Video");f.allow="autoplay; encrypted-media; picture-in-picture; fullscreen";f.allowFullscreen=true;f.referrerPolicy="strict-origin-when-cross-origin";y.replaceWith(f);f.focus()});
})();
