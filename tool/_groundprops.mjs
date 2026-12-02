import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const imp = 'import { VmfDoc } from "./lib/vmf.mjs";';
if (!s.includes('from "./lib/vpk.mjs"')) {
  s = s.replace(imp, imp + '\nimport { extractFile } from "./lib/vpk.mjs";');
}
const hline = 'const H = (x, y) => (heights ? (heights.surfaceHeightAt ? heights.surfaceHeightAt(x, y) : heights.heightAt(x, y)) : 0);';
const helper = [
  hline,
  "  // 第36批：按模型真实包围盒把 props 底部对齐地形（MDL hull_min.z）",
  "  const _modelBaseCache = new Map();",
  "  const _modelBaseZ = (mdl) => {",
  "    if (_modelBaseCache.has(mdl)) return _modelBaseCache.get(mdl);",
  "    let z = 0;",
  "    try {",
  "      const pak = join(opt.game, 'pak01_dir.vpk');",
  "      const r = extractFile(pak, mdl.replace(/\\\\/g, '/'));",
  "      if (r && r.data.length > 128 && r.data.toString('latin1', 0, 4) === 'IDST') z = r.data.readFloatLE(112);",
  "    } catch {}",
  "    _modelBaseCache.set(mdl, z);",
  "    return z;",
  "  };",
  "  const groundZ = (mdl, x, y, scale = 1) => {",
  "    const sc = Number.isFinite(scale) && scale > 0 ? scale : 1;",
  "    const base = _modelBaseZ(mdl) * sc;",
  "    if (Math.abs(base) > 0.5) stats.groundFixes = (stats.groundFixes || 0) + 1;",
  "    return H(x, y) - base;",
  "  };",
].join("\n");
s = s.replace(hline, helper);

// 通用街道杂项/车辆
s = s.replace(
  'origin: `${r2(x)} ${r2(y)} ${r2(H(x, y))}`, angles: `0 ${yaw.toFixed(1)} 0`, skin: "0", solid: "6"',
  'origin: `${r2(x)} ${r2(y)} ${r2(groundZ(mdl, x, y))}`, angles: `0 ${yaw.toFixed(1)} 0`, skin: "0", solid: "6"'
);
// 车辆报警
s = s.replace('model: mdl, origin: `${r2(x)} ${r2(y)} ${r2(H(x, y))}`,', 'model: mdl, origin: `${r2(x)} ${r2(y)} ${r2(groundZ(mdl, x, y))}`,');
// 路灯
s = s.replace('const lz = H(x, y);', 'const lz = groundZ(opt.lampModel, x, y);');
// 树木
s = s.replace('origin: `${r2(tr.x)} ${r2(tr.y)} ${r2(tr.z)}`,', 'origin: `${r2(tr.x)} ${r2(tr.y)} ${r2(groundZ(tr.mdl, tr.x, tr.y, tr.s))}`,');
// 灌木
s = s.replace('origin: `${r2(bs.x)} ${r2(bs.y)} ${r2(H(bs.x, bs.y) + 2)}`,', 'origin: `${r2(bs.x)} ${r2(bs.y)} ${r2(groundZ(mdl, bs.x, bs.y, Number(bs.s)))}`,');
// 岩石
s = s.replace('origin: `${r2(x)} ${r2(y)} ${r2(H(x, y) + 2)}`,', 'origin: `${r2(x)} ${r2(y)} ${r2(groundZ(mdl, x, y, s))}`,');
// 广场长椅
s = s.replace('origin: `${r2(bx)} ${r2(by)} ${r2(H(bx, by))}`,', 'origin: `${r2(bx)} ${r2(by)} ${r2(groundZ(benchPool[0], bx, by))}`,');
writeFileSync(p, s, "utf8");
console.log("grounding patch applied");
