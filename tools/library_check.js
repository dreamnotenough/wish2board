const sys = await eda.lib_LibrariesList.getSystemLibraryUuid();
async function searchByName(name) {
  try {
    const items = await eda.lib_Device.search(name, sys, undefined, undefined, 5, 1);
    return (items || []).map(function (d) { return { name: d.name || d.title, lcsc: d.supplierPart || d.lcsc || d.manufacturerId || null }; });
  } catch (e) { return { error: e.message }; }
}
const out = [];
for (const p of __args.parts) {
  const row = { id: p.id, value: p.value, authored: !!p.authored };
  if (p.ic) { row.kind = 'device'; row.name = p.ic; row.hits = await searchByName(p.ic); row.found = Array.isArray(row.hits) && row.hits.length > 0; }
  else if (p.footprint) { row.kind = 'footprint'; row.name = p.footprint; row.found = null; }
  else { row.kind = 'inline'; row.name = null; row.found = false; }
  out.push(row);
}
return { total: out.length,
  devices: out.filter(function (r) { return r.kind === 'device'; }).length,
  footprints: out.filter(function (r) { return r.kind === 'footprint'; }).length,
  inline: out.filter(function (r) { return r.kind === 'inline'; }).map(function (r) { return r.id; }),
  rows: out };
