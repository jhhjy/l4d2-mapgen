import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const old = `          } else {
            console.log(\`⚠ 放不进游戏 addons（\${lastErr?.code || lastErr?.message}），包保留在：\${finalVpk}\`);
            console.log("   → 多半是游戏正在运行占用了旧 VPK；关闭游戏后重跑，或手动拖进 addons");
          }`;
const neu = `          } else {
            // 目标同名 VPK 被占用时，退而求其次装成唯一文件名，保证新图一定出现在 addons
            try {
              const alt = join(addons, \`\${opt.name}_\${Date.now()}.vpk\`);
              copyFileSync(finalVpk, alt);
              ok = true;
              console.log(\`✅ 同名 VPK 被占用，已自动装成：\${alt}\`);
            } catch (e3) {
              console.log(\`⚠ 放不进游戏 addons（\${lastErr?.code || lastErr?.message}），包保留在：\${finalVpk}\`);
              console.log("   → 关闭游戏后重跑，或手动拖进 addons");
            }
          }`;
if (!s.includes("同名 VPK 被占用")) {
  if (!s.includes(old)) throw new Error("install fallback marker missing");
  s = s.replace(old, neu);
  writeFileSync(p, s, "utf8");
  console.log("alternate addon fallback added");
} else console.log("exists");
