// 临时探针：把玩家和四个幸存者出生点都搬到灯塔南侧，纯为截图。
import { readFileSync, writeFileSync } from "node:fs";
const [src, out] = process.argv.slice(2);
let s = readFileSync(src, "utf8");
const pts = [[1157,-1780],[1120,-1810],[1194,-1810],[1157,-1735]];
let i = 0;
s = s.replace(/entity\s*\{[^{}]*"classname"\s+"(?:info_player_start|info_survivor_position)"[^{}]*\}/g, (b) => {
  const p = pts[i % pts.length]; i++;
  let x = b.replace(/"origin"\s+"[^"]*"/, `"origin" "${p[0]} ${p[1]} 210"`);
  if (/"angles"\s+"[^"]*"/.test(x)) x = x.replace(/"angles"\s+"[^"]*"/, '"angles" "0 270 0"');
  else x = x.replace(/"origin"\s+"[^"]*"/, `"origin" "${p[0]} ${p[1]} 210"\n\t"angles" "0 270 0"`);
  return x;
});
writeFileSync(out, s, "utf8");
console.log("spawns patched ->", out);

