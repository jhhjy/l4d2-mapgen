// 临时脚本：删除重复的街头道具块（保留原有 7.5 街景道具实现）
const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
const a = t.indexOf('  prog(84, "布置街头杂物");');
const b = t.indexOf("  // 7.5) 街景道具");
if (a < 0 || b < 0 || b < a) {
  console.log("未找到块边界", a, b);
  process.exit(1);
}
t = t.slice(0, a) + t.slice(b);
fs.writeFileSync(p, t);
console.log("已删除重复块，长度", t.length);
