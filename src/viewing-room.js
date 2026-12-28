(()=>{"use strict";
const root=document.querySelector("[data-vr-root]");
if(!root)return;
const EN=document.documentElement.lang==="en";
const L=(b,e)=>EN?e:b;
const room=document.getElementById("vr-room");
if(!room)return;

const chapters=[...root.querySelectorAll("[data-vr-chapter]")].map(el=>({
  idx:Number(el.dataset.chIdx||0),
  id:el.dataset.chId||"",
  num:el.dataset.chNum||"",
  title:el.dataset.chTitle||"",
  quote:el.dataset.chQuote||"",
  author:el.dataset.chAuthor||"",
  year:el.dataset.chYear||"",
  audio:el.dataset.chAudio||"",
  credit:el.dataset.chCredit||""
}));
const items=[...root.querySelectorAll("[data-vr-item]")].map(el=>({
  idx:Number(el.dataset.idx||0),
  chIdx:Number(el.dataset.chIdx||0),
  id:el.dataset.id||"",
  title:el.dataset.title||"",
  tech:el.dataset.tech||"",
  year:el.dataset.year||"",
  href:el.dataset.href||"#",
  full:el.dataset.full||"",
  w:Number(el.dataset.w||1200),
  h:Number(el.dataset.h||900),
  alt:el.dataset.alt||"",
  cam:el.dataset.cam||"slow-push",
  fx:Number(el.dataset.fx||0.5),
  fy:Number(el.dataset.fy||0.5),
  zoom:Number(el.dataset.zoom||0)
}));
if(!items.length)return;

const stage=room.querySelector("[data-vr-stage]");
const layers=[...room.querySelectorAll(".vr-layer")];
const curtain=room.querySelector("[data-vr-curtain]");
const curtainInner=room.querySelector(".vr-curtain-inner");
const curtainSkip=room.querySelector("[data-vr-curtain-skip]");
const ilKicker=room.querySelector("[data-vr-il-kicker]");
const ilTitle=room.querySelector("[data-vr-il-title]");
const ilQuote=room.querySelector("[data-vr-il-quote]");
const ilMeta=room.querySelector("[data-vr-il-meta]");
const chPills=[...room.querySelectorAll("[data-vr-ch-pill]")];
const progBar=room.querySelector("[data-vr-progress]");
const slideProgEl=room.querySelector("[data-vr-slide-prog]");
const capWrap=room.querySelector(".vr-cap");
const capCh=room.querySelector("[data-vr-cap-ch]");
const capTitle=room.querySelector("[data-vr-cap-title]");
const capMeta=room.querySelector("[data-vr-cap-meta]");
const countEl=room.querySelector("[data-vr-count]");
const prevBtn=room.querySelector("[data-vr-prev]");
const nextBtn=room.querySelector("[data-vr-next]");
const pauseBtn=room.querySelector("[data-vr-pause]");
const paceSel=room.querySelector("[data-vr-pace]");
const motionBtn=room.querySelector("[data-vr-motion]");
const wallBtn=room.querySelector("[data-vr-wall]");
const fitBtn=room.querySelector("[data-vr-fit]");
const musicBtn=room.querySelector("[data-vr-music]");
const nextTrkBtn=room.querySelector("[data-vr-track-next]");
const creditEl=room.querySelector("[data-vr-credit]");
const fsBtn=room.querySelector("[data-vr-fs]");
const exitBtn=room.querySelector("[data-vr-exit]");
const audioEls=[...room.querySelectorAll("audio[data-vr-audio]")];

const tracks=chapters.map(c=>({url:c.audio,credit:c.credit})).filter(t=>Boolean(t.url));

const reduced=matchMedia("(prefers-reduced-motion: reduce)").matches;
const compactMQ=matchMedia("(max-width: 520px)");
const isCompact=()=>compactMQ.matches;
const FADE_MS=1400;
const CAP_SWAP_MS=520;
const VEIL_MS=1400;
const CURTAIN_FADE_MS=820;
const CHAPTER_BONUS_SEC=4.5;
const IDLE_MS=5000;
const TARGET_VOL=0.28;
const AUDIO_XFADE_MS=1800;

let open=false;
let cur=0;
let curCh=-1;
let activeLayer=0;
let reqSeq=0;
let paceSec=Number((paceSel&&paceSel.value)||12);
let curSlideSec=paceSec;
let paused=reduced;
let motionOn=!reduced;
let timer=null;
let idleTimer=null;
let capTimer=null;
let veilTimer=null;
let curtainTimer=null;
let curtainHideTimer=null;
let curtainOpen=false;
let curtainStartAt=0;
let curtainRemain=0;
let curtainHovered=false;
let kbAnims=[null,null];
let layerCleanTimers=[null,null];
let slideProgAnim=null;
let lastTrigger=null;
let musicOn=false;
let activeAuIdx=0;
let curTrackIdx=-1;
let audioFadeRaf=null;
let touchX=null;
let touchY=null;
let pseudoFs=false;
let fitMode="contain";

const clamp=(v,lo,hi)=>Math.max(lo,Math.min(hi,v));

const calcReadMs=text=>{
  const wc=(text||"").trim().split(/\s+/).filter(Boolean).length;
  return clamp(Math.round((wc/3.4+2.2)*1000),7500,12000);
};

const preloadCache=new Map();
const preload=idx=>{
  const it=items[(idx+items.length)%items.length];
  if(!it||!it.full)return Promise.resolve(null);
  if(preloadCache.has(it.full))return preloadCache.get(it.full);
  const p=new Promise(resolve=>{
    const im=new Image();
    im.decoding="async";
    im.onload=()=>{
      if(typeof im.decode==="function"){
        im.decode().then(()=>resolve(im)).catch(()=>resolve(im));
      }else resolve(im);
    };
    im.onerror=()=>resolve(null);
    im.src=it.full;
  });
  preloadCache.set(it.full,p);
  return p;
};
const warmNeighbors=idx=>{
  preload(idx);
  preload(idx+1);
  preload(idx+2);
  preload(idx-1);
};

const isNativeFs=()=>Boolean(document.fullscreenElement||document.webkitFullscreenElement);
const canNativeFs=()=>Boolean(room.requestFullscreen||room.webkitRequestFullscreen);

const updateFsUI=()=>{
  const active=isNativeFs()||pseudoFs;
  if(!fsBtn)return;
  fsBtn.setAttribute("aria-pressed",String(active));
  fsBtn.textContent=active?L("Изход","Exit FS"):L("Цял екран",isCompact()?"Full":"Full screen");
};
const requestFs=()=>{
  if(canNativeFs()){
    try{
      const fn=room.requestFullscreen||room.webkitRequestFullscreen;
      const res=fn.call(room);
      if(res&&res.catch)res.catch(()=>{pseudoFs=true;room.classList.add("is-fs");updateFsUI()});
      return;
    }catch{}
  }
  pseudoFs=true;
  room.classList.add("is-fs");
  updateFsUI();
};
const exitFs=()=>{
  pseudoFs=false;
  room.classList.remove("is-fs");
  if(isNativeFs()){
    try{
      const fn=document.exitFullscreen||document.webkitExitFullscreen;
      const res=fn.call(document);
      if(res&&res.catch)res.catch(()=>{});
    }catch{}
  }
  updateFsUI();
};
const toggleFs=()=>{
  if(isNativeFs()||pseudoFs)exitFs();
  else requestFs();
};

const applyWall=mode=>{
  const dark=mode!=="light";
  room.classList.toggle("dark-wall",dark);
  if(wallBtn){
    wallBtn.setAttribute("aria-pressed",String(!dark));
    if(isCompact())wallBtn.textContent=dark?L("Светла","Light"):L("Тъмна","Dark");
    else wallBtn.textContent=dark?L("Светла стена","Light wall"):L("Тъмна стена","Dark wall");
  }
};
try{
  applyWall(localStorage.getItem("vgVrWallV2")==="light"?"light":"dark");
}catch{
  applyWall("dark");
}

const applyFit=mode=>{
  fitMode=mode==="cover"?"cover":"contain";
  const cover=fitMode==="cover";
  room.classList.toggle("fit-cover",cover);
  if(fitBtn){
    fitBtn.setAttribute("aria-pressed",String(cover));
    if(isCompact())fitBtn.textContent=cover?L("Цяло","Fit"):L("Запълни","Fill");
    else fitBtn.textContent=cover?L("Цяло платно","Full canvas"):L("Запълни екрана","Fill screen");
  }
};
try{
  applyFit(localStorage.getItem("vgVrFit")==="cover"?"cover":"contain");
}catch{
  applyFit("contain");
}

const fitLayer=(layer,w,h)=>{
  if(!layer||!stage)return{boxW:800,boxH:600,stageW:800,stageH:600};
  const frame=layer.querySelector(".vr-frame");
  if(!frame)return{boxW:800,boxH:600,stageW:800,stageH:600};
  const stageW=Math.max(120,stage.clientWidth);
  const stageH=Math.max(90,stage.clientHeight);
  const natW=w>0?w:1200;
  const natH=h>0?h:900;
  let boxW,boxH;
  if(fitMode==="cover"){
    const sc=Math.max(stageW/natW,stageH/natH);
    boxW=Math.ceil(natW*sc);
    boxH=Math.ceil(natH*sc);
  }else{
    const cs=getComputedStyle(layer);
    const padX=(parseFloat(cs.paddingLeft)||0)+(parseFloat(cs.paddingRight)||0);
    const padY=(parseFloat(cs.paddingTop)||0)+(parseFloat(cs.paddingBottom)||0);
    const availW=Math.max(120,stageW-padX);
    const availH=Math.max(90,stageH-padY);
    const sc=Math.min(availW/natW,availH/natH);
    boxW=Math.max(120,Math.floor(natW*sc));
    boxH=Math.max(90,Math.floor(natH*sc));
  }
  frame.style.width=boxW+"px";
  frame.style.height=boxH+"px";
  return{boxW,boxH,stageW,stageH};
};
const refitAll=()=>{
  layers.forEach(ly=>{
    const lw=Number(ly.dataset.w||0);
    const lh=Number(ly.dataset.h||0);
    if(lw&&lh)fitLayer(ly,lw,lh);
  });
};

const stopLayerAnim=i=>{
  if(kbAnims[i]){kbAnims[i].cancel();kbAnims[i]=null}
  const im=layers[i]&&layers[i].querySelector(".vr-img");
  if(im)im.style.transform="none";
};
const stopAllAnims=()=>{
  stopLayerAnim(0);
  stopLayerAnim(1);
  if(slideProgAnim){slideProgAnim.cancel();slideProgAnim=null}
  if(slideProgEl)slideProgEl.style.transform="scaleX(0)";
};

const clampStage=(s,fx,fy,boxW,boxH,stageW,stageH)=>{
  const sw=boxW*s,sh=boxH*s;
  const maxTx=sw>stageW+4?(sw-stageW)/2-2:0;
  const maxTy=sh>stageH+4?(sh-stageH)/2-2:0;
  const tx=maxTx>0?clamp((0.5-fx)*sw,-maxTx,maxTx):0;
  const ty=maxTy>0?clamp((0.5-fy)*sh,-maxTy,maxTy):0;
  return{tx,ty,maxTx,maxTy};
};

const fmtFrame=(offset,tx,ty,s)=>({offset,transform:`translate3d(${tx.toFixed(1)}px,${ty.toFixed(1)}px,0) scale(${s.toFixed(3)})`});

const crossUs=(sA,sB,boxW,boxH,stageW,stageH)=>{
  const knots=[0,1];
  const ds=sB-sA;
  if(Math.abs(ds)>1e-6){
    for(const sc of [(stageW+4)/Math.max(1,boxW),(stageH+4)/Math.max(1,boxH)]){
      const u=(sc-sA)/ds;
      if(u>0.001&&u<0.999)knots.push(u);
    }
  }
  knots.sort((a,b)=>a-b);
  return knots.filter((v,i)=>i===0||v-knots[i-1]>0.001);
};

const mergeKnots=(must,extraCount)=>{
  const out=[...must];
  for(let k=1;k<extraCount;k++){
    const u=k/extraCount;
    if(!out.some(m=>Math.abs(m-u)<0.004))out.push(u);
  }
  out.sort((a,b)=>a-b);
  return out;
};

const buildSlowPushFrames=(sEnd,fx,fy,boxW,boxH,stageW,stageH,T,maxLowDrift,sStart)=>{
  const s0=(typeof sStart==="number"&&sStart>0)?sStart:1;
  const hold=Math.min(0.18,1.5/T);
  const frames=[fmtFrame(0,0,0,s0),fmtFrame(hold,0,0,s0)];
  const us=crossUs(s0,sEnd,boxW,boxH,stageW,stageH);
  const useYDrift=maxLowDrift&&(boxH*sEnd>stageH+4)&&(Math.abs(sEnd-s0)<0.16);
  for(const u of us){
    if(u<=0)continue;
    const su=s0+(sEnd-s0)*u;
    const fyCur=useYDrift?(0.32+0.36*u):fy;
    const p=clampStage(su,fx,fyCur,boxW,boxH,stageW,stageH);
    frames.push(fmtFrame(Number((hold+(1-hold)*u).toFixed(4)),p.tx,p.ty,su));
  }
  return frames;
};

const measureMotion=frames=>{
  let minTx=Infinity,maxTx=-Infinity,minTy=Infinity,maxTy=-Infinity,minS=Infinity,maxS=-Infinity;
  for(const f of frames){
    const m=f.transform.match(/translate3d\(([-\d.]+)px,([-\d.]+)px,0\)\s*scale\(([-\d.]+)\)/);
    if(!m)continue;
    const tx=Number(m[1]),ty=Number(m[2]),s=Number(m[3]);
    if(tx<minTx)minTx=tx;if(tx>maxTx)maxTx=tx;
    if(ty<minTy)minTy=ty;if(ty>maxTy)maxTy=ty;
    if(s<minS)minS=s;if(s>maxS)maxS=s;
  }
  return{dMove:Math.hypot(maxTx-minTx,maxTy-minTy),dScale:maxS-minS};
};

const buildKeyframes=(it,natW,natH,boxW,boxH,stageW,stageH,durSec)=>{
  const pixelRatio=Math.min(natW/Math.max(1,boxW),natH/Math.max(1,boxH));
  const maxSafe=clamp(pixelRatio*1.45,1.02,2.25);
  const fx=clamp(it.fx,0.08,0.92);
  const fy=clamp(it.fy,0.08,0.92);
  const cam=it.cam||"slow-push";
  const T=Math.max(4,durSec||paceSec);
  const cover=(fitMode==="cover");
  let frames;

  if(cam==="deep-reveal"){
    const s0=Math.min(maxSafe,cover?1.55:2.08);
    const p0=clampStage(s0,fx,fy,boxW,boxH,stageW,stageH);
    const dx=fx>0.5?-0.08:0.08;
    const fxMid=clamp(fx+dx,0.12,0.88);
    const fyMid=clamp(fy-0.04,0.12,0.88);
    const sMid=Math.min(s0,Math.max(1.02,s0*0.93));
    const p1=clampStage(sMid,fxMid,fyMid,boxW,boxH,stageW,stageH);
    const settle=clamp((T-2.3)/T,0.66,0.82);
    frames=[fmtFrame(0,p0.tx,p0.ty,s0),fmtFrame(0.20,p1.tx,p1.ty,sMid)];
    const sorted=mergeKnots(crossUs(sMid,1,boxW,boxH,stageW,stageH),6).filter(u=>u>0);
    for(const u of sorted){
      const su=sMid+(1-sMid)*u;
      const pu=clampStage(su,fxMid,fyMid,boxW,boxH,stageW,stageH);
      const decay=1-u;
      const txu=pu.maxTx>0?clamp(pu.tx*decay,-pu.maxTx,pu.maxTx):0;
      const tyu=pu.maxTy>0?clamp(pu.ty*decay,-pu.maxTy,pu.maxTy):0;
      frames.push(fmtFrame(Number((0.20+(settle-0.20)*u).toFixed(4)),txu,tyu,su));
    }
    frames.push(fmtFrame(1,0,0,1));
  }else if(cam==="pan-lr"||cam==="pan-rl"){
    const sTarget=Math.max(cover?1.24:1.52,((stageW+4)/Math.max(1,boxW))*1.10);
    const s=Math.min(maxSafe,sTarget);
    const sw=boxW*s,sh=boxH*s;
    const maxTx=sw>stageW+4?((sw-stageW)/2-2)*0.94:0;
    if(maxTx<40){
      frames=buildSlowPushFrames(Math.min(maxSafe,1.55),fx,fy,boxW,boxH,stageW,stageH,T,true);
    }else{
      const maxTy=sh>stageH+4?((sh-stageH)/2-2)*0.7:0;
      const ty=maxTy>0?clamp((0.5-fy)*sh*0.5,-maxTy,maxTy):0;
      const x0=cam==="pan-lr"?maxTx:-maxTx;
      const x1=-x0;
      const sEnd=Math.min(s*0.92,1.18);
      frames=[fmtFrame(0,x0,ty,s),fmtFrame(0.72,x1,ty,s)];
      const sorted=mergeKnots(crossUs(s,sEnd,boxW,boxH,stageW,stageH),4).filter(u=>u>0);
      for(const u of sorted){
        const su=s+(sEnd-s)*u;
        const swu=boxW*su,shu=boxH*su;
        const mTx=swu>stageW+4?((swu-stageW)/2-2)*0.94:0;
        const mTy=shu>stageH+4?((shu-stageH)/2-2)*0.68:0;
        const txu=mTx>0?clamp(x1*(1-u*0.45),-mTx,mTx):0;
        const tyu=mTy>0?clamp(ty*(1-u*0.5),-mTy,mTy):0;
        frames.push(fmtFrame(Number((0.72+0.28*u).toFixed(4)),txu,tyu,su));
      }
    }
  }else if(cam==="diagonal-drift"){
    const sTarget=Math.max(cover?1.28:1.48,((stageW+4)/Math.max(1,boxW))*1.12);
    const s=Math.min(maxSafe,sTarget);
    const sw=boxW*s,sh=boxH*s;
    const maxTx=sw>stageW+4?((sw-stageW)/2-2)*0.92:0;
    if(maxTx<40){
      frames=buildSlowPushFrames(Math.min(maxSafe,1.55),fx,fy,boxW,boxH,stageW,stageH,T,true);
    }else{
      const dir=(it.idx%2===0)?1:-1;
      const maxTy=sh>stageH+4?((sh-stageH)/2-2)*0.86:0;
      const x0=dir*maxTx,y0=dir*maxTy;
      const x1=-x0,y1=-y0;
      const sEnd=Math.min(s*0.92,1.18);
      frames=[fmtFrame(0,x0,y0,s),fmtFrame(0.72,x1,y1,s)];
      const sorted=mergeKnots(crossUs(s,sEnd,boxW,boxH,stageW,stageH),4).filter(u=>u>0);
      for(const u of sorted){
        const su=s+(sEnd-s)*u;
        const swu=boxW*su,shu=boxH*su;
        const mTx=swu>stageW+4?((swu-stageW)/2-2)*0.92:0;
        const mTy=shu>stageH+4?((shu-stageH)/2-2)*0.84:0;
        const txu=mTx>0?clamp(x1*(1-u*0.45),-mTx,mTx):0;
        const tyu=mTy>0?clamp(y1*(1-u*0.45),-mTy,mTy):0;
        frames.push(fmtFrame(Number((0.72+0.28*u).toFixed(4)),txu,tyu,su));
      }
    }
  }else{
    const rawTarget=it.zoom>1?Math.min(maxSafe,it.zoom):Math.min(maxSafe,cover?1.45:1.82);
    const sEnd=rawTarget<1.14?Math.max(1.04,Math.min(pixelRatio*1.47,1.14)):rawTarget;
    const sStart=sEnd<1.14?0.90:1;
    frames=buildSlowPushFrames(Math.max(1.01,sEnd),fx,fy,boxW,boxH,stageW,stageH,T,sEnd<1.14,sStart);
  }

  const {dMove,dScale}=measureMotion(frames);
  if(dMove<60&&dScale<0.14){
    if(maxSafe>=1.14)frames=buildSlowPushFrames(Math.min(maxSafe,1.45),fx,fy,boxW,boxH,stageW,stageH,T,false,1);
    else frames=buildSlowPushFrames(Math.max(1.04,Math.min(pixelRatio*1.47,1.14)),fx,fy,boxW,boxH,stageW,stageH,T,true,0.90);
  }
  return frames;
};

const startLayerCamera=(layerIdx,it,natW,natH,boxW,boxH,stageW,stageH,durSec)=>{
  stopLayerAnim(layerIdx);
  if(!motionOn||reduced)return;
  const im=layers[layerIdx]&&layers[layerIdx].querySelector(".vr-img");
  if(!im||typeof im.animate!=="function")return;
  const T=durSec||curSlideSec||paceSec;
  const frames=buildKeyframes(it,natW,natH,boxW,boxH,stageW,stageH,T);
  const anim=im.animate(frames,{duration:T*1000,easing:"cubic-bezier(0.42,0,0.58,1)",fill:"forwards"});
  kbAnims[layerIdx]=anim;
  if(paused)anim.pause();
};

const startSlideProg=durSec=>{
  if(slideProgAnim){slideProgAnim.cancel();slideProgAnim=null}
  if(!slideProgEl)return;
  slideProgEl.style.transform="scaleX(0)";
  if(paused||!open)return;
  if(typeof slideProgEl.animate!=="function")return;
  const T=durSec||curSlideSec||paceSec;
  slideProgAnim=slideProgEl.animate([{transform:"scaleX(0)"},{transform:"scaleX(1)"}],{duration:T*1000,easing:"linear",fill:"forwards"});
};

const clearTimer=()=>{if(timer){clearTimeout(timer);timer=null}};
const schedule=durSec=>{
  clearTimer();
  if(!open||paused||items.length<2)return;
  const T=durSec||curSlideSec||paceSec;
  timer=setTimeout(()=>show(cur+1,true),T*1000);
};

const updatePauseUI=()=>{
  if(!pauseBtn)return;
  pauseBtn.setAttribute("aria-pressed",String(paused));
  if(isCompact())pauseBtn.innerHTML=paused?"&#9654;":"&#10074;&#10074;";
  else pauseBtn.innerHTML=paused?"&#9654; "+L("Пуск","Play"):"&#10074;&#10074; "+L("Пауза","Pause");
  pauseBtn.setAttribute("aria-label",paused?L("Продължи разходката","Resume tour"):L("Пауза на разходката","Pause tour"));
};
const updateMotionUI=()=>{
  if(!motionBtn)return;
  if(reduced){motionBtn.hidden=true;return}
  motionBtn.setAttribute("aria-pressed",String(motionOn));
  if(isCompact())motionBtn.textContent=motionOn?L("Движение","Motion"):L("Стоп","Static");
  else motionBtn.textContent=motionOn?L("Движение: вкл.","Motion: on"):L("Движение: изкл.","Motion: off");
};
const updateMusicUI=()=>{
  if(musicBtn){
    musicBtn.setAttribute("aria-pressed",String(musicOn));
    if(isCompact())musicBtn.textContent=musicOn?"\u266a "+L("Вкл.","On"):"\u266a "+L("Изкл.","Off");
    else musicBtn.textContent=musicOn?L("\u266a Музика: вкл.","\u266a Music: on"):L("\u266a Музика: изкл.","\u266a Music: off");
  }
  if(creditEl)creditEl.hidden=!musicOn;
};
const updateCredit=idx=>{
  if(!creditEl)return;
  const t=tracks[idx];
  if(t&&t.credit)creditEl.textContent=t.credit;
};
const syncCompactLabels=()=>{
  updatePauseUI();
  updateMotionUI();
  applyWall(room.classList.contains("dark-wall")?"dark":"light");
  applyFit(fitMode);
  updateMusicUI();
  updateFsUI();
};
if(typeof compactMQ.addEventListener==="function")compactMQ.addEventListener("change",syncCompactLabels);

const clearIdle=()=>{
  room.classList.remove("is-idle");
  if(idleTimer){clearTimeout(idleTimer);idleTimer=null}
  if(!open||paused||curtainOpen)return;
  const active=document.activeElement;
  if(active&&(active.tagName==="SELECT"||active.closest(".vr-bar")||active.closest(".vr-top")))return;
  idleTimer=setTimeout(()=>{
    if(open&&!paused&&!curtainOpen)room.classList.add("is-idle");
  },IDLE_MS);
};

/* Dual-channel lazy classical guitar player (1.8 s crossfade, user-gesture only) */
const cancelAudioFade=()=>{if(audioFadeRaf){cancelAnimationFrame(audioFadeRaf);audioFadeRaf=null}};
const fadeDual=(inAu,inTarget,outAu,dur,onDone)=>{
  cancelAudioFade();
  const inStart=inAu?inAu.volume:0;
  const outStart=outAu?outAu.volume:0;
  const t0=performance.now();
  const step=now=>{
    const p=Math.min(1,(now-t0)/dur);
    if(inAu)inAu.volume=clamp(inStart+(inTarget-inStart)*p,0,1);
    if(outAu)outAu.volume=clamp(outStart*(1-p),0,1);
    if(p<1)audioFadeRaf=requestAnimationFrame(step);
    else{
      audioFadeRaf=null;
      if(outAu){outAu.pause()}
      if(onDone)onDone();
    }
  };
  audioFadeRaf=requestAnimationFrame(step);
};
const crossfadeToTrack=(idx,fadeMs)=>{
  if(!tracks.length||audioEls.length<2)return;
  const nextT=((idx%tracks.length)+tracks.length)%tracks.length;
  const oldAu=audioEls[activeAuIdx];
  if(nextT===curTrackIdx&&oldAu&&!oldAu.paused&&musicOn)return;
  const nextIdx=1-activeAuIdx;
  const newAu=audioEls[nextIdx];
  const trk=tracks[nextT];
  if(!trk||!trk.url)return;
  if(newAu.dataset.loadedUrl!==trk.url){
    newAu.src=trk.url;
    newAu.dataset.loadedUrl=trk.url;
  }
  newAu.currentTime=0;
  newAu.volume=0;
  const pr=newAu.play();
  const go=()=>{
    activeAuIdx=nextIdx;
    curTrackIdx=nextT;
    musicOn=true;
    updateCredit(nextT);
    updateMusicUI();
    fadeDual(newAu,TARGET_VOL,(oldAu&&!oldAu.paused)?oldAu:null,fadeMs||AUDIO_XFADE_MS);
  };
  if(pr&&pr.then){
    pr.then(go).catch(()=>{
      musicOn=false;
      updateMusicUI();
    });
  }else go();
};
const stopMusic=()=>{
  musicOn=false;
  updateMusicUI();
  const a0=audioEls[0],a1=audioEls[1];
  const playing=[a0,a1].filter(a=>a&&!a.paused);
  if(playing.length){
    cancelAudioFade();
    const starts=playing.map(a=>a.volume);
    const t0=performance.now();
    const step=now=>{
      const p=Math.min(1,(now-t0)/800);
      playing.forEach((a,i)=>{a.volume=clamp(starts[i]*(1-p),0,1)});
      if(p<1)audioFadeRaf=requestAnimationFrame(step);
      else{audioFadeRaf=null;playing.forEach(a=>a.pause())}
    };
    audioFadeRaf=requestAnimationFrame(step);
  }
};
const toggleMusic=()=>{
  if(!tracks.length||audioEls.length<2)return;
  if(musicOn){
    stopMusic();
  }else{
    const targetCh=curCh>=0?curCh:0;
    crossfadeToTrack(curTrackIdx>=0?curTrackIdx:targetCh,1400);
  }
};
audioEls.forEach((au,i)=>{
  au.addEventListener("ended",()=>{
    if(musicOn&&i===activeAuIdx&&tracks.length){
      crossfadeToTrack((curTrackIdx+1)%tracks.length,AUDIO_XFADE_MS);
    }
  });
});

const writeLabels=(it,ch)=>{
  if(capCh)capCh.textContent=ch?(L("Глава ","Chapter ")+ch.num+" · "+ch.title):"";
  if(capTitle){capTitle.textContent=it.title;capTitle.href=it.href}
  const bits=[];
  if(it.tech)bits.push(it.tech);
  if(it.year)bits.push(it.year);
  bits.push(it.id);
  if(capMeta)capMeta.textContent=bits.join(" · ");
  if(countEl)countEl.textContent=(it.idx+1)+" / "+items.length;
  if(progBar)progBar.style.width=(((it.idx+1)/items.length)*100).toFixed(2)+"%";
  chPills.forEach(btn=>btn.classList.toggle("on",Number(btn.dataset.vrChPill)===it.chIdx));
};
const updateLabels=(it,ch,syncFade)=>{
  if(capTimer){clearTimeout(capTimer);capTimer=null}
  if(!syncFade||!capWrap){
    if(capWrap)capWrap.classList.remove("is-fading");
    writeLabels(it,ch);
    return;
  }
  capWrap.classList.add("is-fading");
  capTimer=setTimeout(()=>{
    writeLabels(it,ch);
    capWrap.classList.remove("is-fading");
    capTimer=null;
  },CAP_SWAP_MS);
};

/* Two-phase ethereal chapter quote reveal (lower scrim + soft initial veil) */
const dismissCurtain=quick=>{
  if(veilTimer){clearTimeout(veilTimer);veilTimer=null}
  if(curtainTimer){clearTimeout(curtainTimer);curtainTimer=null}
  if(stage)stage.classList.remove("is-veiled");
  room.classList.remove("has-curtain");
  curtainOpen=false;
  curtainHovered=false;
  curtainRemain=0;
  if(!curtain)return;
  curtain.classList.toggle("is-quick",Boolean(quick));
  curtain.classList.remove("show");
  if(curtainHideTimer)clearTimeout(curtainHideTimer);
  curtainHideTimer=setTimeout(()=>{
    if(!curtainOpen){
      curtain.hidden=true;
      curtain.classList.remove("is-quick");
    }
  },(quick?420:CURTAIN_FADE_MS+60));
  clearIdle();
};
const hideCurtainImmediate=()=>{
  if(veilTimer){clearTimeout(veilTimer);veilTimer=null}
  if(curtainTimer){clearTimeout(curtainTimer);curtainTimer=null}
  if(curtainHideTimer){clearTimeout(curtainHideTimer);curtainHideTimer=null}
  if(stage)stage.classList.remove("is-veiled");
  room.classList.remove("has-curtain");
  curtainOpen=false;
  curtainHovered=false;
  curtainRemain=0;
  if(curtain){
    curtain.classList.remove("show","is-quick");
    curtain.hidden=true;
  }
};
const scheduleCurtainHide=ms=>{
  if(curtainTimer){clearTimeout(curtainTimer);curtainTimer=null}
  curtainStartAt=performance.now();
  curtainRemain=ms;
  curtainTimer=setTimeout(()=>dismissCurtain(false),ms);
};
const showChapterReveal=ch=>{
  if(!curtain||!ch)return;
  if(veilTimer){clearTimeout(veilTimer);veilTimer=null}
  if(curtainTimer){clearTimeout(curtainTimer);curtainTimer=null}
  if(curtainHideTimer){clearTimeout(curtainHideTimer);curtainHideTimer=null}
  const readMs=calcReadMs(ch.quote);
  curtainOpen=true;
  curtainHovered=false;
  room.classList.remove("is-idle");
  room.classList.add("has-curtain");
  if(ilKicker)ilKicker.textContent=L("Глава ","Chapter ")+ch.num;
  if(ilTitle)ilTitle.textContent=ch.title;
  if(ilQuote)ilQuote.textContent=ch.quote?L("„","“")+ch.quote+L("“","”"):"";
  if(ilMeta)ilMeta.textContent=ch.author?("— "+ch.author+(ch.year?" ("+ch.year+")":"")):"";
  curtain.classList.remove("is-quick");
  curtain.hidden=false;
  void curtain.offsetWidth;
  curtain.classList.add("show");
  if(stage){
    stage.classList.add("is-veiled");
    veilTimer=setTimeout(()=>{
      stage.classList.remove("is-veiled");
      veilTimer=null;
    },VEIL_MS);
  }
  scheduleCurtainHide(readMs);
};
if(curtainInner){
  curtainInner.addEventListener("mouseenter",()=>{
    if(!curtainOpen||curtainHovered)return;
    curtainHovered=true;
    if(curtainTimer){clearTimeout(curtainTimer);curtainTimer=null}
    curtainRemain=Math.max(1200,curtainRemain-(performance.now()-curtainStartAt));
  });
  curtainInner.addEventListener("mouseleave",()=>{
    if(!curtainOpen||!curtainHovered)return;
    curtainHovered=false;
    scheduleCurtainHide(curtainRemain);
  });
  curtainInner.addEventListener("click",()=>dismissCurtain(true));
}
if(curtainSkip)curtainSkip.addEventListener("click",e=>{e.stopPropagation();dismissCurtain(true)});

const show=async(idx,animate=true)=>{
  const target=(idx+items.length)%items.length;
  const it=items[target];
  const ch=chapters.find(c=>c.idx===it.chIdx)||chapters[0];
  const chChanged=(curCh!==it.chIdx);
  const seq=++reqSeq;

  clearTimer();
  const imgPromise=preload(target);
  warmNeighbors(target);
  const imLoaded=await imgPromise;
  if(!open||seq!==reqSeq)return;

  const natW=(imLoaded&&imLoaded.naturalWidth)||it.w||1200;
  const natH=(imLoaded&&imLoaded.naturalHeight)||it.h||900;
  const nextIdx=1-activeLayer;
  const oldIdx=activeLayer;
  const oldLayer=layers[oldIdx];
  const newLayer=layers[nextIdx];
  const newImg=newLayer.querySelector(".vr-img");
  const newAmb=newLayer.querySelector(".vr-amb");

  if(layerCleanTimers[nextIdx]){clearTimeout(layerCleanTimers[nextIdx]);layerCleanTimers[nextIdx]=null}
  if(newImg){
    if(newImg.src!==it.full)newImg.src=it.full;
    newImg.alt=it.alt;
    newImg.width=natW;
    newImg.height=natH;
  }
  if(newAmb&&newAmb.src!==it.full)newAmb.src=it.full;
  newLayer.dataset.w=String(natW);
  newLayer.dataset.h=String(natH);
  const {boxW,boxH,stageW,stageH}=fitLayer(newLayer,natW,natH);

  oldLayer.classList.remove("on");
  newLayer.classList.add("on");
  if(layerCleanTimers[oldIdx])clearTimeout(layerCleanTimers[oldIdx]);
  layerCleanTimers[oldIdx]=setTimeout(()=>{
    if(activeLayer!==oldIdx)stopLayerAnim(oldIdx);
    layerCleanTimers[oldIdx]=null;
  },FADE_MS+120);

  activeLayer=nextIdx;
  cur=target;
  curCh=it.chIdx;
  curSlideSec=(chChanged&&!reduced)?(paceSec+CHAPTER_BONUS_SEC):paceSec;

  updateLabels(it,ch,animate&&!chChanged);
  startLayerCamera(nextIdx,it,natW,natH,boxW,boxH,stageW,stageH,curSlideSec);
  startSlideProg(curSlideSec);
  schedule(curSlideSec);

  if(chChanged&&!reduced){
    showChapterReveal(ch);
  }
  if(chChanged&&musicOn&&tracks.length){
    crossfadeToTrack(it.chIdx,AUDIO_XFADE_MS);
  }else if(chChanged&&!musicOn){
    updateCredit(it.chIdx);
  }
};

const openRoom=(startIdx=0,wantFs=false,trigger=null)=>{
  lastTrigger=trigger||document.activeElement;
  open=true;
  curCh=-1;
  paused=reduced;
  musicOn=false;
  room.hidden=false;
  document.body.classList.add("vr-open");
  updatePauseUI();
  updateMotionUI();
  updateMusicUI();
  updateFsUI();
  if(wantFs)requestFs();
  room.focus({preventScroll:true});
  show(startIdx,false);
  clearIdle();
};

const closeRoom=()=>{
  if(!open)return;
  open=false;
  reqSeq++;
  clearTimer();
  if(capTimer){clearTimeout(capTimer);capTimer=null}
  if(idleTimer){clearTimeout(idleTimer);idleTimer=null}
  layerCleanTimers.forEach((t,i)=>{if(t){clearTimeout(t);layerCleanTimers[i]=null}});
  hideCurtainImmediate();
  stopAllAnims();
  stopMusic();
  exitFs();
  room.hidden=true;
  room.classList.remove("is-idle");
  document.body.classList.remove("vr-open");
  layers.forEach(ly=>ly.classList.remove("on"));
  if(lastTrigger&&typeof lastTrigger.focus==="function"){
    try{lastTrigger.focus()}catch{}
  }
};

const jumpToChapter=chIdx=>{
  const first=items.find(it=>it.chIdx===chIdx);
  if(!first)return;
  if(!open)openRoom(first.idx,false);
  else{
    curCh=-1;
    show(first.idx,true);
  }
  clearIdle();
};

root.querySelectorAll("[data-vr-start]").forEach(btn=>{
  btn.addEventListener("click",()=>openRoom(0,false,btn));
});
root.querySelectorAll("[data-vr-fs-start]").forEach(btn=>{
  btn.addEventListener("click",()=>openRoom(0,true,btn));
});
root.querySelectorAll("[data-vr-ch-start]").forEach(btn=>{
  btn.addEventListener("click",()=>{
    const chIdx=Number(btn.dataset.vrChStart||0);
    const first=items.find(it=>it.chIdx===chIdx);
    openRoom(first?first.idx:0,false,btn);
  });
});
root.querySelectorAll("[data-vr-item]").forEach(el=>{
  el.addEventListener("click",e=>{
    if(e.metaKey||e.ctrlKey||e.shiftKey||e.altKey||e.button!==0)return;
    e.preventDefault();
    openRoom(Number(el.dataset.idx||0),false,el);
  });
});

const togglePause=()=>{
  paused=!paused;
  updatePauseUI();
  if(kbAnims[activeLayer]){paused?kbAnims[activeLayer].pause():kbAnims[activeLayer].play()}
  if(slideProgAnim){paused?slideProgAnim.pause():slideProgAnim.play()}
  else if(!paused)startSlideProg(curSlideSec);
  schedule(curSlideSec);
  clearIdle();
};
if(prevBtn)prevBtn.addEventListener("click",()=>{dismissCurtain(true);show(cur-1,true);clearIdle()});
if(nextBtn)nextBtn.addEventListener("click",()=>{dismissCurtain(true);show(cur+1,true);clearIdle()});
if(pauseBtn)pauseBtn.addEventListener("click",togglePause);
room.addEventListener("click",e=>{
  if(e.detail>0&&e.target&&e.target.closest){
    const btn=e.target.closest(".vr-bar button, .vr-top button");
    if(btn&&typeof btn.blur==="function")btn.blur();
  }
});
if(paceSel)paceSel.addEventListener("change",()=>{
  paceSec=Number(paceSel.value||12);
  curSlideSec=paceSec;
  if(open){
    const it=items[cur];
    const ly=layers[activeLayer];
    const im=ly&&ly.querySelector(".vr-img");
    const nw=(im&&im.naturalWidth)||Number(ly.dataset.w||it.w);
    const nh=(im&&im.naturalHeight)||Number(ly.dataset.h||it.h);
    const {boxW,boxH,stageW,stageH}=fitLayer(ly,nw,nh);
    if(motionOn&&!reduced)startLayerCamera(activeLayer,it,nw,nh,boxW,boxH,stageW,stageH,curSlideSec);
    startSlideProg(curSlideSec);
    schedule(curSlideSec);
  }
  clearIdle();
});
if(motionBtn)motionBtn.addEventListener("click",()=>{
  motionOn=!motionOn;
  updateMotionUI();
  if(open){
    if(motionOn){
      const it=items[cur];
      const ly=layers[activeLayer];
      const im=ly&&ly.querySelector(".vr-img");
      const nw=(im&&im.naturalWidth)||Number(ly.dataset.w||it.w);
      const nh=(im&&im.naturalHeight)||Number(ly.dataset.h||it.h);
      const {boxW,boxH,stageW,stageH}=fitLayer(ly,nw,nh);
      startLayerCamera(activeLayer,it,nw,nh,boxW,boxH,stageW,stageH,curSlideSec);
    }else{
      stopLayerAnim(activeLayer);
      refitAll();
    }
  }
  clearIdle();
});
if(wallBtn)wallBtn.addEventListener("click",()=>{
  const next=room.classList.contains("dark-wall")?"light":"dark";
  applyWall(next);
  try{localStorage.setItem("vgVrWallV2",next)}catch{}
  clearIdle();
});
if(fitBtn)fitBtn.addEventListener("click",()=>{
  const next=fitMode==="cover"?"contain":"cover";
  applyFit(next);
  try{localStorage.setItem("vgVrFit",next)}catch{}
  if(open){
    refitAll();
    const it=items[cur];
    const ly=layers[activeLayer];
    const im=ly&&ly.querySelector(".vr-img");
    const nw=(im&&im.naturalWidth)||Number(ly.dataset.w||it.w);
    const nh=(im&&im.naturalHeight)||Number(ly.dataset.h||it.h);
    const {boxW,boxH,stageW,stageH}=fitLayer(ly,nw,nh);
    if(motionOn&&!reduced)startLayerCamera(activeLayer,it,nw,nh,boxW,boxH,stageW,stageH,curSlideSec);
  }
  clearIdle();
});
if(musicBtn)musicBtn.addEventListener("click",()=>{toggleMusic();clearIdle()});
if(nextTrkBtn)nextTrkBtn.addEventListener("click",()=>{
  if(!tracks.length)return;
  crossfadeToTrack((curTrackIdx>=0?curTrackIdx+1:1)%tracks.length,AUDIO_XFADE_MS);
  clearIdle();
});
if(fsBtn)fsBtn.addEventListener("click",()=>{toggleFs();clearIdle()});
if(exitBtn)exitBtn.addEventListener("click",closeRoom);

chPills.forEach(btn=>{
  btn.addEventListener("click",()=>jumpToChapter(Number(btn.dataset.vrChPill||0)));
});

room.querySelectorAll(".vr-img").forEach(im=>{
  im.addEventListener("contextmenu",e=>e.preventDefault());
  im.addEventListener("dragstart",e=>e.preventDefault());
});

["mousemove","pointerdown","touchstart","focusin"].forEach(ev=>{
  room.addEventListener(ev,()=>{if(open)clearIdle()},{passive:true});
});

if(stage){
  stage.addEventListener("touchstart",e=>{
    if(e.touches.length!==1)return;
    touchX=e.touches[0].clientX;
    touchY=e.touches[0].clientY;
  },{passive:true});
  stage.addEventListener("touchend",e=>{
    if(touchX===null||touchY===null||!e.changedTouches.length)return;
    const dx=e.changedTouches[0].clientX-touchX;
    const dy=e.changedTouches[0].clientY-touchY;
    touchX=null;touchY=null;
    if(Math.abs(dx)>=48&&Math.abs(dx)>Math.abs(dy)*1.3){
      dismissCurtain(true);
      show(dx<0?cur+1:cur-1,true);
      clearIdle();
    }
  },{passive:true});
  if(typeof ResizeObserver==="function"){
    new ResizeObserver(()=>{if(open)refitAll()}).observe(stage);
  }
}

window.addEventListener("resize",()=>{if(open)refitAll()});
window.addEventListener("orientationchange",()=>{if(open)setTimeout(refitAll,120)});
document.addEventListener("fullscreenchange",()=>{updateFsUI();if(open)refitAll()});
document.addEventListener("webkitfullscreenchange",()=>{updateFsUI();if(open)refitAll()});

document.addEventListener("keydown",e=>{
  if(!open)return;
  clearIdle();
  const tag=(document.activeElement&&document.activeElement.tagName)||"";
  if(curtainOpen&&(e.key==="Enter")){
    e.preventDefault();
    dismissCurtain(true);
    return;
  }
  if(e.key==="Escape"){
    if(isNativeFs())return;
    e.preventDefault();
    closeRoom();
  }else if(e.key==="ArrowRight"){
    e.preventDefault();
    dismissCurtain(true);
    show(cur+1,true);
  }else if(e.key==="ArrowLeft"){
    e.preventDefault();
    dismissCurtain(true);
    show(cur-1,true);
  }else if(e.key===" "||e.code==="Space"){
    if(tag==="SELECT"||tag==="INPUT"||tag==="TEXTAREA")return;
    e.preventDefault();
    if(curtainOpen)dismissCurtain(true);
    togglePause();
  }else if((e.key==="f"||e.key==="F"||e.code==="KeyF")&&!e.metaKey&&!e.ctrlKey&&!e.altKey){
    e.preventDefault();
    toggleFs();
  }
});

const h=location.hash||"";
if(h.startsWith("#work=")){
  const id=decodeURIComponent(h.slice(6)).toUpperCase();
  const found=items.find(it=>it.id.toUpperCase()===id);
  if(found)openRoom(found.idx,false);
}else if(h.startsWith("#chapter=")){
  const cid=decodeURIComponent(h.slice(9));
  const ch=chapters.find(c=>c.id===cid);
  if(ch)jumpToChapter(ch.idx);
}
})();
