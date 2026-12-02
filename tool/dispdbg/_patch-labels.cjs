const fs = require("fs");
const p = "tool/MapGenApp.cs";
let t = fs.readFileSync(p, "utf8");
let n = 0;
const rep = (a, b) => { if (t.includes(a)) { t = t.split(a).join(b); n++; } else console.log("miss:", a); };

// 中文标签加宽，避免 DPI 下被截成"半径/"、"格/"、"时"、"天"
rep('grpArea.Controls.Add(L("半径/米", 14, 58, 60));', 'grpArea.Controls.Add(L("半径/米", 12, 58, 70));');
rep('grpArea.Controls.Add(L("格/米", 178, 58, 44));', 'grpArea.Controls.Add(L("格/米", 180, 58, 54));');
rep('grpArea.Controls.Add(L("地图名", 14, 90, 60));', 'grpArea.Controls.Add(L("地图名", 12, 90, 70));');
rep('grpOut.Controls.Add(L("时段", 14, 76, 34));', 'grpOut.Controls.Add(L("时段", 12, 76, 46));');
rep('grpOut.Controls.Add(L("天气", 150, 76, 34));', 'grpOut.Controls.Add(L("天气", 146, 76, 46));');

fs.writeFileSync(p, t);
console.log("patched:", n);
