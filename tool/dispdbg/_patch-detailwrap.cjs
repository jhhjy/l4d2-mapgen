const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");

// 室内隔墙包进 func_detail：begin 插在第一个分区 if 之前
const bAnchor = "        if (maxx - minx > u(6)) {";
if (!t.includes(bAnchor)) { console.log("begin anchor missing"); process.exit(1); }
t = t.replace(bAnchor, "        doc.beginDetail();   // 隔墙属于装饰层，编进 func_detail 省面数\n" + bAnchor);

// end 插在最后一次 stats.rooms 自增之后（也就是第二个分区块结束处）
const eAnchor = "          stats.rooms = (stats.rooms || 0) + 2;";
const idx = t.lastIndexOf(eAnchor);
if (idx < 0) { console.log("end anchor missing"); process.exit(1); }
const insertAt = idx + eAnchor.length;
t = t.slice(0, insertAt) + "\n        doc.endDetail();" + t.slice(insertAt);

fs.writeFileSync(p, t);
console.log("detail wrapped, begin/end:", (t.match(/doc\.beginDetail\(\)/g) || []).length, (t.match(/doc\.endDetail\(\)/g) || []).length);
