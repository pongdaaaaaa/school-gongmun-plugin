#!/usr/bin/env node
// 한글이 없는 PC(맥 등)에서 작업본을 rhwp(@rhwp/core, MIT)로 그린다.
// kordoc 근사 그림은 쪽 나눔을 무시해 붙임을 본문 위에 겹쳐 그리고 쪽수가 틀렸다. rhwp는 쪽 나눔·표를 실제에 가깝게 그린다.
// 사용: node rhwp-render.mjs <작업본.hwpx> <rhwp가 깔린 폴더>
// 출력(JSON 한 줄): {"pages":[{"w","h","svg","lines":[{"text","x","y","w","h"}]}]}  (x·y·w·h는 쪽 크기에 대한 비율)
import fs from "fs";
import path from "path";
import { pathToFileURL } from "url";

const [src, home] = process.argv.slice(2);
const base = path.join(home, "node_modules", "@rhwp", "core");
const m = await import(pathToFileURL(path.join(base, "rhwp.js")).href);
await m.default({ module_or_path: fs.readFileSync(path.join(base, "rhwp_bg.wasm")) });
const doc = new m.HwpDocument(new Uint8Array(fs.readFileSync(src)));
const n = doc.pageCount();
const unesc = s => s.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&amp;/g, "&");
const pages = [];
for (let i = 0; i < n; i++) {
  let svg = doc.renderPageSvg(i);
  const sw = parseFloat((svg.match(/<svg[^>]*\swidth="([\d.]+)/) || [])[1]) || 793.7;
  const sh = parseFloat((svg.match(/<svg[^>]*\sheight="([\d.]+)/) || [])[1]) || 1122.5;
  // 글자마다 붙은 긴 font-family를 class 하나로 묶어 크기를 1/5 정도로
  const fams = new Map();
  svg = svg.replace(/ font-family="([^"]*)"/g, (_, f) => { if (!fams.has(f)) fams.set(f, "f" + fams.size); return ` class="${fams.get(f)}"`; });
  const style = "<style>" + [...fams].map(([f, c]) => `.${c}{font-family:${unesc(f)}}`).join("") + "</style>";
  svg = svg.replace(/(<svg[^>]*>)/, `$1${style}`);
  // 글자 → 줄 (같은 높이에서 이어진 글자들. 표의 다른 칸은 틈으로 나눈다)
  const gl = [];
  for (const g of svg.matchAll(/<text ([^>]*)>([^<]*)<\/text>/g)) {
    const a = g[1], ch = unesc(g[2]);
    const num = k => { const v = a.match(new RegExp(`\\b${k}="([-\\d.]+)"`)); return v ? parseFloat(v[1]) : null; };
    let x = num("x"), y = num("y"), sx = 1;
    const fs_ = num("font-size") || 12, tl = num("textLength");
    const tr = a.match(/transform="translate\(([-\d.]+)[ ,]+([-\d.]+)\)(?:\s*scale\(([-\d.]+))?/);   // 장평을 줄인 글자: translate(x,y) scale(sx,1)
    if (tr) { x = (x || 0) + parseFloat(tr[1]); y = (y || 0) + parseFloat(tr[2]); sx = tr[3] ? parseFloat(tr[3]) : 1; }
    if (x === null || y === null || !ch) continue;
    gl.push({ x, y, fs: fs_, w: (tl !== null ? tl : (/[\u0000-ɏ]/.test(ch) ? fs_ * 0.55 : fs_)) * sx, ch });
  }
  gl.sort((p, q) => Math.abs(p.y - q.y) < 0.6 ? p.x - q.x : p.y - q.y);
  const lines = [];
  let cur = null;
  for (const g of gl) {
    const gap = cur ? g.x - cur.x1 : 0;
    if (cur && Math.abs(g.y - cur.y) < 0.6 && gap < cur.fs * 1.6 && gap > -cur.fs) {
      if (gap > cur.fs * 0.2) cur.text += " ";
      cur.text += g.ch; cur.x1 = Math.max(cur.x1, g.x + g.w); cur.fs = Math.max(cur.fs, g.fs);
    } else {
      if (cur) lines.push(cur);
      cur = { x0: g.x, x1: g.x + g.w, y: g.y, fs: g.fs, text: g.ch };
    }
  }
  if (cur) lines.push(cur);
  pages.push({
    w: sw, h: sh, svg,
    lines: lines.filter(l => l.text.trim()).map(l => ({
      text: l.text, x: l.x0 / sw, y: (l.y - l.fs * 0.88) / sh, w: (l.x1 - l.x0) / sw, h: (l.fs * 1.12) / sh,
    })),
  });
}
process.stdout.write(JSON.stringify({ pages }));
