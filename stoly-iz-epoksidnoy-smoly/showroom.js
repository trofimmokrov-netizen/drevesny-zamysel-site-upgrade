(() => {
'use strict';
const $=s=>document.querySelector(s),canvas=$('#model'),stage=$('#stage'),room=$('#room');
const specs=Object.fromEntries(window.SITE_DATA.projects.map(p=>[p.id,{...p.preview}]));specs.cabinet={...window.SITE_DATA.cabinet,...window.SITE_DATA.cabinet.preview};
const originalSpecs=JSON.parse(JSON.stringify(specs));const params=new URLSearchParams(location.search);const embedded=params.get('embed')==='1';if(embedded)document.body.classList.add('embedded');
let id=new URLSearchParams(location.search).get('item');if(!specs[id])id='flora';
let yaw=25,pitch=25,scale=embedded?1.4:1,px=0,py=0,mode='rotate',photoURL=null,photoToken=0,drag=null,frame=0,last=0,busy=false;
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
const gl=canvas.getContext('webgl',{alpha:true,antialias:true,preserveDrawingBuffer:true,premultipliedAlpha:false});
let activeConfig=null;
function data(){if(activeConfig?.product==='custom')return{...window.SITE_DATA.projects[0],title:'Индивидуальная идея'};return id==='cabinet'?specs.cabinet:(window.SITE_DATA?.projects.find(p=>p.id===id)||specs.cabinet)}
function updateInfo(){const p=data(),s=specs[id];$('#product').value=id;$('#reference').src=p.image;$('#reference').alt=p.title+' — фотография изделия';$('#materials').textContent=p.material;$('#fallback-photo').src=p.image;$('#original-3d').hidden=id!=='cabinet';$('#dimension-text').textContent=(s.shape==='round'?`Ø ${s.w} см · высота ${s.h} см`:`${s.w} × ${s.d} × ${s.h} см`)+` · ${s.shape==='cabinet'?'верхняя панель':'столешница'} ${p.dimensionsConfirmed?'':'≈ '}${s.t} см`;const dimensionBox=$('.dimensions');dimensionBox.querySelector('.eyebrow').textContent=p.dimensionsConfirmed?'Размеры образца':'Предварительные размеры';dimensionBox.querySelector('small').textContent=p.dimensionsConfirmed?'Размеры предоставлены мастерской. Визуализация передаёт общую форму; изменения согласуем с мастером.':'Ориентиры для этой визуализации, не замеры готового изделия. Размеры и толщину уточнит мастер.';$('#order').href=TABLE_CONFIG.requestUrl(activeConfig || TABLE_CONFIG.defaults(id));document.title=p.title+' — примерка / Древесный Замысел';if(!embedded){const url=new URL(location.href);url.searchParams.set('item',id);if(activeConfig)url.searchParams.set('config',TABLE_CONFIG.encode(activeConfig));history.replaceState(null,'',url)}}
function status(text){$('#status').textContent=text}
function upload(file){const token=++photoToken;if(!file)return;if(!['image/jpeg','image/png','image/webp'].includes(file.type)){status('Выберите JPG, PNG или WebP.');return}if(file.size>15*1024*1024){status('Файл больше 15 МБ. Уменьшите фотографию и попробуйте снова.');return}const url=URL.createObjectURL(file),image=new Image();image.onload=()=>{if(token!==photoToken){URL.revokeObjectURL(url);return}if(image.naturalWidth*image.naturalHeight>40e6){URL.revokeObjectURL(url);status('Слишком большое разрешение. Используйте фото до 40 мегапикселей.');return}window.DREV_EPOXY_CAMERA?.stop(false);if(photoURL)URL.revokeObjectURL(photoURL);photoURL=url;room.src=url;room.hidden=false;stage.classList.add('has-room');$('#remove').hidden=false;$('#auto').checked=false;status('Фото готово. Переместите предмет и подберите размер на экране.');requestRender()};image.onerror=()=>{URL.revokeObjectURL(url);if(token===photoToken)status('Не удалось открыть фото. Попробуйте другой JPG, PNG или WebP.')};image.src=url}
$('#upload').addEventListener('change',e=>upload(e.target.files[0]));addEventListener('drev-epoxy-room-capture',e=>upload(e.detail));
$('#remove').addEventListener('click',()=>{photoToken++;room.hidden=true;room.removeAttribute('src');stage.classList.remove('has-room');if(photoURL)URL.revokeObjectURL(photoURL);photoURL=null;$('#upload').value='';$('#remove').hidden=true;status('Фото удалено из примерки.');requestRender()});
function loadConfigFromUrl(apply) {
  try {
    const raw = params.get('config');
    if (raw && raw.length < 6000) apply(TABLE_CONFIG.decode(raw));
  } catch {}
}
function isPreviewMessage(event) {
  return embedded && event.source === parent && event.origin === TABLE_CONFIG.messageOrigin
    && event.data?.type === 'drev-epoxy-preview';
}
function showFallback() {
  loadConfigFromUrl(selectConfig);
  $('#product').addEventListener('change', event => {
    id = event.target.value;
    activeConfig = null;
    specs[id] = { ...originalSpecs[id] };
    updateInfo();
  });
  if (embedded) {
    addEventListener('message', event => {
      if (isPreviewMessage(event) && selectConfig(event.data.config)) {
        parent.postMessage({ type: 'drev-epoxy-preview-unavailable' }, TABLE_CONFIG.messageTarget);
      }
    });
    parent.postMessage({ type: 'drev-epoxy-preview-unavailable' }, TABLE_CONFIG.messageTarget);
  }
  $('#fallback').hidden = false;
  canvas.hidden = true;
  document.querySelectorAll('.scene-tools button,.scene-tools input,input[type=range],#save,#upload,#camera-start')
    .forEach(element => { element.disabled = true; });
}
updateInfo();
if (!gl) {
  showFallback();
  return;
}
const VS=`attribute vec3 aP;attribute vec3 aN;attribute vec2 aUV;attribute float aM;uniform mat4 uVP;uniform vec2 uOffset;uniform float uScale;varying vec3 vN;varying vec3 vP;varying vec2 vUV;varying float vM;void main(){vP=aP;vN=aN;vUV=aUV;vM=aM;gl_Position=uVP*vec4(aP,1.);gl_Position.xy*=uScale;gl_Position.xy+=uOffset*gl_Position.w;}`;
const FS=`precision mediump float;varying vec3 vN;varying vec3 vP;varying vec2 vUV;varying float vM;uniform sampler2D uTop;uniform vec3 uEye;uniform float uGloss;uniform vec3 uWoodColor;uniform vec3 uMetalColor;uniform vec3 uBrassColor;void main(){float m=floor(vM+.5);vec3 n=normalize(vN);vec3 col;float shine=.15;if(m<.5){col=texture2D(uTop,vUV).rgb;shine=.38;}else if(m<1.5){float grain=sin(vP.z*180.+sin(vP.x*6.)*1.3)*.018;col=uWoodColor+grain;}else if(m<2.5){col=uBrassColor;shine=.65;}else if(m<3.5){col=uMetalColor;shine=.24;}else if(m<4.5){float grain=sin(vP.x*390.)*sin(vP.y*370.);col=vec3(.67,.40,.41)+grain*.025;shine=.12;}else if(m<5.5){float r=length((vUV-.5)*2.);float alpha=(1.-smoothstep(.1,1.,r))*.26;gl_FragColor=vec4(.16,.14,.10,alpha);return;}else{col=vec3(.11,.105,.10);shine=.04;}vec3 light=normalize(vec3(-.5,1.2,1.));float diff=max(dot(n,light),0.);vec3 h=normalize(normalize(uEye-vP)+light);float spec=pow(max(dot(n,h),0.),45.)*shine*uGloss;col=col*(.63+diff*.48)+vec3(1.,.95,.82)*spec;gl_FragColor=vec4(col,1.);}`;
function compile(type,src){const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s}
let program;try{program=gl.createProgram();gl.attachShader(program,compile(gl.VERTEX_SHADER,VS));gl.attachShader(program,compile(gl.FRAGMENT_SHADER,FS));gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error('link');}catch { showFallback(); return; }
gl.useProgram(program);
const loc={};for(const name of ['aP','aN','aUV','aM'])loc[name]=gl.getAttribLocation(program,name);for(const name of ['uVP','uOffset','uScale','uTop','uEye','uGloss','uWoodColor','uMetalColor','uBrassColor'])loc[name]=gl.getUniformLocation(program,name);
const buffer=gl.createBuffer(),texture=gl.createTexture();let vertices=[],count=0,shadowStart=0;
const woodPreview = window.TableWoodPreview?.create(finish => {
  if (specs[id].woodFinish !== finish) return;
  makeTexture();
  requestRender();
});
const basePreview = window.TableBasePreview?.create(() => {
  if (blenderBase(specs[id])) build();
});

function blenderBase(spec) {
  if (spec.shape === 'cabinet') return null;
  if (spec.base === 'X-образное') return 'Base_X';
  if (spec.base === 'Лаконичный металл' || (id === 'ivory' && (!spec.base || spec.base === 'Как у образца'))) return 'Base_U';
  return null;
}
function tri(a,b,c,m,uv=[[0,0],[1,0],[1,1]],normal){let e=b.map((v,i)=>v-a[i]),f=c.map((v,i)=>v-a[i]);let n=normal||[e[1]*f[2]-e[2]*f[1],e[2]*f[0]-e[0]*f[2],e[0]*f[1]-e[1]*f[0]],l=Math.hypot(...n)||1;n=n.map(v=>v/l);[a,b,c].forEach((p,i)=>vertices.push(...p,...n,...uv[i],m))}
function quad(a,b,c,d,m,n,uv=[[0,0],[1,0],[1,1],[0,1]]){tri(a,b,c,m,[uv[0],uv[1],uv[2]],n);tri(a,c,d,m,[uv[0],uv[2],uv[3]],n)}
function box(x,y,z,w,h,d,m,top=m){const a=x-w/2,b=x+w/2,c=y-h/2,e=y+h/2,f=z-d/2,g=z+d/2;quad([a,c,g],[b,c,g],[b,e,g],[a,e,g],m,[0,0,1]);quad([b,c,f],[a,c,f],[a,e,f],[b,e,f],m,[0,0,-1]);quad([a,c,f],[a,c,g],[a,e,g],[a,e,f],m,[-1,0,0]);quad([b,c,g],[b,c,f],[b,e,f],[b,e,g],m,[1,0,0]);quad([a,e,g],[b,e,g],[b,e,f],[a,e,f],top,[0,1,0]);quad([a,c,f],[b,c,f],[b,c,g],[a,c,g],m,[0,-1,0])}
function cylinder(x,y,z,rx,rz,h,m,top=m,N=80){for(let i=0;i<N;i++){const a=i/N*Math.PI*2,b=(i+1)/N*Math.PI*2;const A=[x+rx*Math.cos(a),y-h/2,z+rz*Math.sin(a)],B=[x+rx*Math.cos(b),y-h/2,z+rz*Math.sin(b)],C=[B[0],y+h/2,B[2]],D=[A[0],y+h/2,A[2]];quad(A,B,C,D,m,[Math.cos((a+b)/2),0,Math.sin((a+b)/2)]);tri([x,y+h/2,z],D,C,top,[[.5,.5],[.5+.5*Math.cos(a),.5+.5*Math.sin(a)],[.5+.5*Math.cos(b),.5+.5*Math.sin(b)]],[0,1,0]);tri([x,y-h/2,z],B,A,m,[[.5,.5],[0,0],[1,1]],[0,-1,0])}}
function ring(x,y,z,r,t,m,N=80){for(let i=0;i<N;i++){const a=i/N*Math.PI*2,b=(i+1)/N*Math.PI*2;quad([x+(r-t)*Math.cos(a),y,z+(r-t)*Math.sin(a)],[x+r*Math.cos(a),y,z+r*Math.sin(a)],[x+r*Math.cos(b),y,z+r*Math.sin(b)],[x+(r-t)*Math.cos(b),y,z+(r-t)*Math.sin(b)],m,[0,1,0])}}
function paintWoodGrain(ctx, size, color) {
  ctx.fillStyle = color;
  ctx.fillRect(0, 0, size, size);
  for (let i = 0; i < 140; i++) {
    ctx.beginPath();
    ctx.lineWidth = i % 8 === 0 ? 3 : 1;
    ctx.strokeStyle = i % 3 === 0 ? '#2f211a44' : '#f1d1a34a';
    for (let y = 0; y <= size; y += 8) {
      const x = i * 8 + Math.sin(y * .007 + i * .3) * 14 + Math.sin(y * .021 + i * .12) * 4;
      if (y === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.stroke();
  }
}

function paintResin(ctx, spec, size) {
  ctx.beginPath();
  const half = size * (spec.riverWidth ?? 25) / 200;
  const curve = (spec.riverCurve ?? 50) / 50;
  const channels = {
    'Две реки': [[280, half / 2], [740, half / 2]],
    'У края': [[size - half - 25, half]],
  }[spec.pattern] ?? [[size / 2, half]];
  for (const [center, channelHalf] of channels) {
    for (let y = 0; y <= size; y += 8) {
      const x = center - channelHalf + curve * (35 * Math.sin(y * .006) + 12 * Math.sin(y * .022));
      if (y === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    for (let y = size; y >= 0; y -= 8) {
      ctx.lineTo(center + channelHalf + curve * (28 * Math.sin(y * .005 + 1) + 13 * Math.sin(y * .017)), y);
    }
    ctx.closePath();
  }
  ctx.globalAlpha = (spec.resinSaturation ?? 100) / 100;
  ctx.fillStyle = spec.resin || '#88634b';
  ctx.fill();
  ctx.globalAlpha = 1;

  const leaves = spec.inclusions === 'Листья';
  const inclusions = leaves || spec.inclusions === 'Сухоцветы' || spec.botanical
    || spec.pattern === 'Ботаническая композиция' || (!activeConfig && !['ivory', 'cabinet', 'poplar'].includes(id));
  if (!inclusions || spec.inclusions === 'Без включений') return;
  const palette = leaves ? ['#52643e', '#818452', '#9a854a'] : {
    violet: ['#73547d', '#957aab', '#d7c2da'],
    autumn: ['#8a3623', '#bf723e', '#5f673e'],
  }[id] ?? ['#647c59', '#a8a47d', '#d9c88d'];
  ctx.save();
  ctx.clip();
  ctx.strokeStyle = '#455540';
  for (let i = 0; i < Math.round((spec.inclusionDensity ?? 55) * 1.7); i++) {
    const x = 140 + (Math.sin(i * 9.2) + 1) * 390;
    const y = (i * 137) % size;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x + 20, y + 60);
    ctx.stroke();
    ctx.fillStyle = palette[i % palette.length];
    for (let j = 0; j < (leaves ? 2 : 5); j++) {
      ctx.save();
      ctx.translate(x + Math.sin(j * 2) * 12, y + Math.cos(j * 2) * 12);
      ctx.rotate(j * 1.7 + i);
      ctx.beginPath();
      ctx.ellipse(0, 0, leaves ? 9 : 5, leaves ? 23 : 16, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
  }
  ctx.restore();
}

function makeTexture() {
  const spec = specs[id];
  const tile = document.createElement('canvas');
  const size = tile.width = tile.height = 1024;
  const ctx = tile.getContext('2d');
  const usingBlender = spec.shape !== 'cabinet' && woodPreview?.paint(ctx, size, size, spec.woodFinish);
  canvas.dataset.woodSource = usingBlender ? 'blender' : 'procedural';
  if (!usingBlender) paintWoodGrain(ctx, size, spec.wood || '#76513b');
  if (!spec.noResin) paintResin(ctx, spec, size);
  const light = ctx.createLinearGradient(0, 0, size, size);
  light.addColorStop(0, '#ffffff38');
  light.addColorStop(.5, '#ffffff00');
  light.addColorStop(1, '#301c1722');
  ctx.fillStyle = light;
  ctx.fillRect(0, 0, size, size);
  gl.activeTexture(gl.TEXTURE0);
  gl.bindTexture(gl.TEXTURE_2D, texture);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, tile);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.uniform1i(loc.uTop, 0);
}
function beam(a,b,width,depth,m){const dx=b[0]-a[0],dy=b[1]-a[1],dz=b[2]-a[2],length=Math.hypot(dx,dy,dz);if(length<.0001)return;const u=[dx/length,dy/length,dz/length],ref=Math.abs(u[1])>.9?[1,0,0]:[0,1,0];let v=[u[1]*ref[2]-u[2]*ref[1],u[2]*ref[0]-u[0]*ref[2],u[0]*ref[1]-u[1]*ref[0]],l=Math.hypot(...v);v=v.map(x=>x/l*width/2);const n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]].map(x=>x/(width/2)*depth/2);const points=p=>[[1,1],[-1,1],[-1,-1],[1,-1]].map(([sv,sn])=>p.map((x,i)=>x+v[i]*sv+n[i]*sn)),A=points(a),B=points(b);for(let i=0;i<4;i++){const j=(i+1)%4;quad(A[i],A[j],B[j],B[i],m)}quad(...A,m);quad(B[3],B[2],B[1],B[0],m)}
function tube(a,b,r,m){const u=b.map((v,i)=>v-a[i]),len=Math.hypot(...u);if(len<.0001)return;for(let i=0;i<3;i++)u[i]/=len;const ref=Math.abs(u[1])>.9?[1,0,0]:[0,1,0];let v=[u[1]*ref[2]-u[2]*ref[1],u[2]*ref[0]-u[0]*ref[2],u[0]*ref[1]-u[1]*ref[0]],n=Math.hypot(...v);v=v.map(x=>x/n);const q=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]],point=(p,angle)=>p.map((x,i)=>x+r*(v[i]*Math.cos(angle)+q[i]*Math.sin(angle)));for(let i=0;i<20;i++){const theta=i/20*Math.PI*2,next=(i+1)/20*Math.PI*2,A=point(a,theta),B=point(a,next),C=point(b,next),D=point(b,theta);quad(A,B,C,D,m);tri(a,B,A,m);tri(b,D,C,m)}}
function customLegs(s,w,d,h){const spreadX=w*(s.spanW??65)/200,spreadZ=d*(s.spanD??65)/200,count=Number(s.legCount)||4,positions=count===3?Array.from({length:3},(_,i)=>[spreadX*Math.cos(i/3*Math.PI*2+Math.PI/6),spreadZ*Math.sin(i/3*Math.PI*2+Math.PI/6)]):count===6?[-1,0,1].flatMap(x=>[-1,1].map(z=>[x*spreadX,z*spreadZ])):[[-spreadX,-spreadZ],[spreadX,-spreadZ],[spreadX,spreadZ],[-spreadX,spreadZ]];positions.sort((a,b)=>Math.atan2(a[1],a[0])-Math.atan2(b[1],b[0]));const width=(s.legSize??4)/100,tilt=Math.tan((s.legTilt??0)*Math.PI/180)*h,material=s.customBaseMaterial==='Дерево'?1:3,segments=[];for(const [x,z]of positions){const top=[x,h,z],bottom=[x+tilt*x/spreadX,.015,z+tilt*z/spreadZ];if(s.legShape==='Круглый')tube(bottom,top,width/2,material);else beam(bottom,top,width,width,material);segments.push([bottom,top])}const at=(i,f)=>segments[i][0].map((x,k)=>x+(segments[i][1][k]-x)*f);if(s.bracing==='По периметру')for(let i=0;i<count;i++)beam(at(i,.28),at((i+1)%count,.28),width*.65,width*.65,material);else if(s.bracing==='Крестовые')for(let i=0;i<count;i++){const j=(i+1)%count;beam(at(i,.25),at(j,.7),width*.55,width*.55,material);beam(at(i,.7),at(j,.25),width*.55,width*.55,material)}}
function topOutline(s,w,d){if(['round','oval'].includes(s.shape))return Array.from({length:96},(_,i)=>[w/2*Math.cos(i/96*Math.PI*2),d/2*Math.sin(i/96*Math.PI*2)]);if(s.shape==='live')return Array.from({length:42},(_,i)=>{const n=i<21?i:41-i,x=-w/2+n/20*w,z=(i<21?-1:1)*(d/2)*(1+.045*Math.sin(n*1.9)+.025*Math.sin(n*4.3));return [x,z]});let r=s.shape==='capsule'?Math.min(w,d)/2:s.shape==='rounded'||s.edge==='Скруглённая'?Math.min(w,d)*.14:0;if(!r)return [[-w/2,-d/2],[w/2,-d/2],[w/2,d/2],[-w/2,d/2]];const out=[];for(const [x,z,angle]of [[w/2-r,d/2-r,0],[-w/2+r,d/2-r,Math.PI/2],[-w/2+r,-d/2+r,Math.PI],[w/2-r,-d/2+r,Math.PI*1.5]])for(let i=0;i<=16;i++){const a=angle+i/16*Math.PI/2;out.push([x+r*Math.cos(a),z+r*Math.sin(a)])}return out}
function tabletop(s,w,d,h,t){const points=topOutline(s,w,d),bevel=s.edge==='Фаска'?Math.min(t*.25,.012):s.edge==='Скруглённая'?Math.min(t*.2,.008):0,upper=points.map(([x,z])=>[x*(1-bevel/(w/2)),z*(1-bevel/(d/2))]);for(let i=0;i<points.length;i++){const j=(i+1)%points.length,[x,z]=points[i],[xx,zz]=points[j],[tx,tz]=upper[i],[ux,uz]=upper[j],uv=([a,b])=>[a/w+.5,b/d+.5];quad([x,h-t,z],[xx,h-t,zz],[xx,h-bevel,zz],[x,h-bevel,z],1);if(bevel)quad([x,h-bevel,z],[xx,h-bevel,zz],[ux,h,uz],[tx,h,tz],1);tri([0,h,0],[tx,h,tz],[ux,h,uz],0,[[.5,.5],uv(upper[i]),uv(upper[j])],[0,1,0]);tri([0,h-t,0],[xx,h-t,zz],[x,h-t,z],1,undefined,[0,-1,0])}}
function build(){vertices=[];delete canvas.dataset.baseSource;const s=specs[id],w=s.w/100,d=s.d/100,h=s.h/100,t=s.t/100,thick=s.legSection==='Массивный профиль',profile=thick?.065:.032;
if(s.shape==='cabinet'){box(0,h*.57,0,w,h*.75,d,1);box(0,h-t/2,0,w+.025,t,d+.025,1);for(const x of [-w*.245,w*.245])box(x,h*.57,d/2+.01,w*.48,h*.70,.018,s.material==='Натуральное дерево'?1:4);for(const x of [-.055,.055])box(x,h*.64,d/2+.03,.018,.09,.018,2);if(s.base==='Цоколь')box(0,h*.12,0,w*.9,h*.24,d*.85,1);else for(const x of [-w*.37,w*.37])for(const z of [-d*.3,d*.3])box(x,h*.12,z,s.base==='Невысокие опоры'?(thick?.12:.09):profile,h*.24,s.base==='Невысокие опоры'?(thick?.12:.09):profile,s.base==='Лаконичный металл'?3:1)}else{tabletop(s,w,d,h,t);const legH=h-t,metal=id==='flora'||id==='autumn'?2:3,base=s.base||'Как у образца';
const kind = blenderBase(s);
const xOffset = w * (kind === 'Base_X' ? .31 : .32);
const span = d * (kind === 'Base_X' ? .70 : .68);
const hasBlenderBase = kind && basePreview?.append(vertices, kind, { x: -xOffset, span, top: legH, profile, material: 3 });
if (hasBlenderBase) {
  basePreview.append(vertices, kind, { x: xOffset, span, top: legH, profile, material: 3 });
  canvas.dataset.baseSource = kind;
} else if(base==='Собрать своё подстолье'){customLegs(s,w,d,legH)}
else if(base==='Деревянное основание'){for(const x of [-w*.3,w*.3])for(const z of [-d*.3,d*.3])box(x,legH/2,z,thick?.09:.055,legH,thick?.09:.055,1)}
else if(base==='Акцентное основание'){box(0,legH/2,0,w*(thick?.3:.22),legH,d*(thick?.54:.45),3);box(0,.025,0,w*.55,.04,d*.65,3)}
else if(base==='Центральная колонна'||(base==='Как у образца'&&id==='violet')){cylinder(0,legH/2,0,w*(thick?.08:.055),d*(thick?.08:.055),legH,3);cylinder(0,.025,0,w*.3,d*.3,.04,3)}
else if(base==='Трапеция'){for(const x of [-w*.3,w*.3]){for(const z of [-1,1])beam([x,.025,z*d*.4],[x,legH,z*d*.22],profile,profile,3);box(x,.025,0,profile,profile,d*.8,3)}}
else if(base==='X-образное'){for(const x of [-w*.31,w*.31]){beam([x,.02,-d*.35],[x,legH,d*.35],profile,profile,3);beam([x,.02,d*.35],[x,legH,-d*.35],profile,profile,3)}}
else if(base==='Шпильки'){for(const x of [-1,1])for(const z of [-1,1]){const foot=[x*w*.4,.01,z*d*.4];beam([x*w*.28,legH,z*d*.24],foot,thick?.025:.014,thick?.025:.014,3);beam([x*w*.28,legH,z*d*.34],foot,thick?.025:.014,thick?.025:.014,3)}}
else if(base==='Две тумбы-опоры'){for(const x of [-w*.29,w*.29])box(x,legH/2,0,w*(thick?.2:.14),legH,d*.62,1)}
else if(base==='Как у образца'&&id==='poplar'){for(let i=0;i<3;i++){const a=i*Math.PI*2/3,x=Math.cos(a)*w*.38,z=Math.sin(a)*d*.38;beam([x,.02,z],[x,legH,z],profile,profile,3);beam([0,.02,0],[x,.02,z],profile,profile,3);beam([0,legH,0],[x,legH,z],profile,profile,3)}}
else if(base==='Как у образца'&&id==='autumn'){cylinder(0,legH/2,0,thick?.055:.035,thick?.055:.035,legH,2);ring(0,.025,0,w*.35,.025,2);ring(0,.04,0,w*.35,.025,2)}
else{for(const x of [-w*.32,w*.32]){for(const z of [-d*.32,d*.32])box(x,legH/2,z,profile,legH,profile,base==='Лаконичный металл'?3:metal);box(x,.025,0,profile,profile,d*.68,base==='Лаконичный металл'?3:metal)}}}
shadowStart=vertices.length/9;quad([-w*.8,.002,-d*.8],[w*.8,.002,-d*.8],[w*.8,.002,d*.8],[-w*.8,.002,d*.8],5,[0,1,0]);count=vertices.length/9;gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(vertices),gl.STATIC_DRAW);makeTexture();requestRender();canvas.dataset.vertexCount=String(count)}
function rgb(hex){return hex.replace('#','').match(/../g).map(x=>parseInt(x,16)/255)}
function perspective(fov,aspect,n,f){const a=1/Math.tan(fov/2);return[a/aspect,0,0,0,0,a,0,0,0,0,(f+n)/(n-f),-1,0,0,2*f*n/(n-f),0]}
function lookAt(e,t){let z=e.map((v,i)=>v-t[i]),l=Math.hypot(...z);z=z.map(v=>v/l);let x=[z[2],0,-z[0]];l=Math.hypot(...x);x=x.map(v=>v/l);const y=[z[1]*x[2]-z[2]*x[1],z[2]*x[0]-z[0]*x[2],z[0]*x[1]-z[1]*x[0]];return[x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-x.reduce((a,v,i)=>a+v*e[i],0),-y.reduce((a,v,i)=>a+v*e[i],0),-z.reduce((a,v,i)=>a+v*e[i],0),1]}
function mul(a,b){const out=[];for(let j=0;j<4;j++)for(let i=0;i<4;i++){let n=0;for(let k=0;k<4;k++)n+=a[k*4+i]*b[j*4+k];out[j*4+i]=n}return out}
function draw(){dispatchEvent(new Event('drev-epoxy-project-changed'));const s=specs[id],ratio=Math.min(devicePixelRatio||1,2),w=Math.round(stage.clientWidth*ratio),h=Math.round(stage.clientHeight*ratio);if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}gl.viewport(0,0,w,h);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.useProgram(program);const a=yaw*Math.PI/180,p=pitch*Math.PI/180,dim=Math.max(s.w,s.d,s.h)/100;const dist=Math.max(dim*2.5,dim*1.85/(w/h)),target=[0,s.h/230,0],eye=[Math.sin(a)*Math.cos(p)*dist,target[1]+Math.sin(p)*dist,Math.cos(a)*Math.cos(p)*dist];gl.uniformMatrix4fv(loc.uVP,false,new Float32Array(mul(perspective(.64,w/h,.02,25),lookAt(eye,target))));gl.uniform3fv(loc.uEye,new Float32Array(eye));const tone={'Графит':'#333633','Латунь':'#aa8750','Молочный':'#ddd9ce','Бронза':'#795337'}[s.baseTone];gl.uniform3fv(loc.uWoodColor,rgb(s.wood||'#76513b'));gl.uniform3fv(loc.uMetalColor,rgb(tone||'#272d28'));gl.uniform3fv(loc.uBrassColor,rgb(tone||'#aa8750'));gl.uniform2f(loc.uOffset,px,py);gl.uniform1f(loc.uScale,scale);gl.uniform1f(loc.uGloss,s.finish==='Выразительный глянец'?1.8:s.finish==='Матовый характер'?.12:.7);gl.bindBuffer(gl.ARRAY_BUFFER,buffer);for(const [name,size,off]of [['aP',3,0],['aN',3,3],['aUV',2,6],['aM',1,8]]){gl.enableVertexAttribArray(loc[name]);gl.vertexAttribPointer(loc[name],size,gl.FLOAT,false,36,off*4)}gl.drawArrays(gl.TRIANGLES,0,shadowStart);gl.depthMask(false);gl.drawArrays(gl.TRIANGLES,shadowStart,count-shadowStart);gl.depthMask(true)}
function tick(time){frame=0;if(reduced.matches)$('#auto').checked=false;const auto=$('#auto').checked&&!reduced.matches&&!document.hidden;if(auto){yaw=(yaw+Math.min(50,time-(last||time))*.008)%360;$('#angle').value=yaw;$('#angle-value').value=Math.round(yaw)+'°'}last=time;draw();if(auto)frame=requestAnimationFrame(tick)}
function requestRender(){if(!frame)frame=requestAnimationFrame(tick)}
function reset(){yaw=25;pitch=25;scale=1;px=py=0;$('#angle').value=25;$('#angle-value').value='25°';$('#elevation').value=25;$('#elevation-value').value='25°';$('#size').value=100;$('#size-value').value='100%';$('#left').value=$('#up').value=0;$('#auto').checked=false;requestRender()}
$('#product').addEventListener('change',e=>{id=e.target.value;activeConfig=null;specs[id]={...originalSpecs[id]};reset();updateInfo();build()});$('#size').addEventListener('input',e=>{scale=Number(e.target.value)/100;$('#size-value').value=e.target.value+'%';requestRender()});$('#angle').addEventListener('input',e=>{yaw=Number(e.target.value);$('#angle-value').value=Math.round(yaw)+'°';requestRender()});$('#elevation').addEventListener('input',e=>{pitch=Number(e.target.value);$('#elevation-value').value=pitch+'°';requestRender()});$('#left').addEventListener('input',e=>{px=Number(e.target.value)/100;requestRender()});$('#up').addEventListener('input',e=>{py=Number(e.target.value)/100;requestRender()});$('#reset').addEventListener('click',reset);$('#auto').addEventListener('change',()=>{last=0;if(reduced.matches&&$('#auto').checked){$('#auto').checked=false;status('Автовращение отключено согласно настройке уменьшения движения.')}requestRender()});
for(const key of ['rotate','move'])$('#'+key).addEventListener('click',()=>{mode=key;$('#rotate').setAttribute('aria-pressed',String(key==='rotate'));$('#move').setAttribute('aria-pressed',String(key==='move'));canvas.classList.toggle('moving',key==='move');$('#hint').textContent=key==='move'?'Перетащите предмет в нужное место':'Проведите по предмету, чтобы повернуть'});
canvas.addEventListener('pointerdown',e=>{if(e.button!==0&&e.pointerType==='mouse')return;$('#auto').checked=false;drag={pointer:e.pointerId,x:e.clientX,y:e.clientY,yaw,pitch,px,py};canvas.setPointerCapture(e.pointerId)});canvas.addEventListener('pointermove',e=>{if(!drag||drag.pointer!==e.pointerId)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(mode==='rotate'){yaw=((drag.yaw+dx*.45)%360+360)%360;pitch=Math.max(5,Math.min(80,drag.pitch+dy*.2));$('#angle').value=yaw;$('#angle-value').value=Math.round(yaw)+'°';$('#elevation').value=pitch;$('#elevation-value').value=Math.round(pitch)+'°'}else{px=Math.max(-.8,Math.min(.8,drag.px+dx/stage.clientWidth*2));py=Math.max(-.8,Math.min(.8,drag.py-dy/stage.clientHeight*2));$('#left').value=px*100;$('#up').value=py*100}requestRender()});function end(e){if(drag?.pointer===e.pointerId)drag=null}canvas.addEventListener('pointerup',end);canvas.addEventListener('pointercancel',end);canvas.addEventListener('lostpointercapture',end);
canvas.addEventListener('keydown',e=>{if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return;e.preventDefault();$('#auto').checked=false;if(e.key==='ArrowLeft'||e.key==='ArrowRight'){yaw=(yaw+(e.key==='ArrowLeft'?-5:5)+360)%360;$('#angle').value=yaw;$('#angle-value').value=Math.round(yaw)+'°'}else{pitch=Math.max(5,Math.min(80,pitch+(e.key==='ArrowUp'?5:-5)));$('#elevation').value=pitch;$('#elevation-value').value=Math.round(pitch)+'°'}requestRender()});
$('#save').addEventListener('click',()=>{draw();try{const out=document.createElement('canvas');out.width=canvas.width;out.height=canvas.height;const c=out.getContext('2d');c.fillStyle='#e7ddce';c.fillRect(0,0,out.width,out.height);const video=$('#live-camera');const bg=video&&!video.hidden&&video.readyState>=2?video:photoURL&&!room.hidden?room:null;if(bg){const bw=bg.videoWidth||bg.naturalWidth,bh=bg.videoHeight||bg.naturalHeight,r=Math.max(out.width/bw,out.height/bh),w=bw*r,h=bh*r;c.drawImage(bg,(out.width-w)/2,(out.height-h)/2,w,h)}c.drawImage(canvas,0,0);const font=Math.max(11,out.width*.014);c.fillStyle='#f8f4e9e6';c.fillRect(0,out.height-font*5,out.width,font*5);c.fillStyle='#433d30';c.font=font+'px Arial';c.fillText('Древесный Замысел / '+data().title+' — концептуальная примерка',font,out.height-font*2.8);c.font=(font*.8)+'px Arial';c.fillText('Размеры предварительные. Масштаб в комнате не откалиброван.',font,out.height-font*1.2);out.toBlob(blob=>{if(!blob){status('Не удалось сохранить изображение.');return}const a=document.createElement('a'),url=URL.createObjectURL(blob);a.href=url;a.download='Древесный Замысел-'+id+'-interior.png';a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);status('Примерка сохранена с пометкой о предварительных размерах.')},'image/png')}catch{status('Не удалось сохранить. Попробуйте другое фото или браузер.')}});
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();if(frame)cancelAnimationFrame(frame);frame=0;$('#auto').checked=false;$('#save').disabled=true;status('3D-контекст потерян. Обновите страницу для продолжения.')});
function selectConfig(input){if(!input||typeof input!=='object')return null;const c=TABLE_CONFIG.normalize(input);id=c.product==='custom'?'flora':c.product;const s={...originalSpecs[id],w:c.w,d:c.d,h:c.h,t:c.t};const shapes={'Круглая':'round','Овальная':'oval','Прямоугольная':'rectangle','Квадратная':'rectangle','Мягкий прямоугольник':'rounded','Капсула':'capsule','Живой край':'live','Прямоугольная тумба':'cabinet'};s.shape=shapes[c.shape]||'rectangle';s.noResin=c.resin==='Без смолы';for(const key of ['material','base','finish','pattern','baseTone','legSection','edge','legCount','customBaseMaterial','legShape','bracing','inclusions','legSize','legTilt','spanW','spanD','riverWidth','riverCurve','inclusionDensity','resinSaturation'])s[key]=c[key];if(c.wood!=='Как у образца')s.woodFinish=c.wood;s.wood={'Светлый дуб':'#c8a671','Тёплый орех':'#755039','Выбеленный ясень':'#d6c6a5','Тёмный морёный':'#3c3028'}[c.wood]||s.wood||'#76513b';const tones={'Изумрудная':'#28594b','Молочная':'#e7dfd4','Светлая река':'#e7e4d9','Прозрачная с ботаникой':'#8aaba4','Прозрачная без ботаники':'#b1beb5','Морская синяя':'#275b72','Графитовая':'#353b3d','Янтарная':'#ac7029'};if(tones[c.resin])s.resin=tones[c.resin];if(c.resin==='Свой оттенок')s.resin=c.resinColor;s.botanical=c.resin==='Прозрачная с ботаникой'||(id==='violet'&&c.resin==='Молочная');specs[id]=s;activeConfig=c;updateInfo();canvas.dataset.configuration=JSON.stringify(c);return c;}
function applyConfig(input) {
  if (!selectConfig(input)) return;
  build();
  if (embedded) parent.postMessage({ type: 'drev-epoxy-preview-rendered' }, TABLE_CONFIG.messageTarget);
}
addEventListener('message', event => {
  if (isPreviewMessage(event)) applyConfig(event.data.config);
});
loadConfigFromUrl(applyConfig);
if(embedded)parent.postMessage({type:'drev-epoxy-preview-ready'},TABLE_CONFIG.messageTarget);
window.DREV_EPOXY_PROJECT_CONTEXT={get:()=>({config:TABLE_CONFIG.normalize(activeConfig||TABLE_CONFIG.defaults(id)),view:{yaw:((yaw%360)+360)%360,pitch,scale,px,py}})};
try{const raw=params.get('scene');if(raw&&raw.length<500){const v=JSON.parse(raw),bounds={yaw:[0,360],pitch:[5,80],scale:[.35,2],px:[-.8,.8],py:[-.8,.8]};if(Object.entries(bounds).every(([k,[lo,hi]])=>Number.isFinite(v[k])&&v[k]>=lo&&v[k]<=hi)){({yaw,pitch,scale,px,py}=v);$('#angle').value=yaw;$('#angle-value').value=Math.round(yaw)+'°';$('#elevation').value=pitch;$('#elevation-value').value=Math.round(pitch)+'°';$('#size').value=scale*100;$('#size-value').value=Math.round(scale*100)+'%';$('#left').value=px*100;$('#up').value=py*100}}}catch{}
addEventListener('resize',requestRender,{passive:true});document.addEventListener('visibilitychange',()=>{last=0;requestRender()});reduced.addEventListener('change',()=>{if(reduced.matches)$('#auto').checked=false;requestRender()});addEventListener('pagehide',()=>{if(photoURL)URL.revokeObjectURL(photoURL)});build();
})();
