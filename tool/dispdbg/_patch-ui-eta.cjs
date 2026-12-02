const fs = require("fs");
const p = "tool/MapGenApp.cs";
let t = fs.readFileSync(p, "utf8");
let n = 0;
const rep = (a, b) => { if (t.includes(a)) { t = t.split(a).join(b); n++; } else console.log("miss:", a.slice(0, 40)); };

// 1) 复选框加宽，避免中文被截断（"道路"只剩"道"）
rep('chkRoads = C("道路", 14, 24, 66, true); chkGreens = C("绿地", 84, 24, 66, true);',
    'chkRoads = C("道路", 12, 24, 80, true); chkGreens = C("绿地", 94, 24, 80, true);');
rep('chkWater = C("水面", 154, 24, 66, true); chkTrees = C("树木", 224, 24, 66, true);',
    'chkWater = C("水面", 176, 24, 80, true); chkTrees = C("树木", 258, 24, 80, true);');

// 2) 剩余时间：改成按最近一段的进度速率平滑估算（原来的 elapsed/pct 在前期会给出荒谬的小值）
rep('                var eta = el.TotalSeconds / (pct / 100.0) - el.TotalSeconds;',
`                // 用最近 8 秒的进度增量估速率，避免"24% 时显示还剩 14 秒"这种离谱值
                if (pct > lastPct)
                {
                    var now = DateTime.Now;
                    var dt = (now - lastEtaTime).TotalSeconds;
                    if (dt >= 1.0)
                    {
                        var inst = (pct - lastPct) / dt;                  // %/s
                        etaRate = etaRate <= 0 ? inst : (etaRate * 0.65 + inst * 0.35);
                        lastPct = pct;
                        lastEtaTime = now;
                    }
                }
                var eta = etaRate > 0.01 ? (100 - pct) / etaRate : -1;`);

rep('lblTime.Text = string.Format("已用 {0} 秒 · 预计剩余 {1} 秒", (int)el.TotalSeconds, Math.Max(0, (int)eta));',
    'lblTime.Text = eta < 0 ? string.Format("已用 {0} 秒 · 剩余时间估算中…", (int)el.TotalSeconds) : string.Format("已用 {0} 秒 · 预计剩余 {1} 秒", (int)el.TotalSeconds, Math.Max(0, (int)eta));');

// 3) 字段：速率与上一采样
rep('        string lastMap = "";', '        string lastMap = "";\n        DateTime lastEtaTime = DateTime.Now;\n        int lastPct = -1;\n        double etaRate = 0;');

fs.writeFileSync(p, t);
console.log("patched:", n);
