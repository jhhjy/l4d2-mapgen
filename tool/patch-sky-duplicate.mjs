// tool/patch-sky-duplicate.mjs —— 第22批 P-15 存量修复：
// 把"保险壳"那层大块天空墙改成 NODRAW（只保留阶梯区域墙一层天空），消除天空重影/z-fighting。
// 判定：solid 所有面都是 TOOLS/TOOLSSKYBOX，且水平跨度≥1000、垂直跨度≥1000（大墙；天花板 zspan≈32 不会命中）。
// 用法：node tool/patch-sky-duplicate.mjs maps/xian_8548.vmf
import { readFileSync, writeFileSync, copyFileSync } from "node:fs";
const vmf = process.argv[2];
if (!vmf) { console.error("用法：node tool/patch-sky-duplicate.mjs <vmf>"); process.exit(2); }
const stamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);
copyFileSync(vmf, `${vmf}.bak-skyfix-${stamp}`);
const lines = readFileSync(vmf, "utf8").split(/\r?\n/);
const out = lines.slice();
let patched = 0, candidates = 0;
for (let i = 0; i < lines.length; i++) {
  if (lines[i].trim() !== "solid") continue;
  let depth = 0, k = i; const pts = []; const matLines = [];
  for (; k < lines.length; k++) {
    const t = lines[k].trim();
    if (t.startsWith('"material"')) matLines.push(k);
    if (t.startsWith('"plane"')) { const m = t.match(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/); if (m) pts.push([+m[1], +m[2], +m[3]]); }
    for (const ch of lines[k]) { if (ch === "{") depth++; else if (ch === "}") depth--; }
    if (k > i && depth <= 0) break;
  }
  i = k;
  if (pts.length < 4 || matLines.length === 0) continue;
  const allSky = matLines.every((ln) => /TOOLSSKYBOX/i.test(lines[ln]));
  if (!allSky) continue;
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
  const sx = Math.max(...xs) - Math.min(...xs), sy = Math.max(...ys) - Math.min(...ys), sz = Math.max(...zs) - Math.min(...zs);
  if (Math.max(sx, sy) >= 1000 && sz >= 1000) {
    candidates++;
    for (const ln of matLines) out[ln] = out[ln].replace(/TOOLSSKYBOX/gi, "TOOLS/TOOLSNODRAW");
    patched++;
  }
}
writeFileSync(vmf, out.join("\r\n"), "utf8");
console.log(`天空重影修复：候选大墙 ${candidates} 块 → 已改 NODRAW ${patched} 块（备份 ${vmf}.bak-skyfix-${stamp}）`);
