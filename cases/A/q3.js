const out = { has: typeof eda.lib_Device };
if (typeof eda.lib_Device?.search === 'function') {
  try { const r = await eda.lib_Device.search('TYPE-C-31-M-12', undefined, undefined, 5);
    out.search = (r||[]).slice(0,5).map(x => ({name:x.name, uuid:x.uuid, fp:x.footprintName||x.footprint||null}));
  } catch(e) { out.err1 = String(e).slice(0,120); }
}
if (typeof eda.lib_Footprint?.search === 'function') {
  try { const r2 = await eda.lib_Footprint.search('TYPE-C-31-M-12', undefined, undefined, 5);
    out.fp = (r2||[]).slice(0,5).map(x => ({name:x.name, uuid:x.uuid}));
  } catch(e) { out.err2 = String(e).slice(0,120); }
}
return out;
