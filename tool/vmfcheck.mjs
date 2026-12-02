// tool/vmfcheck.mjs —— VMF 几何自检：找出"内外翻转/退化"的笔刷
//
// 判据（与 vbsp 一致）：
//   每个面由三点定义，法线 n = cross(p2-p1, p3-p1) 指向笔刷**内部**；
//   因此对笔刷的任意顶点 v 都应满足 dot(n, v - p1) >= 0（在平面内侧或面上）。
//   若出现顶点在平面外侧，说明该面绕反了 → vbsp 会出现
//   "FindPortalSide: Couldn't find a good match..." / "no visible sides" / 泄漏。
//
// 用法：node tool/vmfcheck.mjs maps/xxx.vmf [--max 20]

import { readFileSync } from "node:fs";

const file = process.argv[2];
const maxShow = Number((process.argv.find((a) => a.startsWith("--max")) ? process.argv[process.argv.indexOf("--max") + 1] : 20));
if (!file) { console.error("用法：node tool/vmfcheck.mjs maps/xxx.vmf"); process.exit(2); }

const text = readFileSync(file, "utf8");
const lines = text.split(/\r?\n/);

// 收集 solid 块
const solids = [];
let cur = null, depth = 0;
for (const raw of lines) {
  const line = raw.trim();
  if (/^solid$/.test(line)) { cur = { id: null, sides: [] }; depth = 0; continue; }
  if (!cur) continue;
  if (/^side$/.test(line)) { cur._side = {}; continue; }
  if (cur._side !== undefined && /^"plane" "(.*)"$/.test(line)) {
    const m = line.match(/^"plane" "\((.*?)\) \((.*?)\) \((.*?)\)"$/);
    if (m) {
      const pt = (s) => s.trim().split(/\s+/).map(Number);
      cur._side.plane = [pt(m[1]), pt(m[2]), pt(m[3])];
      cur.sides.push(cur._side);
      cur._side = undefined;
    }
    continue;
  }
  const idm = line.match(/^"id" "(\d+)"$/);
  if (idm && cur.id === null) cur.id = idm[1];
}

let firstId = null;
// 重新按块解析（上面简化了嵌套，这里用括号配对更稳）
const solids2 = [];
{
  const stack = [];
  let cur2 = null;
  for (const raw of lines) {
    const line = raw.trim();
    if (line === "solid") { cur2 = { id: null, sides: [], faces: [] }; stack.push("solid"); continue; }
    if (!cur2) continue;
    if (line === "side") { stack.push("side"); cur2._p = []; continue; }
    if (line === "}") {
      const top = stack.pop();
      if (top === "side") { if (cur2._p.length === 3) cur2.faces.push(cur2._p); cur2._p = []; continue; }
      if (top === "solid") { if (cur2.faces.length) solids2.push(cur2); cur2 = null; continue; }
      continue;
    }
    const pm = line.match(/^"plane" "\((.*?)\) \((.*?)\) \((.*?)\)"$/);
    if (pm && cur2._p) {
      const pt = (s) => s.trim().split(/\s+/).map(Number);
      cur2._p = [pt(pm[1]), pt(pm[2]), pt(pm[3])];
      continue;
    }
    const idm = line.match(/^"id" "(\d+)"$/);
    if (idm && cur2.id === null) cur2.id = idm[1];
  }
}

const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

let bad = 0, degenerate = 0;
const samples = [];
for (const s of solids2) {
  const verts = [];
  for (const f of s.faces) for (const v of f) verts.push(v);
  let ok = true, why = "";
  for (const f of s.faces) {
    const n = cross(sub(f[1], f[0]), sub(f[2], f[0]));
    const len = Math.hypot(n[0], n[1], n[2]);
    if (len < 1e-6) { degenerate++; continue; }
    const nn = [n[0] / len, n[1] / len, n[2] / len];
    for (const v of verts) {
      const d = dot(nn, sub(v, f[0]));
      if (d < -0.05) { ok = false; why = `顶点在面外侧 d=${d.toFixed(2)}`; break; }
    }
    if (!ok) break;
  }
  if (!ok) {
    bad++;
    if (samples.length < maxShow) samples.push({ id: s.id, faces: s.faces.length, why, verts: verts.length });
    if (!firstId) firstId = s.id;
  }
}

console.log(`笔刷总数: ${solids2.length}`);
console.log(`几何不合法: ${bad}`);
console.log(`退化面: ${degenerate}`);
if (bad) {
  console.log("\n示例：");
  for (const s of samples) console.log(`  brush id=${s.id} 面数=${s.faces} 顶点=${s.verts} → ${s.why}`);
  process.exit(1);
} else {
  console.log("✅ 所有笔刷内外朝向正确");
}
