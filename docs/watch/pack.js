'use strict';
// ZIP 使用不压缩存储，文件名为 UTF-8。原生工程数据始终留在本机。
const encoder = new TextEncoder();
const bytesOf = text => encoder.encode(text);
function saveBlob(blob, name) {
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
}
function zipFiles(files) {
  const data = [], directory = [];
  const table = Uint32Array.from({length:256}, (_, x) => {
    for (let i=0; i<8; i++) x = (x >>> 1) ^ ((x & 1) ? 0xedb88320 : 0);
    return x >>> 0;
  });
  function header(...values) {
    const bytes = new Uint8Array(values.reduce((n,v) => n + (Array.isArray(v) ? 4 : 2), 0));
    const view = new DataView(bytes.buffer);
    let i=0;
    for (const v of values) {
      if (Array.isArray(v)) {view.setUint32(i,v[0],true); i+=4;}
      else {view.setUint16(i,v,true); i+=2;}
    }
    return bytes;
  }
  let pos=0, size=0;
  for (const [name, bytes] of files) {
    const filename = bytesOf(name);
    let crc = 0xffffffff;
    for (const b of bytes) crc = table[(crc^b)&255] ^ (crc>>>8);
    const shared = [20,2048,0,0,33,[crc^0xffffffff],[bytes.length],[bytes.length],filename.length,0];
    const local = header([0x04034b50],...shared);
    const central = header([0x02014b50],20,...shared,0,0,0,[0],[pos]);
    data.push(local,filename,bytes);
    directory.push(central,filename);
    pos += local.length+filename.length+bytes.length;
    size += central.length+filename.length;
  }
  return new Blob([...data,...directory,header([0x06054b50],0,0,files.length,files.length,[size],[pos],0)],{type:'application/zip'});
}
async function hashOf(bytes) {
  const digest = await crypto.subtle.digest('SHA-256',bytes);
  return Array.from(new Uint8Array(digest),b => b.toString(16).padStart(2,'0')).join('');
}
async function exportBoard(template, plan) {
  const files = [], checked = {};
  for (const file of template.files) {
    if (await hashOf(bytesOf(file.text)) !== file.hash) throw Error('原工程数据不一致');
    let output = file.text;
    if (file.edits) {
      const rows = file.text.split(/(?<=\n)/);
      for (const change of plan.changes) {
        for (const [index, row] of file.edits[change]) rows[index] = row;
      }
      output = rows.join('');
    }
    const data = bytesOf(output);
    const expected = file.edits ? file.expected[plan.r + '/' + plan.c] : file.hash;
    const sha = await hashOf(data);
    if (sha !== expected) throw Error('改动超出授权字段');
    files.push([file.name,data]);
    checked[file.name] = sha;
  }
  const summary = {
    '原工程':'许愿台示例 A','锁定项':plan.locks,'改值':plan.changes,
    '目标频率Hz':plan.hz,'标称频率Hz':plan.f,'高电平占空比':plan.duty,
    '文件校验值SHA256':checked,'验证范围':'仅对照经离线复核的工程记录，未运行客户端规则检查，未生成制造文件。'
  };
  files.push(['改版记录.json',bytesOf(JSON.stringify(summary,null,2))]);
  return zipFiles(files);
}
