import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const imp = 'import { VmfDoc } from "./lib/vmf.mjs";';
if (!s.includes('from "./lib/clouds.mjs"')) {
  s = s.replace(imp, imp + '\nimport { ensureCloudMaterials, addCloudLayers } from "./lib/clouds.mjs";');
}
const key = "  if (opt.ceiling) {";
const i = s.indexOf(key);
if (i < 0) throw new Error("ceiling not found");
const patterns = ["\r\n  }\r\n", "\n  }\n"];
let end = -1, nl = 0;
for (const pat of patterns) {
  const k = s.indexOf(pat, i);
  if (k >= 0) { end = k; nl = pat.length; break; }
}
if (end < 0) throw new Error("ceiling end not found");
const insertAt = end + nl;
if (!s.includes("addCloudLayers(doc")) {
  const lines = [
    "",
    "  // 第33批：动态云层（2D 天空上方，加法混合 + TextureScroll 漂移）",
    "  if (opt.clouds) {",
    "    ensureCloudMaterials(GEN_MAT_DIR);",
    "    addCloudLayers(doc, { gx0, gy0, gx1, gy1, topZ, skyTop });",
    "    stats.clouds = 2;",
    '    log("动态云层：2 层（clouds_drift / clouds_drift2，TextureScroll 漂移）");',
    "  }",
    "",
  ];
  s = s.slice(0, insertAt) + lines.join("\n") + s.slice(insertAt);
}
writeFileSync(p, s, "utf8");
console.log("patched clouds at", insertAt);
