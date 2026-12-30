'use strict';
const $ = id => document.getElementById(id);
function route() {
  const tab = location.hash === '#climate' ? 'climate' : 'timer';
  for (const id of ['climate','timer']) {
    $(id).hidden = id !== tab;
    const link = document.querySelector('.switch a[href="#'+id+'"]');
    if (tab === id) link.setAttribute('aria-current','page');
    else link.removeAttribute('aria-current');
  }
}
window.addEventListener('hashchange',route);
route();

// 沿用桌面版的候选顺序、最小改动原则及 8% 偏差上限。
const base = {r:100,c:4.7};
const evaluate = ({r,c}) => ({r,c,f:1440/((100+2*r)*c),duty:(100+r)/(100+2*r)});
function solve({hz,lc,lr}, data) {
  if (!Number.isFinite(hz) || hz < 0.2 || hz > 5) return null;
  const list = [];
  for (const r of data.resistors) for (const c of data.capacitors) {
    if ((lr && r!==base.r) || (lc && c!==base.c)) continue;
    const metrics = evaluate({r,c});
    const delta = Math.abs(metrics.f/hz-1);
    if (delta > 0.08) continue;
    const changes = [];
    if (r!==base.r) changes.push('R6='+r+'k');
    if (c!==base.c) changes.push('C5='+c+'uF');
    list.push({...metrics,hz,delta,changes,locks:['R5',...(lr?['R6']:[]),...(lc?['C5']:[])]});
  }
  return list.sort((a,b)=>a.changes.length-b.changes.length || a.delta-b.delta)[0] || null;
}
let template = null;
let busy = false;
let last = null;
const undo = [];
const read = () => ({hz:$('hz').valueAsNumber,lc:$('lc').checked,lr:$('lr').checked});
function drawWave({f,duty}) {
  let path = 'M0 30';
  for (let cycle=0; cycle<2*f; cycle++) {
    const falling = 300*(cycle+duty)/f;
    const rising = 300*(cycle+1)/f;
    path += 'H'+Math.min(falling,600);
    if (falling<600) path += 'V120 H'+Math.min(rising,600);
    if (rising<600) path += 'V30';
  }
  $('curve').setAttribute('d',path);
}
function paint() {
  const state = read();
  const ok = $('hz').checkValidity();
  const plan = template && ok && solve(state,template);
  const v = plan || evaluate(base);
  const changed = plan && plan.changes.length>0;
  $('build').disabled = busy || !changed;
  $('undo').disabled = !undo.length;
  $('displayState').textContent = changed ? '改版预览' : '原板波形';
  $('targetColumn').textContent = changed ? '改版预览' : '未改动';
  $('actual').textContent = $('fnew').textContent = v.f.toFixed(3)+' Hz';
  $('dnew').textContent = (v.duty*100).toFixed(1)+'%';
  $('duty').textContent = '高电平 '+$('dnew').textContent;
  $('r6').textContent = v.r+' kΩ';
  $('c5').textContent = v.c+' µF';
  drawWave(v);
  $('verdict').classList.toggle('bad', !plan);
  $('verdict').textContent = !template ? '正在读取示例 A…'
    : !ok ? '请填写 0.20 到 5.00 Hz，最多两位小数。'
    : !plan ? (state.lc && state.lr ? 'C5 与 R6 都已锁定，原板达不到这个目标。取消一项锁定后再试。' :
    '现有候选中没有满足 8% 偏差的组合。请调整频率或锁定项。')
    : !changed ? '原板频率已在允许偏差内，无须改版。'
    : '选中 '+plan.changes.join('、')+'，标称频率偏差 '+(plan.delta*100).toFixed(2)+'%。';
  return plan;
}
function put(state) {
  $('hz').value = $('slide').value = state.hz;
  $('lc').checked=state.lc;
  $('lr').checked=state.lr;
  $('buildlog').textContent='';
  paint();
}
function remember() {
  const next = read();
  if (!$('hz').checkValidity() || JSON.stringify(next) === JSON.stringify(last)) return;
  if (last) undo.push(last);
  if (undo.length>40) undo.shift();
  last=next;
  $('undo').disabled = !undo.length;
}
last=read();
$('settings').addEventListener('input',e => {
  if (e.target.id==='slide') $('hz').value = $('slide').value;
  if (e.target.id==='hz' && $('hz').checkValidity()) $('slide').value = $('hz').value;
  $('buildlog').textContent='';
  paint();
});
$('settings').addEventListener('change', remember);
document.querySelectorAll('[data-preset]').forEach(b=>b.onclick=()=>{
  const preset=b.dataset.preset;
  put({hz:preset==='lock'?2:Number(preset),lc:preset!=='0.5',lr:preset!=='2'});
  remember();
});
$('undo').onclick=()=>{if (undo.length) put(last=undo.pop());};
$('settings').onsubmit=async e=>{
  e.preventDefault();
  const plan=paint();
  if (busy || !plan || !plan.changes.length) return;
  const snapshot=JSON.stringify(read());
  busy=true;
  $('build').disabled=true;
  try {
    const blob=await exportBoard(template,plan);
    if (snapshot !== JSON.stringify(read())) throw Error('导出期间参数改变，请按当前设置重试');
    saveBlob(blob,'WishBoard-A-'+plan.r+'k-'+plan.c+'uF.zip');
    $('buildlog').textContent='已核对并导出工程副本。请解压到新目录，打开前先关闭同名原板。';
  } catch (error) {
    $('buildlog').textContent='未导出。'+error.message+'。请在新版浏览器中使用 HTTPS 播放页或本机预览。';
  } finally {busy=false;paint();}
};
async function prepare() {
  try {
    const bytes = Uint8Array.from(atob(timerSource),x=>x.charCodeAt(0));
    const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate'));
    template=await new Response(stream).json();
    paint();
  } catch {
    $('verdict').textContent='示例加载失败，请使用新版 Edge、Chrome 或 Safari，并确认配套文件完整。';
    $('build').disabled=true;
  }
}
paint();
prepare();

// 模拟读数遵循集成版 L4 的回差规则。导入日志只显示设备实际发送的状态位。
let latch=false;
let records=[];
let mode='模拟输入';
let clock;
const tenth=n=>(n/10).toFixed(1);
function sensors() {
  $('tval').textContent=$('temp').valueAsNumber.toFixed(1)+' ℃';
  $('hval').textContent=$('humidity').valueAsNumber.toFixed(1)+' %';
}
function renderReadings() {
  const [t,h,alarm,fault]=records.at(-1);
  $('origin').textContent=mode;
  $('tv').textContent=fault?'— ℃':tenth(t)+' ℃';
  $('hv').textContent=fault?'— % RH':tenth(h)+' % RH';
  $('signal').textContent=fault?'传感器故障':alarm?'超温报警':'报警关闭';
  $('lamp').className=fault?'fault':alarm?'hot':'';
  const tbody=$('readings');
  tbody.replaceChildren();
  records.slice(-40).reverse().forEach(([a,b,on,err],i)=>{
    const tr=tbody.insertRow();
    for(const value of [records.length-i,err?'—':tenth(a),err?'—':tenth(b),err?'故障':on?'报警':'关闭']) {
      tr.insertCell().textContent=value;
    }
  });
  tbody.parentElement.parentElement.scrollTop=0;
  $('fileInfo').classList.remove('bad');
  $('fileInfo').textContent=mode+'，共 '+records.length+' 条。最近 40 条列在右侧或下方，导出包含全部保留记录。';
}
function sample(fault=false) {
  if (mode!=='模拟输入') {records=[];latch=false;mode='模拟输入';}
  sensors();
  const t=Math.round($('temp').valueAsNumber*10);
  const h=Math.round($('humidity').valueAsNumber*10);
  if (fault || t<=270) latch=false;
  else if (t>300) latch=true;
  records.push(fault?[0,0,0,1]:[t,h,+latch,0]);
  if (records.length>10000) records.shift();
  renderReadings();
}
function stop(){ clearInterval(clock); $('cycle').textContent='演示完整回差'; }
for (const id of ['temp','humidity']) $(id).oninput=()=>{stop();sample();};
$('breakSensor').onclick=()=>{stop();sample(true);};
$('clear').onclick=()=>{stop();records=[];latch=false;$('temp').value=25;$('humidity').value=65;sample();};
$('cycle').onclick=()=>{
  stop();records=[];latch=false;
  const steps=[25,30,30.1,32,29,27.1,27,26];
  function tick() {
    $('temp').value=steps.shift();sample();
    if (!steps.length) stop();
  }
  $('cycle').textContent='重新演示';
  tick();clock=setInterval(tick,800);
};
function decodeLog(text) {
  const lines=text.trim().split(/\r?\n/);
  if (!text.trim() || lines.length>10000) throw Error('请提供 1 至 10000 条记录');
  return lines.map((line,i)=>{
    const parts=line.trim().split(',');
    const [t,h,a,f]=parts.slice(1).map(Number);
    if (!/^WB,-?\d{1,4},\d{1,4},[01],[01]$/.test(line.trim()) ||
        t< -400 || t>1250 || h>1000 || (f && (a||t||h))) throw Error('第 '+(i+1)+' 行不符合固件格式');
    return [t,h,a,f];
  });
}
$('importLog').onchange=async e=>{
  const file=e.target.files[0];
  if(!file) return;
  stop();
  try {
    if(file.size>512000) throw Error('日志过大，请分批导入');
    const next=decodeLog(await file.text());
    stop();
    mode='导入日志';records=next;renderReadings();
  } catch(error) {
    $('fileInfo').textContent=error.message+'，已保留原有记录。';
    $('fileInfo').classList.add('bad');
  } finally {e.target.value='';}
};
$('saveLog').onclick=()=>{
  const log=records.map(r=>'WB,'+r.join(',')).join('\r\n')+'\r\n';
  saveBlob(new Blob([log],{type:'text/csv'}),mode==='模拟输入'?'模拟温湿度.csv':'导入记录.csv');
};
sample();
