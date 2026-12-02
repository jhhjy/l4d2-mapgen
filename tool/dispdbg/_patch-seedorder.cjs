const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
if (t.includes("const masterSeed") && t.indexOf("const masterSeed") < t.indexOf("prog(14,")) {
  console.log("already early"); process.exit(0);
}
// 1) 在地形块之前定义 masterSeed
t = t.replace('      prog(14, "准备地形数据");',
  '      const masterSeed = opt.seed !== null ? opt.seed : hashSeed(bbox);   // 主种子（地形/天气/内容共用）\n      prog(14, "准备地形数据");');
// 2) 删除后面的重复定义
t = t.replace('  // 主种子：--seed 优先，否则按坐标哈希（同一地点可复现）\n  const masterSeed = opt.seed !== null ? opt.seed : hashSeed(bbox);\n  const rng = mulberry32(masterSeed);',
  '  // 主种子在地形阶段已定义（见上）\n  const rng = mulberry32(masterSeed);');
fs.writeFileSync(p, t);
console.log("masterSeed hoisted");
