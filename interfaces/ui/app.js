'use strict';
const $ = sel => document.querySelector(sel);
const chart=$('#chart'), model=$('#model'), fields=$('#fields'), result=$('#result');
let system, ticket, report, busy=false;
const buttons=document.querySelectorAll('.choice');
const birth = '<label class="wide">出生时间<input name="solar" type="datetime-local" required></label>';
const gender = '<label>性别<select name="gender"><option value="male">男</option><option value="female">女</option></select></label>';
const year = '<label>目标年份<input name="target_year" type="number" min="1900" max="2100" value="'+new Date().getFullYear()+'"></label>';
const coords = `<label>纬度<input name="latitude" type="number" min="-90" max="90" step="any" placeholder="北纬为正" required></label>
<label>经度<input name="longitude" type="number" min="-180" max="180" step="any" placeholder="东经为正" required></label>
<label>时区 <small>选填</small><input name="zone" placeholder="自动匹配或输入 IANA"></label>
<label>夏令时重复时刻<select name="fold"><option value="">自动</option><option value="0">第一次</option><option value="1">第二次</option></select></label>`;
const city='<label>出生城市<input required list="cities" name="city" placeholder="搜索城市" autocomplete="off"></label>';
const calendar='<label>历法<select name="calendar"><option value="solar">公历</option><option value="lunar">农历</option><option value="leap">农历闰月</option></select></label>';
const locationMode='<label>地点输入<select name="location"><option value="city">城市 · 东八区</option><option value="global">全球经纬度</option></select></label>';
const house='<label>宫位制<select name="house_system"><option value="whole">整宫制</option><option value="placidus">普拉西德制</option></select></label>';
const casting=`<label>起卦方法<select name="cast"><option value="coins">铜钱摇卦</option><option value="time">时间起卦</option><option value="numbers">报数起卦</option><option value="lines">指定卦象</option></select></label>
<label class="wide">起卦时间 · 东八区<input type="datetime-local" name="at" required></label>`;
const tarot='<label>选择牌阵<select name="spread"><option value="triangle">圣三角 · 3 张</option><option value="choice">二选一 · 5 张</option><option value="relationship">关系牌阵 · 6 张</option><option value="celtic">凯尔特十字 · 10 张</option></select></label>';
function replaceArea(html) {
  $('#dynamic').innerHTML=html;
}
function updateCast(){
  const kind=chart.elements.cast.value;
  replaceArea(({numbers:'<label>报数<input name="numbers" required placeholder="两至三个正整数，用空格分隔"></label>',
    lines:'<label>初爻至上爻<input name="lines" required pattern="[6789]{6}" placeholder="例如 977777"></label>'})[kind]||'');
  $('#ritual').hidden=kind!=='coins';
  $('#submit span:last-child').textContent=kind==='coins'?'摇三枚铜钱':'开始起卦';
}
function clearResult(){
  report=ticket=null;
  $('#zone-options').replaceChildren();
  result.hidden=true;
  $('iframe').removeAttribute('srcdoc');
  $('#status').textContent=$('#phase').textContent=$('#facts').textContent=$('#response').textContent='';
  model.reset();
  $('#blind').hidden=true;
  $('progress').hidden=true;
  $('#advice').open=false;
}
function choose(button){
  if(busy || system===button.dataset.system) return;
  system=button.dataset.system;
  clearResult();
  buttons.forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
  $('#heading').replaceChildren(...Array.from(button.querySelector('strong').childNodes,n=>n.cloneNode(true)));
  const name=document.createElement('b');
  name.textContent=button.dataset.name;
  $('#welcome').replaceChildren(name,button.dataset.hello);
  const east=system==='bazi'||system==='ziwei';
  fields.toggleAttribute("data-cross",system==="cross");
  const extra='<div id="dynamic" style="display:contents"></div>';
  fields.innerHTML=east?calendar+gender+birth+locationMode+extra+year:
    system==='liuyao'?casting+extra:system==='tarot'?tarot:
    birth+(system==='cross'?gender:'')+coords+house+year;
  $('#ritual').hidden=true;
  $('#submit span:last-child').textContent='开始排盘';
  chart.elements.question.value='';
  if(east){
    replaceArea(city);
    chart.elements.location.onchange=e=>replaceArea(e.target.value==='city'?city:coords);
    chart.elements.calendar.onchange=e=>{
      const previous=fields.querySelector('[name=solar],[name=lunar]').parentElement;
      previous.outerHTML=e.target.value==='solar'?birth:
        '<label class="wide">农历日期与时分<input required name="lunar" placeholder="年-月-日 时:分" pattern="[0-9]{4}-[0-9]{1,2}-[0-9]{1,2} [0-9]{1,2}:[0-9]{2}"></label>';
    };
  }
  if(system==='liuyao'||system==='tarot'){
    $('#ritual').replaceChildren($(system==='tarot'?'#cards':'#coins').content.cloneNode(true));
    $('#ritual').hidden=false;
    if(system==='liuyao'){
      chart.elements.at.value=new Date(Date.now()+8*3600000).toISOString().slice(0,16);
      chart.elements.cast.onchange=updateCast;
      updateCast();
    }else $('#submit span:last-child').textContent='洗牌并抽取';
  }
}
buttons.forEach(button=>button.onclick=()=>choose(button));
choose(buttons[0]);
$('#theme').onclick=e=>{
  const light=document.documentElement.classList.toggle('light');
  e.currentTarget.textContent=light?'☾':'☀';
  e.currentTarget.title=light?'观星夜幕':'宣纸水墨';
  e.currentTarget.setAttribute('aria-pressed',String(light));
};
$('#help').onclick=()=>$('dialog').showModal();
function setBusy(value){
  busy=value;
  [...buttons,...chart.elements,...model.elements].forEach(el=>el.disabled=value);
}
function payload(){
  const values={};
  for(const [k,v] of new FormData(chart)){
    if(!v.trim() || ['location','calendar','cast'].includes(k)) continue;
    values[k]=['latitude','longitude','target_year','fold'].includes(k)?Number(v):
      k==='numbers'?v.trim().split(/[ ,，]+/).map(Number):v.trim();
  }
  if(chart.elements.calendar?.value==='leap') values.leap=true;
  const cast=chart.elements.cast?.value;
  if(['coins','time'].includes(cast)) values.method=cast;
  return values;
}
async function post(url,body,signal){
  const res=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal});
  if(!res.ok){
    const {detail,zones}=await res.json();
    const error=new Error(detail||'请求失败，请检查输入。');
    error.zones=zones;
    throw error;
  }
  return res;
}
function display(doc){
  report=doc;
  $('iframe').srcdoc=doc;
}
chart.onsubmit=async e=>{
  e.preventDefault();
  if(busy) return;
  const data=payload();
  clearResult();
  setBusy(true);
  $('#ritual').classList.add('rolling');
  $('#status').textContent='正在排盘…';
  try{
    const [res]=await Promise.all([post('/chart/'+system+'?prepare=true&report=true',data),
      new Promise(resolve=>setTimeout(resolve,$('#ritual').hidden?0:850))]);
    const packet=await res.json();
    ticket=packet.ticket;
    $('#facts').textContent=packet.chart_md;
    display(packet.report_html);
    result.hidden=false;
    $('#status').textContent='';
    result.scrollIntoView({block:'start'});
  }catch(err){
    $('#status').textContent=err.message;
    for(const zone of err.zones||[]){
      const option=document.createElement('button');
      option.textContent=zone;
      option.onclick=()=>{
        chart.elements.zone.value=zone;
        $('#zone-options').replaceChildren();
        $('#status').textContent='时区已填入，请确认后重新排盘。';
        chart.elements.zone.focus();
      };
      $('#zone-options').append(option);
    }
  }
  finally{setBusy(false);$('#ritual').classList.remove('rolling')}
};
$('#download').onclick=()=>{
  if(!report)return;
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([report],{type:'text/html;charset=utf-8'}));
  a.download='report.html';
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),10000);
};
model.onchange=()=>{$('#blind').hidden=model.elements.mode.value!=='council'};
async function stream(res){
  const reader=res.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer='';
  const progress=$('progress');
  const stages={round1:[1,'独立初诊'],compare:[2,'核对分歧'],round2:[3,'交叉质询'],done:[4,'会诊完成']};
  while(true){
    const {value,done}=await reader.read();
    if(done)throw Error('连接已中断，请检查服务。');
    buffer+=value;
    const events=buffer.split('\n\n');
    buffer=events.pop();
    for(const event of events){
      const [line,raw]=event.split('\n');
      const tag=line.slice(7), data=JSON.parse(raw.slice(6));
      if(tag==='error')throw Error(data.message);
      const [step,title]=stages[tag];
      progress.value=step;
      $('#phase').textContent=title;
      if(tag==='done'){
        display(data.report_html);
        delete data.report_html;
        $('#response').textContent=JSON.stringify(data,null,2);
        return;
      }
    }
  }
}
model.onsubmit=async e=>{
  e.preventDefault();
  if(busy)return;
  const mode=model.elements.mode.value;
  if(!ticket){$('#phase').textContent='凭证已使用，请重新排盘。';return}
  const data={mode,ticket,report:true};
  if(mode==='council'){
    try{data.primary=JSON.parse($('textarea').value)}
    catch{$('#phase').textContent='请粘贴有效的初诊 JSON。';return}
  }
  setBusy(true);
  $('progress').value=0;
  $('progress').hidden=false;
  const controller=new AbortController();
  $('#cancel').hidden=false;
  $('#cancel').onclick=()=>controller.abort();
  $('#phase').textContent='校验会诊凭证…';
  try{
    const res=await post('/consult',data,controller.signal);
    ticket=null;
    await stream(res);
  }catch(err){
    if(controller.signal.aborted){
      ticket=null;
      $('#phase').textContent='已取消会诊。排盘保留，可继续下载。';
    }else $('#phase').textContent=err.message;
  }finally{
    $('#cancel').hidden=true;
    $('#cancel').onclick=null;
    setBusy(false);
  }
};
