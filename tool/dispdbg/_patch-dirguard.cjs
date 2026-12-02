const fs = require("fs");
const p = "tool/MapGenApp.cs";
let t = fs.readFileSync(p, "utf8");
if (t.includes("DirAccessible")) { console.log("already"); process.exit(0); }

// 1) 在 OpenPath 前插入可访问性探测
const anchor = "        static void OpenPath(string p)";
if (!t.includes(anchor)) { console.log("anchor missing"); process.exit(1); }

const helper = `        // 目录是否可枚举 / 可写（受控文件夹访问、ACL、只读盘都会让 shell 弹"无法访问指定设备"）
        static bool DirAccessible(string p, out string why)
        {
            why = "";
            try { System.IO.Directory.GetFileSystemEntries(p); return true; }
            catch (UnauthorizedAccessException) { why = "没有权限（ACL 拒绝）"; return false; }
            catch (System.IO.IOException ex) { why = ex.Message; return false; }
            catch (Exception ex) { why = ex.Message; return false; }
        }

        static bool DirWritable(string p)
        {
            try
            {
                string probe = Path.Combine(p, "_write_probe_" + Guid.NewGuid().ToString("N").Substring(0, 8) + ".tmp");
                File.WriteAllText(probe, "x");
                File.Delete(probe);
                return true;
            }
            catch { return false; }
        }

` + anchor;
t = t.replace(anchor, helper);

// 2) OpenPath 里先探测，不可访问就自己弹中文提示 + 复制路径
const oldBody = `        static void OpenPath(string p)
        {
            if (!Directory.Exists(p)) { MessageBox.Show("目录不存在：\\n" + p, "提示"); return; }`;
const newBody = `        static void OpenPath(string p)
        {
            if (!Directory.Exists(p)) { MessageBox.Show("目录不存在：\\n" + p, "提示"); return; }
            string why;
            if (!DirAccessible(p, out why))
            {
                try { Clipboard.SetText(p); } catch { }
                MessageBox.Show("这个目录当前打不开：" + why + "\\n\\n" + p +
                    "\\n\\n路径已复制到剪贴板。常见原因：Windows「受控文件夹访问」、ACL 被改、或盘符只读。",
                    "打不开目录");
                return;
            }`;
t = t.replace(oldBody, newBody);

fs.writeFileSync(p, t);
console.log("dir accessibility guard added");
