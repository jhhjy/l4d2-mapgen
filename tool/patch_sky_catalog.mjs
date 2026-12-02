import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
const lines = readFileSync(p, "utf8").split(/\r?\n/);
const start = lines.findIndex(l => l.includes("let _sky = opt.skyname;"));
const end = lines.findIndex(l => l.includes("const doc = new VmfDoc"));
if (start < 0 || end < 0) throw new Error("sky block not found");
const code = `  // 天空盒：分类 + 完整性校验，缺面/缺失直接回退官方，禁止黑白噪点
  let _sky = opt.skyname;
  try {
    const _catalog = skyboxCatalog(join(opt.game, "left4dead2"), join(opt.game, "left4dead2", "addons", "workshop"));
    const _cat = String(args["sky-category"] || "auto").toLowerCase();
    const _pickable = _catalog.filter((c) => c.faces >= 6 && (_cat === "auto" || c.category === _cat));
    const _pool = _pickable.length ? _pickable : _catalog.filter((c) => c.faces >= 6);
    if ((!args.skyname || args.skyname === "auto") && _pool.length) {
      _sky = _pool[Math.floor(Math.random() * _pool.length)].name;
      log(\`天空盒：\${_sky}（分类 \${_cat}，候选 \${_pool.length}）\`);
    } else if (args.skyname) {
      const _ok = _catalog.some((c) => c.name === args.skyname && c.faces >= 6);
      if (!_ok) { log(\`⚠ 天空盒 \${args.skyname} 缺面/不存在，回退官方 sky_l4d_c1_1_hdr\`); _sky = "sky_l4d_c1_1_hdr"; }
    }
  } catch (e) { log(\`⚠ 天空盒扫描失败，回退官方：\${e.message}\`); _sky = "sky_l4d_c1_1_hdr"; }
  if (!/_hdr$/i.test(_sky)) _sky += "_hdr";
`;
lines.splice(start, end - start, ...code.split("\n"));
// import
let s = lines.join("\n");
if (!s.includes("skyboxCatalog")) s = s.replace('import { listSkyboxes } from "./lib/skyboxes.mjs";', 'import { listSkyboxes } from "./lib/skyboxes.mjs";\nimport { skyboxCatalog } from "./lib/skybox_catalog.mjs";');
writeFileSync(p, s, "utf8");
console.log("sky catalog selection installed");
