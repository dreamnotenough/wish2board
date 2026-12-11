#!/usr/bin/env node
'use strict';
/**
 * epcb_pads.js — dump pad geometry from a PCB document with the SAME parser the
 * DRC uses (scripts/lib/drc.js → pcbGeometry). No EDA client needed.
 *
 *   node tools/epcb_pads.js --epcb cases/A/out/pcb/PCB1.epcb2 --out build/A/pads.json
 *
 * Output matches tools/dump_pads.js so tools/widen_traces.py can consume either:
 *   { "value": { "padCount": n, "pads": [ {id,net,layer,x,y,hole,pad:[type,w,h,angle]} ] } }
 */
const fs = require('fs');
const path = require('path');

const SKILL = process.env.EASYEDA_SKILL || 'D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts';
const { pcbGeometry } = require(path.join(SKILL, 'lib', 'drc.js'));

function arg(name, def) {
  const i = process.argv.indexOf(`--${name}`);
  return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : def;
}

const src = arg('epcb');
if (!src) {
  console.error('usage: node tools/epcb_pads.js --epcb <PCB.epcb2> [--out pads.json]');
  process.exit(2);
}
const geo = pcbGeometry(path.resolve(src));
const pads = geo.pads.map((p) => ({
  id: `${p.ref}${p.num}`,
  ref: p.ref,
  num: p.num,
  net: p.net,
  layer: p.layer,
  x: Math.round(p.x * 1000) / 1000,
  y: Math.round(p.y * 1000) / 1000,
  hole: p.hole || null,
  // widen_traces.py 只用宽高做净空箱；lib 里旋转后的包围盒已折算到 w/h
  pad: [p.hole ? 'OVAL' : 'RECT', Math.round(p.w * 1000) / 1000, Math.round(p.h * 1000) / 1000, 0],
}));
const doc = {
  value: {
    padCount: pads.length,
    pads,
    vias: geo.vias.length,
    viaList: geo.vias.map((v) => ({
      net: v.net,
      x: Math.round(v.x * 1000) / 1000,
      y: Math.round(v.y * 1000) / 1000,
      width: v.width,
      hole: v.hole,
    })),
    lines: geo.tracks.length,
    board: geo.outline,
  },
};
const out = arg('out');
if (out) {
  fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
  fs.writeFileSync(out, JSON.stringify(doc, null, 1));
  console.log(`wrote ${out}: ${pads.length} pads, ${geo.tracks.length} lines, ${geo.vias.length} vias`);
} else {
  console.log(JSON.stringify(doc.value.pads.slice(0, 5), null, 1));
}
