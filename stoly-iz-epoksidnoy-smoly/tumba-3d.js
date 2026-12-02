(()=>{'use strict';
const orderLink = document.getElementById('tumba-order');
if (orderLink && window.TABLE_CONFIG && window.SITE_DATA) {
  orderLink.href = TABLE_CONFIG.requestUrl(TABLE_CONFIG.defaults('cabinet'));
}
const canvas=document.getElementById('scene'),load=document.getElementById('loading'),err=document.getElementById('err');
let gl=canvas.getContext('webgl',{antialias:true,alpha:false,preserveDrawingBuffer:false})||canvas.getContext('experimental-webgl',{antialias:true});
const cpu=!gl;const ctx2=cpu?canvas.getContext('2d',{alpha:true}):null;
if(cpu&&!ctx2){load.style.display='none';err.style.display='flex';return;}
if(cpu){const noop=()=>{};gl=new Proxy({FLOAT:5126,ARRAY_BUFFER:34962,STATIC_DRAW:35044,VERTEX_SHADER:35633,FRAGMENT_SHADER:35632,COMPILE_STATUS:35713,LINK_STATUS:35714,DEPTH_TEST:2929,BLEND:3042,CULL_FACE:2884,LEQUAL:515,SRC_ALPHA:770,ONE_MINUS_SRC_ALPHA:771,COLOR_BUFFER_BIT:16384,DEPTH_BUFFER_BIT:256,createShader:()=>({}),createProgram:()=>({}),createBuffer:()=>({}),getShaderParameter:()=>true,getProgramParameter:()=>true,getAttribLocation:()=>0,getUniformLocation:()=>1,bindBuffer:function(t,b){this.currentBuffer=b},bufferData:function(t,data){this.currentBuffer.arr=data}},{get:(t,k)=>k in t?t[k]:noop});}
const VS=`attribute vec3 aPosition;attribute vec3 aNormal;attribute vec2 aUV;attribute float aMat;uniform mat4 uProj,uView;varying vec3 vWorld,vNormal;varying vec2 vUV;varying float vMat;void main(){vWorld=aPosition;vNormal=aNormal;vUV=aUV;vMat=aMat;gl_Position=uProj*uView*vec4(aPosition,1.0);}`;
const FS=`precision highp float;varying vec3 vWorld,vNormal;varying vec2 vUV;varying float vMat;uniform vec3 uEye;uniform float uStudio;float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453123);}float noiz(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),mix(hash(i+vec2(0.,1.)),hash(i+vec2(1.,1.)),f.x),f.y);}void main(){float m=floor(vMat+.5);vec3 n=normalize(vNormal);vec3 col=vec3(.85);float rough=.6;float spec=.07;float alpha=1.;vec2 u=vUV;
if(m<.5){col=vec3(.755,.477,.475);vec2 grid=u*vec2(32.,30.);vec2 id=floor(grid);vec2 jitter=vec2(hash(id+.37),hash(id+8.1))-.5;float d=length(fract(grid)-.5-.28*jitter);float bead=1.-smoothstep(.065,.18,d);float rim=(1.-smoothstep(.16,.27,d))*smoothstep(.085,.16,d);col+=vec3(.052,.040,.041)*rim-vec3(.106,.072,.074)*bead;col+=(noiz(u*vec2(165.,115.))-.5)*.052;rough=.83;}
else if(m<1.5){float p=u.y*32.+noiz(vec2(u.x*4.,u.y*3.))*3.;float grain=sin(p*6.28)*.028+sin(p*17.3)*.014;col=vec3(.247,.136,.101)+vec3(grain*.78,grain*.55,grain*.38)+.055*noiz(u*vec2(12.,10.));rough=.5;spec=.1;}
else if(m<2.5){col=vec3(.73,.55,.30);float brushing=sin(u.x*640.)*.018;col+=brushing;rough=.36;spec=.34;}
else if(m<3.5){col=vec3(.88,.833,.768)+(noiz(u*10.)-.5)*.023;rough=1.;}
else if(m<4.5){float z=noiz(u*3.5),vein=pow(abs(sin(u.x*13.+u.y*6.+z*10.)),60.);col=vec3(.83,.794,.743)+z*.055-vec3(.085,.073,.068)*vein;float lines=min(abs(fract(u.x*1.6)-.5),abs(fract(u.y*1.6)-.5));col-=.025*(1.-smoothstep(.002,.008,lines));rough=.86;}
else if(m<5.5){col=vec3(.21,.122,.091)+(noiz(u*vec2(14.,2.))-.5)*.065;rough=.78;}
else if(m<6.5){col=vec3(.86,.80,.71)+(noiz(u*85.)-.5)*.08;rough=1.;}
else if(m<7.5){float n1=noiz(u*5.),n2=noiz(u*12.);col=vec3(.66,.57,.45)+n1*.15+n2*.055;rough=1.;}
else if(m<8.5){col=vec3(.76,.706,.623)+(noiz(u*22.)-.5)*.067;rough=.83;}
else if(m<9.5){col=vec3(.81,.777,.707)+(noiz(u*22.)-.5)*.04;rough=.74;}
else if(m<10.5){col=vec3(.28,.34,.21)+vec3(noiz(u*12.)*.05);rough=.91;}
else if(m<11.5){col=vec3(.93,.82,.76)+.06*noiz(u*11.);rough=.86;}
else if(m<12.5){col=vec3(.57,.32,.33);rough=.8;}
else if(m<13.5){col=vec3(.42,.33,.26);rough=.75;}
else if(m<14.5){col=vec3(.89,.855,.79);rough=.9;}
else if(m<15.5){col=vec3(.56,.44,.37);rough=.9;}
else if(m<16.5){col=vec3(.82,.77,.70)+(noiz(u*vec2(45.,2.))-.5)*.045;rough=1.;}
else if(m<17.5){col=vec3(.34,.27,.23);rough=.83;}
else if(m<18.5){col=vec3(.91,.887,.856)+(noiz(u*15.)-.5)*.021;rough=.98;}
else if(m<19.5){col=vec3(.35,.28,.225);float radial=length((u-.5)*vec2(1.2,1.));alpha=.21*(1.-smoothstep(.17,.52,radial));}
else if(m<20.5){col=vec3(.68,.48,.47);rough=.95;}
else {col=vec3(.67,.59,.49);rough=.9;}
vec3 sun=normalize(vec3(-.63,.91,1.15)),fill=normalize(vec3(.5,.44,-.8));float light=max(dot(n,sun),0.);float light2=max(dot(n,fill),0.);float ambient=.72+.09*max(n.y,0.);vec3 result=col*(ambient+light*.34+light2*.12);vec3 toEye=normalize(uEye-vWorld);vec3 h=normalize(toEye+sun);float sh=pow(max(dot(n,h),0.),mix(10.,90.,1.-rough));result+=vec3(1.,.91,.76)*sh*spec*light;result=pow(result,vec3(.96));gl_FragColor=vec4(result,alpha);}`;
function compile(type,src){let s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s;}
let prog;try{prog=gl.createProgram();gl.attachShader(prog,compile(gl.VERTEX_SHADER,VS));gl.attachShader(prog,compile(gl.FRAGMENT_SHADER,FS));gl.linkProgram(prog);if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));}catch(e){load.style.display='none';err.style.display='flex';err.textContent='Не удалось запустить 3D: '+e.message;return;}
gl.useProgram(prog);const loc={pos:gl.getAttribLocation(prog,'aPosition'),normal:gl.getAttribLocation(prog,'aNormal'),uv:gl.getAttribLocation(prog,'aUV'),mat:gl.getAttribLocation(prog,'aMat'),proj:gl.getUniformLocation(prog,'uProj'),view:gl.getUniformLocation(prog,'uView'),eye:gl.getUniformLocation(prog,'uEye'),studio:gl.getUniformLocation(prog,'uStudio')};
const M={leather:0,wood:1,brass:2,wall:3,floor:4,base:5,rug:6,art:7,vase:8,bowl:9,stem:10,flower:11,seam:12,frame:13,paper:14,book:15,curtain:16,shadow:17,studio:18,shade:19,cord:20,cord2:21};
function mesh(){return []};const groups={furniture:mesh(),decor:mesh(),walls:mesh(),floor:mesh(),rug:mesh(),shadow:mesh(),studio:mesh()};let dest=groups.furniture;
function pushVertex(a,n,uv,m){dest.push(a[0],a[1],a[2],n[0],n[1],n[2],uv[0],uv[1],m)}
function tri(a,b,c,m,uvA=[0,0],uvB=[1,0],uvC=[0,1],fixedNormal=null){let e=[b[0]-a[0],b[1]-a[1],b[2]-a[2]],f=[c[0]-a[0],c[1]-a[1],c[2]-a[2]],n=fixedNormal||[e[1]*f[2]-e[2]*f[1],e[2]*f[0]-e[0]*f[2],e[0]*f[1]-e[1]*f[0]];let q=Math.hypot(...n)||1;n=n.map(v=>v/q);pushVertex(a,n,uvA,m);pushVertex(b,n,uvB,m);pushVertex(c,n,uvC,m)}
function quad(a,b,c,d,m,uv=[[0,0],[1,0],[1,1],[0,1]],n=null){tri(a,b,c,m,uv[0],uv[1],uv[2],n);tri(a,c,d,m,uv[0],uv[2],uv[3],n)}
function box(x,y,z,w,h,d,m){let x0=x-w/2,x1=x+w/2,y0=y-h/2,y1=y+h/2,z0=z-d/2,z1=z+d/2;quad([x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1],m);quad([x1,y0,z0],[x0,y0,z0],[x0,y1,z0],[x1,y1,z0],m);quad([x1,y0,z1],[x1,y0,z0],[x1,y1,z0],[x1,y1,z1],m);quad([x0,y0,z0],[x0,y0,z1],[x0,y1,z1],[x0,y1,z0],m);quad([x0,y1,z1],[x1,y1,z1],[x1,y1,z0],[x0,y1,z0],m);quad([x0,y0,z0],[x1,y0,z0],[x1,y0,z1],[x0,y0,z1],m)}
function plan(w,d,r,N=12){let c=[],cc=[[w/2-r,d/2-r,0],[-w/2+r,d/2-r,Math.PI/2],[-w/2+r,-d/2+r,Math.PI],[w/2-r,-d/2+r,Math.PI*1.5]];for(let [x,z,t] of cc)for(let i=0;i<=N;i++){let a=t+Math.PI/2*i/N;c.push([x+r*Math.cos(a),z+r*Math.sin(a)])}return c}
function extrudeRounded(cx,cy,cz,w,h,d,r,m,capMat=m,N=12){let pp=plan(w,d,r,N),yb=cy-h/2,yt=cy+h/2;for(let i=0;i<pp.length;i++){let a=pp[i],b=pp[(i+1)%pp.length],a0=[cx+a[0],yb,cz+a[1]],b0=[cx+b[0],yb,cz+b[1]],a1=[cx+a[0],yt,cz+a[1]],b1=[cx+b[0],yt,cz+b[1]];let segUV=i/pp.length*3.5;quad(b0,a0,a1,b1,m,[[segUV+.055,0],[segUV,0],[segUV,h],[segUV+.055,h]]);tri([cx,yt,cz],a1,b1,capMat,[.5,.5],[.5+a[0]/w,.5+a[1]/d],[.5+b[0]/w,.5+b[1]/d],[0,1,0]);tri([cx,yb,cz],b0,a0,capMat,[.5,.5],[.5+b[0]/w,.5+b[1]/d],[.5+a[0]/w,.5+a[1]/d],[0,-1,0]);}}
function wire(a,b,r,m,segments=7){let v=[b[0]-a[0],b[1]-a[1],b[2]-a[2]],length=Math.hypot(...v);if(length<.00001)return;v=v.map(t=>t/length);let ref=Math.abs(v[1])>.88?[1,0,0]:[0,1,0];let t=[v[1]*ref[2]-v[2]*ref[1],v[2]*ref[0]-v[0]*ref[2],v[0]*ref[1]-v[1]*ref[0]];let tl=Math.hypot(...t);t=t.map(i=>i/tl);let s=[v[1]*t[2]-v[2]*t[1],v[2]*t[0]-v[0]*t[2],v[0]*t[1]-v[1]*t[0]];function p(c,k){let q=k*Math.PI*2/segments;return[c[0]+r*(Math.cos(q)*t[0]+Math.sin(q)*s[0]),c[1]+r*(Math.cos(q)*t[1]+Math.sin(q)*s[1]),c[2]+r*(Math.cos(q)*t[2]+Math.sin(q)*s[2])]};for(let k=0;k<segments;k++)quad(p(a,k),p(b,k),p(b,k+1),p(a,k+1),m,[[k/segments,0],[k/segments,1],[(k+1)/segments,1],[(k+1)/segments,0]])}
function polyline(points,r,m){for(let i=0;i<points.length-1;i++)wire(points[i],points[i+1],r,m,6)}
function lathe(x,y,z,prof,m,N=20){for(let k=0;k<N;k++){let a=2*Math.PI*k/N,b=2*Math.PI*(k+1)/N;for(let j=0;j<prof.length-1;j++){let [yy,r]=prof[j],[yy2,r2]=prof[j+1];quad([x+r*Math.cos(b),y+yy,z+r*Math.sin(b)],[x+r*Math.cos(a),y+yy,z+r*Math.sin(a)],[x+r2*Math.cos(a),y+yy2,z+r2*Math.sin(a)],[x+r2*Math.cos(b),y+yy2,z+r2*Math.sin(b)],m,[[k/N,j/prof.length],[(k+1)/N,j/prof.length],[(k+1)/N,(j+1)/prof.length],[k/N,(j+1)/prof.length]])}}}
function torusXY(cx,cy,cz,R,r,m,N=23){for(let i=0;i<N;i++){let a=2*Math.PI*i/N,b=2*Math.PI*(i+1)/N;wire([cx+R*Math.sin(a),cy+R*Math.cos(a),cz],[cx+R*Math.sin(b),cy+R*Math.cos(b),cz],r,m,6)}}
function stitchRect(x0,x1,y0,y1,z){wire([x0,y0,z],[x1,y0,z],.004,M.seam,5);wire([x0,y1,z],[x1,y1,z],.004,M.seam,5);wire([x0,y0,z],[x0,y1,z],.004,M.seam,5);wire([x1,y0,z],[x1,y1,z],.004,M.seam,5)}
// --- furniture body and carved base ---
extrudeRounded(0,.24,0,2.72,.32,.79,.18,M.base);
// gently shaped feet
for(let x of[-1.07,1.07]){extrudeRounded(x,.115,.20,.52,.23,.58,.12,M.base);}
box(0,.316,0,2.84,.08,.94,M.wood);
extrudeRounded(0,.95,0,3.16,1.19,1.05,.29,M.leather);
// door panels overlay the continuous curved leather carcass
const face=.529;
for(let s of[-1,1]){const xc=s*.645;box(xc,.963,face,1.275,1.118,.024,M.leather);stitchRect(xc-.619,xc+.619,.419,1.505,.549)}
// define central door separation and fine outer gaps
box(0,.956,.548,.014,1.128,.016,M.seam);
for(let x of[-1.295,1.295])wire([x,.396,.55],[x,1.522,.55],.009,M.seam);
// edge bindings
extrudeRounded(0,1.575,0,3.2,.085,1.10,.27,M.wood);
extrudeRounded(0,.355,0,3.20,.055,1.10,.27,M.wood);
// rectangular brass escutcheons and actual 3D round handle rings
for(let x of[-.135,.135]){box(x,1.139,.562,.117,.25,.015,M.brass);torusXY(x,.986,.583,.071,.011,M.brass);wire([x,1.02,.58],[x,.875,.595],.011,M.brass);wire([x,.873,.595],[x-.003,.78,.607],.008,M.cord);
lathe(x,.705,.618,[[0,.017],[.01,.045],[.065,.043],[.088,.021],[.09,.012]],M.cord,14);for(let i=0;i<30;i++){let ang=i*2.39996;let spread=Math.sqrt(i/30)*.070;let dx=Math.cos(ang)*spread,dz=Math.sin(ang)*spread*.23;wire([x+dx*.25,.704,.615+dz*.2],[x+dx,.375+.023*Math.sin(i*9.31),.615+dz],.0029,i%5===0?M.cord2:M.cord,4)}}
// --- lightweight props ---
dest=groups.decor;
// vase and flowering branches left
lathe(-.99,1.64,.01,[[0,.11],[.035,.16],[.10,.207],[.19,.218],[.30,.178],[.36,.098],[.375,.085]],M.vase,25);
let branches=[[-.99,2.0,.01,-1.30,2.58,.05],[-.99,2.02,.01,-.74,2.55,.12],[-.98,2.02,.01,-1.61,2.37,-.09],[-.99,2.03,.01,-.45,2.35,.08]];
for(let [x,y,z,ex,ey,ez]of branches){let mx=(x+ex)/2+.02,my=(y+ey)/2+.05;polyline([[x,y,z],[mx,my,(z+ez)/2],[ex,ey,ez]],.008,M.stem);for(let i=0;i<3;i++){let t=.37+i*.22;let xx=x*(1-t)+ex*t,yy=y*(1-t)+ey*t,zz=z*(1-t)+ez*t;let vx=.065*(i%2?1:-1);wire([xx,yy,zz],[xx+vx,yy+.045,zz+.025],.003,M.stem);let px=xx+vx,py=yy+.052,pz=zz+.025;for(let p=0;p<5;p++){let a=p/5*Math.PI*2;lathe(px+.019*Math.cos(a),py+.019*Math.sin(a),pz,[[0,.001],[.007,.015],[.013,.005]],M.flower,5);}}}
// art books and carved bowl at right
box(.69,1.635,.0,.85,.09,.49,M.book);box(.69,1.694,.01,.79,.035,.45,M.paper);box(.69,1.734,.01,.83,.05,.48,M.book);box(.69,1.768,.015,.83,.023,.48,M.paper);
lathe(.69,1.784,.02,[[0,.115],[.008,.20],[.035,.224],[.077,.145],[.089,.02]],M.bowl,22);
// --- interior architecture ---
dest=groups.floor;quad([-12,-.015,-2.295],[12,-.015,-2.295],[12,-.015,12],[-12,-.015,12],M.floor,[[0,0],[16,0],[16,16],[0,16]],[0,1,0]);
dest=groups.rug;quad([-2.85,.017,-.1],[2.84,.017,-.1],[2.84,.017,3.05],[-2.85,.017,3.05],M.rug,[[0,0],[5,0],[5,3],[0,3]],[0,1,0]);
dest=groups.shadow;quad([-2.0,.026,-.54],[2.0,.026,-.54],[2.0,.026,1.06],[-2.0,.026,1.06],M.shade,[[0,0],[1,0],[1,1],[0,1]],[0,1,0]);
dest=groups.walls;quad([-10,0,-2.3],[10,0,-2.3],[10,6,-2.3],[-10,6,-2.3],M.wall,[[0,0],[7,0],[7,4],[0,4]],[0,0,1]);
// Wainscot and decorative panel borders
for(let x of[-4.6,-2.5,2.5,4.6]){box(x,2.65,-2.265,.035,4.55,.06,M.paper)}
for(let y of[.17,1.92,4.8])box(0,y,-2.245,13,.031,.09,M.paper);
for(let cx of[-5.55,5.55]){box(cx,3.22,-2.235,1.48,.025,.07,M.paper);box(cx,4.44,-2.235,1.48,.025,.07,M.paper);box(cx-.74,3.83,-2.235,.025,1.26,.07,M.paper);box(cx+.74,3.83,-2.235,.025,1.26,.07,M.paper)}
// framed limestone relief behind the cabinet
box(-.02,3.15,-2.16,2.81,1.46,.09,M.frame);box(-.02,3.15,-2.10,2.67,1.32,.085,M.art);
// abstract tonal relief in the frame
for(let i=0;i<18;i++){let xx=-1.08+i*.119;let yy=3.12+.27*Math.sin(i*.27);wire([xx,yy,-2.045],[xx+.09,yy+.09,-2.045],.010,M.bowl,5)}
// baseboard
box(0,.11,-2.19,20,.23,.2,M.paper);box(0,.237,-2.16,20,.026,.15,M.paper);
// heavy linen curtain at left for atmosphere
for(let i=0;i<12;i++){let x=-4.0+i*.11,ww=.09;box(x,2.70,-1.96,ww,5.42,.09,i%3===0?M.paper:M.curtain)}
// --- studio floor ---
dest=groups.studio;quad([-12,-.018,-13],[12,-.018,-13],[12,-.018,12],[-12,-.018,12],M.studio,[[0,0],[10,0],[10,10],[0,10]],[0,1,0]);
function upload(raw){let vbo=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,vbo);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(raw),gl.STATIC_DRAW);return{vbo,count:raw.length/9}}
const uploaded={};for(let [name,raw]of Object.entries(groups))uploaded[name]=upload(raw);
const stride=9*4;function draw(name){if(cpu)return;let g=uploaded[name];gl.bindBuffer(gl.ARRAY_BUFFER,g.vbo);for(let [at,sz,offset]of [[loc.pos,3,0],[loc.normal,3,3],[loc.uv,2,6],[loc.mat,1,8]]){gl.enableVertexAttribArray(at);gl.vertexAttribPointer(at,sz,gl.FLOAT,false,stride,offset*4)}gl.drawArrays(gl.TRIANGLES,0,g.count)}

// Lightweight offline 2D projection fallback. Uses the exact same 3D geometry,
// so orbiting still works even if a Telegram/Android browser disables WebGL.
let cpuPrev=0;
const palette=[ [195,132,134],[74,39,30],[188,146,83],[234,224,210],[211,199,184],[58,34,28],[224,208,183],[168,145,117],[217,196,174],[209,198,177],[68,88,50],[239,215,207],[124,65,66],[117,92,70],[224,211,193],[143,112,90],[205,190,165],[86,61,49],[236,231,221],[79,65,54],[173,119,120],[169,141,119]];
function makePattern(color,dots){if(!ctx2)return null;let t=document.createElement('canvas');t.width=96;t.height=96;let c=t.getContext('2d');c.fillStyle=color;c.fillRect(0,0,96,96);if(dots){for(let yy=7;yy<110;yy+=13)for(let xx=7;xx<110;xx+=13){let x=xx+Math.sin((xx+yy)*2.1)*2,y=yy+Math.cos(xx*.91+yy)*2;c.fillStyle='rgba(75,36,42,.2)';c.beginPath();c.ellipse(x+.7,y+1.2,1.65,2.35,-.3,0,7);c.fill();c.fillStyle='rgba(247,204,204,.36)';c.beginPath();c.ellipse(x-.5,y-.8,1.2,1.1,0,0,7);c.fill()}}else{for(let yy=1;yy<96;yy+=4){c.fillStyle=yy%3?'rgba(233,179,120,.07)':'rgba(5,1,0,.09)';c.fillRect(0,yy,96,1)}}return ctx2.createPattern(t,'repeat')}
const patternLeather=makePattern('#c58989',true),patternWood=makePattern('#563628',false);
function render2D(eye,target,showRoom){let now=performance.now();if(cpuPrev&&now-cpuPrev<50)return;cpuPrev=now;
const c=ctx2,W=canvas.width,H=canvas.height;const scale=W/canvas.clientWidth;c.clearRect(0,0,W,H);c.fillStyle='#eee5db';c.fillRect(0,0,W,H);
let forward=[eye[0]-target[0],eye[1]-target[1],eye[2]-target[2]],q=Math.hypot(...forward);forward=forward.map(v=>v/q);
let right=[forward[2],0,-forward[0]];q=Math.hypot(...right);right=right.map(v=>v/q);
let up=[forward[1]*right[2]-forward[2]*right[1],forward[2]*right[0]-forward[0]*right[2],forward[0]*right[1]-forward[1]*right[0]];
const focal=H/(2*Math.tan(.78/2));
function project(x,y,z){let vx=x-eye[0],vy=y-eye[1],vz=z-eye[2],d=-(vx*forward[0]+vy*forward[1]+vz*forward[2]);if(d<=.02)return null;return [W/2+focal*(vx*right[0]+vy*right[1]+vz*right[2])/d,H/2-focal*(vx*up[0]+vy*up[1]+vz*up[2])/d,d]}
const light=[-.38,.60,.74];
function collect(name,arr){let data=uploaded[name].vbo.arr;if(!data)return;for(let i=0;i<data.length;i+=27){let A=project(data[i],data[i+1],data[i+2]),B=project(data[i+9],data[i+10],data[i+11]),C=project(data[i+18],data[i+19],data[i+20]);if(!A||!B||!C)continue;let signed=(B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0]);if(Math.abs(signed)<.012)continue;let m=Math.round(data[i+8]);let lit=Math.max(.0,data[i+3]*light[0]+data[i+4]*light[1]+data[i+5]*light[2]);let brightness=.77+.26*lit;arr.push({A,B,C,m,brightness,depth:(A[2]+B[2]+C[2])/3})}}
function paint(item){let {A,B,C,m,brightness}=item;c.beginPath();c.moveTo(A[0],A[1]);c.lineTo(B[0],B[1]);c.lineTo(C[0],C[1]);c.closePath();if(m===0){c.fillStyle=patternLeather;c.fill();c.fillStyle='rgba(80,43,39,'+Math.max(0,1-brightness)*.5+')';c.fill()}else if(m===1||m===5){c.fillStyle=patternWood;c.fill();c.fillStyle='rgba(26,13,11,'+Math.max(0,1-brightness)*.7+')';c.fill()}else if(m===19){c.fillStyle='rgba(65,51,41,.07)';c.fill()}else{let p=palette[m]||palette[3];let k=Math.min(1.17,brightness);c.fillStyle='rgb('+p.map(n=>Math.min(255,Math.round(n*k))).join(',')+')';c.fill()}}
if(showRoom){let background=[];for(let name of['walls','floor','rug'])collect(name,background);for(let f of background)paint(f)}else{let background=[];collect('studio',background);for(let f of background)paint(f)}
let shadow=[];collect('shadow',shadow);for(let f of shadow)paint(f);
let objects=[];collect('furniture',objects);collect('decor',objects);objects.sort((a,b)=>b.depth-a.depth);for(let f of objects)paint(f);
}
function perspective(fovy,aspect,near,far){let f=1/Math.tan(fovy/2),nf=1/(near-far);return new Float32Array([f/aspect,0,0,0,0,f,0,0,0,0,(far+near)*nf,-1,0,0,2*far*near*nf,0])}
function lookAt(e,t){let zx=e[0]-t[0],zy=e[1]-t[1],zz=e[2]-t[2];let zlen=Math.hypot(zx,zy,zz);zx/=zlen;zy/=zlen;zz/=zlen;let xx=zz,xy=0,xz=-zx;let xn=Math.hypot(xx,xy,xz)||1;xx/=xn;xy/=xn;xz/=xn;let yx=zy*xz-zz*xy,yy=zz*xx-zx*xz,yz=zx*xy-zy*xx;return new Float32Array([xx,yx,zx,0,xy,yy,zy,0,xz,yz,zz,0,-(xx*e[0]+xy*e[1]+xz*e[2]),-(yx*e[0]+yy*e[1]+yz*e[2]),-(zx*e[0]+zy*e[1]+zz*e[2]),1])}
let yaw=.37,phi=1.34,rad=6.0,toYaw=yaw,toPhi=phi,toRad=rad,mode='room',drag=false,lastFrame=0,manual=false,gesture=new Map(),pinchDist=0;
function defaultRadius(){let ratio=canvas.clientWidth/Math.max(1,canvas.clientHeight);return Math.max(4.35,3.35/(2*.405*ratio)*1.14)}
rad=toRad=defaultRadius();
function resize(){const r=canvas.getBoundingClientRect(),scale=Math.min(devicePixelRatio||1,cpu?1.3:2),w=Math.max(1,Math.round(r.width*scale)),h=Math.max(1,Math.round(r.height*scale));if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;gl.viewport(0,0,w,h)}}
function render(t){resize();let step=lastFrame?Math.min(2,(t-lastFrame)/16.67):1;lastFrame=t;let smooth=1-Math.pow(.78,step);yaw+=(toYaw-yaw)*smooth;phi+=(toPhi-phi)*smooth;rad+=(toRad-rad)*smooth;let target=[0,1.12,0];let eye=[target[0]+rad*Math.sin(yaw)*Math.sin(phi),target[1]+rad*Math.cos(phi),target[2]+rad*Math.cos(yaw)*Math.sin(phi)];gl.clearColor(.935,.907,.871,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);gl.disable(gl.CULL_FACE);gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.uniformMatrix4fv(loc.proj,false,perspective(.78,canvas.width/canvas.height,.04,85));gl.uniformMatrix4fv(loc.view,false,lookAt(eye,target));gl.uniform3fv(loc.eye,new Float32Array(eye));let a=((yaw%(Math.PI*2))+(Math.PI*2))%(Math.PI*2);let showRoom=mode==='room'&&(a<1.65||a>Math.PI*2-1.65)&&phi<1.90;gl.uniform1f(loc.studio,showRoom?0:1);if(showRoom){draw('walls');draw('floor');draw('rug')}else draw('studio');gl.depthMask(false);draw('shadow');gl.depthMask(true);draw('furniture');draw('decor');if(cpu)render2D(eye,target,showRoom);requestAnimationFrame(render)}
function preset(key){let r=defaultRadius();let vals={angle:[.42,1.34,r],front:[0,1.49,r*.99],side:[Math.PI/2,1.38,r*.99],top:[.01,.19,r*.9]};let v=vals[key];let delta=((v[0]-toYaw+Math.PI)%(Math.PI*2)+Math.PI*2)%(Math.PI*2)-Math.PI;toYaw+=delta;toPhi=v[1];toRad=v[2];manual=false;document.querySelectorAll('[data-view]').forEach(el=>el.classList.toggle('active',el.dataset.view===key))}
function noPreset(){document.querySelectorAll('[data-view]').forEach(e=>e.classList.remove('active'))}
document.querySelectorAll('[data-view]').forEach(el=>el.addEventListener('click',()=>preset(el.dataset.view)));
document.querySelectorAll('[data-mode]').forEach(el=>el.addEventListener('click',()=>{mode=el.dataset.mode;document.querySelectorAll('[data-mode]').forEach(e=>e.classList.toggle('active',e===el))}));
document.getElementById('plus').addEventListener('click',()=>toRad=Math.max(3.1,toRad*.82));document.getElementById('minus').addEventListener('click',()=>toRad=Math.min(13,toRad*1.2));
function pDistance(){let q=[...gesture.values()];return q.length<2?0:Math.hypot(q[0].x-q[1].x,q[0].y-q[1].y)}
canvas.addEventListener('pointerdown',e=>{canvas.setPointerCapture(e.pointerId);gesture.set(e.pointerId,{x:e.clientX,y:e.clientY});canvas.classList.add('drag');drag=true;if(gesture.size===2)pinchDist=pDistance()});
canvas.addEventListener('pointermove',e=>{if(!gesture.has(e.pointerId))return;let before=gesture.get(e.pointerId);gesture.set(e.pointerId,{x:e.clientX,y:e.clientY});if(gesture.size===1){let dx=e.clientX-before.x,dy=e.clientY-before.y;toYaw-=dx/Math.max(200,canvas.clientWidth)*5.0;toPhi=Math.max(.12,Math.min(2.63,toPhi+dy/Math.max(220,canvas.clientHeight)*3.0));noPreset()}else if(gesture.size===2){let nd=pDistance();if(pinchDist>0){toRad=Math.max(3.1,Math.min(14,toRad*pinchDist/Math.max(1,nd)))}pinchDist=nd;noPreset()}});
function endPointer(e){gesture.delete(e.pointerId);if(gesture.size<2)pinchDist=0;if(gesture.size===0){canvas.classList.remove('drag');drag=false}}canvas.addEventListener('pointerup',endPointer);canvas.addEventListener('pointercancel',endPointer);canvas.addEventListener('lostpointercapture',endPointer);
canvas.addEventListener('wheel',e=>{e.preventDefault();toRad=Math.max(3.1,Math.min(14,toRad*Math.exp(e.deltaY*.001))),noPreset()},{passive:false});
canvas.addEventListener('keydown',e=>{if(e.key==='ArrowLeft')toYaw-=.15;else if(e.key==='ArrowRight')toYaw+=.15;else if(e.key==='ArrowUp')toPhi=Math.max(.12,toPhi-.13);else if(e.key==='ArrowDown')toPhi=Math.min(2.63,toPhi+.13);else if(e.key==='+'||e.key==='=')toRad*=.90;else if(e.key==='-')toRad*=1.1;else return;e.preventDefault();noPreset()});
window.addEventListener('resize',()=>{if(!drag)toRad=Math.max(toRad,defaultRadius()*.75)});
requestAnimationFrame(render);load.classList.add('done');setTimeout(()=>load.style.display='none',700);
})();
