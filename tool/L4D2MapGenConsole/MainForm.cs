using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Windows.Forms;

namespace L4D2MapGenConsole
{
    /// <summary>
    /// MainForm.cs —— 桌面控制台主窗口
    /// ------------------------------------------------------------------------
    /// 布局（自上而下）：
    ///   1. 工作区根目录条：定位仓库根（含 tool\build_all_15maps.ps1 的目录），可手改/浏览；
    ///   2. 中部：左 = 六类×三关（18 图）目录树；右 = 两个参数页签
    ///      （批量 build_all_15maps.ps1 / 单类 build_type_campaign.ps1）；
    ///   3. 进度条 + 阶段文字 + 已用时间；
    ///   4. 启动 / 停止按钮；
    ///   5. 底部实时日志（滚动）。
    /// 所有参数控件只往 BuildOptions 填值，真正的命令行组装在 BuildLauncher 里，
    /// 参数名严格对齐脚本参数块（见 docs\参数对照表.md）。
    ///
    /// 双轨兼容说明：为迁就 Framework 自带的 C# 5 老编译器，本文件不用
    /// 插值字符串、可空标注、空条件运算符、模式匹配、using 声明等 C# 6+ 语法。
    /// </summary>
    internal sealed class MainForm : Form
    {
        // ---- 工作区与进程 ----
        private readonly BuildLauncher _launcher = new BuildLauncher();
        private readonly System.Windows.Forms.Timer _elapsedTimer = new System.Windows.Forms.Timer();
        private DateTime _startTime;

        // ---- 顶部：工作区根 ----
        private readonly TextBox _txtRoot = new TextBox();
        private readonly Button _btnBrowse = new Button();
        private readonly TextBox _txtExe = new TextBox();

        // ---- 左侧：18 图目录树 ----
        private readonly TreeView _tree = new TreeView();

        // ---- 右侧页签 ----
        private readonly TabControl _tabs = new TabControl();

        // 批量页控件
        private readonly TextBox _txtOutRoot = new TextBox();
        private readonly TextBox _txtTag = new TextBox();
        private readonly TextBox _txtManifest = new TextBox();
        private readonly NumericUpDown _numBatchRadius = MakeNum(0, 600);
        private readonly CheckBox _chkBatchNoCompile = MakeCheck("NoCompile：只出 VMF，不编译");
        private readonly CheckBox _chkBatchReuse = MakeCheck("ReuseArtifacts：复用已有 BSP/NAV，只打包");
        private readonly CheckBox _chkBatchNavGen = MakeCheck("NavGenerate：编译后生成 NAV（脚本默认开）", true);
        private readonly CheckBox _chkBatchNavReuse = MakeCheck("NavReuse：复用旧 NAV");
        private readonly CheckBox _chkBatchSkip = MakeCheck("SkipUnchanged：内容哈希缓存，跳过未改关卡");
        private readonly CheckBox _chkBatchElev = MakeCheck("ElevatorFixLenient：放行电梯门面固化失败");

        // 单类页控件
        private readonly ComboBox _cmbType = new ComboBox();
        private readonly TextBox _txtName = new TextBox();
        private readonly TextBox _txtCenter = new TextBox();
        private readonly TextBox _txtOutDir = new TextBox();
        private readonly NumericUpDown _numSingleRadius = MakeNum(0, 600);
        private readonly ComboBox _cmbWeather = new ComboBox();
        private readonly ComboBox _cmbTime = new ComboBox();
        private readonly CheckBox _chkCompile = MakeCheck("Compile：编译 BSP", true);
        private readonly CheckBox _chkPackage = MakeCheck("Package：三关合并打包 VPK");
        private readonly CheckBox _chkInstall = MakeCheck("Install：安装进游戏 addons");
        private readonly CheckBox _chkSingleReuse = MakeCheck("ReuseArtifacts：复用现成 BSP/NAV 打包（须配 Package）");
        private readonly CheckBox _chkSingleNoCompile = MakeCheck("NoCompile：只出 VMF（与 Compile 互斥）");
        private readonly CheckBox _chkForce = MakeCheck("Force：VMF 已存在则先备份再覆盖");
        private readonly CheckBox _chkSingleNavGen = MakeCheck("NavGenerate：编译后生成 NAV（本脚本默认关）");
        private readonly CheckBox _chkSingleNavReuse = MakeCheck("NavReuse：复用基线 NAV");
        private readonly CheckBox _chkSingleSkip = MakeCheck("SkipUnchanged：阶段内容指纹缓存");
        private readonly CheckBox _chkSingleElev = MakeCheck("ElevatorFixLenient：放行电梯门面固化失败");

        // ---- 脚本链不支持项的只读说明条（种子 / 关卡数：脚本参数块里没有，不能自造参数名）----
        private readonly TextBox _txtSeedInfo = new TextBox();
        private readonly TextBox _txtLevelInfo = new TextBox();

        // ==== R563 直出页控件（新链：coord2map.mjs → chain_first_map.ps1）====
        private readonly TextBox _txtR563Center = new TextBox();
        private readonly TextBox _txtR563Name = new TextBox();
        private readonly TextBox _txtR563Out = new TextBox();
        private readonly NumericUpDown _numR563Radius = MakeNum(16, 400);
        private readonly NumericUpDown _numR563Seed = MakeNum(1, 999999);
        private readonly ComboBox _cmbR563Theme = new ComboBox();
        private readonly CheckBox _chkR563Flat = MakeCheck("--flat-ground：整城压平（城市/地铁/迷宫必须勾，否则 nav 会碎成几百片、主连通率掉到 0.87）", true);
        private readonly Button _btnR563Gen = new Button();
        private readonly Button _btnR563Build = new Button();
        private readonly Button _btnR563Full = new Button();

        // ---- 底部：进度与按钮 ----
        private readonly ProgressBar _bar = new ProgressBar();
        private readonly Label _lblStage = new Label();
        private readonly Label _lblElapsed = new Label();
        private readonly Button _btnStart = new Button();
        private readonly Button _btnStop = new Button();
        private readonly RichTextBox _log = new RichTextBox();

        public MainForm()
        {
            // ---- 窗口基本属性 ----
            // 说明：不要在这里强设 AutoScaleMode=Dpi。程序集是用 in-box csc 编的、
            // 控件坐标全是手写像素值，运行期再切 DPI 模式会按 96/当前DPI 二次缩放，
            // 窗口会被压成 479×169 这种残废尺寸（实测踩过）。
            // 正确做法：保持默认缩放，左栏宽度按“最长图名 + 字号”实测计算（见 BuildMiddle）。
            Text = "L4D2 地图生成控制台（C# 重构版）";
            Width = 1120;
            Height = 800;
            MinimumSize = new Size(960, 680);
            StartPosition = FormStartPosition.CenterScreen;

            // 下拉样式（DropDownList：只选不填）
            _cmbType.DropDownStyle = ComboBoxStyle.DropDownList;
            _cmbWeather.DropDownStyle = ComboBoxStyle.DropDownList;
            _cmbTime.DropDownStyle = ComboBoxStyle.DropDownList;

            // 只读说明条文案
            _txtSeedInfo.Enabled = false;
            _txtSeedInfo.Width = 300;
            _txtSeedInfo.Text = "两个 ps1 脚本均无 -Seed 参数，脚本链不可调种子";
            _txtLevelInfo.Enabled = false;
            _txtLevelInfo.Width = 300;
            _txtLevelInfo.Text = "固定 3 关（c1/c2/c3），脚本无关卡数参数";

            // 进度条 / 标签 / 按钮 / 日志的基础属性
            _bar.Minimum = 0;
            _bar.Maximum = 100;
            _bar.Width = 500;
            _lblStage.AutoSize = true;
            _lblStage.Text = "准备中…";
            _lblElapsed.AutoSize = true;
            _lblElapsed.Text = "";
            _btnStart.Text = "▶ 启动构建";
            _btnStart.Width = 140;
            _btnStart.Height = 36;
            _btnStop.Text = "■ 停止（杀进程树）";
            _btnStop.Width = 160;
            _btnStop.Height = 36;
            _btnStop.Enabled = false;
            _log.Dock = DockStyle.Fill;
            _log.ReadOnly = true;
            _log.BackColor = Color.FromArgb(24, 24, 24);
            _log.ForeColor = Color.Gainsboro;
            _log.Font = new Font("Consolas", 9f);

            // 停靠顺序很关键：WinForms 按“控件集合的倒序”做停靠布局，
            // 所以 Fill 的主分栏必须先加，Top 条和 Bottom 面板后加，否则分栏会从
            // 客户区最顶端铺起，把顶部的种子条/工作区条压在树和页签上面（旧版就是这个问题）。
            // 目标视觉顺序：种子条（最上）→ 工作区条 → 中部 → 底部日志。
            BuildMiddle();
            BuildBottom();
            BuildWorkspaceStrip();
            BuildCommonInfo();
            WireEvents();

            // 启动时定位仓库根
            string detectedRoot = DetectRepoRoot();
            _txtRoot.Text = detectedRoot != null ? detectedRoot : @"C:\Users\<user>\Documents\agent-workspace\default-workspace";
            // 默认用 Windows 自带 powershell.exe：本机若 pwsh 仅由 Microsoft Store 应用别名提供，
            // BuildLauncher 以 UseShellExecute=false + 重定向 stdio 启动时会报“系统无法访问此文件”；
            // 需要 PowerShell 7 时可在界面改为 pwsh 的真实安装路径。
            _txtExe.Text = "powershell.exe";

            // 天气/时段下拉填充（取值域来自 Catalog，核对自 tool\lib\weather.mjs）
            foreach (KeyValuePair<string, string> kv in Catalog.WeatherOptions) _cmbWeather.Items.Add(kv);
            _cmbWeather.DisplayMember = "Key";
            _cmbWeather.ValueMember = "Value";
            _cmbWeather.SelectedIndex = 0;
            foreach (KeyValuePair<string, string> kv in Catalog.TimeOptions) _cmbTime.Items.Add(kv);
            _cmbTime.DisplayMember = "Key";
            _cmbTime.ValueMember = "Value";
            _cmbTime.SelectedIndex = 0;

            // 类型下拉填充（与目录树同源）
            foreach (Catalog.MapType t in Catalog.Types) _cmbType.Items.Add(t);
            _cmbType.DisplayMember = "Label";
            if (_cmbType.Items.Count > 0) _cmbType.SelectedIndex = 0;
        }

        // ====================================================================
        // 界面搭建辅助
        // ====================================================================

        /// <summary>生成一个标准复选框。</summary>
        private static CheckBox MakeCheck(string text, bool @checked = false)
        {
            CheckBox c = new CheckBox();
            c.Text = text;
            c.AutoSize = true;
            c.Checked = @checked;
            c.Margin = new Padding(4, 3, 4, 3);
            return c;
        }

        /// <summary>生成一个数值框。</summary>
        private static NumericUpDown MakeNum(int min, int max)
        {
            NumericUpDown n = new NumericUpDown();
            n.Minimum = min;
            n.Maximum = max;
            n.Width = 100;
            n.Increment = 10;
            return n;
        }

        /// <summary>顶部工作区根目录条（表格布局，随窗口宽度自适应，窄窗口不裁右半边）。</summary>
        private void BuildWorkspaceStrip()
        {
            Panel strip = new Panel();
            strip.Dock = DockStyle.Top;
            strip.Height = 56;
            strip.Padding = new Padding(8);

            // 五列：标签 | 根目录输入框（占满剩余） | 浏览按钮 | Shell 标签 | Shell 输入框
            TableLayoutPanel t = new TableLayoutPanel();
            t.Dock = DockStyle.Fill;
            t.ColumnCount = 5;
            t.RowCount = 1;
            t.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            t.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100F));
            t.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            t.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            t.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 100F));

            Label rootLabel = new Label();
            rootLabel.Text = "工作区根：";
            rootLabel.AutoSize = true;
            rootLabel.Anchor = AnchorStyles.Left;
            t.Controls.Add(rootLabel, 0, 0);

            _txtRoot.Dock = DockStyle.Fill;
            _txtRoot.Margin = new Padding(4, 8, 4, 8);
            t.Controls.Add(_txtRoot, 1, 0);

            _btnBrowse.Text = "浏览…";
            _btnBrowse.Dock = DockStyle.Fill;
            _btnBrowse.Margin = new Padding(4, 6, 4, 6);
            t.Controls.Add(_btnBrowse, 2, 0);

            Label shellLabel = new Label();
            shellLabel.Text = "Shell：";
            shellLabel.AutoSize = true;
            shellLabel.Anchor = AnchorStyles.Left;
            shellLabel.Margin = new Padding(8, 0, 0, 0);
            t.Controls.Add(shellLabel, 3, 0);

            _txtExe.Dock = DockStyle.Fill;
            _txtExe.Margin = new Padding(4, 8, 4, 8);
            t.Controls.Add(_txtExe, 4, 0);

            strip.Controls.Add(t);
            Controls.Add(strip);
        }

        /// <summary>
        /// 公共只读说明条：种子 / 关卡数。
        /// 这两项在两个 ps1 脚本参数块里都不存在，界面只做如实说明，绝不向脚本
        /// 传 -Seed 或关卡数参数（验收⑤：不自造参数名）。
        /// </summary>
        private void BuildCommonInfo()
        {
            Panel info = new Panel();
            info.Dock = DockStyle.Top;
            info.Height = 38;
            info.Padding = new Padding(8, 4, 8, 4);
            info.BackColor = Color.FromArgb(245, 245, 238);

            // 四列：种子标签 | 种子说明（50%） | 关卡标签 | 关卡说明（50%）
            TableLayoutPanel t = new TableLayoutPanel();
            t.Dock = DockStyle.Fill;
            t.ColumnCount = 4;
            t.RowCount = 1;
            t.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            t.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 50F));
            t.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            t.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 50F));

            Label seedLabel = new Label();
            seedLabel.Text = "随机种子：";
            seedLabel.AutoSize = true;
            seedLabel.Anchor = AnchorStyles.Left;
            t.Controls.Add(seedLabel, 0, 0);

            _txtSeedInfo.Dock = DockStyle.Fill;
            _txtSeedInfo.Width = 0;
            _txtSeedInfo.Margin = new Padding(4, 4, 8, 4);
            t.Controls.Add(_txtSeedInfo, 1, 0);

            Label levelLabel = new Label();
            levelLabel.Text = "关卡数：";
            levelLabel.AutoSize = true;
            levelLabel.Anchor = AnchorStyles.Left;
            t.Controls.Add(levelLabel, 2, 0);

            _txtLevelInfo.Dock = DockStyle.Fill;
            _txtLevelInfo.Width = 0;
            _txtLevelInfo.Margin = new Padding(4, 4, 4, 4);
            t.Controls.Add(_txtLevelInfo, 3, 0);

            info.Controls.Add(t);
            Controls.Add(info);
        }

        /// <summary>
        /// 中部：左右分栏（SplitContainer）。
        /// 左 = 六类×三关（18 图）目录树；右 = 两个参数页签。
        /// 用分栏而不是两个 Fill，避免 WinForms 多 Fill 控件互相覆盖。
        /// </summary>
        private void BuildMiddle()
        {
            SplitContainer split = new SplitContainer();
            split.Dock = DockStyle.Fill;
            split.Orientation = Orientation.Vertical;
            split.FixedPanel = FixedPanel.Panel1;
            split.Margin = new Padding(4);
            // 左栏宽度不写死：等树建好后按最长图名的实测像素宽度算（见本方法末尾）

            // ---- 左栏：18 图目录树 ----
            Label head = new Label();
            head.Text = "六类 × 三关（18 图）";
            head.Dock = DockStyle.Top;
            head.Height = 24;
            head.Padding = new Padding(6, 2, 0, 0); // 别让标题贴到窗口左边缘
            head.Font = new Font(Font, FontStyle.Bold);
            split.Panel1.Controls.Add(head);
            _tree.Dock = DockStyle.Fill;
            _tree.CheckBoxes = true;
            _tree.HideSelection = false;
            // 长名字被裁时，鼠标悬停显示完整图名（DPI 缩放下的兜底）
            _tree.ShowNodeToolTips = true;
            split.Panel1.Controls.Add(_tree);
            _tree.BringToFront(); // Fill 控件置底停靠，头部标签压在上方

            foreach (Catalog.MapType t in Catalog.Types)
            {
                TreeNode parent = new TreeNode(t.Label);
                parent.Tag = t.Key;
                parent.ToolTipText = t.Label + "（脚本名 " + t.Key + "，共 " + t.Levels.Length + " 关）";
                foreach (string lv in t.Levels)
                {
                    TreeNode child = new TreeNode(lv);
                    child.Tag = lv;
                    child.ToolTipText = lv;
                    parent.Nodes.Add(child);
                }
                _tree.Nodes.Add(parent);
            }
            _tree.ExpandAll();
            // 展开后强制把第一类滚回顶部，避免启动时目录树停在中段、上面的“海岛/小麦”看不见
            if (_tree.Nodes.Count > 0) _tree.TopNode = _tree.Nodes[0];

            // ---- 右栏：参数页签 ----
            _tabs.Dock = DockStyle.Fill;
            TabPage batch = new TabPage("批量构建（build_all_15maps.ps1）");
            TabPage single = new TabPage("单类三关（build_type_campaign.ps1）");
            TabPage r563 = new TabPage("R563 直出（coord2map）");
            FillBatchTab(batch);
            FillSingleTab(single);
            FillR563Tab(r563);
            _tabs.TabPages.Add(batch);
            _tabs.TabPages.Add(single);
            _tabs.TabPages.Add(r563);
            split.Panel2.Controls.Add(_tabs);

            Controls.Add(split);

            // ---- 左栏宽度实测 ----
            // 图名 "all15_highrise_c1" 是最长的一个；按当前字体量出像素宽度，
            // 再留出复选框(约20px)+缩进(约34px)+滚动条(约24px)+边距，避免文字被裁成省略号。
            // 上限 520，防止小屏上右栏被挤没。
            int namePx = TextRenderer.MeasureText("all15_highrise_c1", _tree.Font).Width;
            int wantLeft = namePx + 100;
            if (wantLeft < 340) wantLeft = 340;
            if (wantLeft > 520) wantLeft = 520;
            split.Panel1MinSize = 280;
            split.Panel2MinSize = 380;
            if (split.Width > wantLeft + split.Panel2MinSize)
                split.SplitterDistance = wantLeft;
        }

        /// <summary>批量页：参数名逐项对齐 build_all_15maps.ps1 参数块。</summary>
        private void FillBatchTab(TabPage page)
        {
            // 页内容比可视区高时允许纵向滚动，避免复选框和底部说明叠在一起
            page.AutoScroll = true;
            int y = 12;
            page.Controls.Add(RowLabel("-OutRoot 产物根目录：", 12, ref y));
            _txtOutRoot.Text = Catalog.DefaultOutRoot;
            page.Controls.Add(FullRow(_txtOutRoot, ref y));
            page.Controls.Add(RowLabel("-Tag 批次后缀（空=稳定名 all15_<type>_cN）：", 12, ref y));
            page.Controls.Add(FullRow(_txtTag, ref y));
            page.Controls.Add(RowLabel("-ManifestPath 产物清单路径（空=默认 reports\\build_manifest.json）：", 12, ref y));
            page.Controls.Add(FullRow(_txtManifest, ref y));
            page.Controls.Add(RowLabel("-Radius 半径/米（参数块已声明；批量脚本当前按类型安全半径，>0 才透传）：", 12, ref y));
            page.Controls.Add(FullRow(_numBatchRadius, ref y));
            CheckBox[] batchChecks = { _chkBatchNoCompile, _chkBatchReuse, _chkBatchNavGen, _chkBatchNavReuse, _chkBatchSkip, _chkBatchElev };
            foreach (CheckBox c in batchChecks)
                page.Controls.Add(FullRow(c, ref y));
            Label note = new Label();
            note.Text = "说明：批量脚本参数块不含天气/种子/关卡数——天气不透传、无 -Seed、三关固定。\n" +
                   "左侧目录树勾选的类型即 -Types；至少勾选一类。";
            note.AutoSize = true;
            note.MaximumSize = new Size(700, 0);
            note.Location = new Point(16, y + 6);
            note.ForeColor = Color.DimGray;
            page.Controls.Add(note);
        }

        /// <summary>单类页：参数名逐项对齐 build_type_campaign.ps1 参数块。</summary>
        private void FillSingleTab(TabPage page)
        {
            page.AutoScroll = true; // 同批量页：内容超高时可滚动
            int y = 12;
            page.Controls.Add(RowLabel("-Type 地图类型：", 12, ref y));
            page.Controls.Add(FullRow(_cmbType, ref y));
            page.Controls.Add(RowLabel("-Name 战役名（英文/数字/下划线/短横）：", 12, ref y));
            page.Controls.Add(FullRow(_txtName, ref y));
            page.Controls.Add(RowLabel("-Center 中心坐标 纬度,经度：", 12, ref y));
            _txtCenter.Text = Catalog.DefaultCenter;
            page.Controls.Add(FullRow(_txtCenter, ref y));
            page.Controls.Add(RowLabel("-OutDir 输出目录（空=脚本默认 maps）：", 12, ref y));
            page.Controls.Add(FullRow(_txtOutDir, ref y));
            page.Controls.Add(RowLabel("-Radius 半径/米（0=不传，脚本默认）：", 12, ref y));
            page.Controls.Add(FullRow(_numSingleRadius, ref y));
            page.Controls.Add(RowLabel("-Weather 天气：", 12, ref y));
            page.Controls.Add(FullRow(_cmbWeather, ref y));
            page.Controls.Add(RowLabel("-TimeOfDay 时段：", 12, ref y));
            page.Controls.Add(FullRow(_cmbTime, ref y));
            CheckBox[] singleChecks = { _chkCompile, _chkPackage, _chkInstall, _chkSingleReuse, _chkSingleNoCompile, _chkForce, _chkSingleNavGen, _chkSingleNavReuse, _chkSingleSkip, _chkSingleElev };
            foreach (CheckBox c in singleChecks)
                page.Controls.Add(FullRow(c, ref y));
            Label note = new Label();
            note.Text = "说明：-Seed 两个脚本均无此参数，脚本链不可调种子；关卡固定 3 关（c1/c2/c3），无该参数。\n" +
                       "Compile / NoCompile / ReuseArtifacts 互斥；ReuseArtifacts 须配 Package（或 Install）。";
            note.AutoSize = true;
            note.MaximumSize = new Size(700, 0);
            note.Location = new Point(16, y + 6);
            note.ForeColor = Color.DimGray;
            page.Controls.Add(note);
        }

        // =====================================================================
        // R563 直出页
        // ---------------------------------------------------------------------
        // 这一页只做三件事，命令行与脚本参数块一一对齐（不自造参数名）：
        //   ① 生成：node tool\coord2map.mjs --center --radius --seed --name
        //           [--metro|--island|--farm|--maze] [--flat-ground] --out --no-compile
        //   ② 编译+门禁：pwsh tool\chain_first_map.ps1 -Vmf -OutDir -Name -SkipShots
        //   ③ 完整链：同上但不带 -SkipShots（会真的装图、起游戏、跑 216 机位实拍，约 40–60 分钟）
        // 为什么另起一页而不是塞进前两页：前两页的参数是旧脚本的（-Type/-Weather/...），
        // 新链的参数形状完全不同，硬塞会让 BuildOptions 越来越歪。
        // =====================================================================
        private void FillR563Tab(TabPage page)
        {
            page.AutoScroll = true;
            int y = 12;
            Label head = new Label();
            head.Text = "R563 生成器直出：不依赖 OSM，按 中心/半径/种子 出图，可直接走门禁与实拍。";
            head.AutoSize = true;
            head.MaximumSize = new Size(720, 0);
            head.ForeColor = Color.DimGray;
            head.Location = new Point(16, y);
            y += 30;
            page.Controls.Add(head);

            page.Controls.Add(RowLabel("--center 中心 纬度,经度：", 12, ref y));
            _txtR563Center.Text = Catalog.DefaultCenter;
            page.Controls.Add(FullRow(_txtR563Center, ref y));

            page.Controls.Add(RowLabel("--name 图名（英文/数字/下划线/短横）：", 12, ref y));
            _txtR563Name.Text = "r563_map";
            page.Controls.Add(FullRow(_txtR563Name, ref y));

            page.Controls.Add(RowLabel("--out 输出目录：", 12, ref y));
            _txtR563Out.Text = @"D:\L4D2_Work\R563_out";
            page.Controls.Add(FullRow(_txtR563Out, ref y));

            page.Controls.Add(RowLabel("--radius 半径/米：", 12, ref y));
            _numR563Radius.Value = 120;
            page.Controls.Add(FullRow(_numR563Radius, ref y));

            page.Controls.Add(RowLabel("--seed 种子（同种子同参数 = 逐字节相同的图）：", 12, ref y));
            _numR563Seed.Value = 2001;
            page.Controls.Add(FullRow(_numR563Seed, ref y));

            page.Controls.Add(RowLabel("主题（影响 --metro/--island/--farm/--maze 开关）：", 12, ref y));
            _cmbR563Theme.DropDownStyle = ComboBoxStyle.DropDownList;
            _cmbR563Theme.Items.Clear();
            _cmbR563Theme.Items.AddRange(new object[] { "城市 city", "地铁 metro", "海岛 island", "田类 farm", "迷宫 maze" });
            _cmbR563Theme.SelectedIndex = 0;
            page.Controls.Add(FullRow(_cmbR563Theme, ref y));

            page.Controls.Add(FullRow(_chkR563Flat, ref y));

            _btnR563Gen.Text = "① 只生成 VMF";
            _btnR563Gen.Height = 30;
            _btnR563Gen.Click += OnR563Gen;
            page.Controls.Add(FullRow(_btnR563Gen, ref y));

            _btnR563Build.Text = "② 编译 + 静态门禁（不起游戏）";
            _btnR563Build.Height = 30;
            _btnR563Build.Click += OnR563Build;
            page.Controls.Add(FullRow(_btnR563Build, ref y));

            _btnR563Full.Text = "③ 完整链：编译 → 门禁 → 216 实拍 → 评分（约 40–60 分钟）";
            _btnR563Full.Height = 30;
            _btnR563Full.BackColor = Color.FromArgb(47, 125, 130);
            _btnR563Full.ForeColor = Color.White;
            _btnR563Full.Click += OnR563Full;
            page.Controls.Add(FullRow(_btnR563Full, ref y));

            Label tip = new Label();
            tip.Text = "说明：③ 会独占游戏（同一时刻不能再开别的实拍）；出图后关掉游戏窗口即自动收尾。\n" +
                       "三档按钮都写进同一套门禁：编译日志 / nav / 截图 全过才算是好图，UNKNOWN 不当 PASS。";
            tip.AutoSize = true;
            tip.MaximumSize = new Size(700, 0);
            tip.Location = new Point(16, y + 8);
            tip.ForeColor = Color.DimGray;
            page.Controls.Add(tip);
        }

        /// <summary>读取本页共用参数并做基本校验（三条命令都要用）。</summary>
        private void ReadR563Inputs(out string root, out string name, out string outDir, out string center)
        {
            root = _txtRoot.Text.Trim();
            if (string.IsNullOrWhiteSpace(root) || !Directory.Exists(root))
                throw new InvalidOperationException("工作区根目录不存在，请先在上方选择仓库根（含 tool\\coord2map.mjs 的目录）。");
            if (!File.Exists(Path.Combine(root, @"tool\coord2map.mjs")))
                throw new InvalidOperationException("这个目录里没有 tool\\coord2map.mjs，不像是当前仓库根。");
            name = _txtR563Name.Text.Trim();
            if (name.Length == 0)
                throw new InvalidOperationException("请填写图名（英文/数字/下划线/短横）。");
            foreach (char ch in name)
            {
                bool ok = (ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z') || (ch >= '0' && ch <= '9') || ch == '_' || ch == '-';
                if (!ok) throw new InvalidOperationException("图名只能含字母、数字、下划线、短横，当前：" + name);
            }
            outDir = _txtR563Out.Text.Trim();
            if (string.IsNullOrWhiteSpace(outDir))
                throw new InvalidOperationException("请填写输出目录。");
            center = _txtR563Center.Text.Trim();
            string[] cs = center.Split(',');
            double lat, lon;
            if (cs.Length != 2 || !double.TryParse(cs[0].Trim(), out lat) || !double.TryParse(cs[1].Trim(), out lon)
                || lat < -90 || lat > 90 || lon < -180 || lon > 180)
                throw new InvalidOperationException("中心坐标格式应为 纬度,经度（如 22.8170,108.3665）。");
        }

        /// <summary>按主题拼生成器的开关（城市不加开关，其余各加一个）。</summary>
        private List<string> R563ThemeFlags()
        {
            List<string> f = new List<string>();
            switch (_cmbR563Theme.SelectedIndex)
            {
                case 1: f.Add("--metro"); break;
                case 2: f.Add("--island"); break;
                case 3: f.Add("--farm"); break;
                case 4: f.Add("--maze"); break;
                default: break;
            }
            if (_chkR563Flat.Checked) f.Add("--flat-ground");
            return f;
        }

        private void OnR563Gen(object sender, EventArgs e)
        {
            try
            {
                string root, name, outDir, center;
                ReadR563Inputs(out root, out name, out outDir, out center);
                Directory.CreateDirectory(outDir);

                List<string> a = new List<string>();
                a.Add(Path.Combine(root, @"tool\coord2map.mjs"));
                a.AddRange(new[] { "--center", center });
                a.AddRange(new[] { "--radius", ((int)_numR563Radius.Value).ToString() });
                a.AddRange(new[] { "--seed", ((int)_numR563Seed.Value).ToString() });
                a.AddRange(new[] { "--name", name });
                a.AddRange(new[] { "--no-osm", "--terrain", "proc" });
                a.AddRange(R563ThemeFlags());
                a.AddRange(new[] { "--out", outDir, "--no-compile" });

                AppendLog("=== R563 生成：" + name + "（seed " + ((int)_numR563Seed.Value) + "） ===");
                _launcher.StartRaw("node", a, root);
            }
            catch (Exception ex)
            {
                MessageBox.Show(this, ex.Message, "R563 生成", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            }
        }

        /// <summary>②③ 共用：调 chain_first_map.ps1（② 带 -SkipShots）。</summary>
        private void RunR563Chain(bool skipShots)
        {
            try
            {
                string root, name, outDir, center;
                ReadR563Inputs(out root, out name, out outDir, out center);
                string vmf = Path.Combine(outDir, name + ".vmf");
                if (!File.Exists(vmf))
                    throw new InvalidOperationException("还没出图：" + vmf + " 不存在，先点 ①。");

                List<string> a = new List<string>();
                a.Add("-NoProfile");
                a.Add("-File");
                a.Add(Path.Combine(root, @"tool\chain_first_map.ps1"));
                a.AddRange(new[] { "-Vmf", vmf });
                a.AddRange(new[] { "-OutDir", Path.Combine(outDir, "work") });
                a.AddRange(new[] { "-Name", name });
                if (skipShots) a.Add("-SkipShots");

                AppendLog(skipShots ? "=== R563 编译+静态门禁（不起游戏） ===" : "=== R563 完整链（会起游戏实拍） ===");
                _launcher.StartRaw("pwsh", a, root);
            }
            catch (Exception ex)
            {
                MessageBox.Show(this, ex.Message, skipShots ? "R563 编译+门禁" : "R563 完整链", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            }
        }

        private void OnR563Build(object sender, EventArgs e) { RunR563Chain(true); }
        private void OnR563Full(object sender, EventArgs e) { RunR563Chain(false); }

        /// <summary>底部区（整条 Dock 到底部）：按钮条 / 进度条带 / 日志 Fill。</summary>
        private void BuildBottom()
        {
            Panel bottom = new Panel();
            bottom.Dock = DockStyle.Bottom;
            bottom.Height = 260;
            bottom.Padding = new Padding(8);

            // 按钮条（Top）
            Panel btns = new Panel();
            btns.Dock = DockStyle.Top;
            btns.Height = 48;
            _btnStart.Location = new Point(8, 6);
            _btnStop.Location = new Point(160, 6);
            _btnStart.BackColor = Color.FromArgb(47, 125, 130);
            _btnStart.ForeColor = Color.White;
            _btnStop.BackColor = Color.Firebrick;
            _btnStop.ForeColor = Color.White;
            btns.Controls.Add(_btnStart);
            btns.Controls.Add(_btnStop);
            bottom.Controls.Add(btns);

            // 进度条条带（Top）
            Panel prog = new Panel();
            prog.Dock = DockStyle.Top;
            prog.Height = 78;
            _bar.Dock = DockStyle.Top;
            _bar.Height = 22;
            prog.Controls.Add(_bar);
            _lblStage.Dock = DockStyle.Top;
            _lblStage.Height = 20;
            prog.Controls.Add(_lblStage);
            _lblElapsed.Dock = DockStyle.Top;
            _lblElapsed.Height = 18;
            prog.Controls.Add(_lblElapsed);
            bottom.Controls.Add(prog);

            // 日志（Fill，最后 BringToFront 保证占剩余空间）
            _log.Dock = DockStyle.Fill;
            bottom.Controls.Add(_log);
            _log.BringToFront();

            Controls.Add(bottom);
        }

        // ---- 小工具：标签行 / 整行控件 ----
        private static Label RowLabel(string text, int x, ref int y)
        {
            Label l = new Label();
            l.Text = text;
            l.Location = new Point(x, y);
            l.AutoSize = true;
            return l;
        }

        private static Control FullRow(Control c, ref int y)
        {
            c.Location = new Point(16, y + 18);
            if (c is NumericUpDown || c is ComboBox) c.Width = 220;
            else if (c is TextBox) c.Width = 520;
            y += 46;
            return c;
        }

        // ====================================================================
        // 事件接线
        // ====================================================================

        private void WireEvents()
        {
            // 浏览工作区根
            _btnBrowse.Click += delegate(object sender, EventArgs e)
            {
                using (FolderBrowserDialog dlg = new FolderBrowserDialog())
                {
                    dlg.Description = "选择仓库根目录（含 tool\\build_all_15maps.ps1）";
                    if (Directory.Exists(_txtRoot.Text)) dlg.SelectedPath = _txtRoot.Text;
                    if (dlg.ShowDialog(this) == DialogResult.OK) _txtRoot.Text = dlg.SelectedPath;
                }
            };

            // Compile / NoCompile / ReuseArtifacts 三者互斥（脚本语义：Reuse 与 Compile 互斥）
            _chkSingleNoCompile.CheckedChanged += delegate(object sender, EventArgs e)
            {
                if (_chkSingleNoCompile.Checked) { _chkCompile.Checked = false; _chkSingleReuse.Checked = false; }
            };
            _chkSingleReuse.CheckedChanged += delegate(object sender, EventArgs e)
            {
                if (_chkSingleReuse.Checked) { _chkCompile.Checked = false; _chkSingleNoCompile.Checked = false; }
            };
            _chkCompile.CheckedChanged += delegate(object sender, EventArgs e)
            {
                if (_chkCompile.Checked) { _chkSingleNoCompile.Checked = false; _chkSingleReuse.Checked = false; }
            };

            // 目录树与单类类型下拉双向同步（单类模式树只做选择展示）
            _tree.AfterSelect += delegate(object sender, TreeViewEventArgs e)
            {
                if (e.Node == null || e.Node.Parent != null) return; // 叶子关卡节点不回写类型
                string key = e.Node.Tag as string;
                if (key == null) return;
                int idx = Catalog.Types.ToList().FindIndex(delegate(Catalog.MapType t) { return t.Key == key; });
                if (idx >= 0) _cmbType.SelectedIndex = idx;
            };
            _cmbType.SelectedIndexChanged += delegate(object sender, EventArgs e)
            {
                Catalog.MapType mt = _cmbType.SelectedItem as Catalog.MapType;
                if (mt == null) return;
                // 下拉切换时，把左侧目录树选中到对应类型节点（双向同步）
                int idx = Catalog.Types.ToList().FindIndex(delegate(Catalog.MapType t) { return t.Key == mt.Key; });
                if (idx >= 0 && idx < _tree.Nodes.Count)
                    _tree.SelectedNode = _tree.Nodes[idx];
            };

            // 页签切换：批量用复选框树，单类用单选树
            _tabs.SelectedIndexChanged += delegate(object sender, EventArgs e) { SyncMode(); };

            // 启动 / 停止
            _btnStart.Click += OnStart;
            _btnStop.Click += delegate(object sender, EventArgs e) { _launcher.Stop(); };

            // 进程事件 → 回 UI 线程刷新
            _launcher.OnLog += delegate(string msg) { SafeInvoke(delegate { AppendLog(msg); }); };
            _launcher.OnProgress += delegate(int pct, string stage)
            {
                SafeInvoke(delegate
                {
                    _bar.Value = pct;
                    _lblStage.Text = string.Format("[{0}%] {1}", pct, stage);
                });
            };
            _launcher.OnExited += delegate(int code, string note)
            {
                SafeInvoke(delegate
                {
                    _elapsedTimer.Stop();
                    SetBusy(false);
                    if (code == 0)
                    {
                        _bar.Value = 100;
                        _lblStage.Text = "100% 完成";
                        AppendLog("✅ " + note);
                    }
                    else
                    {
                        _lblStage.Text = note;
                        AppendLog("❌ " + note);
                    }
                });
            };

            // 已用时间计时
            _elapsedTimer.Interval = 1000;
            _elapsedTimer.Tick += delegate(object sender, EventArgs e)
            {
                if (_startTime == DateTime.MinValue) return;
                TimeSpan el = DateTime.Now - _startTime;
                _lblElapsed.Text = string.Format("已用 {0:F0} 秒", el.TotalSeconds);
            };
        }

        /// <summary>按当前页签切换树的勾选行为说明。</summary>
        private void SyncMode()
        {
            bool batch = _tabs.SelectedIndex == 0;
            _tree.CheckBoxes = batch;
            AppendLog(batch ? "—— 批量模式：勾选左侧类型即 -Types ——" : "—— 单类模式：在左侧树或下拉选择 -Type ——");
        }

        /// <summary>启动按钮：收集参数 → 校验 → 拉起进程。</summary>
        private void OnStart(object sender, EventArgs e)
        {
            try
            {
                BuildOptions opts = CollectOptions();
                SetBusy(true);
                _startTime = DateTime.Now;
                _bar.Value = 0;
                _lblStage.Text = "启动中…";
                _elapsedTimer.Start();
                AppendLog("");
                AppendLog("──── 启动构建 ────");
                _launcher.Start(opts, _txtRoot.Text.Trim(), _txtExe.Text.Trim());
            }
            catch (Exception ex)
            {
                SetBusy(false);
                AppendLog("⚠ " + ex.Message);
                MessageBox.Show(this, ex.Message, "输入有误", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            }
        }

        /// <summary>从界面收集 BuildOptions（不改任何脚本）。</summary>
        private BuildOptions CollectOptions()
        {
            BuildOptions o = new BuildOptions();
            o.BatchMode = _tabs.SelectedIndex == 0;

            if (o.BatchMode)
            {
                // 左侧勾选的类型 → -Types
                foreach (TreeNode n in _tree.Nodes)
                    if (n.Checked) o.SelectedTypes.Add((string)n.Tag);
                o.OutRoot = _txtOutRoot.Text;
                o.Tag = _txtTag.Text;
                o.ManifestPath = _txtManifest.Text;
                o.Radius = (int)_numBatchRadius.Value;
                o.BatchNoCompile = _chkBatchNoCompile.Checked;
                o.BatchReuseArtifacts = _chkBatchReuse.Checked;
                o.BatchNavGenerate = _chkBatchNavGen.Checked;
                o.BatchNavReuse = _chkBatchNavReuse.Checked;
                o.BatchSkipUnchanged = _chkBatchSkip.Checked;
                o.BatchElevatorLenient = _chkBatchElev.Checked;
            }
            else
            {
                Catalog.MapType mt = _cmbType.SelectedItem as Catalog.MapType;
                if (mt == null) throw new InvalidOperationException("请选择地图类型。");
                o.Type = mt.Key;
                o.Name = _txtName.Text;
                o.Center = _txtCenter.Text;
                o.OutDir = _txtOutDir.Text;
                o.Radius = (int)_numSingleRadius.Value;
                o.Compile = _chkCompile.Checked;
                o.Package = _chkPackage.Checked;
                o.Install = _chkInstall.Checked;
                o.SingleReuseArtifacts = _chkSingleReuse.Checked;
                o.SingleNoCompile = _chkSingleNoCompile.Checked;
                o.Force = _chkForce.Checked;
                o.SingleNavGenerate = _chkSingleNavGen.Checked;
                o.SingleNavReuse = _chkSingleNavReuse.Checked;
                o.Weather = ((KeyValuePair<string, string>)_cmbWeather.SelectedItem).Value;
                o.TimeOfDay = ((KeyValuePair<string, string>)_cmbTime.SelectedItem).Value;
                o.SingleSkipUnchanged = _chkSingleSkip.Checked;
                o.SingleElevatorLenient = _chkSingleElev.Checked;
            }
            return o;
        }

        /// <summary>切换按钮可用态。</summary>
        private void SetBusy(bool busy)
        {
            _btnStart.Enabled = !busy;
            _btnStop.Enabled = busy;
            _tabs.Enabled = !busy;
            _tree.Enabled = !busy;
        }

        /// <summary>线程安全地追加日志并滚到底。</summary>
        private void AppendLog(string line)
        {
            _log.AppendText(line + Environment.NewLine);
            _log.SelectionStart = _log.TextLength;
            _log.ScrollToCaret();
        }

        /// <summary>跨线程回 UI 线程执行。</summary>
        private void SafeInvoke(Action a)
        {
            if (IsDisposed) return;
            if (InvokeRequired) BeginInvoke(a);
            else a();
        }

        /// <summary>从程序集位置向上找含 tool\build_all_15maps.ps1 的仓库根。</summary>
        private static string DetectRepoRoot()
        {
            DirectoryInfo dir = new DirectoryInfo(AppContext.BaseDirectory);
            for (DirectoryInfo d = dir; d != null; d = d.Parent)
            {
                if (File.Exists(Path.Combine(d.FullName, @"tool\build_all_15maps.ps1")))
                    return d.FullName;
            }
            return null;
        }
    }
}
