const fs = require("fs");
const p = "tool/MapGenApp.cs";
let t = fs.readFileSync(p, "utf8");
if (t.includes("WorkingDirectory = Path.GetDirectoryName(exe)")) { console.log("already"); process.exit(0); }

const old = `        void OpenHammer()
        {
            string vmf = Path.Combine(GetOutDir(), txtName.Text.Trim() + ".vmf");
            string exe = Path.Combine(GAME, @"bin\\hammerplusplus.exe");
            if (!File.Exists(vmf)) { MessageBox.Show("还没有 VMF，请先生成地图（可取消编译/打包）。", "提示"); return; }
            if (!File.Exists(exe)) { MessageBox.Show("没找到 Hammer++：" + exe, "提示"); return; }
            Process.Start(new ProcessStartInfo(exe, "\\"" + vmf + "\\""));
            Log("已启动 Hammer++：" + vmf);
        }`;
if (!t.includes(old)) { console.log("anchor missing"); process.exit(1); }

const neu = `        void OpenHammer()
        {
            string vmf = Path.Combine(GetOutDir(), txtName.Text.Trim() + ".vmf");
            if (!File.Exists(vmf)) vmf = Path.Combine(GetOutDir(), (string.IsNullOrEmpty(lastMap) ? txtName.Text.Trim() : lastMap) + ".vmf");
            string exe = Path.Combine(GAME, @"bin\\hammerplusplus.exe");
            if (!File.Exists(vmf)) { MessageBox.Show("还没有 VMF，请先生成地图（可取消编译/打包）。", "提示"); return; }
            if (!File.Exists(exe)) { MessageBox.Show("没找到 Hammer++：" + exe, "提示"); return; }
            try
            {
                // 工作目录必须是 bin，否则 Hammer++ 找不到自己的 dll，启动后会瞬间退出（表现为"点了没反应"）
                var psi = new ProcessStartInfo(exe, "\\"" + vmf + "\\"");
                psi.WorkingDirectory = Path.GetDirectoryName(exe);
                psi.UseShellExecute = true;
                var proc = Process.Start(psi);
                Log("已启动 Hammer++（pid " + (proc != null ? proc.Id.ToString() : "?") + "）：" + vmf);
            }
            catch (Exception ex)
            {
                Log("启动 Hammer++ 失败：" + ex.Message);
                MessageBox.Show("启动 Hammer++ 失败：\\n" + ex.Message + "\\n\\n可先点「打开输出目录」再手动拖 VMF 进 Hammer。", "提示");
            }
        }`;

t = t.replace(old, neu);
fs.writeFileSync(p, t);
console.log("OpenHammer fixed");
