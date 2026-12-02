// CaptureUI.cs —— 生成器界面离屏截图，用来验收启动页和新增的海岛/麦田页
// 编译：csc /nologo /target:winexe /codepage:65001 /main:MapGen.CaptureUI /out:tool\capture-ui.exe tool\MapGenApp.cs tool\CaptureUI.cs /r:System.Windows.Forms.dll /r:System.Drawing.dll
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Windows.Forms;

namespace MapGen
{
    public class CaptureUI
    {
        static void Save(Control c, string path)
        {
            using (var bmp = new Bitmap(c.Width, c.Height))
            {
                c.DrawToBitmap(bmp, new Rectangle(0, 0, c.Width, c.Height));
                bmp.Save(path, ImageFormat.Png);
            }
            Console.WriteLine("WROTE " + path);
        }

        [STAThread]
        static void Main(string[] args)
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            string dir = args.Length > 0 ? args[0] : "reports";

            // 1) 启动页
            var splash = new SplashForm();
            splash.CreateControl();
            Save(splash, Path.Combine(dir, "generator_demo_splash.png"));

            // 2) 主界面：放到屏幕外，不打扰真实桌面
            var main = new MainForm();
            main.StartPosition = FormStartPosition.Manual;
            main.Location = new Point(-20000, -20000);
            main.ShowInTaskbar = false;
            main.Show();
            Application.DoEvents();
            Save(main, Path.Combine(dir, "generator_demo_city.png"));

            // 3) 通过导航按钮切到海岛/麦田页；按钮文字是稳定锚点
            foreach (Control c in All(main))
            {
                if (!(c is Button)) continue;
                string t = c.Text.Trim();
                if (t == "海岛" || t == "麦田")
                {
                    ((Button)c).PerformClick();
                    Application.DoEvents();
                    Save(main, Path.Combine(dir, t == "海岛" ? "generator_demo_island.png" : "generator_demo_wheat.png"));
                }
            }
            main.Close();
        }

        // 递归收集所有控件，避免依赖 private 字段
        static System.Collections.Generic.IEnumerable<Control> All(Control parent)
        {
            foreach (Control c in parent.Controls)
            {
                yield return c;
                foreach (var child in All(c)) yield return child;
            }
        }
    }
}
