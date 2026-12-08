const sleep = ms => new Promise(r => setTimeout(r, ms));
let last;
for (let i = 0; i < 6; i++) {
  try { const r = await eda.lib_Device.search('TYPE-C-31-M-12', undefined, undefined, 5);
    return { ok: true, try: i, rows: (r||[]).slice(0,5).map(x => ({ name: x.name, uuid: x.uuid, fp: x.footprintName || null })) };
  } catch (e) { last = String(e).slice(0, 90); await sleep(2500); }
}
return { ok: false, last };
