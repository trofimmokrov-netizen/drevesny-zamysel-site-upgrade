/* Shared constraints and choices: the wizard and WebGL renderer use the same configuration. */
(() => {'use strict';
const lists={material:['Дерево и смола','Слэб без смолы','Массив без смолы','Обсудить с мастером','Как у образца','Натуральное дерево'],shape:['Круглая','Овальная','Прямоугольная','Квадратная','Мягкий прямоугольник','Капсула','Живой край','По индивидуальному эскизу','Прямоугольная тумба'],resin:['Прозрачная с ботаникой','Прозрачная без ботаники','Изумрудная','Молочная','Светлая река','Морская синяя','Графитовая','Янтарная','Свой оттенок','Обсудить оттенок','Без смолы'],base:['Как у образца','Лаконичный металл','Деревянное основание','Акцентное основание','Трапеция','X-образное','Шпильки','Центральная колонна','Две тумбы-опоры','Собрать своё подстолье','Обсудить конструкцию','Невысокие опоры','Цоколь'],finish:['Матовый характер','Выразительный глянец','Натуральная фактура','Обсудить с мастером'],wood:['Как у образца','Светлый дуб','Тёплый орех','Выбеленный ясень','Тёмный морёный','Американский белый дуб','Сахарный клён'],pattern:['По центру','Две реки','У края','Ботаническая композиция'],baseTone:['Как у образца','Графит','Латунь','Молочный','Бронза'],legSection:['Тонкий профиль','Массивный профиль'],edge:['Прямая','Скруглённая','Фаска'],legCount:['3','4','6'],customBaseMaterial:['Металл','Дерево'],legShape:['Квадратный','Круглый'],bracing:['Без перемычек','По периметру','Крестовые'],inclusions:['Как у образца','Сухоцветы','Листья','Без включений']};
const woodTones = Object.freeze({
  'Светлый дуб': '#c8a671',
  'Тёплый орех': '#755039',
  'Выбеленный ясень': '#d6c6a5',
  'Тёмный морёный': '#3c3028',
  'Американский белый дуб': '#bea579',
  'Сахарный клён': '#dcc5a2',
});
const settingLimits={legSize:[2,12],legTilt:[0,15],spanW:[40,85],spanD:[40,85],riverWidth:[10,70],riverCurve:[0,100],inclusionDensity:[0,100],resinSaturation:[20,100]};
const limits={w:[30,300],d:[25,300],h:[20,120],t:[1.5,12]},locked=shape=>shape==='Круглая'||shape==='Квадратная';
function defaults(product='flora'){const p=SITE_DATA.projects.concat(SITE_DATA.cabinet).find(p=>p.id===product),s=p?.preview||{w:120,d:75,h:75,t:4,shape:'rectangle'};return {product:p?product:'custom',material:product==='cabinet'?'Как у образца':'Дерево и смола',shape:s.shape==='round'?'Круглая':s.shape==='cabinet'?'Прямоугольная тумба':'Прямоугольная',w:s.w,d:s.d,h:s.h,t:s.t,resin:product==='cabinet'?'Без смолы':product==='violet'?'Молочная':product==='ivory'?'Светлая река':product==='poplar'?'Графитовая':'Прозрачная с ботаникой',base:'Как у образца',finish:'Обсудить с мастером',wood:'Как у образца',pattern:'По центру',baseTone:'Как у образца',legSection:'Тонкий профиль',edge:'Прямая',legCount:'4',customBaseMaterial:'Металл',legShape:'Квадратный',bracing:'Без перемычек',inclusions:product==='poplar'?'Без включений':'Как у образца',legSize:4,legTilt:0,spanW:65,spanD:65,riverWidth:25,riverCurve:50,inclusionDensity:55,resinSaturation:100,resinColor:'#276c66',idea:''}}
function normalize(input={}){const ids=['custom',...SITE_DATA.projects.map(p=>p.id),'cabinet'],s=defaults(ids.includes(input.product)?input.product:'flora');for(const key of Object.keys(lists))if(lists[key].includes(input[key]))s[key]=input[key];for(const [k,[min,max]]of Object.entries(limits)){const n=Number(input[k]);if(input[k]!==''&&input[k]!==null&&Number.isFinite(n)&&n>=min&&n<=max)s[k]=n}for(const [k,[lo,hi]]of Object.entries(settingLimits)){const n=Number(input[k]);if(input[k]!==''&&input[k]!==null&&Number.isFinite(n)&&n>=lo&&n<=hi)s[k]=n}if(typeof input.resinColor==='string'&&/^#[0-9a-f]{6}$/i.test(input.resinColor))s.resinColor=input.resinColor;if(typeof input.idea==='string')s.idea=input.idea.slice(0,1200);if(s.product==='cabinet'){if(!['Как у образца','Натуральное дерево','Обсудить с мастером'].includes(s.material))s.material='Как у образца';s.shape='Прямоугольная тумба';s.resin='Без смолы';if(!['Как у образца','Невысокие опоры','Цоколь','Лаконичный металл','Обсудить конструкцию'].includes(s.base))s.base='Как у образца'}else{if(s.shape==='Прямоугольная тумба')s.shape='Прямоугольная';if(['Невысокие опоры','Цоколь'].includes(s.base))s.base='Как у образца';if(s.material.includes('без смолы'))s.resin='Без смолы';else if(s.resin==='Без смолы')s.resin='Прозрачная с ботаникой'}if(locked(s.shape))s.d=s.w;return s}
function changeShape(state,shape){const next={...state,shape};if(locked(shape))next.d=next.w;else if((shape==='Овальная'||shape==='Капсула')&&Number(next.d)===Number(next.w))next.d=Math.max(25,Math.round(next.w*.65));return normalize(next)}
function encode(input){const packed={v:2,p:input.product,e:{},n:{},i:typeof input.idea==='string'?input.idea.slice(0,1200):'',c:input.resinColor};for(const [k,values]of Object.entries(lists))packed.e[k]=values.indexOf(input[k]);for(const k of Object.keys({...limits,...settingLimits}))packed.n[k]=input[k];const bytes=new TextEncoder().encode(JSON.stringify(packed));return 'k2.'+btoa(String.fromCharCode(...bytes)).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'')}
function decode(raw){if(!raw.startsWith('k2.'))return JSON.parse(raw);const bytes=Uint8Array.from(atob(raw.slice(3).replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0)),p=JSON.parse(new TextDecoder().decode(bytes));if(p.v!==2)throw Error('Unsupported configuration');const out={product:p.p,idea:p.i,resinColor:p.c};for(const [k,values]of Object.entries(lists))if(Number.isInteger(p.e?.[k])&&p.e[k]>=0&&p.e[k]<values.length)out[k]=values[p.e[k]];for(const k of Object.keys({...limits,...settingLimits}))if(Object.hasOwn(p.n||{},k))out[k]=p.n[k];return out}
const isLocalFile = location.protocol === 'file:';
const messageOrigin = isLocalFile ? 'null' : location.origin;
const messageTarget = isLocalFile ? '*' : location.origin;

function requestUrl(input) {
  const url = new URL('../index.html', location.href);
  url.searchParams.set('service', 'epoxy');
  url.searchParams.set('table_config', encode(normalize(input)));
  url.hash = 'request-form';
  return url.href;
}

window.TABLE_CONFIG={requestUrl,messageOrigin,messageTarget,lists,woodTones,limits,settingLimits,locked,defaults,normalize,changeShape,encode,decode};
})();
