const fs = require("fs");
const p = "tool/MapGenApp.cs";
let t = fs.readFileSync(p, "utf8");
if (t.includes("快速编译")) { console.log("already"); process.exit(0); }

// 在「用 Hammer++ 打开」旁边加一个「快速编译」按钮（第 4 行按钮）
const anchor = '            btnMats = SmallBtn("装材质到游戏", 188, 686, 164); btnMats.Click += (s, e) => InstallMaterials();';
if (!t.includes(anchor)) { console.log("anchor missing"); process.exit(1); }
t = t.replace(anchor, anchor + `

            btnFast = SmallBtn("快速编译(不跑VIS)", 12, 724, 164); btnFast.Click += (s, e) => CompileFast();
            btnFastVis = SmallBtn("完整编译(含VIS)", 188, 724, 164); btnFastVis.Click += (s, e) => CompileFast(true);`);

// 方法：调用 tool/compile-fast.ps1
const method = `        void CompileFast(bool withVis = false)
        {
            string vmf = lastMapPath;
            if (string.IsNullOrEmpty(vmf) || !File.Exists(vmf))
            {
                vmf = Path.Combine(GetOutDir(), txtName.Text.Trim() + ".vmf");
            }
            if (!File.Exists(vmf)) { MessageBox.Show("还没有可编译的 VMF，请先生成地图。", "提示"); return; }
            string script = Path.Combine(root, @"tool\\compile-fast.ps1");
            if (!File.Exists(script)) { MessageBox.Show("缺少 tool\\\\compile-fast.ps1", "提示"); return; }
            string args = "-NoProfile -ExecutionPolicy Bypass -File \\"" + script + "\\" -Map \\"" + vmf + "\\"" + (withVis ? " -WithVis" : "");
            Log((withVis ? "完整编译（含 vvis，可能较久）：" : "快速编译（跳过 vvis）：") + vmf);
            Run("编译", "powershell", args);
        }

        void CompileFastPlaceholder() { }`;

t = t.replace("        void StartGenerate()", method + "\n\n        void StartGenerate()");

// 字段声明
t = t.replace('        string offlineScene = "";', '        string offlineScene = "";\n        Button btnFast, btnFastVis;');

fs.writeFileSync(p, t);
console.log("fast compile button added");
