// tool/patch-door-yaw.mjs —— 第22批 P-13 存量修复：把 VMF 里 prop_door_rotating 的 yaw 转 180°
// 用法：node tool/patch-door-yaw.mjs maps/xian_8548.vmf
import { readFileSync, writeFileSync, copyFileSync } from "node:fs";
const vmf = process.argv[2];
if (!vmf) { console.error("用法：node tool/patch-door-yaw.mjs <vmf>"); process.exit(2); }
const stamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);
const bak = `${vmf}.bak-${stamp}`;
copyFileSync(vmf, bak);
let text = readFileSync(vmf, "utf8");
let n = 0;
text = text.replace(/entity\s*\r?\n\{[\s\S]*?\r?\n\}/g, (block) => {
  if (!/"classname"\s+"prop_door_rotating"/.test(block)) return block;
  return block.replace(/"angles"\s+"0 (-?[\d.]+) (-?[\d.]+)"/, (m, yaw, roll) => {
    const y = ((Number(yaw) + 180) % 360 + 360) % 360;
    n++;
    return `"angles" "0 ${y.toFixed(1)} ${roll}"`;
  });
});
writeFileSync(vmf, text, "utf8");
console.log(`已备份 ${bak}；旋转 ${n} 樘门（yaw +180°，朝墙外）`);
