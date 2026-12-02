// L4D2MapGeneratorLauncher.cs —— 无控制台 C# 启动器
// 用途：双击 exe 时直接拉起 tool/mapgen-gui.ps1，不闪 PowerShell 控制台窗口。
// 说明：这是“启动器”，不是把整个 GUI 重写成 C#；生成器仍复用当前 PowerShell 源码。
using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("L4D2 地图生成器")]
[assembly: AssemblyProduct("L4D2 Map Generator")]
[assembly: AssemblyDescription("L4D2 三关战役地图生成器启动器")]
[assembly: AssemblyCompany("Doubao + DSH")]
[assembly: AssemblyFileVersion("1.1.0.0")]
[assembly: AssemblyInformationalVersion("v1.1 / 20261202-R288")]

namespace L4D2MapGenerator
{
    internal static class Program
    {
        [STAThread]
        private static void Main()
        {
            // 单实例锁：避免用户连点两次开出两个 GUI。
            bool created = false;
            using (var mutex = new Mutex(true, @"Local\L4D2MapGenerator.Launcher", out created))
            {
                if (!created) return;

                // exe 必须与 tool 文件夹同级；发布包里也保持这个结构。
                string root = AppDomain.CurrentDomain.BaseDirectory.TrimEnd(
                    Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
                string gui = Path.Combine(root, "tool", "mapgen-gui.ps1");
                if (!File.Exists(gui))
                {
                    MessageBox.Show(
                        "找不到 GUI 源码：\r\n" + gui + "\r\n\r\n请把 exe 放在生成器根目录（与 tool 文件夹同级）。",
                        "L4D2 地图生成器", MessageBoxButtons.OK, MessageBoxIcon.Error);
                    return;
                }

                string ps = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.System),
                    @"WindowsPowerShell\v1.0\powershell.exe");
                if (!File.Exists(ps))
                {
                    MessageBox.Show("找不到 Windows PowerShell：" + ps,
                        "L4D2 地图生成器", MessageBoxButtons.OK, MessageBoxIcon.Error);
                    return;
                }

                // -WindowStyle Hidden 只隐藏 PowerShell 控制台；GUI 仍由脚本创建并显示。
                string args = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File \"" + gui + "\"";
                var psi = new ProcessStartInfo(ps, args)
                {
                    WorkingDirectory = root,
                    UseShellExecute = false,
                    CreateNoWindow = true,
                    WindowStyle = ProcessWindowStyle.Hidden
                };

                try
                {
                    // 启动器跟随 GUI 生命周期：GUI 不关，启动器就继续持有上面的单实例锁，
                    // 这样用户连点 exe 时第二次启动会被直接挡掉。
                    var child = Process.Start(psi);
                    if (child != null) child.WaitForExit();
                }
                catch (Exception ex)
                {
                    MessageBox.Show("启动失败：\r\n" + ex.Message,
                        "L4D2 地图生成器", MessageBoxButtons.OK, MessageBoxIcon.Error);
                }
            }
        }
    }
}
