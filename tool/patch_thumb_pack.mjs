import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const marker = '      log(`vpk.exe 打包：${stage}`);';
if (!s.includes("thumb_template.vtf")) {
  if (!s.includes(marker)) throw new Error("vpk log marker missing");
  const add = `      // 附加战役缩略图：每个地图自带 vgui/maps/<name>.vmt/vtf
      try {
        const _tpl = resolve("tool", "thumb_template.vtf");
        if (existsSync(_tpl)) {
          const _td = join(stage, "materials", "vgui", "maps");
          mkdirSync(_td, { recursive: true });
          writeFileSync(join(_td, \`\${opt.name}.vtf\`), readFileSync(_tpl));
          writeFileSync(join(_td, \`\${opt.name}.vmt\`), \`"UnlitGeneric"\\n{\\n    "$basetexture" "vgui/maps/\${opt.name}"\\n    "$translucent" "1"\\n}\\n\`, "utf8");
          log("打包：已加入附加战役缩略图");
        }
      } catch (e) { log(\`⚠ 缩略图打包失败：\${e.message}\`); }
`;
  s = s.replace(marker, add + marker);
  writeFileSync(p, s, "utf8");
  console.log("thumbnail packing added");
} else console.log("exists");
