// raycast_vmf.mjs —— 从机位沿视线方向在 VMF 里做射线求交，报出最近的实心块
// 目的：把"画面里那块黑东西到底是什么"从猜测变成可验证的事实。
// 用法：node raycast_vmf.mjs <vmf> <x> <y> <z> <yawDeg> <pitchDeg> [horizOffsetDeg] [vertOffsetDeg]
// 说明：按 solid 的顶点包围盒求交（boxes 近似），会跳过 skybox / nodraw / trigger 材质。
import { readFileSync } from "fs";

const [vmfPath, X, Y, Z, YAW, PITCH, OFFH = "0", OFFV = "0"] = process.argv.slice(2);
const text = readFileSync(vmfPath, "utf8");
const lines = text.split("\n");

// —— 切 solid：按花括号配平（起始行必须判断 buf.length>1，否则首行就闭合）——
function solids(text) {
  const out = [];
  const ls = text.split("\n");
  let i = 0;
  while (i < ls.length) {
    if (ls[i].trim() === "solid") {
      let depth = 0, j = i; const buf = [];
      for (; j < ls.length; j++) {
        buf.push(ls[j]);
        depth += (ls[j].match(/{/g) || []).length;
        depth -= (ls[j].match(/}/g) || []).length;
        if (depth === 0 && buf.length > 1) { j++; break; }
      }
      out.push(buf.join("\n"));
      i = j; continue;
    }
    i++;
  }
  return out;
}
const SOLIDS = solids(text);

const parseBox = (s) => {
  const P = /\(([-\d.eE+]+) ([-\d.eE+]+) ([-\d.eE+]+)\)/g;
  let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9, m;
  while ((m = P.exec(s))) {
    const x = +m[1], y = +m[2], z = +m[3];
    x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
    z0 = Math.min(z0, z); z1 = Math.max(z1, z);
  }
  const mats = {};
  for (const mm of s.matchAll(/"material"\s+"([^"]+)"/g)) mats[mm[1]] = (mats[mm[1]] || 0) + 1;
  const id = (s.match(/"id"\s+"(\d+)"/) || [])[1] || "?";
  return { x0, y0, z0, x1, y1, z1, mats, id, s };
};

const SKIP = /skybox|nodraw|toolsblack|invisible/i;
const boxes = SOLIDS.map(parseBox).filter((b) => b.x0 < 1e8 && !Object.keys(b.mats).some((k) => SKIP.test(k)));

const rad = (d) => (d * Math.PI) / 180;
const dirOf = (yaw, pitch) => {
  const cp = Math.cos(rad(pitch));
  return [cp * Math.cos(rad(yaw)), cp * Math.sin(rad(yaw)), -Math.sin(rad(pitch))];
};

// 屏幕偏移：按 90° 水平 FOV / 16:9 换算成角度偏移
const hfovHalf = Math.tan(rad(90) / 2);
const offH = Math.atan(Number(OFFH) * hfovHalf);
const vfovHalfTan = hfovHalf * (720 / 1280);
const offV = Math.atan(Number(OFFV) * vfovHalfTan);
const d = dirOf(Number(YAW) + (offH * 180) / Math.PI, Number(PITCH) + (offV * 180) / Math.PI);

// 射线与 AABB 求交（slab 法）
function hitBox(o, dd, b) {
  let t0 = 0, t1 = 1e9;
  for (let a = 0; a < 3; a++) {
    const oo = o[a], v = dd[a];
    const lo = [b.x0, b.y0, b.z0][a], hi = [b.x1, b.y1, b.z1][a];
    if (Math.abs(v) < 1e-9) { if (oo < lo || oo > hi) return null; continue; }
    let ta = (lo - oo) / v, tb = (hi - oo) / v;
    if (ta > tb) [ta, tb] = [tb, ta];
    t0 = Math.max(t0, ta); t1 = Math.min(t1, tb);
    if (t0 > t1) return null;
  }
  return t0 > 0 ? t0 : null;
}

const o = [Number(X), Number(Y), Number(Z)];
const hits = [];
for (const b of boxes) {
  const t = hitBox(o, d, b);
  if (t !== null) hits.push({ t, b });
}
hits.sort((p, q) => p.t - q.t);
console.log(`射线 origin=(${X},${Y},${Z}) yaw=${YAW} pitch=${PITCH} off=(${OFFH},${OFFV}) dir=(${d.map((v) => v.toFixed(3)).join(",")})`);
console.log(`命中 ${hits.length} 块，前 6：`);
for (const h of hits.slice(0, 6)) {
  const b = h.b;
  console.log(`  t=${h.t.toFixed(1)}  hit=(${(o[0] + d[0] * h.t).toFixed(0)},${(o[1] + d[1] * h.t).toFixed(0)},${(o[2] + d[2] * h.t).toFixed(0)})`);
  console.log(`     id=${b.id}  box=(${b.x0.toFixed(0)},${b.y0.toFixed(0)},${b.z0.toFixed(0)})~(${b.x1.toFixed(0)},${b.y1.toFixed(0)},${b.z1.toFixed(0)})  尺寸=${(b.x1 - b.x0).toFixed(0)}×${(b.y1 - b.y0).toFixed(0)}×${(b.z1 - b.z0).toFixed(0)}`);
  console.log(`     材质：${JSON.stringify(b.mats)}`);
}
