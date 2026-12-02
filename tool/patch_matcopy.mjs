import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/MapGenApp.cs";
let s = readFileSync(p, "utf8");
if (!s.includes("CopyFileRobust")) {
  s = s.replace(
    "                foreach (var f in files) File.Copy(f, Path.Combine(dst, Path.GetFileName(f)), true);",
    "                int ok = 0, fail = 0;\n                foreach (var f in files) { if (CopyFileRobust(f, Path.Combine(dst, Path.GetFileName(f)))) ok++; else fail++; }"
  );
  s = s.replace(
    "                Log(\"已安装 \" + files.Length + \" 个材质到 \" + dst);\n                MessageBox.Show(\"已安装 \" + files.Length + \" 个材质文件。\", \"完成\");",
    "                Log(\"已安装 \" + ok + \"/\" + files.Length + \" 个材质到 \" + dst + (fail > 0 ? \"，失败 \" + fail : \"\"));\n                MessageBox.Show(\"已安装 \" + ok + \"/\" + files.Length + \" 个材质文件\" + (fail > 0 ? \"，失败 \" + fail + \" 个（可能被游戏占用）\" : \"。\"), \"完成\");"
  );
  s = s.replace(
    "        void InstallMaterials()",
    `        static bool CopyFileRobust(string src, string dst)
        {
            for (int attempt = 0; attempt < 6; attempt++)
            {
                try
                {
                    if (File.Exists(dst)) File.SetAttributes(dst, FileAttributes.Normal);
                    File.Copy(src, dst, true);
                    return true;
                }
                catch
                {
                    try
                    {
                        string tmp = dst + ".tmp";
                        File.Copy(src, tmp, true);
                        if (File.Exists(dst)) File.Delete(dst);
                        File.Move(tmp, dst);
                        return true;
                    }
                    catch { System.Threading.Thread.Sleep(250); }
                }
            }
            return false;
        }

        void InstallMaterials()`
  );
  writeFileSync(p, s, "utf8");
  console.log("robust material copy added");
} else console.log("exists");
