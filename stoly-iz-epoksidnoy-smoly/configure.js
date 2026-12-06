(() => {
'use strict';
const $=s=>document.querySelector(s),escape=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const products=[...window.SITE_DATA.projects,window.SITE_DATA.cabinet],custom={id:'custom',title:'Индивидуальная идея',image:'assets/images/detail-02.webp',preview:{w:80,d:80,h:75,t:4,shape:'round'}};
const titles=['Какой предмет вам близок?','С чего начнём композицию?','Какая форма нужна?','Подберём габариты','Характер заливки','Основание и опоры','Финишное настроение','Ваш проект — в одном брифе'];
const notes=['Выберите работу для вдохновения или начните с собственной идеи.','Это пожелание к проекту. Материал и возможность исполнения согласуем с мастером.','Форма образца — отправная точка. Её можно изменить под интерьер.','Значения по умолчанию предварительные, не замеры изделия. Введите желаемые размеры в сантиметрах.','Подбираем впечатление от смолы. Итоговый оттенок нужно согласовать на образце.','Внешний вид и конструкция основания зависят от габаритов и нагрузки.','Выберите желаемый эффект. Конкретное покрытие мастер предложит под материал и условия использования.','Проверьте пожелания. Это отправная точка для разговора, а не окончательная смета.'];
const C=window.TABLE_CONFIG;
const state=C.defaults('flora');let step=0,visited=0;const undoStack=[],redoStack=[];
const params=new URLSearchParams(location.search),requested=params.get('item');
if([...products,custom].some(p=>p.id===requested))Object.assign(state,C.defaults(requested));
try{const raw=params.get('config');if(raw&&raw.length<6000)Object.assign(state,C.normalize({...C.decode(raw),product:requested||C.decode(raw).product}));else{const saved=JSON.parse(sessionStorage.getItem('drev-epoxy-table-draft-v2')||'null');if(saved&&(!requested||saved.state.product===requested)){Object.assign(state,C.normalize(saved.state));step=Math.max(0,Math.min(7,Number(saved.step)||0));visited=Math.max(step,Math.min(7,Number(saved.visited)||0))}}}catch{}
function remember(){undoStack.push({...state});if(undoStack.length>40)undoStack.shift();redoStack.length=0}
function persist(){try{sessionStorage.setItem('drev-epoxy-table-draft-v2',JSON.stringify({state,step,visited}))}catch{}$('#undo').disabled=!undoStack.length;$('#redo').disabled=!redoStack.length;$('#current-spec').textContent=state.shape+' · '+state.base;}
function product(){return products.find(p=>p.id===state.product)||custom}
function selectProduct(id){const idea=state.idea;Object.assign(state,C.defaults(id),{idea})}
function dimensions(){return (state.shape==='Круглая'?`диаметр ${state.w} см`:`${state.w} × ${state.d} см`)+`, высота ${state.h} см, ${state.product==='cabinet'?'верхняя панель':'столешница'} ${state.t} см`}
function referencePrice(){if(product().priceValue)return `Стоимость выбранного образца: ${product().price}. Изменения конструкции и размеров рассчитываются отдельно.`;return product().price?.startsWith('от ')?`Ориентир выбранного образца: ${product().price}. Это не расчёт вашей конфигурации.`:'Цена выбранного образца — по запросу.'}
function hasMetalBase(){return state.base==='Собрать своё подстолье'?state.customBaseMaterial==='Металл':!['Деревянное основание','Две тумбы-опоры','Цоколь'].includes(state.base)}
function summary(){return ['Здравствуйте! Хочу обсудить проект Древесный Замысел.',`1. Предмет / образец: ${product().title}.`,state.idea?'Моя идея: '+state.idea.trim():null,`2. Материал: ${state.material}; древесина / тон: ${state.wood}; кромка: ${state.edge}.`,`3. Форма: ${state.shape}.`,`4. Желаемые размеры: ${dimensions()}.`,`5. Заливка: ${state.resin}${state.resin==='Без смолы'?'':'; композиция: '+state.pattern+'; ширина заливки '+state.riverWidth+'% в модели; изгиб '+state.riverCurve+'%; насыщенность '+state.resinSaturation+'%; включения: '+state.inclusions+', плотность '+state.inclusionDensity+'%'+(state.resin==='Свой оттенок'?'; цвет '+state.resinColor:'')}.`,`6. Основание: ${state.base}${hasMetalBase()?'; цвет металлических деталей: '+state.baseTone:''}${state.base==='Собрать своё подстолье'?'':'; профиль: '+state.legSection}.`,state.base==='Собрать своё подстолье'?`Сборка подстолья: ${state.legCount} ножек; ${state.customBaseMaterial}; профиль ${state.legShape.toLowerCase()}, ${state.legSize} см; наклон ${state.legTilt}°; расстановка по длине ${state.spanW}% и по ширине ${state.spanD}%; перемычки: ${state.bracing}. Параметры модели требуют конструктивной проверки.`:null,`7. Финиш: ${state.finish}.`,`8. Стоимость: индивидуальный расчёт. ${referencePrice()}`,'Размеры — мои пожелания; точные параметры выбранного образца указаны в его карточке, остальные ориентиры предварительные. Прошу подтвердить возможность исполнения, реальные размеры, сроки и итоговую стоимость.'].filter(Boolean).join('\n')}
function sidebar(){persist();dispatchEvent(new Event('drev-epoxy-project-changed'));const p=product();const note=document.querySelector('.model-note');if(note)note.textContent=state.shape==='По индивидуальному эскизу'?'Для индивидуального эскиза показана условная форма. Точный контур согласуем с мастером.':state.base==='Обсудить конструкцию'||state.material==='Обсудить с мастером'?'Показана условная конструкция. Точный материал и основание согласуем с мастером.':'Меняйте форму, материал и размеры — модель обновляется. Вращайте её пальцем или мышью.';const label=document.querySelector('.live-3d-header>span');if(label)label.textContent=step===7?'ВАШ ИТОГОВЫЙ ВАРИАНТ / 3D':'ВАШ ПРЕДМЕТ / 3D';$('#reference-photo').src=p.image;$('#reference-photo').alt=p.title+' — образец';$('#reference-name').textContent=p.title;$('#live-summary').textContent=`${state.material} · ${state.shape.toLowerCase()} · ${dimensions()}`;const previewURL='showroom.html?v=20261018-projects&item='+(state.product==='custom'?'flora':state.product)+'&config='+encodeURIComponent(C.encode(state));$('#preview-link').href=previewURL;if($('#final-preview'))$('#final-preview').href=previewURL;syncPreview();$('#preview-link').textContent=state.product==='custom'?'Пример концептуальной модели в 3D':'Рассмотреть концепцию в 3D';if(step===7)result()}
function optionVisual(key,value){if(key==='product'){const p=products.find(p=>p.id===value)||custom;return `<img class="option-photo product-photo" src="${p.image}" alt="" loading="lazy">`}if(key==='material'){const visuals={'Дерево и смола':'resin','Слэб без смолы':'slab','Массив без смолы':'solid','Обсудить с мастером':'consult','Как у образца':null,'Натуральное дерево':'solid'};const kind=visuals[value],src=kind?'assets/illustrations/material-'+kind+'.svg':product().image;return `<img class="option-photo material-photo" src="${src}" alt="${escape(value)} — иллюстрация материала" loading="lazy">`}if(key==='shape'){const form=value==='Круглая'?'<circle cx="70" cy="45" r="30"/>':(value==='Овальная'||value==='Капсула')?'<ellipse cx="70" cy="45" rx="52" ry="28"/>':value==='Квадратная'?'<rect x="40" y="15" width="60" height="60"/>':value==='Мягкий прямоугольник'?'<rect x="20" y="18" width="100" height="54" rx="16"/>':value==='Живой край'?'<path d="M20 20Q45 13 70 22T120 20V73Q95 65 70 72T20 70Z"/>':'<rect x="20" y="18" width="100" height="54" rx="3"/>';return `<svg class="shape-picture" viewBox="0 0 140 90" fill="none" stroke="currentColor" stroke-width="1.2" aria-hidden="true">${form}<path d="M25 80h90" opacity=".3"/></svg>`}if(key==='wood'||key==='baseTone'){const tones={'Светлый дуб':'#c8a671','Тёплый орех':'#755039','Выбеленный ясень':'#d6c6a5','Тёмный морёный':'#3c3028','Графит':'#333633','Латунь':'#aa8750','Молочный':'#ddd9ce','Бронза':'#795337'};return `<span class="tone-swatch" style="--tone:${tones[value]||'#aa8e60'}" aria-hidden="true"></span>`}if(key==='base'){const sketches={'Собрать своё подстолье':'M30 27v46M110 27v46M35 50h70M70 35v30M57 50h26','Трапеция':'M40 25 25 74h25l10-49M80 25l10 49h25l-15-49','X-образное':'M28 25 112 73M112 25 28 73','Шпильки':'M35 25 25 75 45 25M95 25 115 75 105 25','Центральная колонна':'M64 25v45h12V25M40 74h60','Две тумбы-опоры':'M27 25h25v49H27zM88 25h25v49H88z'};const path=sketches[value]||(value==='Деревянное основание'?'M28 22v52M112 22v52M26 22h88M24 74h14M104 74h14':value==='Акцентное основание'||value==='Цоколь'?'M48 25h44v43H48zM32 72h76':value==='Невысокие опоры'?'M26 48h88M32 48v24M108 48v24':'M25 23h90M30 25v48h21V25M89 25v48h21V25');return `<svg class="base-picture" viewBox="0 0 140 90" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="${path}"/><path d="M18 20h104" stroke-width="6"/></svg>`}if(key==='resin'){const color={'Изумрудная':'#28594b','Молочная':'#e7dfd4','Светлая река':'#d4d7c9','Прозрачная с ботаникой':'#8aaba4','Без смолы':'#aa7e4e'}[value]||'#b5a485';return `<span class="resin-swatch" style="--sample:${color}" aria-hidden="true"></span>`}return ''}
function options(key,items){return '<div class="options-grid" role="group" aria-label="'+escape(titles[step])+'">'+items.map(item=>{const [value,label,note]=Array.isArray(item)?item:[item,item,''];return `<button class="option" type="button" data-key="${key}" data-value="${escape(value)}" aria-pressed="${state[key]===value}">${optionVisual(key,value)}<strong>${escape(label)}</strong>${note?'<small>'+escape(note)+'</small>':''}</button>`}).join('')+'</div>'}
function range(key,label,unit=''){const [min,max]=C.settingLimits[key];return `<label class="config-range" for="setting-${key}"><span>${escape(label)} <output id="value-${key}">${state[key]}${unit}</output></span><input type="range" id="setting-${key}" data-setting="${key}" data-unit="${unit}" min="${min}" max="${max}" step="1" value="${state[key]}"></label>`}
function customBase(){return `<div class="custom-builder"><h3>Соберите своё основание</h3><p>Комбинируйте ножки и перемычки. Высота опор рассчитывается как высота стола минус толщина столешницы. Это концепция для проверки мастером.</p>`+group('Число ножек','legCount',C.lists.legCount)+group('Материал опор','customBaseMaterial',C.lists.customBaseMaterial)+group('Сечение ножек','legShape',C.lists.legShape)+range('legSize','Ширина / диаметр профиля',' см')+range('legTilt','Наклон наружу','°')+range('spanW','Расстановка по длине столешницы','%')+range('spanD','Расстановка по ширине столешницы','%')+group('Соединение опор','bracing',C.lists.bracing)+'</div>'}
function resinBuilder(){return '<div class="custom-builder"><h3>Соберите рисунок заливки</h3>'+ (state.resin==='Свой оттенок'?`<label class="custom-color" for="resin-color">Ваш оттенок <input type="color" id="resin-color" data-setting="resinColor" value="${state.resinColor}"><output id="value-resinColor">${state.resinColor}</output></label>`:'')+range('riverWidth','Ширина заливки в модели','%')+range('riverCurve','Изгиб реки','%')+range('resinSaturation','Насыщенность оттенка','%')+group('Включения','inclusions',C.lists.inclusions)+(state.inclusions==='Без включений'?'':range('inclusionDensity','Плотность композиции','%'))+'<p>Оттенок и рисунок условные: реальный образец смолы и ботаники нужно согласовать с мастером.</p></div>'}
function group(title,key,items){return `<h3 class="choice-heading">${escape(title)}</h3>`+options(key,items)}
function content(){switch(step){case 0:return options('product',[...products,custom].map(p=>[p.id,p.title,p.id==='cabinet'?'Тумба / мебель':p.type||'Собственный замысел']))+`<label class="idea-label" for="idea">Расскажите о своей идее<textarea aria-describedby="idea-privacy" id="idea" maxlength="1200" rows="3" placeholder="Например: овальный стол для кухни, светлая смола, деревянные опоры…">${escape(state.idea||'')}</textarea><small id="idea-privacy">Не указывайте здесь контакты и другие персональные данные: описание попадёт в сохраняемую ссылку проекта.</small></label><p class="idea-note">Описание попадёт в бриф для мастерской. 3D меняется по выбранным ниже параметрам; свободный текст не превращается в модель автоматически.</p>`;case 1:return options('material',state.product==='cabinet'?['Как у образца','Натуральное дерево','Обсудить с мастером']:['Дерево и смола','Слэб без смолы','Массив без смолы','Обсудить с мастером'])+group('Древесина / тон','wood',C.lists.wood);case 2:return options('shape',state.product==='cabinet'?['Прямоугольная тумба']:C.lists.shape.filter(x=>x!=='Прямоугольная тумба'))+group('Кромка столешницы','edge',C.lists.edge);case 3:{const labels=[['w',state.shape==='Круглая'?'Диаметр, см':state.shape==='Квадратная'?'Сторона, см':'Длина, см',30,300],...(C.locked(state.shape)?[]:[['d','Ширина, см',25,300]]),['h','Высота, см',20,120],['t',state.product==='cabinet'?'Верхняя панель, см':'Толщина столешницы, см',1.5,12]];return '<div class="dimension-fields">'+labels.map(([key,label,min,max])=>`<label>${label}<input type="number" inputmode="decimal" data-dim="${key}" id="dim-${key}" value="${state[key]}" min="${min}" max="${max}" step="0.5" required></label>`).join('')+'</div><p class="dimension-note">Нет точных замеров? Оставьте ориентиры и обсудите их с мастером. Это желаемые размеры, а не автоматически измеренные параметры помещения.</p>'}case 4:{const noResin=state.material.includes('без смолы')||state.product==='cabinet';return options('resin',noResin?['Без смолы']:C.lists.resin.filter(x=>x!=='Без смолы'))+(noResin?'<p class="dimension-note">Для выбранного материала заливка отключена. Вернитесь к материалу, чтобы добавить смолу.</p>':group('Рисунок заливки','pattern',C.lists.pattern)+resinBuilder())}case 5:return options('base',state.product==='cabinet'?['Как у образца','Невысокие опоры','Цоколь','Лаконичный металл','Обсудить конструкцию']:C.lists.base.filter(x=>!['Невысокие опоры','Цоколь'].includes(x)))+(state.base==='Собрать своё подстолье'?customBase():'')+(hasMetalBase()?group('Цвет металлических деталей','baseTone',C.lists.baseTone):'')+(state.base==='Собрать своё подстолье'?'':group('Характер профиля','legSection',C.lists.legSection));case 6:return options('finish',['Матовый характер','Выразительный глянец','Натуральная фактура','Обсудить с мастером']);default:return ''}}
function result() {
  const text = summary();
  $('#result-text').textContent = text;
  $('#reference-price').textContent = referencePrice();
  $('#telegram').href = 'https://t.me/TheWoodPlan?text=' + encodeURIComponent(text);
  $('#project-request').href = C.requestUrl(state);
}
function render(focus=true){$('#steps-nav').innerHTML=titles.map((title,i)=>`<button type="button" data-step="${i}" ${i>visited?'disabled':''} ${i===step?'aria-current="step"':''} class="${i<step?'done':''}" aria-label="Шаг ${i+1}: ${escape(title)}">${String(i+1).padStart(2,'0')}</button>`).join('');$('#step-counter').textContent=`Шаг ${step+1} из 8`;$('#step-title').textContent=titles[step];$('#step-note').textContent=step===3&&product().dimensionsConfirmed?'Размеры образца предоставлены мастерской: Ø 110 см, высота 50 см, толщина 5 см. Можно указать желаемые размеры.':notes[step];$('#step-content').innerHTML=content();$('#step-error').textContent='';$('#previous').disabled=step===0;$('#step-form').hidden=step===7;$('#result').hidden=step!==7;sidebar();if(focus&&!matchMedia('(prefers-reduced-motion: reduce)').matches)$('#step-content').animate([{opacity:0,transform:'translateY(10px)'},{opacity:1,transform:'translateY(0)'}],{duration:320,easing:'cubic-bezier(.22,1,.36,1)'});if(focus)$('#step-title').focus({preventScroll:false})}
function validate() {
  if (step !== 3) return true;
  const fields = [...document.querySelectorAll('[data-dim]')];
  fields.forEach(field => {
    field.removeAttribute('aria-invalid');
    field.removeAttribute('aria-describedby');
  });
  const input = fields.find(field => field.value === '' || !field.validity.valid);
  if (!input) return true;
  const label = input.parentElement.firstChild.textContent.trim();
  $('#step-error').textContent = `Допустимый диапазон для поля «${label}» — от ${input.min} до ${input.max} см.`;
  input.setAttribute('aria-invalid', 'true');
  input.setAttribute('aria-describedby', 'step-error');
  input.focus();
  return false;
}
$('#step-form').addEventListener('submit',e=>{e.preventDefault();if(!validate())return;step=Math.min(7,step+1);visited=Math.max(visited,step);render()});$('#previous').addEventListener('click',()=>{step=Math.max(0,step-1);render()});$('#steps-nav').addEventListener('click',e=>{const b=e.target.closest('[data-step]');if(b&&!b.disabled&&validate()){step=Number(b.dataset.step);render()}});$('#step-content').addEventListener('click',e=>{const b=e.target.closest('[data-key]');if(!b)return;const {key,value}=b.dataset;remember();if(key==='product')selectProduct(value);else if(key==='shape')Object.assign(state,C.changeShape(state,value));else{state[key]=value;Object.assign(state,C.normalize(state))}$('#step-content').innerHTML=content();sidebar();document.querySelector(`[data-key="${key}"][data-value="${CSS.escape(value)}"]`)?.focus({preventScroll:true})});
$('#step-content').addEventListener('focusin',e=>{if(e.target.matches('input,textarea'))e.target.dataset.before=e.target.value});
$('#step-content').addEventListener('change',e=>{if(!e.target.matches('input,textarea')||e.target.dataset.before===e.target.value)return;const previous={...state};const key=e.target.dataset.dim||e.target.dataset.setting||'idea';previous[key]=key==='idea'||key==='resinColor'?(e.target.dataset.before||''):Number(e.target.dataset.before);if(key==='w'&&C.locked(state.shape))previous.d=previous.w;undoStack.push(previous);if(undoStack.length>40)undoStack.shift();redoStack.length=0;e.target.dataset.before=e.target.value;persist()});
$('#step-content').addEventListener('input',e=>{if(e.target.dataset.setting){const key=e.target.dataset.setting;state[key]=key==='resinColor'?e.target.value:Number(e.target.value);const out=$('#value-'+key);if(out)out.textContent=state[key]+(e.target.dataset.unit||'');sidebar();return}if(e.target.id==='idea'){state.idea=e.target.value.slice(0,1200);persist();return}const key=e.target.dataset.dim;if(!key)return;state[key]=e.target.value===''?'':Number(e.target.value);if(key==='w'&&C.locked(state.shape))state.d=state.w;sidebar()});
$('#undo').addEventListener('click',()=>{if(!undoStack.length)return;redoStack.push({...state});Object.assign(state,undoStack.pop());render(false)});
$('#redo').addEventListener('click',()=>{if(!redoStack.length)return;undoStack.push({...state});Object.assign(state,redoStack.pop());render(false)});
$('#reset-config').addEventListener('click',()=>{remember();Object.assign(state,C.defaults(state.product));render(false)});
$('#edit-result').addEventListener('click',()=>{step=0;render()});
$('#telegram').addEventListener('click',()=>{if(window.DREV_EPOXY_PROJECT_SHARE)$('#telegram').href=window.DREV_EPOXY_PROJECT_SHARE.telegram()});
$('#copy').addEventListener('click',async()=>{try{await navigator.clipboard.writeText(summary());$('#copy-status').textContent='Бриф скопирован. Можно вставить в сообщение мастерской.'}catch{$('#copy-status').textContent='Выделите текст брифа выше и скопируйте его вручную.'}});
const frame = $('#live-preview');
const previewButton = $('#load-preview');
const previewStatus = $('#preview-status');
let previewTimer;
let previewUnavailable = false;

function syncPreview() {
  if (!frame.hasAttribute('src')) return;
  const invalidDimensions = Object.entries(C.limits).some(([key, [min, max]]) => {
    const value = state[key];
    return value === '' || !Number.isFinite(Number(value)) || value < min || value > max;
  });
  if (invalidDimensions) {
    if (!previewUnavailable) previewStatus.textContent = 'Проверьте размеры';
    return;
  }
  frame.contentWindow?.postMessage({type:'drev-epoxy-preview',config:{...state,idea:''}}, C.messageTarget);
  if (!previewUnavailable) previewStatus.textContent = 'Обновляем вид';
}

function loadPreview(moveFocus) {
  if (frame.hasAttribute('src')) return;
  previewStatus.textContent = 'Загружаем модель';
  frame.hidden = false;
  frame.src = frame.dataset.src;
  previewButton.hidden = true;
  if (moveFocus) previewStatus.focus({preventScroll:true});
  previewTimer = setTimeout(() => {
    previewStatus.textContent = 'Модель ещё загружается. Подбор можно продолжить.';
  }, 12000);
}

frame.addEventListener('load', syncPreview);
addEventListener('message', event => {
  if (event.source !== frame.contentWindow || event.origin !== C.messageOrigin) return;
  const type = event.data?.type;
  if (type === 'drev-epoxy-preview-ready') syncPreview();
  if (type === 'drev-epoxy-preview-unavailable' || type === 'drev-epoxy-preview-rendered') {
    clearTimeout(previewTimer);
    previewUnavailable = type === 'drev-epoxy-preview-unavailable';
    if (previewUnavailable) syncPreview();
    previewStatus.textContent = previewUnavailable ? '3D недоступно в браузере' : 'Выбранный вариант';
  }
});
previewButton.addEventListener('click', () => loadPreview(true));
previewButton.hidden = false;
if (matchMedia('(min-width: 651px)').matches) loadPreview(false);
window.DREV_EPOXY_PROJECT_CONTEXT={get:()=>({config:{...state}})};
render(false);
})();
