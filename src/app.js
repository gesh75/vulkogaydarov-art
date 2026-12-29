(()=>{"use strict";
const EN=document.documentElement.lang==="en",L=(b,e)=>EN?e:b;
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];

/* White Cube museum showcase: edge-to-edge cover framing + zero-gap camera choreography + fit/motion/pause controls + smooth atmospheric audio fade */
(function(){
  const root=$("[data-wc-showcase]");
  if(!root)return;
  const reduced=matchMedia("(prefers-reduced-motion: reduce)").matches;
  const slides=$$(".wc-slide",root);
  if(!slides.length)return;
  const stageEl=$(".wc-stage",root);
  const linkEl=$("[data-wc-link]",root),metaEl=$("[data-wc-meta]",root),cntEl=$("[data-wc-count]",root);
  const prevBtn=$("[data-wc-prev]",root),nextBtn=$("[data-wc-next]",root),pauseBtn=$("[data-wc-pause]",root),motionBtn=$("[data-wc-motion]",root),fitBtn=$("[data-wc-fit]",root);
  const INTERVAL=8000,KB_DUR=9400,FADE_MS=1400,MOTION_KEY="vgHomeMotion",FIT_KEY="vgHomeFit";
  let savedMotion=null,savedFit=null;
  try{savedMotion=localStorage.getItem(MOTION_KEY);savedFit=localStorage.getItem(FIT_KEY)}catch{}
  let motionOn=reduced?false:(savedMotion==="0"?false:true);
  let fitContain=(savedFit==="contain");
  let cur=0,timer=null,paused=reduced,kbAnim=null,prevTimer=null,rzTimer=null;

  const clamp=(v,lo,hi)=>Math.max(lo,Math.min(hi,v));
  const updateFitUI=()=>{
    root.classList.toggle("fit-contain",fitContain);
    if(!fitBtn)return;
    fitBtn.setAttribute("aria-pressed",String(fitContain));
    fitBtn.textContent=fitContain?L("Запълни кадъра","Fill frame"):L("Цяло платно","Full canvas");
  };
  const layoutSlide=slide=>{
    const W=stageEl?stageEl.clientWidth:0;
    const H=stageEl?stageEl.clientHeight:0;
    const fg=slide?$(".wc-fg",slide):null;
    if(fitContain||!W||!H||!fg){
      if(fg){fg.style.width="";fg.style.height=""}
      return {W,H,coverW:W,coverH:H};
    }
    let imgAR=0;
    if(fg.complete&&fg.naturalWidth>0&&!fg.dataset.src){
      imgAR=fg.naturalWidth/fg.naturalHeight;
    }else{
      const dw=parseFloat(slide.dataset.w)||1600;
      const dh=parseFloat(slide.dataset.h)||1200;
      imgAR=dw/dh;
    }
    const stageAR=W/H;
    let coverW,coverH;
    if(imgAR<stageAR){
      coverW=Math.ceil(W+2);
      coverH=Math.ceil(coverW/imgAR);
    }else{
      coverH=Math.ceil(H+2);
      coverW=Math.ceil(coverH*imgAR);
    }
    fg.style.width=coverW+"px";
    fg.style.height=coverH+"px";
    return {W,H,coverW,coverH};
  };
  const hydrate=idx=>{
    const s=slides[(idx+slides.length)%slides.length];
    if(!s)return;
    const amb=$(".wc-amb",s);
    if(amb&&amb.loading==="lazy")amb.loading="eager";
    const im=$(".wc-fg",s)||$("img",s);
    if(!im)return;
    if(im.dataset.src){
      im.addEventListener("load",()=>{
        if(slides[cur]===s)startKB(s,cur);
        else layoutSlide(s);
      },{once:true});
      im.src=im.dataset.src;
      delete im.dataset.src;
    }
    if(im.dataset.srcset){im.srcset=im.dataset.srcset;delete im.dataset.srcset}
    if(im.loading==="lazy")im.loading="eager";
  };
  const clearKB=slide=>{
    if(kbAnim){kbAnim.cancel();kbAnim=null}
    if(slide){
      const el=$(".wc-kb",slide);
      if(el)el.style.transform="";
    }
  };
  const startKB=(slide,idx)=>{
    clearKB(slide);
    if(!slide)return;
    const el=$(".wc-kb",slide);
    if(!el)return;
    const {W,H,coverW,coverH}=layoutSlide(slide);
    if(fitContain){
      if(!motionOn||paused||typeof el.animate!=="function")return;
      const sign=(idx%2===0)?1:-1;
      const frames=sign>0
        ?[{transform:"translate3d(0%,0%,0) scale(1)"},{transform:"translate3d(-1.8%,-1.2%,0) scale(1.12)"}]
        :[{transform:"translate3d(1.8%,-1.0%,0) scale(1.12)"},{transform:"translate3d(0%,0%,0) scale(1)"}];
      kbAnim=el.animate(frames,{duration:KB_DUR,easing:"cubic-bezier(0.25, 0.1, 0.25, 1)",fill:"forwards"});
      return;
    }
    const maxTx=s=>Math.max(0,(s*coverW-W)/2-1);
    const maxTy=s=>Math.max(0,(s*coverH-H)/2-1);
    const fx=(parseFloat(slide.dataset.fx)||50)/100;
    const fy=(parseFloat(slide.dataset.fy)||50)/100;
    const fxOff=s=>clamp((0.5-fx)*coverW*s,-maxTx(s),maxTx(s));
    const fyOff=s=>clamp((0.5-fy)*coverH*s,-maxTy(s),maxTy(s));
    const tf=(s,tx,ty)=>{
      const cx=clamp(tx,-maxTx(s),maxTx(s));
      const cy=clamp(ty,-maxTy(s),maxTy(s));
      return `translate3d(${cx.toFixed(1)}px,${cy.toFixed(1)}px,0) scale(${s.toFixed(4)})`;
    };
    if(!motionOn||paused||typeof el.animate!=="function"){
      el.style.transform=tf(1,fxOff(1),fyOff(1));
      return;
    }
    const cam=slide.dataset.cam||"slow-push";
    const sign=(idx%2===0)?1:-1;
    let frames;
    if(cam==="reveal-pan"){
      frames=[
        {offset:0,transform:tf(1.26,fxOff(1.26)+sign*maxTx(1.26)*0.78,fyOff(1.26)+maxTy(1.26)*0.40)},
        {offset:0.5,transform:tf(1.16,fxOff(1.16)-sign*maxTx(1.16)*0.72,fyOff(1.16)-maxTy(1.16)*0.25)},
        {offset:1,transform:tf(1,fxOff(1),fyOff(1))},
      ];
    }else if(cam==="tilt-drift"){
      frames=[
        {offset:0,transform:tf(1.14,sign*maxTx(1.14)*0.65,maxTy(1.14)*0.88)},
        {offset:0.55,transform:tf(1.06,-sign*maxTx(1.06)*0.35,-maxTy(1.06)*0.25)},
        {offset:1,transform:tf(1,-sign*maxTx(1)*0.45,-maxTy(1)*0.82)},
      ];
    }else if(cam==="tilt-rise"){
      frames=[
        {offset:0,transform:tf(1.14,-sign*maxTx(1.14)*0.65,-maxTy(1.14)*0.86)},
        {offset:0.55,transform:tf(1.06,sign*maxTx(1.06)*0.35,maxTy(1.06)*0.25)},
        {offset:1,transform:tf(1,sign*maxTx(1)*0.45,maxTy(1)*0.82)},
      ];
    }else if(cam==="wide-sweep"){
      frames=[
        {transform:tf(1.18,sign*maxTx(1.18)*0.88,fyOff(1.18)+maxTy(1.18)*0.32)},
        {transform:tf(1.04,-sign*maxTx(1.04)*0.88,fyOff(1.04)-maxTy(1.04)*0.32)},
      ];
    }else{
      frames=[
        {transform:tf(1.02,fxOff(1.02),fyOff(1.02)+maxTy(1.02)*0.28)},
        {transform:tf(1.24,fxOff(1.24)-sign*maxTx(1.24)*0.45,fyOff(1.24)-maxTy(1.24)*0.35)},
      ];
    }
    kbAnim=el.animate(frames,{duration:KB_DUR,easing:"cubic-bezier(0.25, 0.1, 0.25, 1)",fill:"forwards"});
  };
  const schedule=()=>{
    if(timer){clearTimeout(timer);timer=null}
    if(!paused&&slides.length>1)timer=setTimeout(()=>show(cur+1,true),INTERVAL);
  };
  const updatePauseUI=()=>{
    if(!pauseBtn)return;
    pauseBtn.setAttribute("aria-pressed",String(paused));
    pauseBtn.innerHTML=paused?"&#9654;":"&#10074;&#10074;";
    pauseBtn.setAttribute("aria-label",paused?L("Продължи слайдшоуто","Resume slideshow"):L("Пауза на слайдшоуто","Pause slideshow"));
    pauseBtn.setAttribute("title",paused?L("Продължи слайдшоуто","Resume slideshow"):L("Пауза на слайдшоуто","Pause slideshow"));
  };
  const updateMotionUI=()=>{
    if(!motionBtn)return;
    motionBtn.setAttribute("aria-pressed",String(motionOn));
    motionBtn.textContent=motionOn?L("Движение: вкл.","Motion: on"):L("Движение: изкл.","Motion: off");
  };
  const show=(idx,animate)=>{
    const next=(idx+slides.length)%slides.length;
    if(animate&&next===cur)return;
    const old=slides[cur];
    cur=next;
    const s=slides[cur];
    hydrate(cur);hydrate(cur+1);hydrate(cur-1);
    slides.forEach((x,j)=>{if(j!==cur&&x!==old)x.classList.remove("on","prev")});
    if(animate&&old!==s){
      old.classList.remove("on");old.classList.add("prev");
      if(prevTimer)clearTimeout(prevTimer);
      prevTimer=setTimeout(()=>old.classList.remove("prev"),FADE_MS+80);
    }
    s.classList.remove("prev");s.classList.add("on");
    if(linkEl){linkEl.textContent=s.dataset.title||"";linkEl.href=s.dataset.href||"#"}
    if(metaEl)metaEl.textContent=s.dataset.meta||"";
    if(cntEl)cntEl.textContent=(cur+1)+" / "+slides.length;
    startKB(s,cur);
    schedule();
  };
  updateFitUI();
  if(prevBtn)prevBtn.addEventListener("click",()=>show(cur-1,true));
  if(nextBtn)nextBtn.addEventListener("click",()=>show(cur+1,true));
  if(pauseBtn){
    updatePauseUI();
    pauseBtn.addEventListener("click",()=>{
      paused=!paused;
      updatePauseUI();
      if(paused){
        if(kbAnim)kbAnim.pause();
      }else{
        if(kbAnim)kbAnim.play();
        else if(motionOn)startKB(slides[cur],cur);
      }
      schedule();
    });
  }
  if(motionBtn){
    updateMotionUI();
    motionBtn.addEventListener("click",()=>{
      motionOn=!motionOn;
      try{localStorage.setItem(MOTION_KEY,motionOn?"1":"0")}catch{}
      updateMotionUI();
      startKB(slides[cur],cur);
    });
  }
  if(fitBtn){
    fitBtn.addEventListener("click",()=>{
      fitContain=!fitContain;
      try{localStorage.setItem(FIT_KEY,fitContain?"contain":"cover")}catch{}
      updateFitUI();
      slides.forEach(layoutSlide);
      startKB(slides[cur],cur);
    });
  }
  window.addEventListener("resize",()=>{
    clearTimeout(rzTimer);
    rzTimer=setTimeout(()=>{
      slides.forEach(layoutSlide);
      startKB(slides[cur],cur);
    },120);
  });
  show(0,false);

  /* Smooth atmospheric guitar fade-in / fade-out (user gesture only, credit hidden when stopped) */
  const mBtn=$("[data-wc-music]",root),au=$("[data-wc-audio]",root),creditEl=$("[data-wc-credit]",root);
  if(mBtn&&au){
    const TARGET_VOL=0.26;
    let playing=false,fadeRaf=null;
    const cancelFade=()=>{if(fadeRaf){cancelAnimationFrame(fadeRaf);fadeRaf=null}};
    const setMusicUI=on=>{
      mBtn.setAttribute("aria-pressed",String(on));
      mBtn.textContent=on?L("\u266a Музика: вкл.","\u266a Music: on"):L("\u266a Музика: изкл.","\u266a Music: off");
      if(creditEl)creditEl.hidden=!on;
    };
    const fadeTo=(target,dur,onDone)=>{
      cancelFade();
      const start=au.volume,t0=performance.now();
      const step=now=>{
        const p=Math.min(1,(now-t0)/dur);
        au.volume=Math.max(0,Math.min(1,start+(target-start)*p));
        if(p<1)fadeRaf=requestAnimationFrame(step);
        else{fadeRaf=null;if(onDone)onDone()}
      };
      fadeRaf=requestAnimationFrame(step);
    };
    setMusicUI(false);
    au.addEventListener("pause",()=>{
      if(playing){playing=false;cancelFade();setMusicUI(false)}
    });
    mBtn.addEventListener("click",()=>{
      if(!playing){
        au.volume=0;
        const p=au.play();
        if(p&&p.then){
          p.then(()=>{
            playing=true;
            setMusicUI(true);
            fadeTo(TARGET_VOL,2000);
          }).catch(()=>{
            playing=false;
            setMusicUI(false);
          });
        }else{
          playing=true;
          setMusicUI(true);
          fadeTo(TARGET_VOL,2000);
        }
      }else{
        playing=false;
        setMusicUI(false);
        fadeTo(0,900,()=>{au.pause()});
      }
    });
  }
})();

/* Artist section: gentle crossfade between VG-0398 and VG-0561 */
$$("[data-portrait-swap]").forEach(box=>{
  const slides=$$(".ap-slide",box);
  if(slides.length<2)return;
  const cap=$("[data-ap-cap]",box),cnt=$("[data-ap-count]",box);
  const pv=$("[data-ap-prev]",box),nx=$("[data-ap-next]",box);
  const reduced=matchMedia("(prefers-reduced-motion: reduce)").matches;
  let cur=0,timer=null,stopped=reduced;
  const stopAuto=()=>{stopped=true;if(timer){clearInterval(timer);timer=null}};
  const show=i=>{
    cur=(i+slides.length)%slides.length;
    slides.forEach((s,j)=>s.classList.toggle("on",j===cur));
    const s=slides[cur];
    if(cap){cap.textContent=s.dataset.cap||"";cap.href=s.dataset.href||"#"}
    if(cnt)cnt.textContent=(cur+1)+" / "+slides.length;
  };
  if(pv)pv.addEventListener("click",()=>{stopAuto();show(cur-1)});
  if(nx)nx.addEventListener("click",()=>{stopAuto();show(cur+1)});
  box.addEventListener("mouseenter",stopAuto,{once:true});
  box.addEventListener("focusin",stopAuto,{once:true});
  if(!stopped)timer=setInterval(()=>show(cur+1),10000);
});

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
  const closeSm=()=>{if(!sm.hidden)sm.hidden=true};
  const toggleModal=open=>{sm.hidden=!open;if(open&&smin){smin.focus();smin.select()}else if(!open){sopen.focus()}};
  sopen.addEventListener("click",()=>toggleModal(true));
  if(sclose)sclose.addEventListener("click",()=>toggleModal(false));
  sm.addEventListener("click",e=>{if(e.target===sm)toggleModal(false)});
  const sform=$(".smodal-form",sm);
  if(sform)sform.addEventListener("submit",closeSm);
  sm.querySelectorAll(".smodal-tags a").forEach(a=>a.addEventListener("click",closeSm));
  window.addEventListener("pageshow",closeSm);
  window.addEventListener("popstate",closeSm);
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

/* sessionStorage helpers for contextual artwork navigation & gallery restore */
const CTX_KEY="vgGalleryCtx";
const loadCtx=()=>{try{return JSON.parse(sessionStorage.getItem(CTX_KEY)||"null")}catch{return null}};
const saveCtx=c=>{try{sessionStorage.setItem(CTX_KEY,JSON.stringify(c))}catch{}};
const navEntryType=()=>{try{const e=performance.getEntriesByType&&performance.getEntriesByType("navigation")[0];return e?e.type:""}catch{return ""}};
const focusArtCard=(root,id)=>{
  if(!id||!root)return false;
  const a=root.querySelector(`figure a[href$="/${CSS.escape(id)}/"]`);
  if(!a)return false;
  const fig=a.closest("figure");
  if(fig){fig.classList.add("ctx-focus");setTimeout(()=>fig.classList.remove("ctx-focus"),2200);fig.scrollIntoView({behavior:"smooth",block:"center"})}
  return true;
};

/* gallery filters (genre x theme x technique + search + sort + URL sync + progressive load + context restore) */
const gfBar=$(".gf"),ggrid=$("#ggrid");
if(gfBar&&ggrid){
  const st={g:"",th:"",t:"",q:"",sort:"cat",limit:48};
  const cnt=$("#gcount"),moreBox=$("#gmore"),moreBtn=$("#gmore-btn"),allBtn=$("#gall-btn");
  const gq=$("#gq"),gsort=$("#gsort"),gtech=$("#gtech");
  if(gsort&&ggrid.dataset.sortDefault&&!new URLSearchParams(location.search).get("sort")){gsort.value=ggrid.dataset.sortDefault;st.sort=ggrid.dataset.sortDefault}
  let gData=null,gProm=null,lastFiltered=[];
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
  const syncBtns=()=>{
    $$(".gf button[data-gg]").forEach(x=>x.classList.toggle("on",x.dataset.gg===st.g));
    $$(".gf button[data-gth]").forEach(x=>x.classList.toggle("on",x.dataset.gth===st.th));
    if(gq&&gq.value!==st.q)gq.value=st.q;
    if(gsort&&gsort.value!==st.sort)gsort.value=st.sort;
    if(gtech&&gtech.value!==st.t)gtech.value=st.t;
  };
  const renderG=(restoreId)=>{
    syncUrl();
    return ensureData().then(data=>{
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
      lastFiltered=rows.map(({it})=>({n:it.n,t:EN?it.te:it.t}));
      if(restoreId){
        const rIdx=rows.findIndex(({it})=>it.n===restoreId);
        if(rIdx>=st.limit)st.limit=Math.ceil((rIdx+1)/48)*48;
      }
      const total=rows.length,shown=Math.min(total,st.limit);
      ggrid.innerHTML=total?rows.slice(0,shown).map(({it})=>figHtml(it)).join(""):`<p class="nores">${L("Няма намерени творби по избраните критерии.","No works match the selected filters.")}</p>`;
      markLq(ggrid);
      if(cnt)cnt.textContent=EN?`Showing ${shown} of ${total} works`:`Показани ${shown} от ${total} творби`;
      if(moreBox){
        moreBox.hidden=shown>=total;
        if(moreBtn)moreBtn.textContent=EN?`Load ${Math.min(48,total-shown)} more`:`Покажи още ${Math.min(48,total-shown)}`;
        if(allBtn)allBtn.textContent=EN?`Show all (${total})`:`Покажи всички (${total})`;
      }
      if(restoreId)requestAnimationFrame(()=>focusArtCard(ggrid,restoreId));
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

  /* Save gallery context before opening an artwork */
  ggrid.addEventListener("click",e=>{
    const a=e.target.closest("figure a[href]");
    if(!a||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
    const m=(a.getAttribute("href")||"").match(/\/(?:kartini|en\/paintings)\/(\d+)\//);
    if(!m)return;
    const ids=lastFiltered.length?lastFiltered.map(x=>x.n):[];
    const titles=lastFiltered.length?Object.fromEntries(lastFiltered.map(x=>[x.n,x.t])):{};
    saveCtx({lang:EN?"en":"bg",path:location.pathname,url:location.pathname+location.search,label:($("h1")?.textContent||"").trim(),st:{...st},scrollY:window.scrollY,lastId:m[1],ids,titles,returning:false,ts:Date.now()});
  });

  /* Restore filters & scroll position when returning from an artwork */
  const ctx=loadCtx();
  const isBack=ctx&&ctx.path===location.pathname&&ctx.lastId&&(ctx.returning||navEntryType()==="back_forward"||/\/(?:kartini|en\/paintings)\/\d+\//.test(document.referrer||""));
  if(isBack&&ctx.st){
    Object.assign(st,{g:ctx.st.g||"",th:ctx.st.th||"",t:ctx.st.t||"",q:ctx.st.q||"",sort:ctx.st.sort||st.sort,limit:Math.max(48,Number(ctx.st.limit)||48)});
    syncBtns();
    const rid=ctx.lastId;
    ctx.returning=false;saveCtx(ctx);
    renderG(rid);
  }else{
    /* restore filters from query params or legacy #cat= / #theme= hash */
    const sp0=new URLSearchParams(location.search);
    let needRender=false;
    const initCat=sp0.get("cat")||(location.hash.match(/cat=([a-z-]+)/)||[])[1]||"";
    const initTheme=sp0.get("theme")||(location.hash.match(/theme=([a-z-]+)/)||[])[1]||"";
    if(initCat){st.g=initCat;needRender=true}
    if(initTheme){st.th=initTheme;needRender=true}
    if(sp0.get("tech")&&gtech){st.t=sp0.get("tech");if(st.t)needRender=true}
    if(sp0.get("sort")&&gsort){st.sort=sp0.get("sort");if(st.sort!=="cat")needRender=true}
    if(sp0.get("q")&&gq){st.q=sp0.get("q");if(st.q)needRender=true}
    if(needRender){syncBtns();renderG()}
  }
  window.addEventListener("pageshow",ev=>{
    if(!ev.persisted)return;
    const c=loadCtx();
    if(c&&c.path===location.pathname&&c.lastId){
      c.returning=false;saveCtx(c);
      if(!focusArtCard(ggrid,c.lastId))renderG(c.lastId);
    }
  });
}else{
  /* Static theme gallery pages (no #ggrid): capture list & restore scroll on return */
  const sGrid=$("main .grid");
  if(sGrid){
    sGrid.addEventListener("click",e=>{
      const a=e.target.closest("figure a[href]");
      if(!a||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
      const m=(a.getAttribute("href")||"").match(/\/(?:kartini|en\/paintings)\/(\d+)\//);
      if(!m)return;
      const figs=$$("figure",sGrid);
      const ids=[],titles={};
      figs.forEach(f=>{
        const fa=$("a[href]",f);
        const mm=fa&&(fa.getAttribute("href")||"").match(/\/(?:kartini|en\/paintings)\/(\d+)\//);
        if(!mm)return;
        ids.push(mm[1]);
        const cap=$("figcaption",f);
        titles[mm[1]]=cap?cap.childNodes[0]?.textContent?.trim()||("VG-"+mm[1]):("VG-"+mm[1]);
      });
      saveCtx({lang:EN?"en":"bg",path:location.pathname,url:location.pathname+location.search,label:($("h1")?.textContent||"").trim(),mode:"static",scrollY:window.scrollY,lastId:m[1],ids,titles,returning:false,ts:Date.now()});
    });
    const ctx=loadCtx();
    const isBack=ctx&&ctx.path===location.pathname&&ctx.lastId&&(ctx.returning||navEntryType()==="back_forward"||/\/(?:kartini|en\/paintings)\/\d+\//.test(document.referrer||""));
    if(isBack){
      const rid=ctx.lastId,sy=ctx.scrollY||0;
      ctx.returning=false;saveCtx(ctx);
      requestAnimationFrame(()=>{if(!focusArtCard(sGrid,rid)&&sy)window.scrollTo(0,sy)});
    }
    window.addEventListener("pageshow",ev=>{
      if(!ev.persisted)return;
      const c=loadCtx();
      if(c&&c.path===location.pathname&&c.lastId){c.returning=false;saveCtx(c);focusArtCard(sGrid,c.lastId)}
    });
  }
}

/* Artwork page: contextual Prev/Next, return link, keyboard arrows & horizontal touch swipe */
(function(){
  const stage=$(".wall-stage[data-art-id]");
  if(!stage)return;
  const artId=stage.dataset.artId;
  const backLink=$("[data-back-link]");
  const base=EN?"/en/paintings/":"/kartini/";
  const ctx=loadCtx();
  if(ctx&&ctx.lang===(EN?"en":"bg")&&ctx.url&&ctx.label){
    const matches=!ctx.ids||!ctx.ids.length||ctx.ids.includes(artId);
    if(matches){
      ctx.lastId=artId;saveCtx(ctx);
      if(backLink){
        backLink.href=ctx.url;
        backLink.textContent="← "+ctx.label;
        backLink.addEventListener("click",()=>{const c=loadCtx();if(c){c.returning=true;c.lastId=artId;saveCtx(c)}});
      }
      if(ctx.ids&&ctx.ids.length>1){
        const len=ctx.ids.length,pos=ctx.ids.indexOf(artId);
        if(pos>=0){
          const pid=ctx.ids[(pos-1+len)%len],nid=ctx.ids[(pos+1)%len];
          const pUrl=base+pid+"/",nUrl=base+nid+"/";
          const pTitle=ctx.titles?.[pid]||("VG-"+pid),nTitle=ctx.titles?.[nid]||("VG-"+nid);
          $$("[data-nav-prev]").forEach(el=>{
            el.href=pUrl;el.classList.remove("is-dis");el.removeAttribute("aria-disabled");
            if(el.hasAttribute("aria-label"))el.setAttribute("aria-label",L("Предишна творба: ","Previous work: ")+pTitle+" (VG-"+pid+")");
          });
          $$("[data-nav-next]").forEach(el=>{
            el.href=nUrl;el.classList.remove("is-dis");el.removeAttribute("aria-disabled");
            if(el.hasAttribute("aria-label"))el.setAttribute("aria-label",L("Следваща творба: ","Next work: ")+nTitle+" (VG-"+nid+")");
          });
          const posEl=$("[data-nav-pos]");if(posEl)posEl.textContent=(pos+1)+" / "+len;
          const pf=$("[data-nav-prev-foot]"),nf=$("[data-nav-next-foot]");
          if(pf){pf.href=pUrl;pf.textContent=`← ${pTitle} (VG-${pid})`}
          if(nf){nf.href=nUrl;nf.textContent=`${nTitle} (VG-${nid}) →`}
        }
      }else if(ctx.ids&&ctx.ids.length===1&&ctx.ids[0]===artId){
        const posEl=$("[data-nav-pos]");if(posEl)posEl.textContent="1 / 1";
        $$("[data-nav-prev],[data-nav-next]").forEach(el=>{el.classList.add("is-dis");el.setAttribute("aria-disabled","true")});
      }
    }
  }
  const goPrev=()=>{const el=$("[data-nav-prev]");if(el&&el.href)location.href=el.href};
  const goNext=()=>{const el=$("[data-nav-next]");if(el&&el.href)location.href=el.href};
  document.addEventListener("keydown",e=>{
    if(e.metaKey||e.ctrlKey||e.altKey||e.shiftKey)return;
    if(V||$(".dz-modal")||(sm&&!sm.hidden))return;
    if(/INPUT|TEXTAREA|SELECT/.test((document.activeElement||{}).tagName||""))return;
    if(e.key==="ArrowLeft")goPrev();
    else if(e.key==="ArrowRight")goNext();
  });
  let sx=0,sy=0,tracking=false;
  stage.addEventListener("touchstart",e=>{
    if(V||$(".dz-modal")||e.touches.length!==1){tracking=false;return}
    sx=e.touches[0].clientX;sy=e.touches[0].clientY;tracking=true;
  },{passive:true});
  stage.addEventListener("touchend",e=>{
    if(!tracking||!e.changedTouches.length)return;
    tracking=false;
    const dx=e.changedTouches[0].clientX-sx,dy=e.changedTouches[0].clientY-sy;
    if(Math.abs(dx)>60&&Math.abs(dx)>Math.abs(dy)*1.6){dx<0?goNext():goPrev()}
  },{passive:true});
})();



/* timeline filters (category x decade, hides empty years, paintings-only note) */
(function(){
  const catBar=$(".tl-filters");
  if(!catBar)return;
  const decBar=$(".tl-dec"),artNote=$("#tl-art-note"),yrs=$$(".tl .yr");
  const st={k:"",d:""};
  const apply=(autoResetDec)=>{
    const decHas={};
    yrs.forEach(yr=>{
      const dc=yr.dataset.dec||"";
      const matchK=$$(".ev",yr).some(ev=>!st.k||ev.dataset.k===st.k);
      if(matchK&&dc)decHas[dc]=true;
    });
    if(autoResetDec&&st.d&&!decHas[st.d])st.d="";
    if(decBar){
      $$("button[data-tl-dec]",decBar).forEach(b=>{
        const dc=b.dataset.tlDec||"";
        const ok=!dc||!!decHas[dc];
        b.disabled=!ok;
        b.classList.toggle("is-empty",!ok);
        b.classList.toggle("on",dc===st.d);
      });
    }
    yrs.forEach(yr=>{
      const dc=yr.dataset.dec||"";
      const decOk=!st.d||dc===st.d;
      let vis=0;
      $$(".ev",yr).forEach(ev=>{
        const show=decOk&&(!st.k||ev.dataset.k===st.k);
        ev.style.display=show?"":"none";
        if(show)vis++;
      });
      yr.hidden=vis===0;
    });
    if(artNote)artNote.hidden=st.k!=="art";
  };
  catBar.addEventListener("click",e=>{
    const b=e.target.closest("button[data-k]");
    if(!b)return;
    $$("button",catBar).forEach(x=>x.classList.toggle("on",x===b));
    st.k=b.dataset.k||"";
    apply(true);
  });
  if(decBar){
    decBar.addEventListener("click",e=>{
      const b=e.target.closest("button[data-tl-dec]");
      if(!b||b.disabled)return;
      st.d=b.dataset.tlDec||"";
      apply(false);
    });
  }
  apply(false);
})();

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

/* press filters (type x decade x year select x quick search) + contextual sessionStorage */
const PCTX_KEY="vgPressCtx";
const loadPCtx=()=>{try{return JSON.parse(sessionStorage.getItem(PCTX_KEY)||"null")}catch{return null}};
const savePCtx=c=>{try{sessionStorage.setItem(PCTX_KEY,JSON.stringify(c))}catch{}};
if($(".pf")){
  const st={t:"",d:"",y:"",q:""},cards=$$(".cards .card[data-type]"),cnt=$("#pcount"),pq=$("#pq"),pyear=$("#pyear");
  const cardId=c=>{const m=(c.getAttribute("href")||"").match(/\/(?:presa|en\/press)\/([^/]+)\//);return m?m[1]:""};
  const activeDecForYear=y=>y?(y==="nd"?"nd":String(Math.floor(Number(y)/10)*10)):st.d;
  const syncDecChips=()=>{
    const ad=activeDecForYear(st.y);
    $$(".pf button[data-g='d']").forEach(x=>x.classList.toggle("on",x.dataset.v===ad));
  };
  const syncUI=()=>{
    $$(".pf button[data-g='t']").forEach(x=>x.classList.toggle("on",x.dataset.v===st.t));
    syncDecChips();
    if(pq&&pq.value!==st.q)pq.value=st.q;
    if(pyear&&pyear.value!==st.y)pyear.value=st.y;
  };
  const up=()=>{
    const q=st.q.trim().toLowerCase(),qAlt=q&&/[a-z]/i.test(q)?lat2cyr(q):"";
    let n=0;
    cards.forEach(c=>{
      let ok=(!st.t||c.dataset.type===st.t)&&(!st.d||c.dataset.dec===st.d)&&(!st.y||c.dataset.yr===st.y);
      if(ok&&q){const tx=c.textContent.toLowerCase();ok=tx.includes(q)||(qAlt&&tx.includes(qAlt))}
      c.style.display=ok?"":"none";if(ok)n++;
    });
    if(cnt)cnt.textContent=(st.t||st.d||st.y||q)?(EN?`${n} of ${cards.length} items`:`${n} от ${cards.length} материала`):"";
  };
  const focusPressCard=id=>{
    if(!id)return;
    const c=cards.find(el=>cardId(el)===id&&el.style.display!=="none");
    if(!c)return;
    c.classList.add("ctx-focus");
    setTimeout(()=>c.classList.remove("ctx-focus"),2200);
    c.scrollIntoView({behavior:"smooth",block:"center"});
  };
  document.addEventListener("click",e=>{
    const b=e.target.closest(".pf button[data-g]");
    if(!b)return;
    $$("button",b.parentNode).forEach(x=>x.classList.toggle("on",x===b));
    st[b.dataset.g]=b.dataset.v;
    if(b.dataset.g==="d"&&st.d){st.y="";if(pyear)pyear.value=""}
    up();
  });
  if(pyear)pyear.addEventListener("change",()=>{
    st.y=pyear.value;
    if(st.y)st.d="";
    syncDecChips();
    up();
  });
  if(pq){let tm;pq.addEventListener("input",()=>{clearTimeout(tm);tm=setTimeout(()=>{st.q=pq.value;up()},120)})}
  const wrap=$(".cards");
  if(wrap){
    wrap.addEventListener("click",e=>{
      const c=e.target.closest("a.card[data-type]");
      if(!c||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
      const id=cardId(c);if(!id)return;
      const list=cards.filter(el=>el.style.display!=="none").map(el=>({
        id:cardId(el),
        href:el.getAttribute("href")||"#",
        title:($(".card-h",el)?.textContent||"").trim(),
        meta:($(".meta",el)?.textContent||"").trim()
      }));
      savePCtx({lang:EN?"en":"bg",path:location.pathname,url:location.pathname+location.search,label:($("h1")?.textContent||"").trim(),st:{...st},scrollY:window.scrollY,lastId:id,items:list,returning:false,ts:Date.now()});
    });
  }
  const pctx=loadPCtx();
  const isBack=pctx&&pctx.path===location.pathname&&pctx.lastId&&(pctx.returning||navEntryType()==="back_forward"||/\/(?:presa|en\/press)\/[^/]+\//.test(document.referrer||""));
  if(isBack&&pctx.st){
    Object.assign(st,{t:pctx.st.t||"",d:pctx.st.d||"",y:pctx.st.y||"",q:pctx.st.q||""});
    syncUI();up();
    const rid=pctx.lastId;
    pctx.returning=false;savePCtx(pctx);
    requestAnimationFrame(()=>focusPressCard(rid));
  }
  window.addEventListener("pageshow",ev=>{
    if(!ev.persisted)return;
    const c=loadPCtx();
    if(c&&c.path===location.pathname&&c.lastId){c.returning=false;savePCtx(c);focusPressCard(c.lastId)}
  });
}

/* press article page: contextual Prev/Next, return link & keyboard arrows */
(function(){
  const row=$(".doc-page .crumb-row[data-press-id]");
  if(!row)return;
  const pid=row.dataset.pressId;
  const backLink=$("[data-press-back]",row);
  const pctx=loadPCtx();
  const syncTop=(sel,item,label)=>{
    const cur=$(sel);if(!cur)return;
    if(item){
      const a=document.createElement("a");
      a.className="art-nav-btn";
      a.href=item.href;
      a.rel=sel.includes("prev")?"prev":"next";
      a.setAttribute(sel.replace(/[\[\]]/g,""),"");
      a.textContent=label;
      cur.replaceWith(a);
    }else{
      const sp=document.createElement("span");
      sp.className="art-nav-btn is-dis";
      sp.setAttribute("aria-disabled","true");
      sp.setAttribute(sel.replace(/[\[\]]/g,""),"");
      sp.textContent=label;
      cur.replaceWith(sp);
    }
  };
  const syncCard=(sel,item)=>{
    const el=$(sel);if(!el)return;
    if(!item){el.hidden=true;el.href="#";return}
    el.hidden=false;el.href=item.href;
    const m=$("[data-pnav-meta]",el),t=$("[data-pnav-title]",el);
    if(m)m.textContent=item.meta||"";
    if(t)t.textContent=item.title||"";
  };
  if(pctx&&pctx.lang===(EN?"en":"bg")&&Array.isArray(pctx.items)&&pctx.items.length){
    const pos=pctx.items.findIndex(x=>x.id===pid);
    if(pos>=0){
      pctx.lastId=pid;savePCtx(pctx);
      if(backLink){
        backLink.href=pctx.url||backLink.href;
        backLink.addEventListener("click",()=>{const c=loadPCtx();if(c){c.returning=true;c.lastId=pid;savePCtx(c)}});
      }
      const prev=pos>0?pctx.items[pos-1]:null;
      const nxt=pos<pctx.items.length-1?pctx.items[pos+1]:null;
      syncTop("[data-pnav-prev]",prev,EN?"‹ Previous":"‹ Предишна");
      syncTop("[data-pnav-next]",nxt,EN?"Next ›":"Следваща ›");
      const posEl=$("[data-pnav-pos]");if(posEl)posEl.textContent=(pos+1)+" / "+pctx.items.length;
      syncCard("[data-pnav-prev-card]",prev);
      syncCard("[data-pnav-next-card]",nxt);
    }
  }
  const go=sel=>{const el=$(sel);if(el&&el.tagName==="A"&&el.href)location.href=el.href};
  document.addEventListener("keydown",e=>{
    if(e.metaKey||e.ctrlKey||e.altKey||e.shiftKey)return;
    if(V||$(".dz-modal")||(sm&&!sm.hidden))return;
    if(/INPUT|TEXTAREA|SELECT/.test((document.activeElement||{}).tagName||""))return;
    if(e.key==="ArrowLeft")go("[data-pnav-prev]");
    else if(e.key==="ArrowRight")go("[data-pnav-next]");
  });
})();

/* contact form (mailto + copy message, no external backend) */
$$("[data-contact-form]").forEach(form=>{
  const email=form.dataset.email||"info@vulkogaydarov.art";
  const status=$("#cf-status",form),copyBtn=$("[data-cf-copy]",form);
  const build=()=>{
    const name=($("#cf-name",form)?.value||"").trim();
    const from=($("#cf-email",form)?.value||"").trim();
    const topic=($("#cf-topic",form)?.value||"").trim();
    const msg=($("#cf-msg",form)?.value||"").trim();
    const subject=`[vulkogaydarov.art] ${topic||L("Запитване","Inquiry")}${name?" — "+name:""}`;
    const body=EN
      ?`Name: ${name}\nEmail: ${from}\nTopic: ${topic}\n\n${msg}`
      :`Име: ${name}\nИмейл: ${from}\nТема: ${topic}\n\n${msg}`;
    return {subject,body};
  };
  form.addEventListener("submit",e=>{
    e.preventDefault();
    if(!form.reportValidity())return;
    const {subject,body}=build();
    const href=`mailto:${email}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
    if(status)status.textContent=L(
      `Подготвено е писмо до ${email}. Ако не се отвори имейл клиент, използвайте „Копирай съобщението“.`,
      `Prepared an email to ${email}. If your email app does not open, use “Copy message”.`
    );
    location.href=href;
  });
  if(copyBtn){
    copyBtn.addEventListener("click",()=>{
      const {subject,body}=build();
      const full=EN?`To: ${email}\nSubject: ${subject}\n\n${body}`:`До: ${email}\nТема: ${subject}\n\n${body}`;
      navigator.clipboard?.writeText(full).then(()=>{
        const old=copyBtn.textContent;
        copyBtn.textContent=L("Копирано ✓","Copied ✓");
        if(status)status.textContent=L("Готовият текст е копиран в клипборда.","The formatted message was copied to your clipboard.");
        setTimeout(()=>{copyBtn.textContent=old},1800);
      }).catch(()=>{
        if(status)status.textContent=L(`Моля, пишете директно на ${email}.`,`Please email ${email} directly.`);
      });
    });
  }
});

/* painting contextmenu & drag protection */
document.addEventListener("contextmenu",e=>{const im=e.target.closest("img");if(im&&(im.currentSrc||im.src||"").includes("/img/a/"))e.preventDefault()});
document.addEventListener("dragstart",e=>{const im=e.target.closest("img");if(im&&(im.currentSrc||im.src||"").includes("/img/a/"))e.preventDefault()});

/* painting page: light / dark gallery wall toggle */
(function(){
  const btn=$("[data-wall-toggle]");
  if(!btn||!document.body.classList.contains("dark-page"))return;
  const apply=mode=>{
    const light=mode==="light";
    document.body.classList.toggle("light-wall",light);
    btn.setAttribute("aria-pressed",String(light));
    btn.textContent=light?L("☾ Тъмна стена","☾ Dark wall"):L("☀ Светла стена","☀ Light wall");
  };
  let saved="";
  try{saved=localStorage.getItem("vgWall")||""}catch{}
  if(saved==="light")apply("light");
  btn.addEventListener("click",()=>{
    const next=document.body.classList.contains("light-wall")?"dark":"light";
    apply(next);
    try{localStorage.setItem("vgWall",next)}catch{}
  });
})();

/* plate <-> print comparison module */
$$("[data-plate-pair]").forEach(root=>{
  const tabs=$$("[data-pp-mode]",root),panels=$$("[data-pp-panel]",root);
  tabs.forEach(t=>t.addEventListener("click",()=>{
    const m=t.dataset.ppMode;
    tabs.forEach(x=>{const on=x===t;x.classList.toggle("on",on);x.setAttribute("aria-selected",String(on))});
    panels.forEach(p=>{p.hidden=p.dataset.ppPanel!==m});
  }));
  const stage=$(".pp-stage",root),range=$("[data-pp-range]",root),mirror=$("[data-pp-mirror]",root),matImg=$(".pp-matrix",root);
  const setPos=v=>{
    const cl=Math.max(0,Math.min(100,Number(v)));
    if(stage)stage.style.setProperty("--pp-pos",cl+"%");
    if(range&&Number(range.value)!==cl)range.value=String(Math.round(cl));
  };
  if(range)range.addEventListener("input",()=>setPos(range.value));
  if(mirror&&matImg)mirror.addEventListener("change",()=>matImg.classList.toggle("mirrored",mirror.checked));
  if(stage){
    let dragging=false;
    const moveAt=clientX=>{const r=stage.getBoundingClientRect();if(r.width>0)setPos(((clientX-r.left)/r.width)*100)};
    stage.addEventListener("pointerdown",e=>{dragging=true;stage.setPointerCapture(e.pointerId);moveAt(e.clientX)});
    stage.addEventListener("pointermove",e=>{if(dragging)moveAt(e.clientX)});
    stage.addEventListener("pointerup",()=>{dragging=false});
    stage.addEventListener("pointercancel",()=>{dragging=false});
  }
});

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
