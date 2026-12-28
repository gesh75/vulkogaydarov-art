(function(){
'use strict';

var root=document.getElementById('ks-root');
if(!root)return;

var lang=root.getAttribute('data-lang')||'bg';
var en=(lang==='en');

var picker=document.getElementById('ks-picker');
var studio=document.getElementById('ks-studio');
var countEl=document.getElementById('ks-count');
var stageArea=document.getElementById('ks-stage-area');
var stageWrap=document.getElementById('ks-canvas-wrap');
var paintC=document.getElementById('ks-paint');
var strokeC=document.getElementById('ks-stroke');
var linesC=document.getElementById('ks-lines');
var loadingEl=document.getElementById('ks-loading');
var titleEl=document.getElementById('ks-st-title');
var promptEl=document.getElementById('ks-st-prompt');
var catLinkEl=document.getElementById('ks-st-cat');
var origPanel=document.getElementById('ks-orig-panel');
var origBtn=document.getElementById('ks-orig-btn');
var origImgWrap=document.getElementById('ks-orig-img-wrap');
var origImg=document.getElementById('ks-orig-img');
var origDot=document.getElementById('ks-orig-dot');
var origTitle=document.getElementById('ks-orig-title');
var origMeta=document.getElementById('ks-orig-meta');
var origLink=document.getElementById('ks-orig-link');
var origClose=document.getElementById('ks-orig-close');
var pickOrigBtn=document.getElementById('ks-pick-orig');
var pickHint=document.getElementById('ks-pick-hint');
var compassWrap=document.getElementById('ks-compass-swatches');
var undoBtn=document.getElementById('ks-undo');
var redoBtn=document.getElementById('ks-redo');
var clearBtn=document.getElementById('ks-clear');
var clearConfirm=document.getElementById('ks-clear-confirm');
var clearYes=document.getElementById('ks-clear-yes');
var clearNo=document.getElementById('ks-clear-no');
var saveBtn=document.getElementById('ks-save');
var printBtn=document.getElementById('ks-print');
var backBtn=document.getElementById('ks-back');
var artistInput=document.getElementById('ks-artist');
var customColor=document.getElementById('ks-custom-color');
var colorLabel=document.getElementById('ks-color-name');
var printSheet=document.getElementById('ks-print-sheet');
var printLine=document.getElementById('ks-print-line');
var printOrig=document.getElementById('ks-print-orig');
var printTitle=document.getElementById('ks-print-title');
var printFoot=document.getElementById('ks-print-foot');
var pageStyle=document.getElementById('ks-page-orient');

if(!paintC||!strokeC||!linesC)return;
var pCtx=paintC.getContext('2d',{willReadFrequently:true});
var sCtx=strokeC.getContext('2d');
var lCtx=linesC.getContext('2d');

var cards=Array.prototype.slice.call(root.querySelectorAll('.ks-card'));
var filterBtns=Array.prototype.slice.call(root.querySelectorAll('[data-ks-diff]'));
var toolBtns=Array.prototype.slice.call(root.querySelectorAll('[data-ks-tool]'));
var sizeBtns=Array.prototype.slice.call(root.querySelectorAll('[data-ks-size]'));
var swatches=Array.prototype.slice.call(root.querySelectorAll('[data-ks-color]'));

var works={};
cards.forEach(function(c){
  var id=c.getAttribute('data-id');
  if(!id)return;
  works[id]={
    id:id,
    num:c.getAttribute('data-num')||id.slice(1),
    catNo:c.getAttribute('data-cat')||'',
    title:c.getAttribute('data-title')||'',
    tech:c.getAttribute('data-tech')||'',
    prompt:c.getAttribute('data-prompt')||'',
    diff:c.getAttribute('data-diff')||'medium',
    url:c.getAttribute('data-url')||'',
    line:c.getAttribute('data-line')||'',
    thumb:c.getAttribute('data-thumb')||'',
    orig:c.getAttribute('data-orig')||'',
    w:parseInt(c.getAttribute('data-w'),10)||1600,
    h:parseInt(c.getAttribute('data-h'),10)||1200
  };
});

var state={
  active:null,
  tool:'bucket',
  prevPaintTool:'bucket',
  size:'m',
  color:'#235375',
  colorName:en?'Rhodope Blue':'Родопско синьо',
  cw:0,
  ch:0,
  barrier:null,
  rawBar:null,
  regionMap:null,
  regionBounds:null,
  hoverRegion:0,
  undo:[],
  redo:[],
  drawing:false,
  pts:[],
  activePtr:null,
  loadSeq:0,
  origOpen:true,
  pickingOrig:false,
  origSeq:0,
  origSampleCtx:null,
  origSampleW:0,
  origSampleH:0,
  dotTimer:null
};

var MAX_UNDO=25;
var SIZE_MAP={s:10,m:24,l:48};

function hexToRgb(hex){
  var h=String(hex||'#235375').replace('#','');
  if(h.length===3)h=h[0]+h[0]+h[1]+h[1]+h[2]+h[2];
  var n=parseInt(h,16);
  if(isNaN(n))return [35,83,117];
  return [(n>>16)&255,(n>>8)&255,n&255];
}

function updateUndoRedoUI(){
  if(undoBtn)undoBtn.disabled=(state.undo.length<=1);
  if(redoBtn)redoBtn.disabled=(state.redo.length===0);
}

function pushUndo(){
  if(!state.cw||!state.ch)return;
  try{
    var snap=pCtx.getImageData(0,0,state.cw,state.ch);
    state.undo.push(snap);
    if(state.undo.length>MAX_UNDO)state.undo.shift();
    state.redo=[];
    updateUndoRedoUI();
  }catch(_e){}
}

function doUndo(){
  if(state.undo.length<=1)return;
  var cur=state.undo.pop();
  state.redo.push(cur);
  var prev=state.undo[state.undo.length-1];
  pCtx.putImageData(prev,0,0);
  updateUndoRedoUI();
}

function doRedo(){
  if(!state.redo.length)return;
  var nxt=state.redo.pop();
  state.undo.push(nxt);
  pCtx.putImageData(nxt,0,0);
  updateUndoRedoUI();
}

function clearHover(){
  if(state.hoverRegion!==0){
    state.hoverRegion=0;
    sCtx.clearRect(0,0,state.cw,state.ch);
  }
}

function setTool(t){
  state.tool=t;
  if(t!=='eraser')state.prevPaintTool=t;
  if(t!=='bucket')clearHover();
  toolBtns.forEach(function(b){
    var on=(b.getAttribute('data-ks-tool')===t);
    b.classList.toggle('on',on);
    b.setAttribute('aria-pressed',on?'true':'false');
  });
  paintC.style.cursor=(t==='bucket')?'pointer':'cell';
}

function setSize(sz){
  state.size=sz;
  sizeBtns.forEach(function(b){
    var on=(b.getAttribute('data-ks-size')===sz);
    b.classList.toggle('on',on);
    b.setAttribute('aria-pressed',on?'true':'false');
  });
}

function rgbToHex(r,g,b){
  function h2(v){var s=Math.max(0,Math.min(255,Math.round(v))).toString(16);return s.length<2?'0'+s:s;}
  return '#'+h2(r)+h2(g)+h2(b);
}

function setColor(hex,name){
  state.color=hex;
  if(name)state.colorName=name;
  if(colorLabel)colorLabel.textContent=state.colorName||hex;
  var norm=hex.toLowerCase();
  var allSw=swatches.concat(compassWrap?Array.prototype.slice.call(compassWrap.querySelectorAll('.ks-swatch')):[]);
  allSw.forEach(function(s){
    var on=(s.getAttribute('data-ks-color')||'').toLowerCase()===norm;
    s.classList.toggle('on',on);
    s.setAttribute('aria-pressed',on?'true':'false');
  });
  if(customColor && /^#[0-9a-f]{6}$/i.test(hex)){
    customColor.value=hex;
  }
  if(state.tool==='eraser'){
    setTool(state.prevPaintTool||'bucket');
  }
}

function setPickingOrig(on){
  state.pickingOrig=!!on;
  if(pickOrigBtn){
    pickOrigBtn.classList.toggle('on',state.pickingOrig);
    pickOrigBtn.setAttribute('aria-pressed',state.pickingOrig?'true':'false');
  }
  if(origImgWrap)origImgWrap.classList.toggle('is-picking',state.pickingOrig);
  if(pickHint)pickHint.hidden=!state.pickingOrig;
}

function setOrigVisible(show){
  state.origOpen=!!show;
  if(origPanel)origPanel.hidden=!state.origOpen;
  if(stageArea)stageArea.classList.toggle('orig-collapsed',!state.origOpen);
  if(origBtn){
    origBtn.classList.toggle('on',state.origOpen);
    origBtn.setAttribute('aria-expanded',state.origOpen?'true':'false');
    origBtn.textContent=state.origOpen?(en?'Hide original':'Сгъни оригинала'):(en?'Show original':'Покажи оригинала');
  }
  if(!state.origOpen)setPickingOrig(false);
}

function extractCompassColors(ctx,w,h){
  var x0=Math.floor(w*0.06),y0=Math.floor(h*0.06);
  var bw=Math.max(1,Math.floor(w*0.88)),bh=Math.max(1,Math.floor(h*0.88));
  var data=ctx.getImageData(x0,y0,bw,bh).data;
  var buckets={};
  var i,r,g,b,mx,mn,sat,key,bk;
  for(i=0;i<data.length;i+=4){
    r=data[i];g=data[i+1];b=data[i+2];
    mx=Math.max(r,g,b);mn=Math.min(r,g,b);
    if(mx<26||mn>242)continue;
    key=((r>>4)<<8)|((g>>4)<<4)|(b>>4);
    bk=buckets[key];
    if(!bk){bk={n:0,rs:0,gs:0,bs:0,sat:0};buckets[key]=bk;}
    sat=mx>0?(mx-mn)/mx:0;
    bk.n++;bk.rs+=r;bk.gs+=g;bk.bs+=b;bk.sat+=sat;
  }
  var list=[];
  Object.keys(buckets).forEach(function(k){
    var item=buckets[k];
    if(item.n<4)return;
    var avgSat=item.sat/item.n;
    list.push({
      r:item.rs/item.n,
      g:item.gs/item.n,
      b:item.bs/item.n,
      score:item.n*(1+1.8*avgSat)
    });
  });
  list.sort(function(a,b){return b.score-a.score;});
  var picked=[];
  function distSq(a,c){
    var dr=a.r-c.r,dg=a.g-c.g,db=a.b-c.b;
    return dr*dr+dg*dg+db*db;
  }
  [58*58,36*36,0].forEach(function(minD){
    for(var j=0;j<list.length && picked.length<4;j++){
      var cand=list[j],ok=true;
      for(var m=0;m<picked.length;m++){
        if(distSq(cand,picked[m])<minD){ok=false;break;}
      }
      if(ok)picked.push(cand);
    }
  });
  return picked.map(function(c){return rgbToHex(c.r,c.g,c.b);});
}

function renderCompass(hexes){
  if(!compassWrap)return;
  while(compassWrap.firstChild)compassWrap.removeChild(compassWrap.firstChild);
  hexes.forEach(function(hex,idx){
    var btn=document.createElement('button');
    var lbl=(en?'Original colour ':'Цвят от оригинала ')+(idx+1);
    btn.type='button';
    btn.className='ks-swatch ks-compass-sw';
    btn.setAttribute('data-ks-color',hex);
    btn.setAttribute('aria-label',lbl+' ('+hex+')');
    btn.setAttribute('title',lbl+' ('+hex+')');
    btn.setAttribute('aria-pressed',hex.toLowerCase()===state.color.toLowerCase()?'true':'false');
    btn.style.background=hex;
    if(hex.toLowerCase()===state.color.toLowerCase())btn.classList.add('on');
    btn.addEventListener('click',function(){setColor(hex,lbl);});
    compassWrap.appendChild(btn);
  });
}

function analyzeOriginal(url){
  var seq=++state.origSeq;
  state.origSampleCtx=null;
  state.origSampleW=0;
  state.origSampleH=0;
  if(!url)return;
  var im=new Image();
  im.crossOrigin='anonymous';
  im.onload=function(){
    if(seq!==state.origSeq)return;
    var nw=im.naturalWidth||im.width,nh=im.naturalHeight||im.height;
    if(!nw||!nh)return;
    var sc=Math.min(1,160/Math.max(nw,nh));
    var sw=Math.max(8,Math.round(nw*sc)),sh=Math.max(8,Math.round(nh*sc));
    var off=document.createElement('canvas');
    off.width=sw;off.height=sh;
    var ctx=off.getContext('2d',{willReadFrequently:true});
    ctx.drawImage(im,0,0,sw,sh);
    state.origSampleCtx=ctx;
    state.origSampleW=sw;
    state.origSampleH=sh;
    try{
      renderCompass(extractCompassColors(ctx,sw,sh));
    }catch(_e){}
  };
  im.src=url;
}

function sampleOriginalAt(ev){
  if(!state.pickingOrig||!origImg||!state.origSampleCtx)return;
  ev.preventDefault();
  var rect=origImg.getBoundingClientRect();
  if(!rect.width||!rect.height)return;
  var fx=(ev.clientX-rect.left)/rect.width;
  var fy=(ev.clientY-rect.top)/rect.height;
  if(fx<0)fx=0;if(fx>1)fx=1;
  if(fy<0)fy=0;if(fy>1)fy=1;
  var sx=fx,sy=fy;
  var cs=window.getComputedStyle?window.getComputedStyle(origImg):null;
  if(cs&&cs.objectFit==='cover'&&state.origSampleW&&state.origSampleH){
    var natR=state.origSampleW/state.origSampleH;
    var renR=rect.width/rect.height;
    if(renR>natR){
      var visH=natR/renR;
      sy=(1-visH)*0.5+fy*visH;
    }else if(renR<natR){
      var visW=renR/natR;
      sx=(1-visW)*0.5+fx*visW;
    }
  }
  var cx=Math.max(0,Math.min(state.origSampleW-1,Math.floor(sx*state.origSampleW)));
  var cy=Math.max(0,Math.min(state.origSampleH-1,Math.floor(sy*state.origSampleH)));
  var x0=Math.max(0,cx-1),y0=Math.max(0,cy-1);
  var bw=Math.min(state.origSampleW-x0,3),bh=Math.min(state.origSampleH-y0,3);
  try{
    var d=state.origSampleCtx.getImageData(x0,y0,bw,bh).data;
    var rs=0,gs=0,bs=0,cnt=bw*bh;
    for(var i=0;i<d.length;i+=4){rs+=d[i];gs+=d[i+1];bs+=d[i+2];}
    var hex=rgbToHex(rs/cnt,gs/cnt,bs/cnt);
    setColor(hex,en?'From original':'От оригинала');
    if(origDot){
      origDot.style.left=(fx*100).toFixed(1)+'%';
      origDot.style.top=(fy*100).toFixed(1)+'%';
      origDot.style.background=hex;
      origDot.hidden=false;
      if(state.dotTimer)clearTimeout(state.dotTimer);
      state.dotTimer=setTimeout(function(){origDot.hidden=true;},900);
    }
  }catch(_e){}
  setPickingOrig(false);
}

function getBrushPx(){
  var base=SIZE_MAP[state.size]||24;
  var scale=state.cw?Math.max(0.65,state.cw/1100):1;
  return Math.max(4,Math.round(base*scale));
}

function canvasPoint(ev){
  var rect=paintC.getBoundingClientRect();
  var sx=state.cw/(rect.width||1);
  var sy=state.ch/(rect.height||1);
  var x=(ev.clientX-rect.left)*sx;
  var y=(ev.clientY-rect.top)*sy;
  if(x<0)x=0;if(y<0)y=0;
  if(x>state.cw-1)x=state.cw-1;
  if(y>state.ch-1)y=state.ch-1;
  return {x:x,y:y};
}

function findRegion(x,y){
  var w=state.cw,h=state.ch,rm=state.regionMap;
  if(!rm||!w||!h)return 0;
  var ix=Math.round(x),iy=Math.round(y);
  if(ix<0)ix=0;if(ix>=w)ix=w-1;
  if(iy<0)iy=0;if(iy>=h)iy=h-1;
  var rid=rm[iy*w+ix];
  if(rid>0)return rid;
  for(var r=1;r<=5;r++){
    for(var dy=-r;dy<=r;dy++){
      var ny=iy+dy;if(ny<0||ny>=h)continue;
      for(var dx=-r;dx<=r;dx++){
        if(Math.abs(dx)<r&&Math.abs(dy)<r)continue;
        var nx=ix+dx;if(nx<0||nx>=w)continue;
        var nr=rm[ny*w+nx];
        if(nr>0)return nr;
      }
    }
  }
  return 0;
}

function buildRegionMap(rawBar,w,h){
  var total=w*h;
  var tmp=new Uint8Array(total);
  var dil=new Uint8Array(total);
  var closed=new Uint8Array(total);
  var x,y,row,i,val;
  for(y=0;y<h;y++){
    row=y*w;
    for(x=0;x<w;x++){
      val=0;
      for(var dx=-2;dx<=2;dx++){
        var nx=x+dx;
        if(nx>=0&&nx<w&&rawBar[row+nx]){val=1;break;}
      }
      tmp[row+x]=val;
    }
  }
  for(y=0;y<h;y++){
    row=y*w;
    for(x=0;x<w;x++){
      val=0;
      for(var dy=-2;dy<=2;dy++){
        var ny=y+dy;
        if(ny>=0&&ny<h&&tmp[ny*w+x]){val=1;break;}
      }
      dil[row+x]=val;
    }
  }
  for(y=0;y<h;y++){
    row=y*w;
    for(x=0;x<w;x++){
      val=1;
      for(var dx2=-2;dx2<=2;dx2++){
        var nx2=x+dx2;
        if(nx2<0||nx2>=w||!dil[row+nx2]){val=0;break;}
      }
      tmp[row+x]=val;
    }
  }
  for(y=0;y<h;y++){
    row=y*w;
    for(x=0;x<w;x++){
      val=1;
      for(var dy2=-2;dy2<=2;dy2++){
        var ny2=y+dy2;
        if(ny2<0||ny2>=h||!tmp[ny2*w+x]){val=0;break;}
      }
      closed[row+x]=val;
    }
  }

  var rmap=new Int32Array(total);
  var queue=new Int32Array(total);
  var boundsArr=[0,0,0,0];
  var rid=0;
  for(i=0;i<total;i++){
    if(closed[i]||rmap[i]!==0)continue;
    rid++;
    var minX=w,minY=h,maxX=0,maxY=0;
    var qh=0,qt=0;
    queue[qt++]=i;
    rmap[i]=rid;
    while(qh<qt){
      var cur=queue[qh++];
      var cy=(cur/w)|0;
      var cx=cur-cy*w;
      if(cx<minX)minX=cx;if(cx>maxX)maxX=cx;
      if(cy<minY)minY=cy;if(cy>maxY)maxY=cy;
      if(cx>0){
        var li=cur-1;
        if(!closed[li]&&rmap[li]===0){rmap[li]=rid;queue[qt++]=li;}
      }
      if(cx<w-1){
        var ri=cur+1;
        if(!closed[ri]&&rmap[ri]===0){rmap[ri]=rid;queue[qt++]=ri;}
      }
      if(cy>0){
        var ui=cur-w;
        if(!closed[ui]&&rmap[ui]===0){rmap[ui]=rid;queue[qt++]=ui;}
      }
      if(cy<h-1){
        var di=cur+w;
        if(!closed[di]&&rmap[di]===0){rmap[di]=rid;queue[qt++]=di;}
      }
    }
    boundsArr.push(minX,minY,maxX,maxY);
  }
  state.rawBar=rawBar;
  state.barrier=rawBar;
  state.regionMap=rmap;
  state.regionBounds=new Int32Array(boundsArr);
  state.hoverRegion=0;
}

function previewRegion(rid){
  if(rid===state.hoverRegion)return;
  state.hoverRegion=rid;
  sCtx.clearRect(0,0,state.cw,state.ch);
  if(!rid||!state.regionMap||!state.regionBounds)return;
  var w=state.cw,h=state.ch;
  var b=rid*4;
  var x0=state.regionBounds[b],y0=state.regionBounds[b+1];
  var x1=state.regionBounds[b+2],y1=state.regionBounds[b+3];
  var bw=x1-x0+1,bh=y1-y0+1;
  if(bw<=0||bh<=0)return;
  var img=sCtx.createImageData(bw,bh);
  var d=img.data;
  var rgb=hexToRgb(state.color);
  var rm=state.regionMap;
  for(var yy=0;yy<bh;yy++){
    var srcRow=(y0+yy)*w+x0;
    var dstRow=yy*bw;
    for(var xx=0;xx<bw;xx++){
      if(rm[srcRow+xx]===rid){
        var p=(dstRow+xx)*4;
        d[p]=rgb[0];d[p+1]=rgb[1];d[p+2]=rgb[2];d[p+3]=62;
      }
    }
  }
  sCtx.putImageData(img,x0,y0);
}

function floodFill(x,y){
  var w=state.cw,h=state.ch,rm=state.regionMap,rb=state.regionBounds,raw=state.rawBar;
  if(!w||!h||!rm||!rb||!raw)return;
  var rid=findRegion(x,y);
  if(!rid)return;
  clearHover();

  var b=rid*4;
  var x0=Math.max(0,rb[b]-3),y0=Math.max(0,rb[b+1]-3);
  var x1=Math.min(w-1,rb[b+2]+3),y1=Math.min(h-1,rb[b+3]+3);
  var bw=x1-x0+1,bh=y1-y0+1;
  if(bw<=0||bh<=0)return;

  var img=pCtx.getImageData(x0,y0,bw,bh);
  var data=img.data;
  var rgb=hexToRgb(state.color);
  var tr=rgb[0],tg=rgb[1],tb=rgb[2];
  var boxTotal=bw*bh;
  var mask=new Uint8Array(boxTotal);
  var yy,xx,sr,lr,li,p;

  for(yy=0;yy<bh;yy++){
    sr=(y0+yy)*w+x0;
    lr=yy*bw;
    for(xx=0;xx<bw;xx++){
      if(rm[sr+xx]===rid){
        li=lr+xx;
        mask[li]=1;
        p=li*4;
        data[p]=tr;data[p+1]=tg;data[p+2]=tb;data[p+3]=255;
      }
    }
  }

  for(var pass=0;pass<2;pass++){
    var nxt=new Uint8Array(boxTotal);
    for(yy=0;yy<bh;yy++){
      sr=(y0+yy)*w+x0;
      lr=yy*bw;
      for(xx=0;xx<bw;xx++){
        li=lr+xx;
        if(mask[li]||!raw[sr+xx])continue;
        var hit=false;
        for(var ny=Math.max(0,yy-1);ny<=Math.min(bh-1,yy+1)&&!hit;ny++){
          var nr=ny*bw;
          for(var nx=Math.max(0,xx-1);nx<=Math.min(bw-1,xx+1);nx++){
            if(mask[nr+nx]){hit=true;break;}
          }
        }
        if(hit){
          nxt[li]=1;
          p=li*4;
          data[p]=tr;data[p+1]=tg;data[p+2]=tb;data[p+3]=255;
        }
      }
    }
    for(var k=0;k<boxTotal;k++){
      if(nxt[k])mask[k]=1;
    }
  }

  pCtx.putImageData(img,x0,y0);
  pushUndo();
}

function drawSmoothPath(ctx,pts,color,size,soft){
  if(!pts.length)return;
  ctx.save();
  ctx.lineCap='round';
  ctx.lineJoin='round';
  ctx.lineWidth=size;
  ctx.strokeStyle=color;
  ctx.fillStyle=color;
  if(soft){
    ctx.shadowColor=color;
    ctx.shadowBlur=Math.max(3,Math.round(size*0.45));
  }
  if(pts.length===1){
    ctx.beginPath();
    ctx.arc(pts[0].x,pts[0].y,size*0.5,0,Math.PI*2);
    ctx.fill();
    ctx.restore();
    return;
  }
  ctx.beginPath();
  ctx.moveTo(pts[0].x,pts[0].y);
  for(var i=1;i<pts.length-1;i++){
    var mx=(pts[i].x+pts[i+1].x)*0.5;
    var my=(pts[i].y+pts[i+1].y)*0.5;
    ctx.quadraticCurveTo(pts[i].x,pts[i].y,mx,my);
  }
  var last=pts[pts.length-1];
  ctx.lineTo(last.x,last.y);
  ctx.stroke();
  ctx.restore();
}

function onPointerDown(ev){
  if(!state.active||!state.barrier)return;
  if(ev.button!==undefined && ev.button!==0 && ev.pointerType==='mouse')return;
  ev.preventDefault();
  var pt=canvasPoint(ev);
  if(state.tool==='bucket'){
    floodFill(pt.x,pt.y);
    return;
  }
  state.drawing=true;
  state.activePtr=ev.pointerId;
  state.pts=[pt];
  if(paintC.setPointerCapture){
    try{paintC.setPointerCapture(ev.pointerId);}catch(_e){}
  }
  if(state.tool==='watercolour'){
    strokeC.style.opacity='0.36';
    sCtx.clearRect(0,0,state.cw,state.ch);
    drawSmoothPath(sCtx,state.pts,state.color,getBrushPx()*1.18,true);
  }else{
    var col=(state.tool==='eraser')?'#FFFFFF':state.color;
    var sz=(state.tool==='eraser')?getBrushPx()*1.2:getBrushPx();
    drawSmoothPath(pCtx,state.pts,col,sz,false);
  }
}

function onPointerMove(ev){
  if(!state.active||!state.regionMap)return;
  if(!state.drawing){
    if(state.tool==='bucket'&&ev.pointerType==='mouse'){
      var hp=canvasPoint(ev);
      previewRegion(findRegion(hp.x,hp.y));
    }
    return;
  }
  if(ev.pointerId!==state.activePtr)return;
  ev.preventDefault();
  var pt=canvasPoint(ev);
  var prev=state.pts[state.pts.length-1];
  if(prev && Math.hypot(pt.x-prev.x,pt.y-prev.y)<1.5)return;
  state.pts.push(pt);
  if(state.tool==='watercolour'){
    sCtx.clearRect(0,0,state.cw,state.ch);
    drawSmoothPath(sCtx,state.pts,state.color,getBrushPx()*1.18,true);
  }else{
    var col=(state.tool==='eraser')?'#FFFFFF':state.color;
    var sz=(state.tool==='eraser')?getBrushPx()*1.2:getBrushPx();
    drawSmoothPath(pCtx,state.pts.slice(-3),col,sz,false);
  }
}

function endStroke(ev){
  if(!state.drawing)return;
  if(ev && ev.pointerId!==undefined && ev.pointerId!==state.activePtr)return;
  state.drawing=false;
  if(paintC.releasePointerCapture && state.activePtr!==null){
    try{paintC.releasePointerCapture(state.activePtr);}catch(_e){}
  }
  state.activePtr=null;
  if(state.tool==='watercolour'){
    pCtx.save();
    pCtx.globalAlpha=0.36;
    pCtx.drawImage(strokeC,0,0);
    pCtx.restore();
    sCtx.clearRect(0,0,state.cw,state.ch);
    strokeC.style.opacity='1';
  }
  state.pts=[];
  pushUndo();
}

function setupCanvases(img){
  var nw=img.naturalWidth||img.width;
  var nh=img.naturalHeight||img.height;
  var maxDim=1400;
  var sc=Math.min(1,maxDim/Math.max(nw,nh));
  var cw=Math.max(1,Math.round(nw*sc));
  var ch=Math.max(1,Math.round(nh*sc));
  state.cw=cw;
  state.ch=ch;

  paintC.width=cw;paintC.height=ch;
  strokeC.width=cw;strokeC.height=ch;
  linesC.width=cw;linesC.height=ch;
  if(stageWrap){
    stageWrap.style.aspectRatio=cw+' / '+ch;
  }

  pCtx.fillStyle='#FFFFFF';
  pCtx.fillRect(0,0,cw,ch);
  sCtx.clearRect(0,0,cw,ch);

  var off=document.createElement('canvas');
  off.width=cw;off.height=ch;
  var oCtx=off.getContext('2d');
  oCtx.fillStyle='#FFFFFF';
  oCtx.fillRect(0,0,cw,ch);
  oCtx.drawImage(img,0,0,cw,ch);
  var raw=oCtx.getImageData(0,0,cw,ch);
  var rd=raw.data;

  var lineImg=lCtx.createImageData(cw,ch);
  var ld=lineImg.data;
  var bar=new Uint8Array(cw*ch);
  for(var i=0,p=0;i<cw*ch;i++,p+=4){
    var lum=0.299*rd[p]+0.587*rd[p+1]+0.114*rd[p+2];
    if(lum<195)bar[i]=1;
    var a=Math.min(255,Math.max(0,Math.round((255-lum)*1.18)));
    if(a<16)a=0;
    ld[p]=24;ld[p+1]=26;ld[p+2]=28;ld[p+3]=a;
  }
  lCtx.putImageData(lineImg,0,0);
  buildRegionMap(bar,cw,ch);
  state.undo=[];
  state.redo=[];
  pushUndo();
}

function openWork(id){
  var w=works[id];
  if(!w)return;
  state.active=w;
  state.barrier=null;
  var seq=++state.loadSeq;

  if(state.cw&&state.ch){
    pCtx.fillStyle='#FFFFFF';
    pCtx.fillRect(0,0,state.cw,state.ch);
    sCtx.clearRect(0,0,state.cw,state.ch);
    lCtx.clearRect(0,0,state.cw,state.ch);
  }
  if(clearConfirm)clearConfirm.hidden=true;
  if(titleEl)titleEl.textContent=w.title;
  if(promptEl)promptEl.textContent=w.prompt;
  if(catLinkEl){
    catLinkEl.href=w.url;
    catLinkEl.textContent=(en?'Catalogue ':'Каталог ')+w.catNo+' →';
  }
  var fastSrc=w.thumb||w.orig;
  if(origImg){
    origImg.alt=w.title;
    if(origImg.getAttribute('src')!==fastSrc){
      origImg.src=fastSrc;
    }
    if(origImg.complete&&origImg.naturalWidth>0){
      origImg.classList.remove('is-loading');
    }else{
      origImg.classList.add('is-loading');
      var doneOrig=function(){
        if(seq!==state.loadSeq)return;
        origImg.classList.remove('is-loading');
      };
      origImg.addEventListener('load',doneOrig,{once:true});
      origImg.addEventListener('error',doneOrig,{once:true});
    }
    if(window.innerWidth>980&&w.orig&&w.orig!==fastSrc){
      var hi=new Image();
      hi.onload=function(){
        if(seq!==state.loadSeq)return;
        if(window.innerWidth>980&&origImg){
          origImg.src=w.orig;
        }
      };
      hi.src=w.orig;
    }
  }
  if(origTitle)origTitle.textContent=w.title;
  if(origMeta)origMeta.textContent=(w.tech?w.tech+' · ':'')+w.catNo;
  if(origLink)origLink.href=w.url;
  renderCompass([]);
  if(origDot)origDot.hidden=true;
  setPickingOrig(false);
  setOrigVisible(true);
  if(loadingEl){
    loadingEl.textContent=en?'Loading outline…':'Зареждане на контура…';
    loadingEl.hidden=false;
  }
  if(picker)picker.hidden=true;
  if(studio)studio.hidden=false;
  analyzeOriginal(fastSrc);

  var img=new Image();
  img.crossOrigin='anonymous';
  img.onload=function(){
    if(seq!==state.loadSeq)return;
    setupCanvases(img);
    if(loadingEl)loadingEl.hidden=true;
  };
  img.onerror=function(){
    if(seq!==state.loadSeq)return;
    if(loadingEl)loadingEl.textContent=en?'Could not load outline image.':'Неуспешно зареждане на контура.';
  };
  img.src=w.line;

  if(window.scrollTo){
    var topY=root.getBoundingClientRect().top+window.pageYOffset-72;
    window.scrollTo({top:Math.max(0,topY),behavior:'smooth'});
  }
}

function backToPicker(){
  if(studio)studio.hidden=true;
  if(picker)picker.hidden=false;
  if(clearConfirm)clearConfirm.hidden=true;
  state.drawing=false;
}

function savePng(){
  var w=state.active;
  if(!w||!state.cw||!state.ch)return;
  var cw=state.cw,ch=state.ch;
  var pad=Math.round(cw*0.055);
  var foot=Math.max(66,Math.round(cw*0.088));
  var ew=cw+pad*2;
  var eh=ch+pad+foot;
  var ex=document.createElement('canvas');
  ex.width=ew;ex.height=eh;
  var ctx=ex.getContext('2d');

  ctx.fillStyle='#FCFBF9';
  ctx.fillRect(0,0,ew,eh);
  ctx.fillStyle='#FFFFFF';
  ctx.fillRect(pad,pad,cw,ch);
  ctx.drawImage(paintC,pad,pad);
  ctx.drawImage(linesC,pad,pad);
  ctx.strokeStyle='#DCE3E6';
  ctx.lineWidth=Math.max(1,Math.round(cw*0.002));
  ctx.strokeRect(pad-0.5,pad-0.5,cw+1,ch+1);

  var name=(artistInput&&artistInput.value)?artistInput.value.trim():'';
  var cap;
  if(en){
    cap=name
      ?('Painted by '+name+' after Vulko Gaydarov — '+w.title+' · vulkogaydarov.art')
      :('After Vulko Gaydarov — '+w.title+' · vulkogaydarov.art');
  }else{
    cap=name
      ?('Нарисувано от '+name+' по Вълко Гайдаров — '+w.title+' · vulkogaydarov.art')
      :('По Вълко Гайдаров — '+w.title+' · vulkogaydarov.art');
  }

  var fs=Math.max(15,Math.round(cw*0.022));
  ctx.fillStyle='#1C252C';
  ctx.textAlign='center';
  ctx.textBaseline='middle';
  ctx.font='500 '+fs+'px "Source Serif 4", Georgia, serif';
  while(fs>12 && ctx.measureText(cap).width>(ew-pad*1.4)){
    fs-=1;
    ctx.font='500 '+fs+'px "Source Serif 4", Georgia, serif';
  }
  ctx.fillText(cap,ew*0.5,pad+ch+foot*0.5);

  var fname='vulko-gaydarov-'+w.num+'.png';
  function dl(url,revoke){
    var a=document.createElement('a');
    a.href=url;
    a.download=fname;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    if(revoke)setTimeout(function(){URL.revokeObjectURL(url);},1500);
  }
  if(ex.toBlob){
    ex.toBlob(function(blob){
      if(blob)dl(URL.createObjectURL(blob),true);
      else dl(ex.toDataURL('image/png'),false);
    },'image/png');
  }else{
    dl(ex.toDataURL('image/png'),false);
  }
}

function waitImg(img){
  return new Promise(function(resolve){
    if(img.complete && img.naturalWidth>0){resolve();return;}
    var done=false;
    function fin(){if(!done){done=true;resolve();}}
    img.addEventListener('load',fin,{once:true});
    img.addEventListener('error',fin,{once:true});
    setTimeout(fin,4000);
  });
}

function printWork(id){
  var w=works[id]||state.active;
  if(!w||!printSheet||!printLine||!printOrig)return;
  var land=(w.w>w.h);
  if(pageStyle){
    pageStyle.textContent='@page{size:A4 '+(land?'landscape':'portrait')+';margin:10mm}';
  }
  printSheet.classList.toggle('is-landscape',land);
  printSheet.classList.toggle('is-portrait',!land);
  if(printTitle)printTitle.textContent=w.title+' ('+w.catNo+')';
  if(printFoot)printFoot.textContent=(en?'Kids’ Studio':'Малко ателие')+' · vulkogaydarov.art';
  printLine.alt=w.title;
  printOrig.alt='';
  printLine.src=w.line;
  printOrig.src=w.thumb||w.orig;

  var cleanup=function(){
    document.body.classList.remove('ks-printing');
    window.removeEventListener('afterprint',cleanup);
  };
  Promise.all([waitImg(printLine),waitImg(printOrig)]).then(function(){
    document.body.classList.add('ks-printing');
    window.addEventListener('afterprint',cleanup);
    setTimeout(function(){
      window.print();
      setTimeout(cleanup,1500);
    },80);
  });
}

function applyDiffFilter(diff){
  var visible=0;
  filterBtns.forEach(function(b){
    var on=(b.getAttribute('data-ks-diff')===diff);
    b.classList.toggle('on',on);
    b.setAttribute('aria-pressed',on?'true':'false');
  });
  cards.forEach(function(c){
    var show=(!diff || c.getAttribute('data-diff')===diff);
    c.hidden=!show;
    if(show)visible++;
  });
  if(countEl){
    countEl.textContent=en
      ?('Showing '+visible+' of '+cards.length+' artworks')
      :('Показани '+visible+' от '+cards.length+' картини');
  }
}

filterBtns.forEach(function(b){
  b.addEventListener('click',function(){
    applyDiffFilter(b.getAttribute('data-ks-diff')||'');
  });
});

root.addEventListener('click',function(ev){
  var ob=ev.target.closest?ev.target.closest('[data-ks-open]'):null;
  if(ob){ev.preventDefault();openWork(ob.getAttribute('data-ks-open'));return;}
  var pb=ev.target.closest?ev.target.closest('[data-ks-print-card]'):null;
  if(pb){ev.preventDefault();printWork(pb.getAttribute('data-ks-print-card'));}
});

toolBtns.forEach(function(b){
  b.addEventListener('click',function(){setTool(b.getAttribute('data-ks-tool'));});
});
sizeBtns.forEach(function(b){
  b.addEventListener('click',function(){setSize(b.getAttribute('data-ks-size'));});
});
swatches.forEach(function(s){
  s.addEventListener('click',function(){
    setColor(s.getAttribute('data-ks-color'),s.getAttribute('data-ks-name'));
  });
});
if(customColor){
  customColor.addEventListener('input',function(){
    setColor(customColor.value,en?'Custom colour':'Собствен цвят');
  });
}

if(undoBtn)undoBtn.addEventListener('click',doUndo);
if(redoBtn)redoBtn.addEventListener('click',doRedo);
if(clearBtn){
  clearBtn.addEventListener('click',function(){
    if(clearConfirm)clearConfirm.hidden=!clearConfirm.hidden;
  });
}
if(clearYes){
  clearYes.addEventListener('click',function(){
    if(state.cw&&state.ch){
      pCtx.fillStyle='#FFFFFF';
      pCtx.fillRect(0,0,state.cw,state.ch);
      pushUndo();
    }
    if(clearConfirm)clearConfirm.hidden=true;
  });
}
if(clearNo){
  clearNo.addEventListener('click',function(){
    if(clearConfirm)clearConfirm.hidden=true;
  });
}
if(origBtn&&origPanel){
  origBtn.addEventListener('click',function(){
    setOrigVisible(!state.origOpen);
  });
}
if(origClose&&origPanel){
  origClose.addEventListener('click',function(){
    setOrigVisible(false);
  });
}
if(pickOrigBtn){
  pickOrigBtn.addEventListener('click',function(){
    setPickingOrig(!state.pickingOrig);
  });
}
if(origImg){
  origImg.addEventListener('click',sampleOriginalAt);
}
if(saveBtn)saveBtn.addEventListener('click',savePng);
if(printBtn)printBtn.addEventListener('click',function(){if(state.active)printWork(state.active.id);});
if(backBtn)backBtn.addEventListener('click',backToPicker);

paintC.addEventListener('pointerdown',onPointerDown);
paintC.addEventListener('pointermove',onPointerMove);
paintC.addEventListener('pointerleave',clearHover);
paintC.addEventListener('pointerup',endStroke);
paintC.addEventListener('pointercancel',endStroke);

document.addEventListener('keydown',function(ev){
  if(!studio||studio.hidden)return;
  var tag=(ev.target&&ev.target.tagName)?ev.target.tagName.toUpperCase():'';
  if(tag==='INPUT'||tag==='TEXTAREA'||tag==='SELECT')return;
  if((ev.ctrlKey||ev.metaKey)&&!ev.altKey){
    var k=ev.key.toLowerCase();
    if(k==='z'){
      ev.preventDefault();
      if(ev.shiftKey)doRedo();
      else doUndo();
    }else if(k==='y'){
      ev.preventDefault();
      doRedo();
    }
  }
});

setTool('bucket');
setSize('m');
setOrigVisible(true);
setColor('#235375',en?'Rhodope Blue':'Родопско синьо');
updateUndoRedoUI();
})();
