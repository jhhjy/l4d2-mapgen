const fs = require("fs");
const p = "tool/MapGenApp.cs";
let t = fs.readFileSync(p, "utf8");
if (t.includes("HandleDrop")) { console.log("already patched"); process.exit(0); }

// 1) 字段：离线场景路径
t = t.replace("        string lastMap = \"\";", "        string lastMap = \"\";\n        string offlineScene = \"\";");

// 2) 在 BuildUI 里挂拖放
const dragCode = `
            // —— 拖放支持：把文件拖进窗口 ——
            AllowDrop = true;
            DragEnter += (s, e) =>
            {
                if (e.Data.GetDataPresent(DataFormats.FileDrop)) e.Effect = DragDropEffects.Copy;
            };
            DragDrop += (s, e) =>
            {
                var files = (string[])e.Data.GetData(DataFormats.FileDrop);
                if (files == null) return;
                foreach (var f in files) HandleDrop(f);
            };
`;
t = t.replace("            lblStatus.Text = \"工作区：\" + root;", dragCode + "\n            lblStatus.Text = \"工作区：\" + root;");

// 3) HandleDrop 方法
const method = `        void HandleDrop(string path)
        {
            try
            {
                string ext = Path.GetExtension(path).ToLowerInvariant();
                if (ext == ".vmf")
                {
                    string exe = Path.Combine(GAME, @"bin\\hammerplusplus.exe");
                    if (File.Exists(exe)) { Process.Start(new ProcessStartInfo(exe, "\\"" + path + "\\"")); Log("拖入 VMF，已用 Hammer++ 打开：" + path); }
                    else Log("没找到 Hammer++，无法打开：" + path);
                }
                else if (ext == ".json")
                {
                    offlineScene = path;
                    Log("已载入离线场景 JSON（下次生成会用它）：" + path);
                }
                else if (ext == ".png" || ext == ".jpg")
                {
                    Process.Start(new ProcessStartInfo(path) { UseShellExecute = true });
                    Log("打开图片：" + path);
                }
                else
                {
                    Log("不支持的文件类型：" + ext + "（支持 .vmf / .json / .png）");
                }
            }
            catch (Exception ex) { Log("拖放处理失败：" + ex.Message); }
        }

        void StartGenerate()`;

t = t.replace("        void StartGenerate()", method);

// 4) 生成时若载入了离线场景，追加参数
t = t.replace(
  '            if (chkRoute.Checked) sb.Append(" --route");',
  '            if (chkRoute.Checked) sb.Append(" --route");\n            if (!string.IsNullOrEmpty(offlineScene)) sb.Append(" --offline \\"" + offlineScene + "\\"");'
);

fs.writeFileSync(p, t);
console.log("drag&drop + offline scene patched");
