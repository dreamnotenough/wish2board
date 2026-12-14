// 从构建器实际生成的符号读取引脚热点。
const P=require((process.env.EASYEDA_SKILL||'D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts')+'/lib/parts.js')
const a=JSON.parse(require('fs').readFileSync(0,'utf8'))
const loc={}
for(const [name,s] of Object.entries(a)){
 const rows=P.buildInlineSymbolEntry(s,{ownerUuid:'',client:'',ms:1}).symbolDoc
 const pins={},numbers={}
 for (const l of rows) {
  let [h,b]=l.split('||')
  h=JSON.parse(h);b=JSON.parse(b.slice(0,-1))
  if(h.type==='PIN')pins[h.id]=[b.x,b.y]
  if(h.type==='ATTR'&&b.key==='Pin Number')numbers[b.parentId]=b.value
 }
 loc[name]=Object.fromEntries(Object.keys(pins).map((id,j)=>[numbers[id]||String(j+1),pins[id]]))
}
console.log(JSON.stringify(loc))
