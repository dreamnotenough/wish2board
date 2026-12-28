let lastPlan=null, running=false, compact=false, started=0, pauseAt=0, reversed=false, costRows=[]
const motions=['伸缩标签','浮岛让位','弹线落点','磨砂透镜','翻面选中','环轨居中','抽屉书签','聚光追踪','双岛开合','墨滴相连']
const icons=['M4 6h16v14H4z M9 3h6v5H9z M8 12h8 M8 16h5','M6 6h12v12H6z M9 2v4m6-4v4 M9 18v4m6-4v4 M2 9h4M2 15h4m12-6h4m-4 6h4 M10 10h4v4h-4z','M2 12h5l2-6 5 12 3-6h5 M4 5h2 M18 19h2','M3 4h18v16H3z M7 8h3v3H7z M14 13h3v3h-3z M10 9h5v4 M8 11v5h6','M3 8l9-5 9 5v9l-9 5-9-5z M3 8l9 5 9-5 M12 13v9 M7 6l9 5','M3 19h18 M6 15v-5 M12 15V5 M18 15v-3']
function setupDesk(){
 let nav=document.querySelector('nav');document.body.append(nav)
 nav.innerHTML=labels.map((s,i)=>'<button aria-label="'+s+'" title="'+s+'" onclick="goStep('+i+')"><svg viewBox="0 0 24 24"><path d="'+icons[i]+'"/></svg><span>'+['需求','选型','原理图','PCB','打样','测试'][i]+'</span></button>').join('')
 $('motion').replaceChildren(...motions.map((s,i)=>new Option(s,i)))
 motionPick('0')
 setInterval(()=>{if(step===0&&mode==='lamp'&&!pauseAt)lampFrame()},160)
 $('wish').addEventListener('input',()=>{$('extra').textContent=''})
}
function motionPick(value){
 document.querySelector('nav').dataset.motion=value
}
function activateStep(n){
 $('eyebrow').textContent='设计流程   /   0'+(n+1)+'  ·  06'
 let nav=document.querySelector('nav')
 nav.style.setProperty('--n',String(n))
 nav.querySelectorAll('button').forEach((b,i)=>{
  b.classList.toggle('past',i<n);b.classList.toggle('on',i===n)
  b.setAttribute('aria-current',i===n?'step':'false')
  b.disabled=running||i>n||(i===1&&n>=2&&!lastPlan)
 })
}
function goStep(n){
 if(running||n===step||n>step)return
 if(n===0){page(0);$('confirmed').checked=false;live();return}
 if(n===1){if(lastPlan)openModal('本次选型记录','<div class="tip">'+esc(lastPlan.summary)+'</div>'+table(lastPlan.items,['位号','参数','器件或目标值']));return}
 if(n>=2&&state.status==='done')stage(n)
}
function settingsPanel(){
 if(running)return
 if(step!==0){openModal('底栏动效','<p>工程生成设置可在需求页修改。</p><select onchange="motionPick(this.value);$(\'motion\').value=this.value">'+motions.map((s,i)=>'<option value="'+i+'" '+(String(i)===$('motion').value?'selected':'')+'>'+esc(s)+'</option>').join('')+'</select>');return}
 $('prefs').open=true;$('prefs').scrollIntoView({behavior:'smooth',block:'center'})
}
async function refreshHistory(){
 let r=await post('init');$('recent').replaceChildren(new Option('历史版本',''),...r.history.map(x=>new Option(x,x)))
}
function openModal(title,body){
 $('mTitle').textContent=title;$('mBody').innerHTML=body
 if(!$('modal').open)$('modal').showModal()
}
function clockStart(){started=performance.now();pauseAt=0;$('pauseGlass').textContent='暂停';if(mode==='lamp')lampFrame()}
function pauseGlass(){
 if(pauseAt){started+=performance.now()-pauseAt;pauseAt=0}
 else pauseAt=performance.now()
 $('pauseGlass').textContent=pauseAt?'继续':'暂停'
}
function flipGlass(){reversed=!reversed;clockStart()}
function lampFrame(){
 let period=Math.max(3,Number(val('seconds'))||30)
 let time=Math.min(period,((pauseAt||performance.now())-started)/1000)
 let n=Math.floor(6*time/period)
 let lamps=[5,3,4,1,0,2].slice(n).concat([10,9,11,7,8,6].slice(0,n))
 let shapes='',i=0
 for(let [y,size] of [3,2,1,1,2,3].entries()){
  for(let x=0;x<size;x++){
   let lit=lamps.includes(reversed?11-i:i)
   let xx=167+(x-(size-1)/2)*45,yy=21+y*30
   shapes+='<circle cx="'+xx+'" cy="'+yy+'" r="9" fill="'+(lit?'#ffca73':'#304956')+'" stroke="'+(lit?'#ffd9a1':'#436470')+'"><title>D'+(++i)+'</title></circle>'
  }
 }
 $('liveView').innerHTML='<svg viewBox="0 0 334 194"><path d="M78 8h178M78 185h178 M78 11l61 84-61 87 M256 11l-61 84 61 87" stroke="#50777a" stroke-width="2" fill="none"/>'+shapes+'</svg>'
 $('pvText').textContent=(reversed?'反向':'正向')+'  ·  '+n+' / 6 步     '+time.toFixed(1)+' / '+period+' 秒'
}
function live(){
 $('playCtl').hidden=mode!=='lamp'
 $('pvTitle').textContent=({timer:'目标波形',mcu:'主控方案',patch:'改版约束',signal:'通道组合',lamp:'沙漏逻辑预览'})[mode]
 $('pvTag').textContent=mode==='lamp'?'4 层':mode==='timer'?val('layers')+' 层':mode==='signal'?'2 层':mode==='patch'?'另存副本':'板型派生'
 if(mode==='lamp'){lampFrame();return}
 let view='',caption=''
 if(mode==='timer'){
  const hz=Number(val('hz'))
  let shape='M18 128',period=hz>0?135/hz:135
  for(let j=18;j<315&&hz>0&&hz<=5;j+=period)shape+=' V53 h'+period*.667+' V128 h'+period*.333
  view='<svg viewBox="0 0 334 180"><path d="M18 23v132h307" stroke="#61919b" fill="none"/><path d="'+shape+'" stroke="#77f5d7" stroke-linejoin="round" stroke-width="3.3" fill="none"/><text x="27" y="33" fill="#e0f7ec" font-size="15">'+(hz>0?hz+' Hz':'请核对频率')+'</text><text x="310" y="174" text-anchor="end" font-size="12" fill="#b4cecf">时间 / 秒</text></svg>'
  caption='定时灯目标示意  ·  选型后核对实际偏差'
 }else if(mode==='mcu'){
  let a=catalog.find(x=>x.id===val('board'))
  if(!a)return
  view='<strong>'+esc(a.id)+'</strong><h3>'+esc(a.name)+'</h3><p>'+esc(a.chip)+'</p>'
  caption=a.layers+' 层   ·   '+a.size_mm.join(' × ')+' mm'
 }else if(mode==='signal'){
  let s=val('wish').split(/[；;、\n]/).map(v=>v.trim()).filter(Boolean)
  view=s.slice(0,4).map((v,i)=>'<p>0'+(i+1)+'  ━  '+esc(v.slice(0,25))+'</p>').join('')
  caption=val('width')+' × '+(val('height')||'自动')+' mm  ·  '+(val('inputSide')==='right'?'右':'左')+'侧输入  ·  双层共地'
 }else{
  view='<p>✓　板框和器件位置</p><p>✓　原有网络与铜线</p><p>✓　封装和自定义属性</p>'
  caption='附加锁定   '+(val('locks')||'暂未指定')
 }
 $('liveView').innerHTML=view;$('pvText').textContent=caption
}
function showCanvas(r){
 if(!r?.ok)return
 const d=r.preview
 if(!d?.width||!d.height||!d.pads?.length)return
 let box=document.createElement('details');box.id='drawing'
 box.innerHTML='<summary>查看布局草图　·　'+esc(d.layers)+' 层　/　'+(d.width*.0254).toFixed(2)+' × '+(d.height*.0254).toFixed(2)+' mm</summary><div id="layerFilter"></div><canvas width="1320" height="760"></canvas><small>按选型坐标绘制，圆点为器件中心。'+(d.tracks.length?'线条为设计中的铜线中心线。':'此方案在生成后查看实际布线。')+'请以嘉立创原生检查为准。</small>'
 const anchor=$('content').querySelector('.tip')
 if(!anchor)return
 anchor.after(box)
 const c=box.querySelector('canvas').getContext('2d'),scale=Math.min(1220/d.width,660/d.height)
 const layers=[...new Set(d.tracks.map(a=>a[0]))].sort((a,b)=>(a===2?100:a)-(b===2?100:b))
 const palette={1:'#f3b36e',2:'#77aaff',15:'#91cd85',16:'#dc94e8',17:'#6ad8df',18:'#faa4a4'}
 $('layerFilter').innerHTML=layers.map(a=>'<label><input type="checkbox" value="'+Number(a)+'" checked><i style="background:'+(palette[a]||'#778899')+'"></i>'+(a===1?'顶层':a===2?'底层':'内层 '+(a-14))+'</label>').join('')
 function paint(){
 const visible=new Set([...document.querySelectorAll('#layerFilter input:checked')].map(a=>Number(a.value)))
 c.resetTransform();c.clearRect(0,0,1320,760)
 c.translate(660-d.width*scale/2,380+d.height*scale/2)
 c.strokeStyle='#70dfc9';c.lineWidth=3;c.strokeRect(0,0,d.width*scale,-d.height*scale)
 for(let [layer,pts] of d.tracks){
  if(!visible.has(layer))continue
  c.strokeStyle=palette[layer]||'#707f8e'
  c.lineWidth=2;c.beginPath()
  for(let [x,y] of pts)c.lineTo(x*scale,-y*scale)
  c.stroke()
 }
 c.font='bold 18px Consolas'
 for(let [ref,x,y] of d.pads){c.fillStyle='#76efd4';c.beginPath();c.arc(x*scale,-y*scale,5,0,Math.PI*2);c.fill();c.fillStyle='white';c.fillText(ref,x*scale+6,-y*scale-7)}
 }
 $('layerFilter').onchange=paint;paint()
}
function inspectOpen(drc=false){
 choose('patch');$('source').focus();$('source').scrollIntoView({block:'center'})
 if(drc)$('drcResult').textContent='粘贴单页工程路径，再点原生 DRC。检查使用临时副本。'
}
async function runDRC(btn){
 const src=val('source')
 if(!src)throw Error('请先填写原生工程路径')
 btn.disabled=true;$('drcResult').textContent='在工程副本中运行嘉立创 PCB 规则检查…'
 try{
  let r=await post('drc',{source:src})
  if(src!==val('source'))return
  $('drcResult').innerHTML='<div class="'+(r.passed?'tip':'warn')+'">'+esc(r.passed?'原生 PCB 规则通过':'未通过，问题数 '+(r.count??'待核对'))+' · '+esc(r.rule||'当前规则')+(r.passed?'':'<br>'+esc(JSON.stringify(r.issues).slice(0,1450)))+'</div>'
 }catch(e){$('drcResult').textContent=e.message}finally{btn.disabled=false}
}
async function pickFile(bom){
 let path=await post('chooseFile',{bom})
 if(!path)return
 let el=$(bom?'bomPath':'source')
 el.value=path;el.dispatchEvent(new Event('input',{bubbles:true}))
 if(bom)await readCost();else await inspect()
}
function drawJob(r){
 const open=!!$('drawing')?.open
 const muted=[...document.querySelectorAll('#layerFilter input:not(:checked)')].map(q=>q.value)

 let elapsed=Math.max(0,Math.floor(Date.now()/1000-r.started))
 let html='<article id="busy"><div class="row"><h2>'+esc(r.message)+'</h2><span class="runtime">'+elapsed+' 秒</span></div><progress></progress>'
 if(!compact)html+='<ol>'+r.events.map(([t,x],i)=>'<li>'+(i<r.events.length-1?'✓ ':'● ')+esc(x)+'　<small>'+t+' 秒</small></li>').join('')+'</ol>'
 $('content').innerHTML=html+'<p>嘉立创操作可能需要数分钟，可收起记录。停止请求会在当前操作完成后的检查点生效。</p><div class="row"><button onclick="compact=!compact;drawJob(state)">'+(compact?'展开记录':'收起记录')+'</button><button onclick="abortJob()" '+(r.cancelled?'disabled':'')+'>停止任务</button></div></article>'
 if(!compact&&lastPlan?.preview){let place=document.createElement('div');place.className='tip';place.hidden=true;$('busy').append(place);showCanvas(lastPlan);if($('drawing')){$('drawing').open=open;for(let q of document.querySelectorAll('#layerFilter input'))if(muted.includes(q.value))q.click()}}
}
async function abortJob(){await post('cancel',{id:state.id});state.cancelled=true;drawJob(state)}
async function costPanel(id){
 openModal('BOM 物料成本','<p>只计算物料。加工、贴片、损耗和运费单独核对。没有报价的行单独标记。</p><div class="row"><input id="bomPath" class="grow" placeholder="粘贴 .xlsx 或 .csv 的完整路径"><button onclick="pickFile(1)">选择文件</button><button onclick="readCost()">读取 BOM</button></div><div id="quote"></div><p class="warn" id="qerr" hidden></p>')
 if(id)await readCost(id)
}
async function readCost(id){
 let box=$('quote');box.textContent='正在读取…';$('qerr').hidden=true
 try{
  let data=await post(id?'bom':'bomload',id?{id}:{source:val('bomPath')});costRows=data.rows
  box.innerHTML='<div class="grid"><label>生产数量 / 块<input type="number" id="qty" min="1" value="1"></label><label>整批预算 / 元<input type="number" id="maxcost" min="0" placeholder="可选"></label></div><p>'+data.warnings.map(esc).join(' · ')+'</p><div class="scroll"><table><thead><tr><th>位号</th><th>参数及料号</th><th>每板数量</th><th>单价 / 元</th></tr></thead><tbody>'+costRows.map((v,i)=>'<tr><td>'+esc(v.ref)+'</td><td>'+esc(v.value||v.part)+'<br><small>'+esc(v.code||'')+'</small></td><td>'+esc(v.qty)+'</td><td><input type="number" min="0" step="0.000001" class="cost" aria-label="'+esc(v.ref)+' 单价" placeholder="待询价" value="'+esc(v.price)+'"></td></tr>').join('')+'</tbody></table></div><div id="sum" class="tip"></div><button class="primary" onclick="saveCost()">另存核算表</button><p id="saved"></p>'
  box.oninput=calc;calc()
 }catch(e){box.textContent=e.message}
}
function calc(){
 let t=0,n=0
 document.querySelectorAll('.cost').forEach((b,i)=>{costRows[i].price=b.value;if(b.value===''||Number(b.value)<0)n++;else t+=Number(b.value)*costRows[i].qty})
 t*=Number(val('qty'));let over=val('maxcost')!==''&&t>Number(val('maxcost'))
 $('sum').className=over?'warn':'tip';$('sum').textContent='已报价小计 ¥ '+t.toFixed(2)+'　·　'+n+' 行待询价'+(over?'　·　超出整批预算':'');$('saved').textContent=''
}
async function saveCost(){
 calc();try{let r=await post('bomexport',{rows:costRows,boards:val('qty'),budget:val('maxcost')});$('saved').textContent='已导出 '+r.path}
 catch(e){$('saved').textContent=e.message}
}
