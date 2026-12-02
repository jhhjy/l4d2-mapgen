import { readFileSync, writeFileSync } from "node:fs";
const b = readFileSync("D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/maps/c1m1_hotel.bsp");
const L = 12;
const lump = (i) => ({ ofs: b.readUInt32LE(L + i * 16), len: b.readUInt32LE(L + i * 16 + 4) });
const pl = lump(1), tex = lump(2), ti = lump(6), str = lump(43), stab = lump(44), br = lump(18), bs = lump(19);
const planeCount = pl.len / 20, texCount = tex.len / 32, tiCount = ti.len / 72;
function plane(i) {
  const o = pl.ofs + i * 20;
  return { n: [b.readFloatLE(o), b.readFloatLE(o + 4), b.readFloatLE(o + 8)], d: b.readFloatLE(o + 12) };
}
const names = [];
for (let i = 0; i < texCount; i++) {
  const off = b.readUInt32LE(stab.ofs + i * 4);
  let e = str.ofs + off;
  while (b[e] !== 0) e++;
  names.push(b.subarray(str.ofs + off, e).toString("latin1"));
}
function texNameOf(texinfo) {
  const o = ti.ofs + texinfo * 72;
  const idx = b.readInt32LE(o + 68);
  return names[idx] || "TOOLS/TOOLSNODRAW";
}
function solve3(a, b2, c) {
  const det = (m) => m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0]) + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]);
  const D = det([a.n, b2.n, c.n]);
  if (Math.abs(D) < 1e-6) return null;
  const x = det([[a.d, a.n[1], a.n[2]], [b2.d, b2.n[1], b2.n[2]], [c.d, c.n[1], c.n[2]]]) / D;
  const y = det([[a.n[0], a.d, a.n[2]], [b2.n[0], b2.d, b2.n[2]], [c.n[0], c.d, c.n[2]]]) / D;
  const z = det([[a.n[0], a.n[1], a.d], [b2.n[0], b2.n[1], b2.d], [c.n[0], c.n[1], c.d]]) / D;
  return [x, y, z];
}
const ox = 2168, oy = 5812.5, oz = 2460; // func_elevator origin
const region = { x0: 2000, x1: 2360, y0: 5600, y1: 6000, z0: 2200, z1: 2700 };
const brushesOut = [];
for (let i = 1; i < br.len / 12; i++) {
  const bo = br.ofs + i * 12;
  const first = b.readInt32LE(bo), num = b.readInt32LE(bo + 4);
  if (num < 4 || num > 16) continue;
  const sides = [];
  for (let s = 0; s < num; s++) {
    const so = bs.ofs + (first + s) * 8;
    const pn = b.readUInt16LE(so), tix = b.readUInt16LE(so + 2);
    if (pn >= planeCount) continue;
    sides.push({ p: plane(pn), mat: texNameOf(tix) });
  }
  if (sides.length < 4) continue;
  const pts = [];
  for (let a = 0; a < sides.length; a++) for (let c = a + 1; c < sides.length; c++) for (let d = c + 1; d < sides.length; d++) {
    const p = solve3(sides[a].p, sides[c].p, sides[d].p);
    if (!p) continue;
    if (sides.every((s) => s.p.n[0] * p[0] + s.p.n[1] * p[1] + s.p.n[2] * p[2] - s.p.d <= 0.05)) pts.push(p);
  }
  if (pts.length < 4) continue;
  const xe = pts.map((p) => p[0] + ox), ye = pts.map((p) => p[1] + oy), ze = pts.map((p) => p[2] + oz);
  const bb = { x0: Math.min(...xe), x1: Math.max(...xe), y0: Math.min(...ye), y1: Math.max(...ye), z0: Math.min(...ze), z1: Math.max(...ze) };
  const cx = (bb.x0 + bb.x1) / 2, cy = (bb.y0 + bb.y1) / 2, cz = (bb.z0 + bb.z1) / 2;
  if (cx < region.x0 || cx > region.x1 || cy < region.y0 || cy > region.y1 || cz < region.z0 || cz > region.z1) continue;
  // 用中心点判断在电梯附近（排除同区域其他楼板）
  brushesOut.push({ sides, pts: pts.map((p) => [p[0] + ox, p[1] + oy, p[2] + oz]), bb });
}
const lines = ["versioninfo", "{", '\t"editorversion" "400"', '\t"editorbuild" "8860"', '\t"mapversion" "1"', '\t"formatversion" "100"', '\t"prefab" "0"', "}", "visgroups", "{", "}", "viewsettings", "{", '\t"bSnapToGrid" "1"', '\t"bShowGrid" "1"', '\t"bShowLogicalGrid" "0"', '\t"nGridSpacing" "128"', '\t"bShow3DGrid" "0"', "}", "world", "{", '\t"id" "1"', '\t"classname" "worldspawn"', '\t"skyname" "sky_l4d_c1_1_hdr"', '\t"maxpropscreenwidth" "-1"', "}"];
lines.push("entity", "{", '\t"id" "2"', '\t"classname" "func_elevator"', '\t"targetname" "elevator_1"', '\t"top" "2168 5848 2464"', '\t"bottom" "2168 5848 1184"', '\t"speed" "55"', "}");
let sid = 10;
for (const br of brushesOut) {
  lines.push("solid", "{", `\t"id" "${sid++}"`);
  for (const s of br.sides) {
    const cand = br.pts.filter((p) => Math.abs(s.p.n[0] * (p[0] - ox) + s.p.n[1] * (p[1] - oy) + s.p.n[2] * (p[2] - oz) - s.p.d) < 0.2);
    if (cand.length < 3) continue;
    const [A, B, C] = cand;
    lines.push("\tside", "\t{", `\t\t"id" "${sid++}"`, `\t\t"plane" "(${A.join(" ")}) (${B.join(" ")}) (${C.join(" ")})"`, `\t\t"material" "${s.mat}"`, '\t\t"uaxis" "[1 0 0 0] 0.25"', '\t\t"vaxis" "[0 -1 0 0] 0.25"', '\t\t"rotation" "0"', '\t\t"lightmapscale" "16"', '\t\t"smoothing_groups" "0"', "\t}");
  }
  lines.push("}");
}
writeFileSync("reports/c1m1_elevator_prefab.vmf", lines.join("\n"), "utf8");
console.log("brushes", brushesOut.length, "bytes", lines.join("\n").length);
