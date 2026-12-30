const model=$('#model');
let ticket;
consultation={
  form:model,
  prepare(packet){ticket=packet.ticket},
  reset(){
    ticket=null;
    $('#phase').textContent=$('#response').textContent='';
    model.reset();
    $('#blind').hidden=true;
    $('progress').hidden=true;
    $('#advice').open=false;
  }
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
