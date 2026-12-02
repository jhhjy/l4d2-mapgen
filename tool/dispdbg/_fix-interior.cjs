// 修复被错误替换破坏的建筑室内代码块（按行号手术）
const fs = require("fs");
const p = "tool/coord2map.mjs";
const lines = fs.readFileSync(p, "utf8").split("\n");
// 1-based 655..658 -> 索引 654..657
const before = lines.slice(0, 654);
const after = lines.slice(658);
const fixed = before.concat(["      if (opt.interior) {"]).concat(after);
fs.writeFileSync(p, fixed.join("\n"));
console.log("已修复，行数", fixed.length);
