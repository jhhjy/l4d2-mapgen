using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text;
using System.Windows.Forms;

namespace L4D2MapGenConsole
{
    /// <summary>
    /// Program.cs —— 应用入口
    /// ------------------------------------------------------------------------
    /// 仅做 WinForms 标准初始化与全局异常兜底；业务都在 MainForm 与 BuildLauncher。
    /// 注意：本控制台不会自行启动游戏、不会运行 vbsp/vvis/vrad/navgen，
    /// 那些只在用户点「启动构建」且所选脚本参数正常时，由脚本链自己执行。
    ///
    /// 双轨说明：本文件同时兼容 .NET 8 SDK 路线（L4D2MapGenConsole.csproj）
    /// 与 .NET Framework 4.8 的 csc.exe 直编路线（build_net48.cmd）。
    /// 为迁就 Framework 自带的 C# 5 老编译器，本文件不使用插值字符串、
    /// 可空标注、using 声明、元组返回等 C# 6+ 语法；这些写法在 net8 下同样合法。
    ///
    /// 自检分支：命令行带 --selftest &lt;输出json路径&gt; 时不显示任何窗体，
    /// 只把类型清单 / 参数表 / 构建脚本路径探测结果写成 JSON 后以退出码 0 结束。
    /// </summary>
    internal static class Program
    {
        /// <summary>应用主入口；返回值即进程退出码。</summary>
        [STAThread]
        private static int Main(string[] args)
        {
            // ---- 自检分支：--selftest <json路径>，无界面，写 JSON 后退出 ----
            int selftestIndex = Array.IndexOf(args, "--selftest");
            if (selftestIndex >= 0 && selftestIndex + 1 < args.Length)
            {
                return RunSelftest(args[selftestIndex + 1]);
            }

            // 全局未处理异常兜底：弹框 + 写日志，避免界面无声崩溃
            Application.SetUnhandledExceptionMode(UnhandledExceptionMode.CatchException);
            Application.ThreadException += new System.Threading.ThreadExceptionEventHandler(OnUiThreadException);
            AppDomain.CurrentDomain.UnhandledException += new UnhandledExceptionEventHandler(OnFatalException);

            // net8 工程里的 ApplicationConfiguration.Initialize() 在 net48 没有对应 API，
            // 这里用两条经典初始化代替（两条在 net8 WinForms 下同样可用，语义等价）
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            Application.Run(new MainForm());
            return 0;
        }

        /// <summary>UI 线程未处理异常弹框（ThreadException 事件回调）。</summary>
        private static void OnUiThreadException(object sender, System.Threading.ThreadExceptionEventArgs e)
        {
            MessageBox.Show("未处理异常：\n" + e.Exception.Message, "L4D2 地图生成控制台",
                MessageBoxButtons.OK, MessageBoxIcon.Error);
        }

        /// <summary>致命异常弹框（UnhandledException 事件回调）。</summary>
        private static void OnFatalException(object sender, UnhandledExceptionEventArgs e)
        {
            Exception ex = e.ExceptionObject as Exception;
            if (ex != null)
            {
                MessageBox.Show("致命异常：\n" + ex.Message, "L4D2 地图生成控制台",
                    MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        // ====================================================================
        // 自检分支（--selftest）
        // ====================================================================

        /// <summary>
        /// 无界面自检：把类型清单、参数表、构建脚本探测结果写成 JSON。
        /// 返回 0 成功；写文件失败返回 1。不弹窗、不建窗体。
        /// </summary>
        private static int RunSelftest(string outputPath)
        {
            try
            {
                // 探测仓库根（含 tool\build_all_15maps.ps1 的目录）
                string repoRoot = DetectRepoRoot();
                string batchPath = CombineScript(repoRoot, Catalog.BatchScript);
                string singlePath = CombineScript(repoRoot, Catalog.SingleScript);

                StringBuilder sb = new StringBuilder();
                sb.Append("{\n");
                sb.Append("  \"tool\": \"L4D2MapGenConsole\",\n");
                sb.Append("  \"mode\": \"selftest\",\n");
                sb.Append("  \"exePath\": ").Append(J(Escape(Assembly.GetExecutingAssembly().Location))).Append(",\n");
                sb.Append("  \"workingDirectory\": ").Append(J(Escape(Environment.CurrentDirectory))).Append(",\n");
                sb.Append("  \"repoRoot\": ").Append(repoRoot == null ? "null" : J(Escape(repoRoot))).Append(",\n");
                sb.Append("  \"scripts\": {\n");
                sb.Append("    \"batchScript\": ").Append(J(Escape(Catalog.BatchScript))).Append(",\n");
                sb.Append("    \"batchScriptExists\": ").Append(File.Exists(batchPath) ? "true" : "false").Append(",\n");
                sb.Append("    \"singleScript\": ").Append(J(Escape(Catalog.SingleScript))).Append(",\n");
                sb.Append("    \"singleScriptExists\": ").Append(File.Exists(singlePath) ? "true" : "false").Append("\n");
                sb.Append("  },\n");

                // ---- 类型清单（数据来自 Catalog.Types，Catalog 加一条即自动出现在这里）----
                sb.Append("  \"mapTypes\": [\n");
                for (int i = 0; i < Catalog.Types.Count; i++)
                {
                    Catalog.MapType t = Catalog.Types[i];
                    sb.Append("    {\n");
                    sb.Append("      \"key\": ").Append(J(Escape(t.Key))).Append(",\n");
                    sb.Append("      \"label\": ").Append(J(Escape(t.Label))).Append(",\n");
                    sb.Append("      \"levels\": [");
                    for (int j = 0; j < t.Levels.Length; j++)
                    {
                        sb.Append(j == 0 ? "" : ", ");
                        sb.Append(J(Escape(t.Levels[j])));
                    }
                    sb.Append("]\n");
                    sb.Append(i == Catalog.Types.Count - 1 ? "    }\n" : "    },\n");
                }
                sb.Append("  ],\n");

                // ---- 天气取值域（来自 Catalog.WeatherOptions）----
                sb.Append("  \"weatherOptions\": [\n");
                for (int i = 0; i < Catalog.WeatherOptions.Count; i++)
                {
                    KeyValuePair<string, string> kv = Catalog.WeatherOptions[i];
                    string tail = (i == Catalog.WeatherOptions.Count - 1) ? " }\n" : " },\n";
                    sb.Append("    { \"label\": ").Append(J(Escape(kv.Key))).Append(", \"id\": ").Append(J(Escape(kv.Value))).Append(tail);
                }
                sb.Append("  ],\n");

                // ---- 时段取值域（来自 Catalog.TimeOptions）----
                sb.Append("  \"timeOptions\": [\n");
                for (int i = 0; i < Catalog.TimeOptions.Count; i++)
                {
                    KeyValuePair<string, string> kv = Catalog.TimeOptions[i];
                    string tail = (i == Catalog.TimeOptions.Count - 1) ? " }\n" : " },\n";
                    sb.Append("    { \"label\": ").Append(J(Escape(kv.Key))).Append(", \"id\": ").Append(J(Escape(kv.Value))).Append(tail);
                }
                sb.Append("  ],\n");

                // ---- 默认值（来自 Catalog 常量）----
                sb.Append("  \"defaults\": {\n");
                sb.Append("    \"center\": ").Append(J(Escape(Catalog.DefaultCenter))).Append(",\n");
                sb.Append("    \"outRoot\": ").Append(J(Escape(Catalog.DefaultOutRoot))).Append("\n");
                sb.Append("  },\n");

                // ---- 参数表：反射 BuildOptions 的全部公共实例字段（控制台对外暴露的参数面）----
                sb.Append("  \"parameterTable\": [\n");
                FieldInfo[] fields = typeof(BuildOptions).GetFields(BindingFlags.Public | BindingFlags.Instance);
                BuildOptions sample = new BuildOptions();
                for (int i = 0; i < fields.Length; i++)
                {
                    FieldInfo f = fields[i];
                    object v = f.GetValue(sample);
                    string valText = (v == null) ? "null" : Escape(v.ToString());
                    string tail = (i == fields.Length - 1) ? " }\n" : " },\n";
                    sb.Append("    { \"field\": ").Append(J(Escape(f.Name)))
                      .Append(", \"type\": ").Append(J(Escape(f.FieldType.Name)))
                      .Append(", \"default\": ").Append(J(valText))
                      .Append(tail);
                }
                sb.Append("  ]\n");

                sb.Append("}\n");

                // 输出目录不存在则创建；JSON 用 UTF-8 无 BOM 写盘
                string fullOut = Path.GetFullPath(outputPath);
                string dir = Path.GetDirectoryName(fullOut);
                if (!string.IsNullOrEmpty(dir) && !Directory.Exists(dir)) Directory.CreateDirectory(dir);
                File.WriteAllText(fullOut, sb.ToString(), new UTF8Encoding(false));
                return 0;
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine("selftest failed: " + ex.Message);
                return 1;
            }
        }

        /// <summary>JSON 字符串字面量包裹：内容已转义，外面再加一对双引号。</summary>
        private static string J(string escaped)
        {
            return "\"" + escaped + "\"";
        }

        /// <summary>转义 JSON 字符串内容（引号 / 反斜杠 / 换行回车制表符 / 其余控制字符）。</summary>
        private static string Escape(string s)
        {
            if (s == null) return "";
            StringBuilder b = new StringBuilder(s.Length);
            foreach (char ch in s)
            {
                switch (ch)
                {
                    case '"': b.Append("\\\""); break;
                    case '\\': b.Append("\\\\"); break;
                    case '\n': b.Append("\\n"); break;
                    case '\r': b.Append("\\r"); break;
                    case '\t': b.Append("\\t"); break;
                    default:
                        if (ch < 0x20) b.Append("\\u").Append(((int)ch).ToString("X4"));
                        else b.Append(ch);
                        break;
                }
            }
            return b.ToString();
        }

        /// <summary>
        /// 从程序集位置向上探测仓库根（含 tool\build_all_15maps.ps1 的目录）；
        /// 探测不到时退回常见默认工作区，仍找不到返回 null。
        /// </summary>
        private static string DetectRepoRoot()
        {
            DirectoryInfo dir = new DirectoryInfo(AppContext.BaseDirectory);
            for (DirectoryInfo d = dir; d != null; d = d.Parent)
            {
                if (File.Exists(Path.Combine(d.FullName, Catalog.BatchScript)))
                    return d.FullName;
            }
            string fallback = @"C:\Users\<user>\Documents\agent-workspace\default-workspace";
            if (File.Exists(Path.Combine(fallback, Catalog.BatchScript))) return fallback;
            return null;
        }

        /// <summary>按探测到的仓库根拼脚本全路径；根未探测到时返回相对路径（供存在性判断）。</summary>
        private static string CombineScript(string repoRoot, string rel)
        {
            if (repoRoot == null) return rel;
            return Path.Combine(repoRoot, rel);
        }
    }
}
