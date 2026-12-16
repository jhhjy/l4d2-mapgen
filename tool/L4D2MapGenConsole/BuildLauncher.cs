using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Text;
using System.Text.RegularExpressions;

namespace L4D2MapGenConsole
{
    /// <summary>
    /// BuildOptions —— 控制台收集到的全部参数
    /// ------------------------------------------------------------------------
    /// 每个字段都对应脚本参数块里真实存在的开关/形参，界面不会往脚本里塞任何
    /// 脚本不认识的参数（验收第⑤条：参数名与取值域逐一对齐，不自造）。
    /// 两类模式共用本结构，未使用的字段留默认即可。
    /// </summary>
    internal sealed class BuildOptions
    {
        // ---- 模式开关：true = 批量 build_all_15maps.ps1；false = 单类 build_type_campaign.ps1 ----
        public bool BatchMode;

        // ===== 公共：地图尺寸（-Radius，两脚本都有；0 = 不传，交脚本按类型安全水位决定）=====
        public int Radius;

        // ===== 批量模式：build_all_15maps.ps1 参数块 =====
        public List<string> SelectedTypes = new List<string>(); // -Types：勾选的类型 key 列表
        public string OutRoot = "";          // -OutRoot，空=用脚本默认 D:\L4D2_Work\ALL15_gen
        public string Tag = "";             // -Tag，空=稳定名（all15_<type>_cN）
        public string ManifestPath = "";     // -ManifestPath，空=脚本默认 reports\build_manifest.json
        public bool BatchNoCompile;          // -NoCompile：只出 VMF
        public bool BatchReuseArtifacts;    // -ReuseArtifacts：复用已有 BSP/NAV，只打包
        public bool BatchNavGenerate = true; // -NavGenerate：编译后生成 NAV（脚本默认开）
        public bool BatchNavReuse;          // -NavReuse：复用旧 NAV
        public bool BatchSkipUnchanged;    // -SkipUnchanged：内容哈希缓存跳过未改关卡
        public bool BatchElevatorLenient;  // -ElevatorFixLenient：放行电梯门面固化失败

        // ===== 单类模式：build_type_campaign.ps1 参数块 =====
        public string Type = "";             // -Type（ValidateSet 之一，含 island…metro、bridge）
        public string Name = "";             // -Name：战役名（英文/数字/下划线）
        public string Center = Catalog.DefaultCenter; // -Center "lat,lon"
        public string OutDir = "";           // -OutDir，空=脚本默认 maps
        public bool Compile = true;          // -Compile：编译 BSP
        public bool Package;                 // -Package：合并打包 VPK
        public bool Install;                 // -Install：安装进游戏 addons
        public bool SingleReuseArtifacts;   // -ReuseArtifacts：复用现成 BSP/NAV 打包（须配 -Package/-Install）
        public bool SingleNoCompile;        // -NoCompile：只出 VMF（与 -Compile 互斥，界面互斥勾选）
        public bool Force;                   // -Force：存在 VMF 先备份再覆盖
        public bool SingleNavGenerate;      // -NavGenerate：本脚本默认关，显式勾才传
        public bool SingleNavReuse;         // -NavReuse：复用基线 NAV
        public string Weather = "auto";     // -Weather：auto/clear/overcast/rain/storm/snow
        public string TimeOfDay = "auto";   // -TimeOfDay：auto/day/dusk/night/predawn
        public bool SingleSkipUnchanged;   // -SkipUnchanged
        public bool SingleElevatorLenient; // -ElevatorFixLenient
    }

    /// <summary>
    /// BuildLauncher —— 构建进程的启动 / 日志采集 / 进度解析 / 停止（杀进程树）
    /// ------------------------------------------------------------------------
    /// 设计要点：
    ///   1. 只负责“拉起 pwsh 跑脚本”，不参与任何生成逻辑；
    ///   2. 日志子进程的 stdout/stderr 增量回读，逐行扔进界面；
    ///   3. 进度沿用旧 GUI 协议：脚本输出 `##PROG|&lt;百分比&gt;|&lt;阶段说明&gt;` 行
    ///      （Write-Prog，见 build_type_campaign.ps1），界面解析后驱动进度条；
    ///   4. 停止用 taskkill /T /F 整树杀（pwsh 下面可能挂着 node / python /
    ///      vbsp 等后代进程，只杀父进程会留下孤儿）。
    ///
    /// 双轨兼容说明：net48 的 ProcessStartInfo 没有 ArgumentList 属性、
    /// 也没有 Math.Clamp、Process.Kill(bool) 重载，这里改用 Arguments 字符串、
    /// 本地 Clamp0100、参数less Kill()，这些在 net8 下同样可用，语义等价。
    /// </summary>
    internal sealed class BuildLauncher
    {
        /// <summary>新日志行到达（主线程外触发，界面需 Invoke 回 UI 线程）</summary>
        public event Action<string> OnLog;

        /// <summary>进度更新：百分比 0-100 + 阶段文字</summary>
        public event Action<int, string> OnProgress;

        /// <summary>进程退出：退出码（0 成功）+ 说明文字</summary>
        public event Action<int, string> OnExited;

        private Process _process;
        private bool _stopping;

        /// <summary>是否有进程正在跑</summary>
        public bool IsRunning
        {
            get { return _process != null && !_process.HasExited; }
        }

        // 进度行正则：##PROG|72|第 2/3 关：all15_maze_c2（迷宫/cave）
        private static readonly Regex ProgRegex =
            new Regex(@"^##PROG\|(\d+)\|(.*)$", RegexOptions.Compiled);

        /// <summary>
        /// 按参数组装 pwsh 命令行（同时用于界面预览与日志首行）。
        /// 返回：Tuple(可执行文件名, 参数列表)。用 Tuple 而不是 C# 7 元组，
        /// 是为了让 C# 5 老编译器也能编。
        /// </summary>
        public static Tuple<string, List<string>> BuildCommand(BuildOptions o, string repoRoot)
        {
            List<string> args = new List<string> { "-NoProfile", "-File" };

            if (o.BatchMode)
            {
                // ---- 批量：build_all_15maps.ps1（参数块逐项对齐）----
                args.Add(CombinePath(repoRoot, Catalog.BatchScript));

                // -OutRoot：非空才传，空走脚本默认
                if (!string.IsNullOrWhiteSpace(o.OutRoot))
                {
                    args.Add("-OutRoot");
                    args.Add(o.OutRoot.Trim());
                }
                // -Tag：非空才传，空=稳定名（不带批次后缀）
                if (!string.IsNullOrWhiteSpace(o.Tag))
                {
                    args.Add("-Tag");
                    args.Add(o.Tag.Trim());
                }
                // -Types：勾选的类型，逗号连接（脚本内部还会二次切分逗号）
                if (o.SelectedTypes.Count > 0)
                    args.AddRange(new[] { "-Types", string.Join(",", o.SelectedTypes) });
                // 开关型参数：勾了才传，不传=脚本默认
                if (o.BatchNoCompile) args.Add("-NoCompile");
                if (o.BatchReuseArtifacts) args.Add("-ReuseArtifacts");
                if (o.BatchNavGenerate) args.Add("-NavGenerate");
                if (o.BatchNavReuse) args.Add("-NavReuse");
                if (o.BatchSkipUnchanged) args.Add("-SkipUnchanged");
                if (o.BatchElevatorLenient) args.Add("-ElevatorFixLenient");
                // -ManifestPath：非空才传
                if (!string.IsNullOrWhiteSpace(o.ManifestPath))
                {
                    args.Add("-ManifestPath");
                    args.Add(o.ManifestPath.Trim());
                }
                // -Radius：>0 才传，0=不传（脚本 Get-RadiusForType 按类型取安全水位）
                if (o.Radius > 0) args.AddRange(new[] { "-Radius", o.Radius.ToString() });
            }
            else
            {
                // ---- 单类：build_type_campaign.ps1（参数块逐项对齐）----
                args.Add(CombinePath(repoRoot, Catalog.SingleScript));
                args.AddRange(new[] { "-Type", o.Type });
                args.AddRange(new[] { "-Name", o.Name.Trim() });
                // -Center：默认也传，与旧 GUI 行为一致
                args.AddRange(new[] { "-Center", o.Center.Trim() });
                // -Radius：>0 才传，0=不传（脚本默认 0，交内部判断）
                if (o.Radius > 0) args.AddRange(new[] { "-Radius", o.Radius.ToString() });
                // -OutDir：非空才传，空走脚本默认 maps
                if (!string.IsNullOrWhiteSpace(o.OutDir))
                {
                    args.Add("-OutDir");
                    args.Add(o.OutDir.Trim());
                }
                // 编译档位：Compile 与 NoCompile / ReuseArtifacts 互斥由界面保证
                if (o.Compile && !o.SingleNoCompile) args.Add("-Compile");
                if (o.Package) args.Add("-Package");
                if (o.Install) args.Add("-Install");
                if (o.SingleReuseArtifacts) args.Add("-ReuseArtifacts"); // 脚本要求与 -Package/-Install 同用
                if (o.SingleNoCompile) args.Add("-NoCompile");
                if (o.Force) args.Add("-Force");
                if (o.SingleNavGenerate) args.Add("-NavGenerate");
                if (o.SingleNavReuse) args.Add("-NavReuse");
                // -Weather / -TimeOfDay：始终传（默认 auto，与脚本默认一致）
                args.AddRange(new[] { "-Weather", o.Weather });
                args.AddRange(new[] { "-TimeOfDay", o.TimeOfDay });
                if (o.SingleSkipUnchanged) args.Add("-SkipUnchanged");
                if (o.SingleElevatorLenient) args.Add("-ElevatorFixLenient");
            }

            // 优先 pwsh（旧 GUI 同款）；调用方可以在界面里改成 powershell.exe
            return Tuple.Create("pwsh", args);
        }

        /// <summary>
        /// R563 新增：直接跑一条外部命令（不做 BuildOptions 组装）。
        /// --------------------------------------------------------------------
        /// 为什么需要：控制台原来只会拼 build_all_15maps / build_type_campaign 这两支旧脚本，
        /// 而 R563 的新链是「node coord2map.mjs 出图 → tool\chain_first_map.ps1 编译+门禁+实拍」，
        /// 参数形状完全不同（中心/半径/种子/主题/flat-ground），塞进 BuildOptions 只会越来越歪。
        /// 所以这里暴露一个瘦接口：调用方自己给 exe 与参数，进程管道、日志、退出码回读全部复用。
        /// </summary>
        public void StartRaw(string exe, List<string> args, string repoRoot)
        {
            if (IsRunning) throw new InvalidOperationException("已有任务在运行，请先停止。");
            LaunchProcess(exe, args, repoRoot);
        }

        /// <summary>
        /// 启动构建进程。启动前做最小校验，不通过则直接抛异常由界面提示。
        /// </summary>
        public void Start(BuildOptions o, string repoRoot, string exeName)
        {
            if (IsRunning) throw new InvalidOperationException("已有任务在运行，请先停止。");

            // ---- 启动前校验（与旧 GUI 一致的基本格式检查，别等脚本半路报错）----
            if (o.BatchMode)
            {
                if (o.SelectedTypes.Count == 0)
                    throw new InvalidOperationException("批量模式至少勾选一类地图。");
            }
            else
            {
                if (string.IsNullOrWhiteSpace(o.Type))
                    throw new InvalidOperationException("请选择地图类型。");
                if (string.IsNullOrWhiteSpace(o.Name))
                    throw new InvalidOperationException("请填写战役名（-Name）。");
                // 战役名只允许英文/数字/下划线/短横（与旧 GUI 正则一致）
                if (!Regex.IsMatch(o.Name.Trim(), @"^[A-Za-z0-9_\-]+$"))
                    throw new InvalidOperationException("战役名只能用英文/数字/下划线/短横，例如 nanning_city。");
                // 中心坐标格式：lat,lon
                string[] parts = o.Center.Split(',');
                double lat;
                double lon;
                if (parts.Length != 2 ||
                    !double.TryParse(parts[0].Trim(), out lat) ||
                    !double.TryParse(parts[1].Trim(), out lon) ||
                    lat < -90 || lat > 90 || lon < -180 || lon > 180)
                    throw new InvalidOperationException("中心坐标格式应为 纬度,经度（如 22.8170,108.3665），纬度 -90~90、经度 -180~180。");
            }

            Tuple<string, List<string>> cmd = BuildCommand(o, repoRoot);
            string exe = cmd.Item1;
            List<string> args = cmd.Item2;
            if (!string.IsNullOrWhiteSpace(exeName)) exe = exeName;

            LaunchProcess(exe, args, repoRoot);
        }

        /// <summary>
        /// 进程管道的公共部分：拼命令行 → 起进程 → 挂输出/退出事件。
        /// 抽出来是为了让 Start（旧两支脚本）与 StartRaw（R563 新链）共用同一套日志与退出码回读，
        /// 避免两处各写一遍、日后只改一处导致行为分叉（C#5 语法，勿用插值字符串）。
        /// </summary>
        private void LaunchProcess(string exe, List<string> args, string repoRoot)
        {
            // net48 没有 ProcessStartInfo.ArgumentList，这里手动拼 Arguments 命令行；
            // 含空格/引号的参数按 CreateProcess 规则加引号
            StringBuilder argLine = new StringBuilder();
            for (int i = 0; i < args.Count; i++)
            {
                if (i > 0) argLine.Append(' ');
                argLine.Append(QuoteArg(args[i]));
            }

            ProcessStartInfo psi = new ProcessStartInfo();
            psi.FileName = exe;
            psi.WorkingDirectory = repoRoot;   // 与旧 GUI 一致：在仓库根目录跑脚本（脚本自身再用 $PSScriptRoot 定位）
            psi.UseShellExecute = false;       // 必须 false 才能重定向输出
            psi.RedirectStandardOutput = true;
            psi.RedirectStandardError = true;
            psi.CreateNoWindow = true;          // 不弹黑窗
            psi.StandardOutputEncoding = Encoding.UTF8;
            psi.StandardErrorEncoding = Encoding.UTF8;
            psi.Arguments = argLine.ToString();

            _stopping = false;
            _process = new Process();
            _process.StartInfo = psi;
            _process.EnableRaisingEvents = true;

            // 退出事件：回读残留后上报退出码
            _process.Exited += delegate
            {
                try { _process.WaitForExit(); } catch { /* 忽略 */ }
                int code = 0;
                try { code = _process.ExitCode; } catch { code = -1; }
                string note = _stopping
                    ? "已被用户停止（进程树已杀）"
                    : (code == 0 ? "完成" : string.Format("失败（退出码 {0}）", code));
                if (OnExited != null) OnExited.Invoke(code, note);
            };
            _process.OutputDataReceived += delegate(object sender, DataReceivedEventArgs e) { HandleLine(e.Data); };
            _process.ErrorDataReceived += delegate(object sender, DataReceivedEventArgs e) { HandleLine(e.Data); };

            // 先把即将执行的命令行打进日志，方便现场核对参数（验收⑤可演示）
            StringBuilder preview = new StringBuilder();
            preview.Append(exe);
            foreach (string a in args) preview.Append(' ').Append(Quote(a));
            if (OnLog != null) OnLog.Invoke("$ " + preview.ToString());

            if (!_process.Start()) throw new InvalidOperationException("进程启动失败。");
            _process.BeginOutputReadLine();
            _process.BeginErrorReadLine();
        }

        /// <summary>逐行处理子进程输出：进度行单独解析，其余原样进日志。</summary>
        private void HandleLine(string data)
        {
            if (data == null) return;
            Match m = ProgRegex.Match(data);
            if (m.Success)
            {
                int pct;
                if (int.TryParse(m.Groups[1].Value, out pct))
                {
                    if (OnProgress != null) OnProgress.Invoke(Clamp0100(pct), m.Groups[2].Value.Trim());
                }
                return;
            }
            if (OnLog != null) OnLog.Invoke(data);
        }

        /// <summary>把百分比夹到 0~100（net48 无 Math.Clamp，手写等价实现）。</summary>
        private static int Clamp0100(int v)
        {
            return v < 0 ? 0 : (v > 100 ? 100 : v);
        }

        /// <summary>
        /// 停止：taskkill /T /F 杀整棵进程树，再兜底 Kill。
        /// pwsh 的后代（node / python / vbsp / vvis / vrad 等）都靠 /T 带走。
        /// </summary>
        public void Stop()
        {
            if (_process == null || _process.HasExited) return;
            _stopping = true;
            try
            {
                // 先按 PID 杀树（/T 连后代，/F 强制）
                ProcessStartInfo tk = new ProcessStartInfo();
                tk.FileName = "taskkill.exe";
                tk.Arguments = QuoteArg("/PID") + " " + QuoteArg(_process.Id.ToString()) + " /T /F";
                tk.UseShellExecute = false;
                tk.CreateNoWindow = true;
                tk.RedirectStandardOutput = true;
                tk.RedirectStandardError = true;
                using (Process p = Process.Start(tk))
                {
                    if (p != null) p.WaitForExit(5000);
                }
            }
            catch { /* taskkill 失败再走兜底 */ }
            try { if (_process != null && !_process.HasExited) _process.Kill(); } catch { /* 已退出则忽略 */ }
            try { if (_process != null) _process.WaitForExit(3000); } catch { /* 忽略 */ }
        }

        /// <summary>拼相对路径（统一反斜杠）。</summary>
        private static string CombinePath(string root, string rel)
        {
            return System.IO.Path.Combine(root, rel);
        }

        /// <summary>命令行预览里给含空格的参数加引号（仅展示用，实际传递走 QuoteArg）。</summary>
        private static string Quote(string s)
        {
            return s.Contains(" ") ? '"' + s + '"' : s;
        }

        /// <summary>
        /// 真实命令行参数加引号：含空格 / 制表符 / 双引号时整体包双引号，
        /// 内部双引号转义为 \"（CreateProcess 与 pwsh 都能正确还原）。
        /// </summary>
        private static string QuoteArg(string s)
        {
            if (string.IsNullOrEmpty(s)) return "\"\"";
            bool needQuote = s.IndexOfAny(new[] { ' ', '\t', '"' }) >= 0;
            if (!needQuote) return s;
            return "\"" + s.Replace("\"", "\\\"") + "\"";
        }
    }
}
