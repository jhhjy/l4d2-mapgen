// MapGenApp.cs —— 现实坐标 → L4D2 地图生成器（Windows 桌面程序）
// 编译：csc /nologo /target:winexe /codepage:65001 /out:地图生成器-demo.exe /win32icon:tool\app.ico tool\MapGenApp.cs /r:System.Windows.Forms.dll /r:System.Drawing.dll
using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Text;
using System.Windows.Forms;

namespace MapGen
{
    // 现代深色卡片
    public class ModernCard : Panel
    {
        public string Title = "";
        public ModernCard()
        {
            DoubleBuffered = true;
            BackColor = Color.FromArgb(20, 27, 37);
            ForeColor = Color.FromArgb(226, 236, 246);
        }
        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            g.SmoothingMode = System.Drawing.Drawing2D.SmoothingMode.AntiAlias;
            var rect = new Rectangle(0, 0, Width - 1, Height - 1);
            using (var path = Round(rect, 10))
            using (var fill = new SolidBrush(Color.FromArgb(255, 252, 246)))
                g.FillPath(fill, path);
            using (var path = Round(rect, 10))
            using (var pen = new Pen(Color.FromArgb(226, 219, 208), 1f))
                g.DrawPath(pen, path);
            using (var f = new Font("Microsoft YaHei UI", 9.5f, FontStyle.Bold))
            using (var b = new SolidBrush(Color.FromArgb(94, 112, 96)))
                g.DrawString(Title, f, b, 14, 8);
            using (var line = new Pen(Color.FromArgb(190, 115, 80), 2f))
                g.DrawLine(line, 14, 29, 52, 29);
        }
        static System.Drawing.Drawing2D.GraphicsPath Round(Rectangle r, int radius)
        {
            var p = new System.Drawing.Drawing2D.GraphicsPath();
            int d = radius * 2;
            p.AddArc(r.X, r.Y, d, d, 180, 90);
            p.AddArc(r.Right - d, r.Y, d, d, 270, 90);
            p.AddArc(r.Right - d, r.Bottom - d, d, d, 0, 90);
            p.AddArc(r.X, r.Bottom - d, d, d, 90, 90);
            p.CloseFigure();
            return p;
        }
    }

    // 现代按钮：圆角、主按钮橙色、次按钮深灰
    public class ModernButton : Button
    {
        public bool Primary { get; set; }
        public bool Success { get; set; }
        public ModernButton()
        {
            FlatStyle = FlatStyle.Flat;
            FlatAppearance.BorderSize = 0;
            ForeColor = Color.FromArgb(230, 238, 247);
            BackColor = Color.FromArgb(33, 43, 56);
            Font = new Font("Microsoft YaHei UI", 9.5f, FontStyle.Bold);
            Cursor = Cursors.Hand;
            DoubleBuffered = true;
        }
        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            g.SmoothingMode = System.Drawing.Drawing2D.SmoothingMode.AntiAlias;
            var c = Primary ? Color.FromArgb(198, 122, 88) : Success ? Color.FromArgb(111, 143, 113) : Color.FromArgb(237, 232, 223);
            if (!Enabled) c = Color.FromArgb(224, 219, 210);
            var rect = new Rectangle(0, 0, Width - 1, Height - 1);
            using (var path = Round(rect, 7))
            using (var b = new SolidBrush(c))
                g.FillPath(b, path);
            Color textColor = (Primary || Success) ? Color.White : Color.FromArgb(48, 53, 57);
            TextRenderer.DrawText(g, Text, Font, rect, textColor,
                TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);
        }
        static System.Drawing.Drawing2D.GraphicsPath Round(Rectangle r, int radius)
        {
            var p = new System.Drawing.Drawing2D.GraphicsPath();
            int d = radius * 2;
            p.AddArc(r.X, r.Y, d, d, 180, 90);
            p.AddArc(r.Right - d, r.Y, d, d, 270, 90);
            p.AddArc(r.Right - d, r.Bottom - d, d, d, 0, 90);
            p.AddArc(r.X, r.Bottom - d, d, d, 90, 90);
            p.CloseFigure();
            return p;
        }
    }

    // 启动界面：深色电影感 + 个性化欢迎
    public class SplashForm : Form
    {
        readonly System.Windows.Forms.Timer timer;
        int frame;

        public SplashForm()
        {
            FormBorderStyle = FormBorderStyle.None;
            StartPosition = FormStartPosition.CenterScreen;
            Size = new Size(680, 380);
            BackColor = Color.FromArgb(10, 13, 20);
            DoubleBuffered = true;
            TopMost = true;

            timer = new System.Windows.Forms.Timer { Interval = 120 };
            timer.Tick += (s, e) =>
            {
                frame++;
                if (frame > 14) { timer.Stop(); Close(); }
                Invalidate();
            };
            timer.Start();
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            g.SmoothingMode = System.Drawing.Drawing2D.SmoothingMode.AntiAlias;
            using (var bg = new System.Drawing.Drawing2D.LinearGradientBrush(
                ClientRectangle, Color.FromArgb(245, 239, 230), Color.FromArgb(226, 210, 192), 35f))
                g.FillRectangle(bg, ClientRectangle);

            using (var glow = new SolidBrush(Color.FromArgb(50, 214, 155, 120)))
                g.FillEllipse(glow, -80, 250, 360, 200);

            using (var accent = new Pen(Color.FromArgb(190, 110, 78), 4))
                g.DrawLine(accent, 54, 96, 54, 184);

            using (var titleFont = new Font("Microsoft YaHei UI", 27f, FontStyle.Bold))
            using (var white = new SolidBrush(Color.FromArgb(48, 43, 38)))
                g.DrawString("MAZE ALONE", titleFont, white, 76, 82);
            using (var subFont = new Font("Microsoft YaHei UI", 12f))
            using (var soft = new SolidBrush(Color.FromArgb(105, 92, 80)))
                g.DrawString("现实坐标 · 求生之路2 地图生成器 Demo", subFont, soft, 80, 144);
            // Demo 角标：一眼区分正式版和演示版，避免拿错旧 exe。
            using (var badge = new SolidBrush(Color.FromArgb(198, 122, 88)))
                g.FillRectangle(badge, 574, 34, 62, 24);
            using (var badgeFont = new Font("Microsoft YaHei UI", 8.5f, FontStyle.Bold))
                g.DrawString("DEMO", badgeFont, Brushes.White, 589, 38);
            using (var smallFont = new Font("Microsoft YaHei UI", 10f))
            using (var dim = new SolidBrush(Color.FromArgb(120, 108, 96)))
            {
                g.DrawString("欢迎，" + Environment.UserName + "。正在准备生成环境…", smallFont, dim, 80, 190);
                g.DrawString("高楼 / 地铁 / 移动迷宫 / 海岛 / 麦田 / 爬山", smallFont, dim, 80, 218);
                g.DrawString("v3.1 Demo  ·  OSM + L4D2 nav + 一键安装", smallFont, dim, 80, 244);
            }

            string dots = new string('.', (frame % 4) + 1);
            using (var loadFont = new Font("Consolas", 10f))
            using (var green = new SolidBrush(Color.FromArgb(92, 130, 94)))
                g.DrawString("SYSTEM READY " + dots, loadFont, green, 80, 292);
            using (var line = new Pen(Color.FromArgb(190, 110, 78), 2))
                g.DrawLine(line, 80, 322, 600, 322);
        }
    }

    public class MainForm : Form
    {
        readonly string root;
        TextBox txtLat, txtLon, txtName;
        // 地铁页独立的一套输入（与城市/高楼页互不干扰）
        TextBox txtMetroLat, txtMetroLon, txtMetroName;
        // 麦田页独立输入：半径默认 200m，地图名默认 wheat_demo
        TextBox txtWheatLat, txtWheatLon, txtWheatName;
        NumericUpDown numWheatRadius;
        Button btnIsland, btnWheat;
        TextBox txtOutDir;
        Label lblOutPath;
        NumericUpDown numRadius, numCell, numMetroRadius;
        CheckBox chkRoads, chkGreens, chkWater, chkTrees, chkLamps, chkGenMat, chkTerrain, chkRoute, chkMaze;
        CheckBox chkCompile, chkPackage, chkInstall;
        ComboBox cmbTexSize;
        ComboBox cmbMazeSize;
        ComboBox cmbMazeTheme;
        TextBox txtMazeSeed;
        ComboBox cmbTime, cmbWeather, cmbSkyCat;
        TrackBar trkRain;
        Label lblRain;
        ProgressBar bar;
        Label lblPct, lblStage, lblTime, lblStatus;
        ListBox lstSteps;
        TextBox txtLog;
        Button btnGen, btnGenTex, btnPreview, btnFolder, btnAddons, btnHammer, btnMats;
        Button btnMazeAlone;
        Process proc;
        DateTime started;
        string curStage = "";
        string lastMap = "";
        DateTime lastEtaTime = DateTime.Now;
        int lastPct = -1;
        System.Windows.Forms.Timer stageTimer;
        DateTime lastProgTime = DateTime.Now;
        double etaRate = 0;
        string offlineScene = "";
        Button btnFast, btnFastVis;

        const string GAME = @"D:\SteamLibrary\steamapps\common\Left 4 Dead 2";

        public MainForm()
        {
            root = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
            Text = "现实坐标 → 求生之路2 地图生成器 Demo";
            Size = new Size(1240, 900);
            MinimumSize = new Size(1100, 760);
            StartPosition = FormStartPosition.CenterScreen;
            Font = new Font("Microsoft YaHei UI", 9f);
            BackColor = Color.FromArgb(244, 246, 249);
            try { if (File.Exists(Path.Combine(root, @"tool\app.ico"))) Icon = new Icon(Path.Combine(root, @"tool\app.ico")); } catch { }

            BuildUI();
            BuildShell();
            BuildPages();
            ApplyDarkTheme(this);
            BackColor = Color.FromArgb(246, 242, 235);
            if (txtLog != null) { txtLog.BackColor = Color.FromArgb(252, 250, 245); txtLog.ForeColor = Color.FromArgb(55, 60, 65); }
            if (lstSteps != null) { lstSteps.BackColor = Color.FromArgb(252, 250, 245); lstSteps.ForeColor = Color.FromArgb(55, 60, 65); }
            btnGen.BackColor = Color.FromArgb(198, 122, 88);
            btnGen.ForeColor = Color.White;
            btnMazeAlone.BackColor = Color.FromArgb(111, 143, 113);
            btnMazeAlone.ForeColor = Color.White;
            stageTimer = new System.Windows.Forms.Timer { Interval = 1000 };
            stageTimer.Tick += (s, e) => TickStage();
            Log("提示：完整编译含 vvis，大图可能 3~10 分钟；日常验收请用快速编译。");
            Log("欢迎使用现实坐标地图生成器");
            Log("步骤：填经纬度 → 生成地图 → 自动编译/打包 → 附加战役 列表 或 控制台 map <名字>");
        }

        void BuildShell()
        {
            // 移除旧顶部栏/状态栏
            var remove = new System.Collections.Generic.List<Control>();
            foreach (Control c in Controls)
                if (c.Dock == DockStyle.Top || c.Dock == DockStyle.Bottom) remove.Add(c);
            foreach (var c in remove) { Controls.Remove(c); c.Dispose(); }

            var sidebar = new Panel { Dock = DockStyle.Left, Width = 220, BackColor = Color.FromArgb(235, 230, 221) };
            Controls.Add(sidebar);
            sidebar.Controls.Add(new Label
            {
                Text = "MAZE", ForeColor = Color.FromArgb(55, 62, 58), Font = new Font("Microsoft YaHei UI", 22f, FontStyle.Bold),
                Location = new Point(24, 26), AutoSize = true
            });
            sidebar.Controls.Add(new Label
            {
                Text = "ALONE STUDIO", ForeColor = Color.FromArgb(172, 98, 70), Font = new Font("Microsoft YaHei UI", 10f, FontStyle.Bold),
                Location = new Point(26, 67), AutoSize = true
            });
            sidebar.Controls.Add(new Label
            {
                Text = "地图生成控制台  v3.1 Demo", ForeColor = Color.FromArgb(122, 118, 108), Font = new Font("Microsoft YaHei UI", 8.5f),
                Location = new Point(26, 92), AutoSize = true
            });

            var content = new Panel { Dock = DockStyle.Fill, AutoScroll = true, BackColor = Color.FromArgb(246, 242, 235) };
            Controls.Add(content);
            content.BringToFront();

            var pageTitle = new Label
            {
                Text = "城市地图生成", ForeColor = Color.FromArgb(45, 51, 55),
                Font = new Font("Microsoft YaHei UI", 18f, FontStyle.Bold), Location = new Point(20, 14), AutoSize = true
            };
            content.Controls.Add(pageTitle);
            content.Controls.Add(new Label
            {
                Text = "OSM 街区 · 真实高程 · 自动编译打包安装", ForeColor = Color.FromArgb(128, 124, 113),
                Font = new Font("Microsoft YaHei UI", 9f), Location = new Point(22, 48), AutoSize = true
            });

            // 把旧界面所有控件放进内容区
            var move = new System.Collections.Generic.List<Control>();
            foreach (Control c in Controls) if (c != sidebar && c != content) move.Add(c);
            foreach (var c in move) { Controls.Remove(c); content.Controls.Add(c); }

            var navs = new System.Collections.Generic.List<ModernButton>();
            Func<string, int, int, string, ModernButton> navMake = (text, y, target, title) =>
            {
                var b = new ModernButton { Text = text, Location = new Point(18, y), Size = new Size(184, 42) };
                b.Click += (s, e) =>
                {
                    content.AutoScrollPosition = new Point(0, target);
                    pageTitle.Text = title;
                    foreach (var n in navs) { n.Success = false; n.Invalidate(); }
                    b.Success = true; b.Invalidate();
                };
                sidebar.Controls.Add(b); navs.Add(b); return b;
            };
            var navCity = navMake("高楼", 130, 0, "高楼地图生成");
            navMake("地铁", 180, 300, "地铁网络");
            navMake("移动迷宫", 230, 700, "移动迷宫");
            navMake("运行日志", 280, 300, "运行日志");
            var navAbout = navMake("关于 / 工具", 330, 980, "关于 / 工具");
            navCity.Success = true;

            var statusLabel = new Label
            {
                Dock = DockStyle.Bottom, Height = 56, ForeColor = Color.FromArgb(110, 106, 96),
                Font = new Font("Microsoft YaHei UI", 8.5f), Padding = new Padding(20, 8, 8, 8),
                Text = "工作区：" + root + "\n游戏：Left 4 Dead 2"
            };
            lblStatus = statusLabel;
            sidebar.Controls.Add(statusLabel);

            BackColor = Color.FromArgb(246, 242, 235);
            if (txtLog != null) { txtLog.BackColor = Color.FromArgb(252, 250, 245); txtLog.ForeColor = Color.FromArgb(55, 60, 65); }
            if (lstSteps != null) { lstSteps.BackColor = Color.FromArgb(252, 250, 245); lstSteps.ForeColor = Color.FromArgb(55, 60, 65); }
        }
        void BuildPages()
        {
            Panel content = null, sidebar = null;
            foreach (Control c in Controls)
            {
                if (c is Panel && c.Dock == DockStyle.Fill) content = (Panel)c;
                if (c is Panel && c.Dock == DockStyle.Left) sidebar = (Panel)c;
            }
            if (content == null || sidebar == null) return;

            Label pageTitle = null;
            foreach (Control c in content.Controls)
                if (c is Label && c.Top < 70 && c.Left < 100) { pageTitle = (Label)c; break; }

            var pageCity = new Panel { Location = new Point(0, 76), Size = new Size(360, 790), BackColor = Color.FromArgb(246, 242, 235) };
            var pageMaze = new Panel { Location = new Point(0, 76), Size = new Size(360, 790), BackColor = Color.FromArgb(246, 242, 235), Visible = false };
            var pageMetro = new Panel { Location = new Point(0, 76), Size = new Size(360, 790), BackColor = Color.FromArgb(246, 242, 235), Visible = false };
            var pageIsland = new Panel { Location = new Point(0, 76), Size = new Size(360, 790), BackColor = Color.FromArgb(246, 242, 235), Visible = false };
            var pageWheat = new Panel { Location = new Point(0, 76), Size = new Size(360, 790), BackColor = Color.FromArgb(246, 242, 235), Visible = false };
            var pageAscent = new Panel { Location = new Point(0, 76), Size = new Size(360, 790), BackColor = Color.FromArgb(246, 242, 235), Visible = false };
            var pageMore = new Panel { Location = new Point(0, 76), Size = new Size(360, 790), BackColor = Color.FromArgb(246, 242, 235), Visible = false };
            content.Controls.Add(pageCity); content.Controls.Add(pageMaze); content.Controls.Add(pageMetro);
            content.Controls.Add(pageIsland); content.Controls.Add(pageWheat); content.Controls.Add(pageAscent); content.Controls.Add(pageMore);
            pageCity.BringToFront(); pageMaze.BringToFront(); pageMetro.BringToFront();
            pageIsland.BringToFront(); pageWheat.BringToFront(); pageAscent.BringToFront(); pageMore.BringToFront();

            // 城市页：把左侧旧控件收进去
            var move = new System.Collections.Generic.List<Control>();
            foreach (Control c in content.Controls)
            {
                if (c == pageCity || c == pageMaze || c == pageMetro || c == pageIsland ||
                    c == pageWheat || c == pageAscent || c == pageMore || c == btnMazeAlone) continue;
                if (c.Left < 360 && c.Top >= 70) move.Add(c);
            }
            foreach (var c in move)
            {
                content.Controls.Remove(c);
                c.Top -= 76;
                pageCity.Controls.Add(c);
            }

            // 迷宫页
            pageMaze.Controls.Add(new Label
            {
                Text = "移动迷宫", ForeColor = Color.FromArgb(45, 51, 55),
                Font = new Font("Microsoft YaHei UI", 14f, FontStyle.Bold), Location = new Point(12, 10), AutoSize = true
            });
            pageMaze.Controls.Add(new Label
            {
                Text = "电影感移动墙迷宫，机关会周期性改变通路。", ForeColor = Color.FromArgb(120, 116, 106),
                Font = new Font("Microsoft YaHei UI", 9f), Location = new Point(12, 42), AutoSize = true
            });
            pageMaze.Controls.Add(new Label
            {
                Text = "迷宫规模", ForeColor = Color.FromArgb(55, 60, 65),
                Location = new Point(12, 80), AutoSize = true
            });
            cmbMazeSize = new ComboBox
            {
                DropDownStyle = ComboBoxStyle.DropDownList, Location = new Point(92, 77),
                Size = new Size(160, 26)
            };
            cmbMazeSize.Items.AddRange(new object[] { "11×11", "15×15", "19×19" });
            cmbMazeSize.SelectedIndex = 1;
            pageMaze.Controls.Add(cmbMazeSize);

            // 【11-24 主题化】迷宫类型：不同材质 + 不同空间结构 + 不同机关密度。
            // 这里只传英文 id 给 build_maze_alone.ps1，中文只用于显示。
            pageMaze.Controls.Add(new Label
            {
                Text = "迷宫类型", ForeColor = Color.FromArgb(55, 60, 65),
                Location = new Point(12, 116), AutoSize = true
            });
            cmbMazeTheme = new ComboBox
            {
                DropDownStyle = ComboBoxStyle.DropDownList, Location = new Point(92, 113),
                Size = new Size(170, 26)
            };
            cmbMazeTheme.Items.AddRange(new object[]
            {
                "夜城街区 · 水泥+钠灯",
                "山洞坑道 · 岩层+矿灯",
                "机关核心 · 金属+刀盘",
                "地下设施 · 混凝土+管线",
                "荒废遗迹 · 砖墙+断柱",
                "随机混合 · 每局抽一种"
            });
            cmbMazeTheme.SelectedIndex = 0;
            pageMaze.Controls.Add(cmbMazeTheme);

            // 种子：同一个类型 + 尺寸 + 种子 = 同一张图；换数字就换布局，方便抽图。
            pageMaze.Controls.Add(new Label
            {
                Text = "布局种子", ForeColor = Color.FromArgb(55, 60, 65),
                Location = new Point(12, 152), AutoSize = true
            });
            txtMazeSeed = new TextBox
            {
                Text = "20261112", Location = new Point(92, 149),
                Size = new Size(170, 26)
            };
            pageMaze.Controls.Add(txtMazeSeed);

            pageMaze.Controls.Add(new Label
            {
                Text = "11×11 快速探索   ·   15×15 标准   ·   19×19 长篇\n换种子 = 换布局；类型决定材质、空间结构与机关密度。",
                ForeColor = Color.FromArgb(135, 130, 120),
                Font = new Font("Microsoft YaHei UI", 8.5f), Location = new Point(12, 184),
                Size = new Size(336, 42)
            });

            btnMazeAlone.Text = "🏃 生成移动迷宫";
            btnMazeAlone.Size = new Size(340, 46);
            btnMazeAlone.Location = new Point(12, 232);
            content.Controls.Remove(btnMazeAlone);
            pageMaze.Controls.Add(btnMazeAlone);

            pageMaze.Controls.Add(new Label
            {
                Text = "已包含：旋转墙、滑动门、单向闸门、节奏地刺、\n队友出生点、尸潮点、街景与出口结算。\n\n山洞：岩层墙 + 钟乳石 + 中央岩柱\n机关：警示条金属 + 旋转刀盘 + 高频活动墙\n地下：混凝土 + 管线 + 封闭顶板\n遗迹：低矮砖墙 + 断柱 + 露天晨昏光",
                ForeColor = Color.FromArgb(105, 102, 94), Font = new Font("Microsoft YaHei UI", 9f),
                Location = new Point(14, 300), Size = new Size(330, 190)
            });

            // 地铁页：与"高楼"并列的独立类型，整张图沉到地下
            pageMetro.Controls.Add(new Label
            {
                Text = "地铁网络", ForeColor = Color.FromArgb(45, 51, 55),
                Font = new Font("Microsoft YaHei UI", 14f, FontStyle.Bold), Location = new Point(12, 10), AutoSize = true
            });
            pageMetro.Controls.Add(new Label
            {
                Text = "整张地图沉到地下：站厅 + L 形隧道 + 地面入口竖井。", ForeColor = Color.FromArgb(120, 116, 106),
                Font = new Font("Microsoft YaHei UI", 9f), Location = new Point(12, 42), AutoSize = true
            });
            pageMetro.Controls.Add(new Label { Text = "纬度", ForeColor = Color.FromArgb(55, 60, 65), Location = new Point(12, 80), AutoSize = true });
            txtMetroLat = new TextBox { Text = "30.5728", Location = new Point(70, 77), Size = new Size(110, 24) };
            pageMetro.Controls.Add(txtMetroLat);
            pageMetro.Controls.Add(new Label { Text = "经度", ForeColor = Color.FromArgb(55, 60, 65), Location = new Point(190, 80), AutoSize = true });
            txtMetroLon = new TextBox { Text = "104.0668", Location = new Point(236, 77), Size = new Size(108, 24) };
            pageMetro.Controls.Add(txtMetroLon);
            pageMetro.Controls.Add(new Label { Text = "半径/米", ForeColor = Color.FromArgb(55, 60, 65), Location = new Point(12, 114), AutoSize = true });
            numMetroRadius = new NumericUpDown { Minimum = 20, Maximum = 600, Value = 260, Increment = 10, Location = new Point(94, 112), Size = new Size(80, 24) };
            pageMetro.Controls.Add(numMetroRadius);
            pageMetro.Controls.Add(new Label { Text = "地图名", ForeColor = Color.FromArgb(55, 60, 65), Location = new Point(12, 148), AutoSize = true });
            txtMetroName = new TextBox { Text = "metro_final", Location = new Point(94, 145), Size = new Size(250, 24) };
            pageMetro.Controls.Add(txtMetroName);

            var btnMetro = new ModernButton
            {
                Primary = true, Text = "🚇  生成地铁地图", Location = new Point(12, 192), Size = new Size(336, 46),
                ForeColor = Color.White, Font = new Font("Microsoft YaHei UI", 11f, FontStyle.Bold)
            };
            btnMetro.Click += (s, e) => StartGenerate(true);
            pageMetro.Controls.Add(btnMetro);

            pageMetro.Controls.Add(new Label
            {
                Text = "生成后直接编译、打包 .vpk 并装进 addons。\n" +
                       "站厅之间靠 L 形隧道连通，入口井从地面通到站台。\n" +
                       "走廊窄、掩体多，适合近距离遭遇战。",
                ForeColor = Color.FromArgb(105, 102, 94), Font = new Font("Microsoft YaHei UI", 9f),
                Location = new Point(14, 256), Size = new Size(330, 140)
            });

            // 海岛页：已有 3 关生成管线，但旧版 GUI 没有入口，这里补上
            pageIsland.Controls.Add(new Label
            {
                Text = "三关连续战役", ForeColor = Color.FromArgb(45, 51, 55),
                Font = new Font("Microsoft YaHei UI", 12f, FontStyle.Bold), Location = new Point(12, 10), AutoSize = true
            });
            pageIsland.Controls.Add(new Label
            {
                Text = "沉船湾 → 山脊 → 灯塔，三关连续；真实海岛地形 + 海面/码头。", ForeColor = Color.FromArgb(120, 116, 106),
                Font = new Font("Microsoft YaHei UI", 9f), Location = new Point(12, 42), Size = new Size(332, 40)
            });
            pageIsland.Controls.Add(new Label
            {
                Text = "① 沉船湾 · 环岛路线  ② 山脊穿越 · 18m 高差  ③ 灯塔终局 · 救援船",
                ForeColor = Color.FromArgb(80, 86, 82), Font = new Font("Microsoft YaHei UI", 9f),
                Location = new Point(12, 96), Size = new Size(332, 70)
            });
            btnIsland = new ModernButton
            {
                Primary = true, Text = "🏝  生成海岛 3 关 Demo", Location = new Point(12, 178), Size = new Size(336, 46),
                ForeColor = Color.White, Font = new Font("Microsoft YaHei UI", 11f, FontStyle.Bold)
            };
            btnIsland.Click += (s, e) => StartCampaign("island");
            pageIsland.Controls.Add(btnIsland);
            pageIsland.Controls.Add(new Label
            {
                Text = "输出到 maps\\_demo_island\\<时间戳>，不覆盖已定稿的 island_c1/c2/c3。\n" +
                       "Demo 版跳过 vvis，先求快速看到可走的三关；正式发布再跑完整编译。",
                ForeColor = Color.FromArgb(105, 102, 94), Font = new Font("Microsoft YaHei UI", 9f),
                Location = new Point(14, 240), Size = new Size(330, 120)
            });

            // 麦田页：单图农场，默认半径 200m，和定稿 wheat_c1 同一套晨雾/土路口径
            pageWheat.Controls.Add(new Label
            {
                Text = "单图农场参数", ForeColor = Color.FromArgb(45, 51, 55),
                Font = new Font("Microsoft YaHei UI", 12f, FontStyle.Bold), Location = new Point(12, 10), AutoSize = true
            });
            pageWheat.Controls.Add(new Label
            {
                Text = "单图 · 农舍 + 红谷仓 + 麦田块 + 9m 土路 + 干草捆", ForeColor = Color.FromArgb(120, 116, 106),
                Font = new Font("Microsoft YaHei UI", 9f), Location = new Point(12, 42), AutoSize = true
            });
            pageWheat.Controls.Add(new Label { Text = "纬度", ForeColor = Color.FromArgb(55, 60, 65), Location = new Point(12, 80), AutoSize = true });
            txtWheatLat = new TextBox { Text = "30.6495", Location = new Point(70, 77), Size = new Size(110, 24) };
            pageWheat.Controls.Add(txtWheatLat);
            pageWheat.Controls.Add(new Label { Text = "经度", ForeColor = Color.FromArgb(55, 60, 65), Location = new Point(190, 80), AutoSize = true });
            txtWheatLon = new TextBox { Text = "104.0655", Location = new Point(236, 77), Size = new Size(108, 24) };
            pageWheat.Controls.Add(txtWheatLon);
            pageWheat.Controls.Add(new Label { Text = "半径/米", ForeColor = Color.FromArgb(55, 60, 65), Location = new Point(12, 114), AutoSize = true });
            numWheatRadius = new NumericUpDown { Minimum = 80, Maximum = 400, Value = 200, Increment = 10, Location = new Point(94, 112), Size = new Size(80, 24) };
            pageWheat.Controls.Add(numWheatRadius);
            pageWheat.Controls.Add(new Label { Text = "地图名", ForeColor = Color.FromArgb(55, 60, 65), Location = new Point(12, 148), AutoSize = true });
            txtWheatName = new TextBox { Text = "wheat_demo", Location = new Point(94, 145), Size = new Size(250, 24) };
            pageWheat.Controls.Add(txtWheatName);

            btnWheat = new ModernButton
            {
                Primary = true, Text = "🌾  生成麦田地图 Demo", Location = new Point(12, 192), Size = new Size(336, 46),
                ForeColor = Color.White, Font = new Font("Microsoft YaHei UI", 11f, FontStyle.Bold)
            };
            btnWheat.Click += (s, e) => StartWheat();
            pageWheat.Controls.Add(btnWheat);
            pageWheat.Controls.Add(new Label
            {
                Text = "输出到 maps\\_demo_wheat\\<时间戳>，不覆盖已定稿的 wheat_c1。\n" +
                       "预留参数：晨雾、土路宽 9m、半径 200m；后续可继续加农场密度滑杆。",
                ForeColor = Color.FromArgb(105, 102, 94), Font = new Font("Microsoft YaHei UI", 9f),
                Location = new Point(14, 254), Size = new Size(330, 100)
            });

            // 爬山页：独立生成器，位移山体 + 五段之字盘山道 + 三油桶/三发电机
            pageAscent.Controls.Add(new Label
            {
                Text = "爬山 / 攀升", ForeColor = Color.FromArgb(45, 51, 55),
                Font = new Font("Microsoft YaHei UI", 14f, FontStyle.Bold), Location = new Point(12, 10), AutoSize = true
            });
            pageAscent.Controls.Add(new Label
            {
                Text = "位移山体 + 之字盘山道：从山脚爬到 1500 单位高差的山顶。",
                ForeColor = Color.FromArgb(120, 116, 106), Font = new Font("Microsoft YaHei UI", 9f),
                Location = new Point(12, 42), Size = new Size(334, 38)
            });
            pageAscent.Controls.Add(new Label
            {
                Text = "地形种子", ForeColor = Color.FromArgb(55, 60, 65),
                Location = new Point(12, 92), AutoSize = true
            });
            var txtAscentSeed = new TextBox
            {
                Text = "20261124", Location = new Point(92, 89),
                Size = new Size(170, 26)
            };
            pageAscent.Controls.Add(txtAscentSeed);
            var btnAscent = new ModernButton
            {
                Primary = true, Text = "⛰  生成爬山地图", Location = new Point(12, 132), Size = new Size(336, 46),
                ForeColor = Color.White, Font = new Font("Microsoft YaHei UI", 11f, FontStyle.Bold)
            };
            btnAscent.Click += (s, e) =>
            {
                string script = Path.Combine(root, @"tool\build_ascent_alone.ps1");
                string seed = txtAscentSeed == null ? "20261124" : txtAscentSeed.Text.Trim();
                if (seed.Length == 0) seed = "20261124";
                // 只允许数字/短横线，防止把命令行引号和空格带进 pwsh 参数
                var clean = new StringBuilder();
                foreach (char ch in seed) if (char.IsDigit(ch) || ch == '-') clean.Append(ch);
                if (clean.Length == 0) clean.Append("20261124");
                Run("生成爬山地图 · seed " + clean,
                    "pwsh",
                    "-NoProfile -ExecutionPolicy Bypass -File \"" + script + "\" -Seed \"" + clean + "\"");
            };
            pageAscent.Controls.Add(btnAscent);
            pageAscent.Controls.Add(new Label
            {
                Text = "已包含：4608×4608 位移山体、五段之字盘山道、\n" +
                       "三桶汽油、三台发电机、山顶安全屋、夜间山雾。\n" +
                       "首次生成会在游戏里自动 nav_mark_walkable + nav_generate，\n" +
                       "比普通迷宫多约 20~40 秒；完成后自动打包并装进 addons。",
                ForeColor = Color.FromArgb(105, 102, 94), Font = new Font("Microsoft YaHei UI", 9f),
                Location = new Point(14, 196), Size = new Size(330, 150)
            });

            // 未来类型占位页
            pageMore.Controls.Add(new Label
            {
                Text = "更多地图类型", ForeColor = Color.FromArgb(45, 51, 55),
                Font = new Font("Microsoft YaHei UI", 14f, FontStyle.Bold), Location = new Point(12, 10), AutoSize = true
            });
            pageMore.Controls.Add(new Label
            {
                Text = "这里预留扩展位：塔防、生存、竞速、剧情章节等。\n每种类型会有自己的参数页，共用右侧进度和日志。",
                ForeColor = Color.FromArgb(110, 106, 96), Font = new Font("Microsoft YaHei UI", 9f),
                Location = new Point(14, 54), Size = new Size(330, 120)
            });

            // 重建左侧导航，只切换页面，不再滚动
            var old = new System.Collections.Generic.List<Control>();
            foreach (Control c in sidebar.Controls)
                if (c is ModernButton) old.Add(c);
            foreach (var c in old) { sidebar.Controls.Remove(c); c.Dispose(); }

            var navs = new System.Collections.Generic.List<ModernButton>();
            Func<string, int, Panel, string, ModernButton> navMake = (text, y, page, title) =>
            {
                var b = new ModernButton { Text = text, Location = new Point(18, y), Size = new Size(184, 42) };
                b.Click += (s, e) =>
                {
                    pageCity.Visible = false; pageMaze.Visible = false; pageMetro.Visible = false;
                    pageIsland.Visible = false; pageWheat.Visible = false; pageAscent.Visible = false; pageMore.Visible = false;
                    page.Visible = true; page.BringToFront();
                    if (pageTitle != null) pageTitle.Text = title;
                    foreach (var n in navs) { n.Success = false; n.Invalidate(); }
                    b.Success = true; b.Invalidate();
                };
                sidebar.Controls.Add(b); navs.Add(b); return b;
            };
            var navCity = navMake("高楼", 130, pageCity, "高楼地图生成");
            navMake("地铁", 180, pageMetro, "地铁网络");
            navMake("移动迷宫", 230, pageMaze, "移动迷宫");
            navMake("海岛", 280, pageIsland, "海岛战役");
            navMake("麦田", 330, pageWheat, "麦田农场");
            navMake("爬山", 380, pageAscent, "爬山 / 攀升");
            navMake("更多类型", 430, pageMore, "更多地图类型");
            navCity.Success = true;
        }

        void ApplyDarkTheme(Control parent)
        {
            foreach (Control c in parent.Controls)
            {
                if (c is Label || c is CheckBox || c is RadioButton)
                    c.ForeColor = Color.FromArgb(47, 53, 58);
                else if (c is TextBox || c is ComboBox || c is ListBox || c is NumericUpDown)
                {
                    c.BackColor = Color.FromArgb(26, 32, 42);
                    c.ForeColor = Color.White;
                }
                else if (c is Button)
                {
                    var b = (Button)c;
                    b.FlatStyle = FlatStyle.Flat;
                    b.BackColor = Color.FromArgb(34, 42, 55);
                    b.ForeColor = Color.FromArgb(52, 58, 62);
                    b.FlatAppearance.BorderColor = Color.FromArgb(70, 84, 104);
                }
                else if (c is Panel || c is GroupBox)
                    c.BackColor = Color.FromArgb(247, 244, 238);
                ApplyDarkTheme(c);
            }
        }

        void BuildUI()
        {
            // 顶部品牌栏
            var hdr = new Panel { Dock = DockStyle.Top, Height = 72, BackColor = Color.FromArgb(18, 28, 40) };
            hdr.Paint += (s, e) => { using (var br = new System.Drawing.Drawing2D.LinearGradientBrush(hdr.ClientRectangle, Color.FromArgb(20, 32, 48), Color.FromArgb(55, 92, 130), 20f)) e.Graphics.FillRectangle(br, hdr.ClientRectangle); };
            hdr.Controls.Add(new Label
            {
                Text = "现实坐标 → 求生之路 2 地图生成器 Demo", ForeColor = Color.White,
                Font = new Font("Microsoft YaHei UI", 15f, FontStyle.Bold),
                Location = new Point(18, 8), AutoSize = true
            });
            hdr.Controls.Add(new Label
            {
                Text = "v3.1 Demo · OSM 街区 + 真实高程地形 + 官方素材 + 自动贴图",
                ForeColor = Color.FromArgb(200, 220, 240), Location = new Point(20, 38), AutoSize = true
            });
            Controls.Add(hdr);

            var status = new Panel { Dock = DockStyle.Bottom, Height = 26, BackColor = Color.FromArgb(228, 232, 238) };
            lblStatus = new Label { Dock = DockStyle.Fill, TextAlign = ContentAlignment.MiddleLeft, Padding = new Padding(10, 0, 0, 0) };
            status.Controls.Add(lblStatus);
            Controls.Add(status);

            // 左侧参数
            var grpArea = Card("① 区域", 12, 76, 340, 170);
            grpArea.Controls.Add(L("纬度", 12, 26, 52));
            txtLat = T("30.5728", 68, 24, 100); grpArea.Controls.Add(txtLat);
            grpArea.Controls.Add(L("经度", 172, 26, 52));
            txtLon = T("104.0668", 226, 24, 108); grpArea.Controls.Add(txtLon);
            grpArea.Controls.Add(L("半径/米", 12, 58, 80));
            numRadius = new NumericUpDown { Minimum = 20, Maximum = 600, Value = 220, Increment = 10, Location = new Point(94, 56), Size = new Size(74, 24) };
            grpArea.Controls.Add(numRadius);
            grpArea.Controls.Add(L("格/米", 176, 58, 58));
            numCell = new NumericUpDown { Minimum = 8, Maximum = 64, Value = 8, Increment = 4, Location = new Point(236, 56), Size = new Size(60, 24) };
            grpArea.Controls.Add(numCell);
            grpArea.Controls.Add(L("地图名", 12, 90, 92));
            txtName = T("chengdu_final", 106, 88, 218); grpArea.Controls.Add(txtName);
            grpArea.Controls.Add(L("提示：最大边长自动限制 520 m，防止地图过大", 12, 120, 318));
            grpArea.Controls.Add(L("雨量", 12, 144, 48));
            trkRain = new TrackBar { Minimum = 0, Maximum = 200, Value = 100, TickFrequency = 25, Location = new Point(58, 138), Size = new Size(190, 32) };
            lblRain = L("100%", 252, 144, 46);
            trkRain.Scroll += (s2, e2) => { lblRain.Text = trkRain.Value + "%"; };
            grpArea.Controls.Add(trkRain);
            grpArea.Controls.Add(lblRain);

            var grpLayer = Card("② 图层", 12, 258, 340, 160);
            chkRoads = C("道路", 12, 24, 80, true); chkGreens = C("绿地", 94, 24, 80, true);
            chkWater = C("水面", 176, 24, 80, true); chkTrees = C("树木", 258, 24, 80, true);
            chkLamps = C("路灯", 12, 50, 76, true); chkTerrain = C("真实地形(DEM)", 92, 50, 140, false);
            chkGenMat = C("程序化贴图", 12, 76, 124, true);
            chkRoute = C("路线式布局(非矩形)", 12, 100, 172, false);
            chkMaze = C("迷宫", 258, 100, 72, false);
            var btnRandom = new ModernButton { Text = "🎲 随机地点", Location = new Point(190, 98), Size = new Size(134, 26), FlatStyle = FlatStyle.Flat };
            btnRandom.Click += (s, e) => RandomPlace();
            grpLayer.Controls.Add(btnRandom);
            grpLayer.Controls.AddRange(new Control[] { chkRoads, chkGreens, chkWater, chkTrees, chkLamps, chkTerrain, chkGenMat, chkRoute, chkMaze });
            grpLayer.Controls.Add(L("贴图尺寸", 146, 76, 70));
            cmbTexSize = new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList, Location = new Point(220, 74), Size = new Size(78, 24) };
            cmbTexSize.Items.AddRange(new object[] { "128", "256", "512" }); cmbTexSize.SelectedIndex = 1;
            grpLayer.Controls.Add(cmbTexSize);
            cmbSkyCat = new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList, Location = new Point(12, 128), Size = new Size(200, 24) };
            cmbSkyCat.Items.AddRange(new object[] { "天空盒自动分类", "上午", "中午", "傍晚", "晚上", "其他" });
            cmbSkyCat.SelectedIndex = 0;
            grpLayer.Controls.Add(cmbSkyCat);

            var grpOut = Card("③ 输出", 12, 426, 340, 152);
            chkCompile = C("编译 BSP", 12, 24, 100, true);
            chkPackage = C("打包 addon(.vpk)", 116, 24, 158, true);
            chkInstall = C("装进游戏 addons", 12, 50, 150, true);
            grpOut.Controls.AddRange(new Control[] { chkCompile, chkPackage, chkInstall });
            grpOut.Controls.Add(L("时段", 12, 76, 54));
            cmbTime = new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList, Location = new Point(70, 74), Size = new Size(70, 24) };
            cmbTime.Items.AddRange(new object[] { "自动", "白天", "黄昏", "夜晚" }); cmbTime.SelectedIndex = 0;
            grpOut.Controls.Add(cmbTime);
            grpOut.Controls.Add(L("天气", 148, 76, 54));
            cmbWeather = new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList, Location = new Point(204, 74), Size = new Size(126, 24) };
            cmbWeather.Items.AddRange(new object[] { "自动", "晴天", "阴天", "小雨", "雷暴大雨", "雪天" });
            cmbWeather.SelectedIndex = 0;
            grpOut.Controls.Add(cmbWeather);

            // —— 输出目录：可改 + 实时显示最终绝对路径 ——
            grpOut.Controls.Add(L("输出目录", 12, 104, 92));
            txtOutDir = T(LoadOutDir(), 106, 102, 156);
            txtOutDir.TextChanged += (s, e) => UpdateOutPath();
            grpOut.Controls.Add(txtOutDir);
            var btnPick = new Button { Text = "…", Location = new Point(270, 100), Size = new Size(46, 28), FlatStyle = FlatStyle.Flat };
            btnPick.Click += (s, e) => PickOutDir();
            grpOut.Controls.Add(btnPick);
            lblOutPath = new Label { Text = "", Location = new Point(14, 128), Size = new Size(312, 18), ForeColor = Color.Gray, AutoEllipsis = true };
            grpOut.Controls.Add(lblOutPath);
            txtName.TextChanged += (s, e) => UpdateOutPath();
            UpdateOutPath();

            btnGen = new ModernButton
            {
                Primary = true,
                Text = "▶  生成地图", Location = new Point(12, 586), Size = new Size(340, 46),
                ForeColor = Color.White,
                Font = new Font("Microsoft YaHei UI", 11f, FontStyle.Bold)
            };
            btnGen.Click += (s, e) => StartGenerate();
            Controls.Add(btnGen);

            btnGenTex = SmallBtn("生成/更新贴图", 12, 640, 164); btnGenTex.Click += (s, e) => Run("生成贴图", "node", "\"tool/gen-textures.mjs\" --size " + cmbTexSize.SelectedItem);
            btnPreview = SmallBtn("查看预览", 188, 640, 164); btnPreview.Click += (s, e) => OpenPreview();
            btnFolder = SmallBtn("打开输出目录", 12, 678, 164); btnFolder.Click += (s, e) => OpenPath(GetOutDir());
            btnAddons = SmallBtn("打开 addons", 188, 678, 164); btnAddons.Click += (s, e) => OpenPath(Path.Combine(GAME, @"left4dead2\addons"));
            btnHammer = SmallBtn("用 Hammer++ 打开", 12, 716, 164); btnHammer.Click += (s, e) => OpenHammer();
            btnMats = SmallBtn("装材质到游戏", 188, 716, 164); btnMats.Click += (s, e) => InstallMaterials();

            btnFast = SmallBtn("快速编译(不跑VIS)", 12, 754, 164); btnFast.Click += (s, e) => CompileFast();
            btnFastVis = SmallBtn("完整编译(含VIS)", 188, 754, 164); btnFastVis.Click += (s, e) => CompileFast(true);

            btnMazeAlone = SmallBtn("🏃 生成移动迷宫", 12, 792, 340);
            btnMazeAlone.BackColor = Color.FromArgb(46, 125, 50);
            btnMazeAlone.ForeColor = Color.White;
            btnMazeAlone.FlatAppearance.BorderSize = 0;
            btnMazeAlone.Click += (s, e) =>
            {
                string script = Path.Combine(root, @"tool\build_maze_alone.ps1");
                string t = cmbMazeSize.SelectedItem == null ? "15×15" : cmbMazeSize.SelectedItem.ToString();
                int size = 15;
                int.TryParse(t.Split('×')[0], out size);
                string[] themeIds = { "city", "cave", "mechanism", "facility", "ruins", "random" };
                int ti = cmbMazeTheme == null ? 0 : cmbMazeTheme.SelectedIndex;
                if (ti < 0 || ti >= themeIds.Length) ti = 0;
                string seed = txtMazeSeed == null ? "20261112" : txtMazeSeed.Text.Trim();
                if (seed.Length == 0) seed = "20261112";
                // 只允许数字和短横线，避免把命令行引号/空格带进 pwsh 参数
                var clean = new System.Text.StringBuilder();
                foreach (char ch in seed) if (char.IsDigit(ch) || ch == '-') clean.Append(ch);
                if (clean.Length == 0) clean.Append("20261112");
                string theme = themeIds[ti];
                string seedArg = clean.ToString();
                Run("生成移动迷宫 · " + cmbMazeTheme.SelectedItem,
                    "pwsh",
                    "-NoProfile -ExecutionPolicy Bypass -File \"" + script + "\" -Size " + size +
                    " -Theme " + theme + " -Seed \"" + seedArg + "\"");
            };
            Controls.Add(btnMazeAlone);

            // 右侧进度
            var grpProg = Card("生成进度", 364, 76, 580, 250);
            bar = new ProgressBar { Location = new Point(16, 34), Size = new Size(546, 26), Minimum = 0, Maximum = 100 };
            grpProg.Controls.Add(bar);
            lblPct = new Label { Text = "—", Font = new Font("Microsoft YaHei UI", 22f, FontStyle.Bold), ForeColor = Color.FromArgb(38, 92, 140), Location = new Point(16, 66), AutoSize = true };
            grpProg.Controls.Add(lblPct);
            lblStage = new Label { Text = "等待开始", Font = new Font("Microsoft YaHei UI", 10f), Location = new Point(110, 78), Size = new Size(440, 22) };
            grpProg.Controls.Add(lblStage);
            lblTime = new Label { Text = "", ForeColor = Color.Gray, Location = new Point(110, 102), AutoSize = true };
            grpProg.Controls.Add(lblTime);
            grpProg.Controls.Add(new Label { Text = "步骤", ForeColor = Color.Gray, Location = new Point(16, 120), AutoSize = true });
            lstSteps = new ListBox { Location = new Point(16, 140), Size = new Size(546, 96), BorderStyle = BorderStyle.None, Font = new Font("Consolas", 9f) };
            grpProg.Controls.Add(lstSteps);

            var grpLog = Card("运行日志", 364, 336, 580, 396);
            txtLog = new TextBox
            {
                Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Both, WordWrap = false,
                BackColor = Color.FromArgb(26, 30, 36), ForeColor = Color.Gainsboro,
                Font = new Font("Consolas", 9f), BorderStyle = BorderStyle.None,
                Location = new Point(12, 24), Size = new Size(556, 360)
            };
            grpLog.Controls.Add(txtLog);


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

            lblStatus.Text = "工作区：" + root;
        }

        ModernCard Card(string title, int x, int y, int w, int h)
        {
            var g = new ModernCard { Title = title, Location = new Point(x, y), Size = new Size(w, h) };
            Controls.Add(g); return g;
        }
        Label L(string t, int x, int y, int w) { return new Label { Text = t, Location = new Point(x, y), AutoSize = true, MinimumSize = new Size(w, 20) }; }
        TextBox T(string t, int x, int y, int w) { return new TextBox { Text = t, Location = new Point(x, y), Size = new Size(w, 24), BorderStyle = BorderStyle.FixedSingle }; }
        CheckBox C(string t, int x, int y, int w, bool on) { return new CheckBox { Text = t, Location = new Point(x, y), AutoSize = true, MinimumSize = new Size(w, 22), Checked = on }; }
        ModernButton SmallBtn(string t, int x, int y, int w)
        {
            var b = new ModernButton { Text = t, Location = new Point(x, y), Size = new Size(w, 34) };
            Controls.Add(b); return b;
        }

        void Log(string s)
        {
            txtLog.AppendText(s + "\r\n");
            txtLog.SelectionStart = txtLog.TextLength;
            txtLog.ScrollToCaret();
        }

        void SetBusy(bool busy)
        {
            foreach (var c in new Control[] { btnGen, btnGenTex, btnPreview, btnFolder, btnAddons, btnHammer, btnMats, btnIsland, btnWheat }) c.Enabled = !busy;
            btnGen.Text = busy ? "生成中…" : "▶  生成地图";
            Cursor = busy ? Cursors.WaitCursor : Cursors.Default;
        }

        void ResetProgress()
        {
            bar.Style = ProgressBarStyle.Blocks;
            bar.Value = 0; lblPct.Text = "0%"; lblStage.Text = "准备中…"; lblTime.Text = "";
            lastProgTime = DateTime.Now;
            lstSteps.Items.Clear(); curStage = ""; started = DateTime.Now;
        }

        void UpdateProgress(int pct, string stage)
        {
            if (pct < 0) pct = 0; if (pct > 100) pct = 100;
            bar.Style = ProgressBarStyle.Blocks;
            lastProgTime = DateTime.Now;
            bar.Value = pct; lblPct.Text = pct + "%"; lblStage.Text = stage;
            if (stage != curStage)
            {
                if (curStage.Length > 0)
                {
                    int i = lstSteps.Items.IndexOf("▶ " + curStage);
                    if (i >= 0) lstSteps.Items[i] = "✓ " + curStage;
                }
                curStage = stage;
                if (!lstSteps.Items.Contains("▶ " + stage)) lstSteps.Items.Add("▶ " + stage);
            }
            if (pct >= 3 && pct < 100)
            {
                var el = DateTime.Now - started;
                // 用最近 8 秒的进度增量估速率，避免"24% 时显示还剩 14 秒"这种离谱值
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
                var eta = etaRate > 0.01 ? (100 - pct) / etaRate : -1;
                lblTime.Text = eta < 0 ? string.Format("已用 {0} 秒 · 剩余时间估算中…", (int)el.TotalSeconds) : string.Format("已用 {0} 秒 · 预计剩余 {1} 秒", (int)el.TotalSeconds, Math.Max(0, (int)eta));
            }
            else if (pct >= 100)
            {
                lblTime.Text = "总耗时 " + (int)(DateTime.Now - started).TotalSeconds + " 秒";
            }
        }

        void RandomPlace()
        {
            string[][] cities = new string[][] {
                new string[]{"chongqing","29.5630","106.5516"},
                new string[]{"guilin","25.2736","110.2900"},
                new string[]{"lijiang","26.8721","100.2299"},
                new string[]{"qingdao","36.0671","120.3826"},
                new string[]{"xiamen","24.4798","118.0894"},
                new string[]{"lhasa","29.6520","91.1721"},
                new string[]{"xian","34.3416","108.9398"},
                new string[]{"chengdu","30.5728","104.0668"},
                new string[]{"hangzhou","30.2741","120.1551"},
                new string[]{"harbin","45.8038","126.5350"},
                new string[]{"kunming","25.0389","102.7183"},
                new string[]{"sanya","18.2528","109.5119"},
            };
            var rnd = new Random();
            var c = cities[rnd.Next(cities.Length)];
            txtLat.Text = c[1];
            txtLon.Text = c[2];
            txtName.Text = c[0] + "_" + rnd.Next(1000, 9999);
            UpdateOutPath();
            Log("随机地点：" + c[0] + " (" + c[1] + ", " + c[2] + ")");
        }

        void HandleDrop(string path)
        {
            try
            {
                string ext = Path.GetExtension(path).ToLowerInvariant();
                if (ext == ".vmf")
                {
                    string exe = Path.Combine(GAME, @"bin\hammerplusplus.exe");
                    if (File.Exists(exe)) { Process.Start(new ProcessStartInfo(exe, "\"" + path + "\"")); Log("拖入 VMF，已用 Hammer++ 打开：" + path); }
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

        void CompileFast(bool withVis = false)
        {
            string vmf = string.IsNullOrEmpty(lastMap) ? "" : Path.Combine(GetOutDir(), lastMap + ".vmf");
            if (string.IsNullOrEmpty(vmf) || !File.Exists(vmf))
            {
                vmf = Path.Combine(GetOutDir(), txtName.Text.Trim() + ".vmf");
            }
            if (!File.Exists(vmf)) { MessageBox.Show("还没有可编译的 VMF，请先生成地图。", "提示"); return; }
            string script = Path.Combine(root, @"tool\compile-fast.ps1");
            if (!File.Exists(script)) { MessageBox.Show("缺少 tool\\compile-fast.ps1", "提示"); return; }
            string args = "-NoProfile -ExecutionPolicy Bypass -File \"" + script + "\" -Map \"" + vmf + "\"" + (withVis ? " -WithVis" : "");
            Log((withVis ? "完整编译（含 vvis，可能较久）：" : "快速编译（跳过 vvis）：") + vmf);
            Run("编译", "powershell", args);
        }

        void CompileFastPlaceholder() { }

        void StartGenerate() { StartGenerate(false); }

        /// <summary>metro=true 走"地铁"页那套输入与参数，false 走"高楼/城市"页。</summary>
        void StartGenerate(bool metro)
        {
            string lat, lon, name;
            int radius;
            if (metro && txtMetroLat != null)
            {
                lat = txtMetroLat.Text.Trim(); lon = txtMetroLon.Text.Trim(); name = txtMetroName.Text.Trim();
                radius = (int)numMetroRadius.Value;
            }
            else
            {
                lat = txtLat.Text.Trim(); lon = txtLon.Text.Trim(); name = txtName.Text.Trim();
                radius = (int)numRadius.Value;
            }
            if (!System.Text.RegularExpressions.Regex.IsMatch(lat, @"^-?\d+(\.\d+)?$") ||
                !System.Text.RegularExpressions.Regex.IsMatch(lon, @"^-?\d+(\.\d+)?$"))
            { MessageBox.Show("经纬度要十进制度，例如 22.8170 / 108.3665", "输入有误"); return; }
            double latV, lonV;
            if (!double.TryParse(lat, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out latV) ||
                !double.TryParse(lon, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out lonV) ||
                latV < -90 || latV > 90 || lonV < -180 || lonV > 180)
            { MessageBox.Show("纬度必须在 -90 ~ 90，经度必须在 -180 ~ 180。\n你填的是 " + lat + " / " + lon, "坐标越界"); return; }
            if (!System.Text.RegularExpressions.Regex.IsMatch(name, @"^[A-Za-z0-9_\-]+$"))
            { MessageBox.Show("地图名只能用英文/数字/下划线", "输入有误"); return; }
            // 先确认输出目录可写（桌面可能被 Windows 受控文件夹访问保护）
            {
                string od = GetOutDir();
                try
                {
                    Directory.CreateDirectory(od);
                    string probe = Path.Combine(od, ".write_probe.tmp");
                    File.WriteAllText(probe, "x");
                    File.Delete(probe);
                }
                catch (Exception ex)
                {
                    var r = MessageBox.Show("输出目录不可写：\n" + od + "\n\n原因：" + ex.Message +
                        "\n\n（常见于 Windows 受控文件夹访问 / 杀软拦截 / 文件被占用）\n\n改用工作区 maps 目录？",
                        "目录不可写", MessageBoxButtons.YesNo);
                    if (r == DialogResult.Yes) { txtOutDir.Text = Path.Combine(root, "maps"); }
                    return;
                }
            }
            lastMap = name;
            SaveOutDir();

            // 地铁模式：整张图沉到地下，只需要坐标/半径/名字，图层参数不适用
            if (metro)
            {
                var msb = new StringBuilder();
                msb.AppendFormat("\"tool/coord2map.mjs\" --center {0},{1} --radius {2} --name {3} --out-dir \"{4}\"",
                    lat, lon, radius, name, GetOutDir());
                msb.Append(" --metro --no-vscript --compile --package --install-addon");
                Run("生成地铁地图", "node", msb.ToString());
                return;
            }

            var sb = new StringBuilder();
            sb.AppendFormat("\"tool/coord2map.mjs\" --center {0},{1} --radius {2} --name {3} --out-dir \"{4}\"",
                lat, lon, radius, name, GetOutDir());
            sb.Append(" --weather " + WeatherId(cmbWeather.SelectedItem as string));
            sb.Append(" --sky-category " + SkyCatId(cmbSkyCat.SelectedItem as string));
            sb.Append(" --time-of-day " + TimeId(cmbTime.SelectedItem as string));
            sb.Append(" --rain-scale " + ((double)trkRain.Value / 100.0).ToString("0.00", System.Globalization.CultureInfo.InvariantCulture));
            if (chkTerrain.Checked) sb.Append(" --terrain-cell " + (int)numCell.Value); else sb.Append(" --no-terrain");
            if (chkRoute.Checked) sb.Append(" --route");
            if (chkMaze.Checked) sb.Append(" --maze");
            if (!string.IsNullOrEmpty(offlineScene)) sb.Append(" --offline \"" + offlineScene + "\"");
            if (!chkRoads.Checked) sb.Append(" --no-roads");
            if (!chkGreens.Checked) sb.Append(" --no-greens");
            sb.Append(chkWater.Checked ? " --water river" : " --water none");
            if (!chkTrees.Checked) sb.Append(" --no-trees");
            if (!chkLamps.Checked) sb.Append(" --no-lamps");
            if (!chkGenMat.Checked) sb.Append(" --no-gen-materials");
            sb.Append(" --no-vscript");
        if (chkCompile.Checked) sb.Append(" --compile");
            if (chkPackage.Checked) sb.Append(" --package");
            if (chkInstall.Checked) sb.Append(" --install-addon");
            Run("生成地图", "node", sb.ToString());
        }

        /// <summary>海岛/麦田这类“战役级”生成：输出到带时间戳的 demo 子目录，绝不覆盖定稿图。</summary>
        void StartCampaign(string campaign)
        {
            string stamp = DateTime.Now.ToString("MMdd-HHmmss");
            string outDir = Path.Combine(root, "maps", "_demo_" + campaign, stamp);
            try
            {
                Directory.CreateDirectory(outDir);
                string probe = Path.Combine(outDir, ".write_probe.tmp");
                File.WriteAllText(probe, "x");
                File.Delete(probe);
            }
            catch (Exception ex)
            {
                MessageBox.Show("Demo 输出目录不可写：\n" + outDir + "\n\n" + ex.Message, "目录不可写");
                return;
            }
            string script = Path.Combine(root, @"tool\build_campaign.ps1");
            if (!File.Exists(script)) { MessageBox.Show("缺少 tool\\build_campaign.ps1，重新打包生成器。", "提示"); return; }
            string args = "-NoProfile -ExecutionPolicy Bypass -File \"" + script + "\" -Campaign " + campaign +
                          " -OutDir \"" + outDir + "\" -SkipVis";
            Log("Demo 输出目录：" + outDir);
            Log("说明：本次只写 demo 子目录，不碰 maps\\campaign 的定稿地图。");
            Run(campaign == "island" ? "生成海岛 3 关 Demo" : "生成麦田地图 Demo", "pwsh", args);
        }

        /// <summary>麦田单图走 coord2map，尊重页面上的经纬度/半径/地图名，不写死 wheat_c1。</summary>
        void StartWheat()
        {
            string lat = txtWheatLat.Text.Trim();
            string lon = txtWheatLon.Text.Trim();
            string name = txtWheatName.Text.Trim();
            int radius = (int)numWheatRadius.Value;
            if (!System.Text.RegularExpressions.Regex.IsMatch(lat, @"^-?\d+(\.\d+)?$") ||
                !System.Text.RegularExpressions.Regex.IsMatch(lon, @"^-?\d+(\.\d+)?$"))
            { MessageBox.Show("经纬度要十进制度，例如 30.6495 / 104.0655", "输入有误"); return; }
            double latV, lonV;
            if (!double.TryParse(lat, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out latV) ||
                !double.TryParse(lon, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out lonV) ||
                latV < -90 || latV > 90 || lonV < -180 || lonV > 180)
            { MessageBox.Show("纬度必须在 -90 ~ 90，经度必须在 -180 ~ 180。\n你填的是 " + lat + " / " + lon, "坐标越界"); return; }
            if (!System.Text.RegularExpressions.Regex.IsMatch(name, @"^[A-Za-z0-9_\-]+$"))
            { MessageBox.Show("地图名只能用英文/数字/下划线", "输入有误"); return; }
            string stamp = DateTime.Now.ToString("MMdd-HHmmss");
            string outDir = Path.Combine(root, "maps", "_demo_wheat", stamp);
            try
            {
                Directory.CreateDirectory(outDir);
                string probe = Path.Combine(outDir, ".write_probe.tmp");
                File.WriteAllText(probe, "x");
                File.Delete(probe);
            }
            catch (Exception ex)
            {
                MessageBox.Show("麦田输出目录不可写：\n" + outDir + "\n\n" + ex.Message, "目录不可写");
                return;
            }
            // 这组参数与 tool\build_campaign.ps1 的 $FarmBase 保持一致：
            // 农场模式 + 整城压平 + predawn02 晨雾 + 9m 土路；只编译/打包，不自动装 addons。
            var sb = new StringBuilder();
            sb.AppendFormat("\"tool/coord2map.mjs\" --center {0},{1} --radius {2} --name {3} --out-dir \"{4}\"",
                lat, lon, radius, name, outDir);
            sb.Append(" --no-osm --farm --flat-ground --route-shape line --route-rise 12 --ending truck");
            sb.Append(" --material-grass nature/ground_grass02 --material-yard nature/dirt_ext_02 --material-road nature/dirt_ext_02");
            sb.Append(" --tree-density 0.7 --max-trees 220 --max-bushes 400 --max-brushes 5200 --no-full-material-pool");
            sb.Append(" --preset predawn --weather clear --skyname sky_l4d_predawn02_hdr");
            sb.Append(" --fog-start 3200 --fog-end 14000 --fog-color \"210 190 165\" --fog-max-density 1");
            sb.Append(" --compile --package");
            Log("麦田 Demo 输出目录：" + outDir);
            Run("生成麦田地图 Demo", "node", sb.ToString());
        }

        void Run(string label, string exe, string args)
        {
            if (proc != null && !proc.HasExited) { Log("[!] 有任务在运行"); return; }
            SetBusy(true); ResetProgress(); stageTimer.Start();
            Log(""); Log(new string('-', 70)); Log("▶ " + label); Log("  " + exe + " " + args);

            var psi = new ProcessStartInfo(exe, args)
            {
                WorkingDirectory = root, UseShellExecute = false, CreateNoWindow = true,
                RedirectStandardOutput = true, RedirectStandardError = true,
                StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8
            };
            proc = new Process { StartInfo = psi, EnableRaisingEvents = true };
            proc.OutputDataReceived += (s, e) => { if (e.Data != null) HandleLine(e.Data); };
            proc.ErrorDataReceived += (s, e) => { if (e.Data != null) HandleLine(e.Data); };
            proc.Exited += (s, e) => BeginInvoke(new Action(() =>
            {
                int code = 0; try { code = proc.ExitCode; } catch { }
                SetBusy(false);
                if (code == 0) { UpdateProgress(100, "完成"); lblStage.ForeColor = Color.SeaGreen; lblStatus.Text = "✅ 完成"; Log("✅ 完成"); AutoPreview(); }
                else { lblStage.Text = "失败（退出码 " + code + "）"; lblStage.ForeColor = Color.Firebrick; lblStatus.Text = "❌ 失败（" + code + "）"; Log("❌ 失败（退出码 " + code + "）"); }
            }));
            proc.Start();
            proc.BeginOutputReadLine(); proc.BeginErrorReadLine();
        }

        bool TryInstallMazeVpk()
        {
            try
            {
                string src = Path.Combine(root, @"maps\_maze_stage\..vpk");
                if (!File.Exists(src)) return false;
                string addons = Path.Combine(GAME, @"left4dead2\addons");
                string dest = Path.Combine(addons, "maze_alone.vpk");
                string alt = Path.Combine(addons, "zzz_maze_alone.vpk");
                for (int i = 0; i < 4; i++)
                {
                    try
                    {
                        foreach (var name in new[] { "left4dead2", "steam" })
                        {
                            foreach (var p in Process.GetProcessesByName(name)) { try { p.Kill(); } catch { } }
                        }
                        System.Threading.Thread.Sleep(1200);
                        File.Copy(src, dest, true);
                        try { if (File.Exists(alt)) File.Delete(alt); } catch { }
                        return true;
                    }
                    catch { System.Threading.Thread.Sleep(1500); }
                }
                try { File.Copy(src, alt, true); return true; } catch { }
            }
            catch { }
            return false;
        }
        void TickStage()
        {
            if (proc == null || proc.HasExited) return;
            var el = (int)(DateTime.Now - started).TotalSeconds;
            if ((DateTime.Now - lastProgTime).TotalSeconds > 6)
            {
                bar.Style = ProgressBarStyle.Marquee;
                lblStage.Text = (curStage.Length > 0 ? curStage : "准备中") + "（进行中… 已用 " + el + " 秒）";
                lblTime.Text = "已用 " + el + " 秒 · 等待下一阶段进度…";
            }
        }

        void HandleLine(string line)
        {
            BeginInvoke(new Action(() =>
            {
                string raw = (line ?? "").TrimStart('\uFEFF', ' ', '\t');
                int pi = raw.IndexOf("##PROG|");
                if (pi >= 0)
                {
                    var parts = raw.Substring(pi).Split('|');
                    int pct;
                    if (parts.Length >= 3 && int.TryParse(parts[1], out pct))
                        UpdateProgress(pct, string.Join("|", parts, 2, parts.Length - 2).Trim());
                    return;
                }
                if (bar.Value == 0 && proc != null && !proc.HasExited)
                {
                    if (raw.Contains("抓取建筑") || raw.Contains("生成地形")) { UpdateProgress(8, "抓取数据/地形"); return; }
                    if (raw.Contains("铺设道路")) { UpdateProgress(20, "铺设道路"); return; }
                    if (raw.Contains("生成绿地")) { UpdateProgress(30, "绿地/水面"); return; }
                    if (raw.Contains("栽种树木")) { UpdateProgress(40, "树木/植被"); return; }
                    if (raw.Contains("布置路灯")) { UpdateProgress(50, "路灯/街景"); return; }
                    if (raw.Contains("编译通过") || raw.Contains("写入 VMF")) UpdateProgress(70, "写 VMF/编译");
                }
                Log(raw);
            }));
        }

        // ---------------- 输出目录 ----------------
        string OutDirFile { get { return Path.Combine(root, @"tool\.gui-outdir.txt"); } }

        string LoadOutDir()
        {
            try
            {
                if (File.Exists(OutDirFile))
                {
                    var s = File.ReadAllText(OutDirFile).Trim();
                    if (s.Length > 0) return s;
                }
            }
            catch { }
            return Path.Combine(root, "maps");
        }

        void SaveOutDir()
        {
            try { File.WriteAllText(OutDirFile, GetOutDir()); } catch { }
        }

        /// <summary>把输入框里的目录解析成绝对路径（相对路径按工作区解析，支持 %ENV%）</summary>
        string GetOutDir()
        {
            string raw = (txtOutDir == null ? "" : txtOutDir.Text).Trim();
            if (raw.Length == 0) raw = Path.Combine(root, "maps");
            try
            {
                raw = Environment.ExpandEnvironmentVariables(raw);
                if (!Path.IsPathRooted(raw)) raw = Path.Combine(root, raw);
                return Path.GetFullPath(raw);
            }
            catch { return raw; }
        }

        void UpdateOutPath()
        {
            if (lblOutPath == null) return;
            string n = txtName.Text.Trim();
            if (n.Length == 0) n = "<地图名>";
            lblOutPath.Text = "→ " + Path.Combine(GetOutDir(), n + ".vmf");
        }

        void PickOutDir()
        {
            var dlg = new FolderBrowserDialog();
            dlg.Description = "选择地图输出目录（VMF / BSP / 预览图都写到这里）";
            dlg.SelectedPath = GetOutDir();
            dlg.ShowNewFolderButton = true;
            if (dlg.ShowDialog() == DialogResult.OK)
            {
                txtOutDir.Text = dlg.SelectedPath;
                UpdateOutPath();
                SaveOutDir();
                Log("输出目录已改为：" + dlg.SelectedPath);
            }
        }

        /// <summary>界面中文 → coord2map 的天气 id</summary>
        static string SkyCatId(string s)
        {
            switch (s)
            {
                case "上午": return "morning";
                case "中午": return "noon";
                case "傍晚": return "evening";
                case "晚上": return "night";
                case "其他": return "other";
                default: return "auto";
            }
        }
        static string WeatherId(string s)
        {
            switch (s)
            {
                case "晴天": return "clear";
                case "阴天": return "overcast";
                case "小雨": return "rain";
                case "雷暴大雨": return "storm";
                case "雪天": return "snow";
                default: return "auto";
            }
        }

        /// <summary>界面中文 → coord2map 的时段 id</summary>
        static string TimeId(string s)
        {
            switch (s)
            {
                case "白天": return "day";
                case "黄昏": return "dusk";
                case "夜晚": return "night";
                default: return "auto";
            }
        }

        void AutoPreview()
        {
            if (lastMap.Length == 0) return;
            string json = Path.Combine(GetOutDir(), lastMap + ".json");
            string png = Path.Combine(GetOutDir(), lastMap + ".png");
            if (!File.Exists(json)) return;
            try
            {
                var p = Process.Start(new ProcessStartInfo("pwsh", "-NoProfile -File \"tool/render-preview.ps1\" -Json \"" + json + "\" -Out \"" + png + "\"")
                { WorkingDirectory = root, UseShellExecute = false, CreateNoWindow = true });
                p.WaitForExit(60000);
                Log("📄 地图位置：" + Path.Combine(GetOutDir(), lastMap + ".vmf"));
                Log("预览已更新：" + png);
            }
            catch { }
            lastMap = "";
        }

        void OpenPreview()
        {
            string png = Path.Combine(GetOutDir(), txtName.Text.Trim() + ".png");
            if (File.Exists(png)) Process.Start(png);
            else MessageBox.Show("还没有预览图：\n" + png + "\n\n请先生成地图。", "提示");
        }

        void OpenHammer()
        {
            string vmf = Path.Combine(GetOutDir(), txtName.Text.Trim() + ".vmf");
            if (!File.Exists(vmf) && !string.IsNullOrEmpty(lastMap))
                vmf = Path.Combine(GetOutDir(), lastMap + ".vmf");
            string exe = Path.Combine(GAME, @"bin\hammerplusplus.exe");
            if (!File.Exists(vmf)) { MessageBox.Show("还没有 VMF，请先生成地图（可取消编译/打包）。", "提示"); return; }
            if (!File.Exists(exe)) { MessageBox.Show("没找到 Hammer++：" + exe, "提示"); return; }
            try
            {
                // 工作目录必须是 bin，否则 Hammer++ 找不到自己的 dll，启动后瞬间退出（表现为"点了没反应"）
                var psi = new ProcessStartInfo(exe, "\"" + vmf + "\"");
                psi.WorkingDirectory = Path.GetDirectoryName(exe);
                psi.UseShellExecute = true;
                var proc = Process.Start(psi);
                Log("已启动 Hammer++（pid " + (proc != null ? proc.Id.ToString() : "?") + "）：" + vmf);
            }
            catch (Exception ex)
            {
                Log("启动 Hammer++ 失败：" + ex.Message);
                MessageBox.Show("启动 Hammer++ 失败：\n" + ex.Message + "\n\n可先点「打开输出目录」，再把 VMF 拖进 Hammer。", "提示");
            }
        }

        static bool CopyFileRobust(string src, string dst)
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

        void InstallMaterials()
        {
            string src = Path.Combine(root, @"tool\generated\materials\coord2map");
            string dst = Path.Combine(GAME, @"left4dead2\materials\coord2map");
            if (!Directory.Exists(src)) { MessageBox.Show("还没有生成贴图，请先点“生成/更新贴图”。", "提示"); return; }
            try
            {
                Directory.CreateDirectory(dst);
                var files = Directory.GetFiles(src);
                int ok = 0, fail = 0;
                foreach (var f in files) { if (CopyFileRobust(f, Path.Combine(dst, Path.GetFileName(f)))) ok++; else fail++; }
                Log("已安装 " + files.Length + " 个材质到 " + dst);
                MessageBox.Show("已安装 " + files.Length + " 个材质文件。", "完成");
            }
            catch (Exception ex) { MessageBox.Show("安装失败：" + ex.Message, "错误"); }
        }

        // 目录是否可枚举 / 可写（受控文件夹访问、ACL、只读盘都会让 shell 弹"无法访问指定设备"）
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

        static void OpenPath(string p)
        {
            if (!Directory.Exists(p)) { MessageBox.Show("目录不存在：\n" + p, "提示"); return; }
            // 先试 shell 关联；被拒（受控文件夹/权限）时退回 cmd start，最后再退回在目录里打开一个文件
            try
            {
                Process.Start(new ProcessStartInfo { FileName = p, UseShellExecute = true });
                return;
            }
            catch { }
            try
            {
                Process.Start(new ProcessStartInfo("cmd.exe", "/c start \"\" \"" + p + "\"") { UseShellExecute = false, CreateNoWindow = true });
                return;
            }
            catch { }
            try
            {
                var probeFiles = System.IO.Directory.GetFiles(p, "*", System.IO.SearchOption.TopDirectoryOnly);
                string probe = probeFiles.Length > 0 ? probeFiles[0] : null;
                if (probe != null) { Process.Start(new ProcessStartInfo { FileName = probe, UseShellExecute = true }); return; }
            }
            catch { }
            MessageBox.Show("系统拒绝打开这个目录：\n" + p + "\n\n可以在文件资源管理器地址栏粘贴上面的路径。", "提示");
        }

        [STAThread]
        static void Main(string[] args)
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            using (var splash = new SplashForm()) splash.ShowDialog();
            var f = new MainForm();
            if (args.Length > 0 && args[0] == "--auto")
                f.Shown += (s, e) => f.BeginInvoke(new Action(() => f.StartGenerate()));
            Application.Run(f);
        }
    }
}












































