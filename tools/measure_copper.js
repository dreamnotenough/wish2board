#!/usr/bin/env node
'use strict';
/**
 * measure_copper.js — 量每块板每层真实铜皮覆盖率（铺铜/填充多边形，按板框裁剪）
 *
 *   node tools/measure_copper.js --dir cases/A/out [--dir ...] [--step 2] [--json]
 *
 * 用法：从一个或多个 --dir 指向 easyeda-eprj3 工程目录，读取其中的 .epcb2，
 * 用 skill 的 pcbGeometry() 解析 POUR/FILL/POLY 区域，把顶层(layer 1)和底层(layer 2)
 * 的多边形按 board outline 裁剪后栅格化，求并集面积，输出「铜面积 / 板面积 / 覆盖率」。
 * 只用于评估铺铜质量，不写任何文件。
 */
const path = require('path');
const SKILL = process.env.EASYEDA_SKILL || 'D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts';
const E = require(path.join(SKILL, 'lib/eprj3'));
const { pcbGeometry } = require(path.join(SKILL, 'lib/drc'));

function argv() {
  const out = { dirs: [], step: 2, json: false };
  const a = process.argv.slice(2);
  for (let i = 0; i < a.length; i++) {
    if (a[i] === '--dir') out.dirs.push(a[++i]);
    else if (a[i] === '--step') out.step = Number(a[++i]) || 2;
    else if (a[i] === '--json') out.json = true;
  }
  return out;
}

const inPoly = (x, y, pts) => {
  let c = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const xi = pts[i][0], yi = pts[i][1], xj = pts[j][0], yj = pts[j][1];
    if (((yi > y) !== (yj > y)) && (x < (xj - xi) * (y - yi) / ((yj - yi) || 1e-9) + xi)) c = !c;
  }
  return c;
};

function measure(dir, stepMil) {
  const project = E.Project.load(path.resolve(dir));
  const pcbs = Object.values(project.profile.pcbs);
  if (!pcbs.length) return { dir, error: 'no pcb' };
  const pcb = pcbs[0];
  const file = project.pcbFile(pcb);
  const g = pcbGeometry(file);
  const bb = g.outline;
  if (!bb) return { dir, error: 'no outline' };
  const MINX=bb.x1!==undefined?bb.x1:bb.minX, MAXX=bb.x2!==undefined?bb.x2:bb.maxX, MINY=bb.y1!==undefined?bb.y1:bb.minY, MAXY=bb.y2!==undefined?bb.y2:bb.maxY;
  const W = MAXX - MINX, H = MAXY - MINY;
  const nx = Math.ceil(W / stepMil), ny = Math.ceil(H / stepMil);
  const board = new Uint8Array(nx * ny);
  const outlinePts = g.outlinePts;
  for (let j = 0; j < ny; j++) {
    const y = MINY + (j + 0.5) * stepMil;
    for (let i = 0; i < nx; i++) {
      const x = MINX + (i + 0.5) * stepMil;
      const opt2 = outlinePts ? outlinePts.map(q => Array.isArray(q) ? q : [q.x, q.y]) : null;
      if (opt2 ? inPoly(x, y, opt2) : (x > MINX && x < MAXX && y > MINY && y < MAXY)) board[j * nx + i] = 1;
    }
  }
  const res = { board: path.basename(path.dirname(dir)) + '/' + path.basename(dir), pcb: pcb.title || 'PCB', boardAreaMil2: 0, layers: {} };
  let boardCount = 0;
  for (let k = 0; k < board.length; k++) if (board[k]) boardCount++;
  res.boardAreaMil2 = boardCount * stepMil * stepMil;
  for (const layerId of [1, 2]) {
    const regs = g.regions.filter(r => (r.layer || 1) === layerId);
    const mask = new Uint8Array(nx * ny);
    for (const r of regs) {
      // 优化：先算每个区域 bbox，只栅格化该区域
      let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
      const pts2 = r.pts.map(q => Array.isArray(q) ? q : [q.x, q.y]);
      for (const p of pts2) { if (p[0] < minX) minX = p[0]; if (p[0] > maxX) maxX = p[0]; if (p[1] < minY) minY = p[1]; if (p[1] > maxY) maxY = p[1]; }
      const i0 = Math.max(0, Math.floor((minX - MINX) / stepMil));
      const i1 = Math.min(nx - 1, Math.ceil((maxX - MINX) / stepMil));
      const j0 = Math.max(0, Math.floor((minY - MINY) / stepMil));
      const j1 = Math.min(ny - 1, Math.ceil((maxY - MINY) / stepMil));
      for (let j = j0; j <= j1; j++) {
        const y = MINY + (j + 0.5) * stepMil;
        for (let i = i0; i <= i1; i++) {
          const x = MINX + (i + 0.5) * stepMil;
          if (inPoly(x, y, pts2)) mask[j * nx + i] = 1;
        }
      }
    }
    let cu = 0;
    for (let k = 0; k < mask.length; k++) if (mask[k] && board[k]) cu++;
    const sx = stepMil / 39.3700787; // mil → mm
    res.layers['L' + layerId] = {
      regions: regs.length,
      copperMm2: Math.round(cu * sx * sx * 100) / 100,
      boardMm2: Math.round(res.boardAreaMil2 * sx * sx * 100) / 100,
      coveragePct: boardCount ? Math.round((cu / boardCount) * 1000) / 10 : 0
    };
  }
  return res;
}

function main() {
  const o = argv();
  if (!o.dirs.length) {
    console.error('usage: node tools/measure_copper.js --dir cases/A/out [--step 2] [--json]');
    process.exit(2);
  }
  const rows = [];
  for (const d of o.dirs) {
    try { rows.push(measure(d, o.step)); } catch (e) { rows.push({ dir: d, error: String(e && e.message || e) }); }
  }
  if (o.json) { console.log(JSON.stringify(rows, null, 2)); return; }
  console.log('板子\t顶层覆盖\t底层覆盖\t顶层铜 mm²\t底层铜 mm²\t区域数');
  for (const r of rows) {
    if (r.error) { console.log(`${path.basename(path.dirname(r.dir))}\tERR ${r.error}`); continue; }
    const a = r.layers.L1, b = r.layers.L2;
    console.log(`${r.board}\t${a.coveragePct}%\t${b.coveragePct}%\t${a.copperMm2}\t${b.copperMm2}\t${a.regions}/${b.regions}`);
  }
}

main();
