import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
if (!s.includes("import { collectSkyboxFiles }")) {
  s = s.replace('import { listSkyboxes } from "./lib/skyboxes.mjs";',
    'import { listSkyboxes } from "./lib/skyboxes.mjs";\nimport { collectSkyboxFiles } from "./lib/skybox_pack.mjs";');
}
const marker = '      // 地图本地资源（凯凯V2 P2-12）：VScript / 声景脚本 / 霓虹 VMT 一起进 addon VPK';
if (!s.includes("// [SKY_PACK]")) {
  if (!s.includes(marker)) throw new Error("pack marker missing");
  const add = `      // [SKY_PACK] 把选中的天空盒 6 面材质一起打进 VPK
      try {
        const _skyFiles = collectSkyboxFiles(_sky, gameDir, join(gameDir, "addons", "workshop"));
        for (const _f of _skyFiles) {
          const _dst = join(stage, _f.path);
          mkdirSync(join(_dst, ".."), { recursive: true });
          writeFileSync(_dst, _f.data);
        }
        if (_skyFiles.length) log(\`打包：已加入天空盒材质 \${_sky}（\${_skyFiles.length} 个文件）\`);
      } catch (e) { log(\`⚠ 天空盒材质打包失败：\${e.message}\`); }
`;
  s = s.replace(marker, add + marker);
  writeFileSync(p, s, "utf8");
  console.log("sky packing inserted");
} else console.log("exists");
