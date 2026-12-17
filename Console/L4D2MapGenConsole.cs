// =============================================================================
// L4D2MapGenConsole.cs —— 《求生之路2》随机地图生成器 · C# 桌面控制台
//
// 作用（对应项目终极交付：GitHub 源码仓库 jhhjy/l4d2-mapgen + C# 桌面控制台）：
//   1) 列出 / 选择 15 张战役图（5 主题 × 3 关），参数列可改：种子(seed)、类型(theme)、尺寸(radius m)；
//   2) 一键调用「生成 → 编译 → 门禁」全链（可选：只到静态门禁的快速链 / 含 nav + 36 格实拍的全链）；
//   3) 表格里实时显示每张图的 gate_full 分数、nav.main_ratio、状态与最近完成时间；
//   4) 日志窗口实时滚动子进程输出；可打开本图产物目录 / 最新日志；
//   5) 单实例纪律：像批跑脚本一样，同一时刻只跑一个任务，跑前等 left4dead2 退出。
//
// 编译（.NET Framework 4.x 自带 csc，全中文注释、零第三方依赖）：
//   powershell -NoProfile -ExecutionPolicy Bypass -File Console\build.ps1
// 产物：Console\bin\L4D2MapGenConsole.exe（bin/ 已进 .gitignore，不入库）
// =============================================================================

using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows.Forms;

namespace L4D2MapGenConsole
{
    // -------------------------------------------------------------------------
    // 单张图的规格（控制台表格里的一行，种子 / 类型 / 尺寸 都可在界面上改）
    // -------------------------------------------------------------------------
    public class MapSpec
    {
        public int Idx;          // 批跑序号（与 tool/batch15.ps1 的 -Only 序号一致）
        public string Name;      // 图名（同时也是工作目录名）
        public string Theme;     // 类型：city / metro / island / farm / maze
        public int Seed;         // 随机种子
        public int Radius;       // 尺寸：半径（米）
    }

    // -------------------------------------------------------------------------
    // 主窗体
    // -------------------------------------------------------------------------
    public class MainForm : Form
    {
        // —— 项目固定路径（可在界面上改仓库根 / 工作根）——
        private const string DefaultRepo = @"D:\L4D2_Work\repo";
        private const string DefaultRoot = @"D:\L4D2_Work\_r563_final";
        private const string GameDir    = @"D:\SteamLibrary\steamapps\common\Left 4 Dead 2";
        // Python 解释器：按当前用户的 LocalAppData 动态拼接（不写死用户名，公开仓库不泄露本机信息）
        private static readonly string PyExe = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"Programs\Python\Python312\python.exe");
        // 批跑脚本等外部脚本所在的固定目录（与 tool/batch15.ps1 里引用的路径保持一致）
        private const string VerifyDir  = @"D:\L4D2_Work\_r526\verify";
        private const string NavToolPy  = @"D:\L4D2_Work\_r526\navtool\navtool.py";
        // 城市主题沿用的固定 36 机位计划（其余主题由 mk_plan_nav.py 按本图 nav 现场生成）
        private const string CityPlan   = @"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6\plan_v6_b1.json";
        private const string Center     = "22.817,108.3665";

        // —— 界面控件 ——
        private TextBox txtRepo, txtRoot;
        private DataGridView dgv;
        private RichTextBox rtbLog;
        private ProgressBar prg;
        private Label lblStage;
        private Button btnRefresh, btnStatic, btnFull, btnOpenDir, btnOpenLog, btnStop;

        // —— 数据 ——
        private List<MapSpec> _specs = new List<MapSpec>();
        private volatile bool _busy = false;      // 同一时刻只允许一个任务（单实例纪律）
        private Process _curProc;                 // 当前子进程（停止按钮用）

        // startRoot：命令行传入的「工作根」（不给就用 DefaultRoot）；方便冒烟测试指到干净目录
        public MainForm(string startRoot)
        {
            // 窗体基本属性
            this.Text = "L4D2 随机地图生成器 · 桌面控制台";
            this.Size = new Size(1240, 840);
            this.MinimumSize = new Size(1000, 700);
            this.StartPosition = FormStartPosition.CenterScreen;
            this.Font = new Font("Microsoft YaHei UI", 9F);

            InitSpecs();
            BuildUi();
            if (!string.IsNullOrEmpty(startRoot)) txtRoot.Text = startRoot;   // 命令行指定的工作根写回顶部文本框
            LoadStateFromDisk();
        }

        // ---------------------------------------------------------------------
        // 15 张图的默认规格（5 主题 × 3 关；与 tool/batch15.ps1 的 $specs 表一致）
        // ---------------------------------------------------------------------
        private void InitSpecs()
        {
            _specs.Add(new MapSpec { Idx = 1,  Name = "city_c1",   Theme = "city",   Seed = 2001, Radius = 120 });
            _specs.Add(new MapSpec { Idx = 2,  Name = "city_c2",   Theme = "city",   Seed = 2002, Radius = 120 });
            _specs.Add(new MapSpec { Idx = 3,  Name = "city_c3",   Theme = "city",   Seed = 2003, Radius = 120 });
            _specs.Add(new MapSpec { Idx = 4,  Name = "metro_c1",  Theme = "metro",  Seed = 2011, Radius = 120 });
            _specs.Add(new MapSpec { Idx = 5,  Name = "metro_c2",  Theme = "metro",  Seed = 2012, Radius = 120 });
            _specs.Add(new MapSpec { Idx = 6,  Name = "metro_c3",  Theme = "metro",  Seed = 2013, Radius = 120 });
            _specs.Add(new MapSpec { Idx = 7,  Name = "island_c1", Theme = "island", Seed = 2021, Radius = 120 });
            _specs.Add(new MapSpec { Idx = 8,  Name = "island_c2", Theme = "island", Seed = 2022, Radius = 120 });
            _specs.Add(new MapSpec { Idx = 9,  Name = "island_c3", Theme = "island", Seed = 2023, Radius = 120 });
            _specs.Add(new MapSpec { Idx = 10, Name = "wheat_c1",  Theme = "farm",   Seed = 2031, Radius = 120 });
            _specs.Add(new MapSpec { Idx = 11, Name = "wheat_c2",  Theme = "farm",   Seed = 2032, Radius = 120 });
            _specs.Add(new MapSpec { Idx = 12, Name = "wheat_c3",  Theme = "farm",   Seed = 2033, Radius = 120 });
            _specs.Add(new MapSpec { Idx = 13, Name = "maze_c1",   Theme = "maze",   Seed = 2041, Radius = 120 });
            _specs.Add(new MapSpec { Idx = 14, Name = "maze_c2",   Theme = "maze",   Seed = 2042, Radius = 120 });
            _specs.Add(new MapSpec { Idx = 15, Name = "maze_c3",   Theme = "maze",   Seed = 2043, Radius = 120 });
        }

        // ---------------------------------------------------------------------
        // 用代码搭界面（不依赖设计器文件，保持单文件可读）
        // ---------------------------------------------------------------------
        private void BuildUi()
        {
            // 顶部：路径栏
            Panel pnlTop = new Panel { Dock = DockStyle.Top, Height = 70, Padding = new Padding(8) };
            Label l1 = new Label { Text = "仓库根：", Location = new Point(10, 14), AutoSize = true };
            txtRepo = new TextBox { Location = new Point(78, 10), Width = 380, Text = DefaultRepo };
            Label l2 = new Label { Text = "工作根：", Location = new Point(470, 14), AutoSize = true };
            txtRoot = new TextBox { Location = new Point(538, 10), Width = 380, Text = DefaultRoot };
            btnRefresh = new Button { Text = "刷新状态", Location = new Point(930, 8), Size = new Size(90, 28) };
            btnRefresh.Click += delegate { TryRunUi(LoadStateFromDisk); };
            pnlTop.Controls.AddRange(new Control[] { l1, txtRepo, l2, txtRoot, btnRefresh });

            // 中间：15 图表格
            dgv = new DataGridView();
            dgv.Dock = DockStyle.Fill;
            dgv.AllowUserToAddRows = false;
            dgv.AllowUserToDeleteRows = false;
            dgv.RowHeadersVisible = false;
            dgv.SelectionMode = DataGridViewSelectionMode.FullRowSelect;
            dgv.MultiSelect = false;
            dgv.AutoSizeColumnsMode = DataGridViewAutoSizeColumnsMode.Fill;
            dgv.EditMode = DataGridViewEditMode.EditOnKeystrokeOrF2;
            // 列定义：序号 / 图名 / 类型(下拉) / 种子(可改) / 尺寸(可改) / 状态 / gate_full 分数 / nav / 36帧均值 / 完成时间
            dgv.Columns.Add(new DataGridViewTextBoxColumn { Name = "cIdx",  HeaderText = "序号",  ReadOnly = true, FillWeight = 40 });
            dgv.Columns.Add(new DataGridViewTextBoxColumn { Name = "cName", HeaderText = "图名",  ReadOnly = true, FillWeight = 80 });
            DataGridViewComboBoxColumn cTheme = new DataGridViewComboBoxColumn { Name = "cTheme", HeaderText = "类型", FillWeight = 70 };
            cTheme.Items.AddRange(new object[] { "city", "metro", "island", "farm", "maze" });
            dgv.Columns.Add(cTheme);
            dgv.Columns.Add(new DataGridViewTextBoxColumn { Name = "cSeed",   HeaderText = "种子",   FillWeight = 60 });
            dgv.Columns.Add(new DataGridViewTextBoxColumn { Name = "cRadius", HeaderText = "尺寸m",  FillWeight = 55 });
            dgv.Columns.Add(new DataGridViewTextBoxColumn { Name = "cState",  HeaderText = "状态",   ReadOnly = true, FillWeight = 110 });
            dgv.Columns.Add(new DataGridViewTextBoxColumn { Name = "cScore",  HeaderText = "gate_full 分数", ReadOnly = true, FillWeight = 80 });
            dgv.Columns.Add(new DataGridViewTextBoxColumn { Name = "cNav",    HeaderText = "nav.main_ratio", ReadOnly = true, FillWeight = 80 });
            dgv.Columns.Add(new DataGridViewTextBoxColumn { Name = "cMean",   HeaderText = "36帧均值", ReadOnly = true, FillWeight = 70 });
            dgv.Columns.Add(new DataGridViewTextBoxColumn { Name = "cTime",   HeaderText = "最近完成", ReadOnly = true, FillWeight = 110 });
            foreach (DataGridViewColumn c in dgv.Columns) { c.SortMode = DataGridViewColumnSortMode.NotSortable; }
            foreach (MapSpec s in _specs)
            {
                dgv.Rows.Add(s.Idx, s.Name, s.Theme, s.Seed, s.Radius, "未运行", "-", "-", "-", "-");
            }
            dgv.CellEndEdit += delegate(object sender, DataGridViewCellEventArgs e)
            {
                // 表格里改完「种子 / 类型 / 尺寸」后立即回写到内存里的规格表
                SyncSpecsFromGrid();
            };

            // 底部：操作按钮 + 进度条 + 日志
            Panel pnlBottom = new Panel { Dock = DockStyle.Bottom, Height = 300 };
            btnStatic = new Button { Text = "一键：生成 → 编译 → 静态门禁（用表格参数）", Location = new Point(10, 8), Size = new Size(300, 32) };
            btnStatic.Click += delegate { StartSelectedJob(false); };
            btnFull = new Button { Text = "一键全链：生成 → 编译 → nav → 36实拍 → gate_full", Location = new Point(320, 8), Size = new Size(360, 32) };
            btnFull.Click += delegate { StartSelectedJob(true); };
            btnStop = new Button { Text = "停止", Location = new Point(690, 8), Size = new Size(70, 32) };
            btnStop.Click += delegate { StopJob(); };
            btnOpenDir = new Button { Text = "打开产物目录", Location = new Point(770, 8), Size = new Size(110, 32) };
            btnOpenDir.Click += delegate { OpenWorkDir(); };
            btnOpenLog = new Button { Text = "查看最新日志", Location = new Point(890, 8), Size = new Size(110, 32) };
            btnOpenLog.Click += delegate { OpenLatestLog(); };
            lblStage = new Label { Text = "就绪", Location = new Point(1010, 14), AutoSize = true, ForeColor = Color.DarkBlue };
            prg = new ProgressBar { Location = new Point(10, 46), Width = 1200, Height = 16, Style = ProgressBarStyle.Blocks };
            rtbLog = new RichTextBox { Location = new Point(10, 70), Width = 1210, Height = 220, Anchor = (AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right | AnchorStyles.Bottom), ReadOnly = true, BackColor = Color.FromArgb(18, 18, 18), ForeColor = Color.Gainsboro, Font = new Font("Consolas", 8.5F), WordWrap = false, ScrollBars = RichTextBoxScrollBars.Both, DetectUrls = false };
            pnlBottom.Controls.AddRange(new Control[] { btnStatic, btnFull, btnStop, btnOpenDir, btnOpenLog, lblStage, prg, rtbLog });

            this.Controls.Add(dgv);
            this.Controls.Add(pnlBottom);
            this.Controls.Add(pnlTop);
        }

        // ---------------------------------------------------------------------
        // 把表格里的 种子 / 类型 / 尺寸 回写到 _specs
        // ---------------------------------------------------------------------
        private void SyncSpecsFromGrid()
        {
            for (int i = 0; i < _specs.Count && i < dgv.Rows.Count; i++)
            {
                MapSpec s = _specs[i];
                object vTheme = dgv.Rows[i].Cells["cTheme"].Value;
                if (vTheme != null && vTheme.ToString().Length > 0) s.Theme = vTheme.ToString();
                int v;
                if (int.TryParse(Convert.ToString(dgv.Rows[i].Cells["cSeed"].Value), out v) && v > 0) s.Seed = v;
                if (int.TryParse(Convert.ToString(dgv.Rows[i].Cells["cRadius"].Value), out v) && v > 0) s.Radius = v;
            }
        }

        // ---------------------------------------------------------------------
        // 读磁盘状态：每图的 gate_full.json（分数 / not_met）、nav_stats.json（main_ratio）、
        // shots_b1_score.json（36 帧均值）、batch_status.jsonl（最近阶段）
        // ---------------------------------------------------------------------
        private void LoadStateFromDisk()
        {
            string root = txtRoot.Text.Trim();
            string statusFile = Path.Combine(root, "batch_status.jsonl");
            Dictionary<string, string[]> lastStatus = new Dictionary<string, string[]>();
            if (File.Exists(statusFile))
            {
                // 每行一条 JSON：只取每个图名最后一次出现的记录（stage / ok）
                foreach (string line in File.ReadAllLines(statusFile, Encoding.UTF8))
                {
                    string nm = Regex.Match(line, "\"name\"\\s*:\\s*\"([^\"]+)\"").Groups[1].Value;
                    if (nm.Length == 0) continue;
                    string st = Regex.Match(line, "\"stage\"\\s*:\\s*\"([^\"]+)\"").Groups[1].Value;
                    string ok = Regex.Match(line, "\"ok\"\\s*:\\s*(true|false)").Groups[1].Value;
                    lastStatus[nm] = new string[] { st, ok };
                }
            }
            for (int i = 0; i < _specs.Count && i < dgv.Rows.Count; i++)
            {
                MapSpec s = _specs[i];
                string w = Path.Combine(root, s.Name);
                // gate_full.json —— 质量分与 not_met
                string scoreTxt = "-", stateTxt = "未运行", navTxt = "-", meanTxt = "-", timeTxt = "-";
                string gf = Path.Combine(w, "gate_full.json");
                if (File.Exists(gf))
                {
                    string txt = File.ReadAllText(gf, Encoding.UTF8);
                    string sc = Regex.Match(txt, "\"quality_score\"\\s*:\\s*(\\d+)").Groups[1].Value;
                    string nm = Regex.Match(txt, "\"counts\"[^}]*\"not_met\"\\s*:\\s*(\\d+)").Groups[1].Value;
                    if (sc.Length > 0)
                    {
                        scoreTxt = sc + (nm.Length > 0 && nm != "0" ? " (未过 " + nm + ")" : " 满分");
                        stateTxt = (nm == "0" || nm.Length == 0) ? "完成 · 全绿" : "完成 · 有未过项";
                        timeTxt = File.GetLastWriteTime(gf).ToString("MM-dd HH:mm");
                    }
                }
                else
                {
                    // 还没有 gate_full.json 时，退一步看「静态门禁」的 gate_static.json（只跑过静态链的图也能看出分数）
                    string gs = Path.Combine(w, "gate_static.json");
                    if (File.Exists(gs))
                    {
                        string txt = File.ReadAllText(gs, Encoding.UTF8);
                        string sc = Regex.Match(txt, "\"quality_score\"\\s*:\\s*(\\d+)").Groups[1].Value;
                        string nm = Regex.Match(txt, "\"counts\"[^}]*\"not_met\"\\s*:\\s*(\\d+)").Groups[1].Value;
                        if (sc.Length > 0)
                        {
                            scoreTxt = sc + "（静态）" + (nm.Length > 0 && nm != "0" ? " 未过 " + nm : "");
                            stateTxt = (nm == "0" || nm.Length == 0) ? "静态门禁 · 通过" : "静态门禁 · 有未过项";
                            timeTxt = File.GetLastWriteTime(gs).ToString("MM-dd HH:mm");
                        }
                    }
                }
                // nav_stats.json —— main_ratio
                string nf = Path.Combine(w, "nav_stats.json");
                if (File.Exists(nf))
                {
                    string txt = File.ReadAllText(nf, Encoding.UTF8);
                    string r = Regex.Match(txt, "\"main_ratio\"\\s*:\\s*([0-9.]+)").Groups[1].Value;
                    if (r.Length > 0) navTxt = r;
                }
                // shots_b1_score.json —— 36 帧均值
                string sf = Path.Combine(w, "shots_b1_score.json");
                if (File.Exists(sf))
                {
                    string txt = File.ReadAllText(sf, Encoding.UTF8);
                    string m = Regex.Match(txt, "\"group_mean\"\\s*:\\s*([0-9.]+)").Groups[1].Value;
                    if (m.Length > 0) meanTxt = m;
                }
                // batch_status.jsonl —— 最近一次跑的阶段（比 gate_full.json 更新时以它为准显示状态）
                if (lastStatus.ContainsKey(s.Name))
                {
                    string st = lastStatus[s.Name][0], ok = lastStatus[s.Name][1];
                    if (st == "error") stateTxt = "失败（看日志）";
                    else if (st != "done") stateTxt = "上次停在：" + st;
                }
                dgv.Rows[i].Cells["cState"].Value = stateTxt;
                dgv.Rows[i].Cells["cScore"].Value = scoreTxt;
                dgv.Rows[i].Cells["cNav"].Value = navTxt;
                dgv.Rows[i].Cells["cMean"].Value = meanTxt;
                dgv.Rows[i].Cells["cTime"].Value = timeTxt;
            }
            Log("已读取 " + root + " 下 15 张图状态。");
        }

        // ---------------------------------------------------------------------
        // 选中的图（表格当前行 → MapSpec）
        // ---------------------------------------------------------------------
        private MapSpec SelectedSpec()
        {
            if (dgv.CurrentRow == null) return null;
            int i = dgv.CurrentRow.Index;
            if (i < 0 || i >= _specs.Count) return null;
            return _specs[i];
        }

        // ---------------------------------------------------------------------
        // 「一键」按钮：起后台线程跑链（静态链 / 全链）
        // ---------------------------------------------------------------------
        private void StartSelectedJob(bool fullChain)
        {
            if (_busy) { Log("已有任务在跑，请等它结束或点『停止』。"); return; }
            SyncSpecsFromGrid();
            MapSpec s = SelectedSpec();
            if (s == null) return;
            // 参数合法性
            if (s.Radius < 60 || s.Radius > 300) { Log("尺寸(半径 m) 需在 60~300 之间，当前 " + s.Radius); return; }
            _busy = true;
            prg.Style = ProgressBarStyle.Marquee;
            lblStage.Text = "运行中：" + s.Name;
            rtbLog.Clear();
            Log("=== " + (fullChain ? "全链" : "静态链") + " 开始：" + s.Name + "（类型 " + s.Theme + " / 种子 " + s.Seed + " / 半径 " + s.Radius + " m） ===");
            Thread t = new Thread(delegate()
            {
                try { RunPipeline(s, fullChain); }
                catch (Exception ex) { Post(delegate { Log("!! 失败：" + ex.Message); lblStage.Text = "失败"; }); }
                finally
                {
                    _busy = false;
                    Post(delegate { prg.Style = ProgressBarStyle.Blocks; dgv.Invalidate(); });
                }
            });
            t.IsBackground = true;
            t.Start();
        }

        private void StopJob()
        {
            try { if (_curProc != null && !_curProc.HasExited) _curProc.Kill(); } catch { }
            Log("已请求停止当前子进程。");
        }

        // ---------------------------------------------------------------------
        // 管线本体：与 tool/batch15.ps1 完全同一套步骤，只是参数取表格里的 类型/种子/尺寸
        // ---------------------------------------------------------------------
        private void RunPipeline(MapSpec s, bool fullChain)
        {
            string repo = txtRepo.Text.Trim();
            string root = txtRoot.Text.Trim();
            string work = Path.Combine(root, s.Name);
            string gen = Path.Combine(work, "gen");
            Directory.CreateDirectory(gen);
            Directory.CreateDirectory(work);
            string vmf = Path.Combine(work, s.Name + ".vmf");
            string bsp = Path.Combine(work, s.Name + ".bsp");
            DateTime t0 = DateTime.Now;

            // ---------- 1) 生成（node coord2map.mjs，参数选择规则与 batch15.ps1 一致） ----------
            if (WaitGameExit() == false) return;
            SetStage(s, "生成");
            StringBuilder ga = new StringBuilder();
            ga.Append("tool\\coord2map.mjs --center " + Center + " --radius " + s.Radius + " --seed " + s.Seed +
                      " --name " + s.Name + " --no-osm --out \"" + gen + "\" --no-compile");
            if (s.Theme == "metro") { ga.Append(" --no-terrain --metro"); }
            else
            {
                ga.Append(" --terrain proc");
                // 城市/迷宫/农场用平地：地形格子会把街区切成一级级台地，nav 会碎成几百个分量
                if (s.Theme == "city" || s.Theme == "maze" || s.Theme == "farm") ga.Append(" --flat-ground");
                if (s.Theme == "island") ga.Append(" --island");
                if (s.Theme == "farm") ga.Append(" --farm");
                if (s.Theme == "maze") ga.Append(" --maze");
                // 非城市主题街道走世界刷（func_detail 下 vbsp FixTjuncs 会在近退化面上爆顶点）
                if (s.Theme == "island" || s.Theme == "farm" || s.Theme == "maze") ga.Append(" --street-world");
            }
            int rc = RunProc("node", ga.ToString(), repo, 1800);
            if (rc != 0) throw new Exception("coord2map 退出码 " + rc);
            string genVmf = Path.Combine(gen, s.Name + ".vmf");
            if (!File.Exists(genVmf)) throw new Exception("生成未产出 vmf");
            if (File.GetLastWriteTime(genVmf) < t0.AddSeconds(-2)) throw new Exception("gen 的 vmf 是旧文件（本次没重新生成）");
            File.Copy(genVmf, vmf, true);
            string genStats = Path.Combine(gen, s.Name + ".gen.stats.json");
            if (File.Exists(genStats)) File.Copy(genStats, Path.Combine(work, s.Name + ".gen.stats.json"), true);
            // 海岛：清洗「平面围不出有限体积」的地形刷（与 batch15 同步）
            if (s.Theme == "island")
            {
                SetStage(s, "清洗 VMF");
                rc = RunProc(PyExe, "\"" + Path.Combine(repo, "tool\\sanitize_vmf.py") + "\" --vmf \"" + vmf + "\" --vbsp \"" +
                            Path.Combine(GameDir, "bin\\vbsp.exe") + "\" --game \"" + Path.Combine(GameDir, "left4dead2") + "\"", repo, 900);
                if (rc != 0) Log("  （sanitize 退出码 " + rc + "，继续）");
            }

            // ---------- 2) 编译（vbsp → vvis → vrad） ----------
            SetStage(s, "编译");
            DateTime vmfTime = File.GetLastWriteTime(vmf);
            rc = RunProc("powershell", "-NoProfile -ExecutionPolicy Bypass -File \"" + Path.Combine(repo, "tool\\build.ps1") +
                         "\" -Vmf \"" + vmf + "\" -OutDir \"" + work + "\" -Name " + s.Name, repo, 3600);
            if (rc != 0) throw new Exception("build.ps1 退出码 " + rc + "（编译槽被占或编译失败）");
            if (!File.Exists(bsp)) throw new Exception("编译未产出 bsp");
            if (File.GetLastWriteTime(bsp) < vmfTime) throw new Exception("bsp 不是本次编译产物");

            // ---------- 3) 静态门禁 ----------
            SetStage(s, "静态门禁");
            string gj = Path.Combine(work, "gate_static.json");
            rc = RunProc("powershell", "-NoProfile -ExecutionPolicy Bypass -File \"" + Path.Combine(repo, "tool\\gate.ps1") +
                         "\" -Vmf \"" + vmf + "\" -Bsp \"" + bsp + "\" -VbspLog \"" + Path.Combine(work, s.Name + ".vbsp.log") +
                         "\" -VvisLog \"" + Path.Combine(work, s.Name + ".vvis.log") + "\" -VradLog \"" + Path.Combine(work, s.Name + ".vrad.log") +
                         "\" -Json \"" + gj + "\"", repo, 900);
            Log("静态门禁 → " + ReadScore(gj));

            if (!fullChain)
            {
                Post(delegate { lblStage.Text = "完成：" + s.Name; LoadStateFromDisk(); });
                return;   // 只要「生成 → 编译 → 门禁」时到此为止
            }

            // ---------- 4) nav 生成（实机 nav_generate） ----------
            if (WaitGameExit() == false) return;
            SetStage(s, "nav 生成");
            string nvb = Path.Combine(work, s.Name + ".navgen.bsp");
            rc = RunProc(PyExe, "\"" + Path.Combine(VerifyDir, "mk_navgen.py") + "\" --base \"" + bsp + "\" --dst \"" + nvb + "\"", repo, 300);
            if (rc != 0) throw new Exception("mk_navgen 退出码 " + rc);
            string navDir = Path.Combine(work, "navgen");
            Directory.CreateDirectory(navDir);
            string genNav = Path.Combine(navDir, s.Name + ".gen.nav");
            int navTimeout = (s.Theme == "maze" || s.Theme == "island") ? 1500 : 700;   // 迷宫/海岛几何量大，超时放宽
            rc = RunProc("powershell", "-NoProfile -ExecutionPolicy Bypass -File \"" + Path.Combine(VerifyDir, "r526_navgen.ps1") +
                         "\" -NavgenBsp \"" + nvb + "\" -MapName " + s.Name + " -OutNav \"" + genNav + "\" -TimeoutSec " + navTimeout, repo, navTimeout + 300);
            if (!File.Exists(genNav)) throw new Exception("nav 未生成（看日志）");
            string navJson = Path.Combine(work, "nav_stats.json");
            RunProc(PyExe, "\"" + NavToolPy + "\" \"" + genNav + "\" --json \"" + navJson + "\"", repo, 300);
            Log("nav 统计 → main_ratio " + ReadJsonNumber(navJson, "main_ratio"));

            // ---------- 4b) 36 机位计划（城市沿用固定计划；其余按本图 nav 现场生成） ----------
            string planUse = CityPlan;
            if (s.Theme != "city")
            {
                planUse = Path.Combine(work, "plan_b1_nav.json");
                rc = RunProc(PyExe, "\"" + Path.Combine(repo, "tool\\mk_plan_nav.py") + "\" --nav \"" + genNav + "\" --vmf \"" + vmf + "\" --out \"" + planUse + "\"", repo, 300);
                if (!File.Exists(planUse)) throw new Exception("nav 计划未生成");
            }

            // ---------- 5) 36 帧实拍 ----------
            if (WaitGameExit() == false) return;
            SetStage(s, "36 帧实拍");
            string inst = "sgmb_" + s.Name + "_b1";
            string dstBsp = Path.Combine(GameDir, "left4dead2\\maps", inst + ".bsp");
            rc = RunProc(PyExe, "\"" + Path.Combine(VerifyDir, "mk_chain36.py") + "\" --base \"" + bsp + "\" --plan \"" + planUse + "\" --dst \"" + dstBsp +
                         "\" --no-disable --on 10 --step 14 --extra-gap-sec 0 --markers", repo, 300);
            if (rc != 0) throw new Exception("mk_chain36 退出码 " + rc);
            string shots = Path.Combine(work, "shots\\b1");
            // 旧帧先归档（Move 到 D 盘归档目录），避免新旧帧混算
            if (Directory.Exists(shots))
            {
                string[] oldPng = Directory.GetFiles(shots, "*.png");
                if (oldPng.Length > 0)
                {
                    string arch = Path.Combine(@"D:\L4D2_Work\_r563_archive", "shots_old_" + s.Name + "_" + DateTime.Now.ToString("MMdd_HHmmss"));
                    Directory.CreateDirectory(arch);
                    foreach (string f in oldPng) { try { File.Move(f, Path.Combine(arch, Path.GetFileName(f))); } catch { } }
                    Log("  旧帧 " + oldPng.Length + " 张已归档 → " + arch);
                }
            }
            rc = RunProc("powershell", "-NoProfile -ExecutionPolicy Bypass -File \"" + Path.Combine(VerifyDir, "r526_shoot36.ps1") +
                         "\" -MapName " + inst + " -PlanJson \"" + planUse + "\" -ShotsDir \"" + shots + "\" -Stage " + (s.Name + "_b1") +
                         " -NamePrefix " + s.Name + " -UseMarker -ExpectShots 36", repo, 1800);
            string shotJson = Path.Combine(work, "shots_b1_score.json");
            RunProc(PyExe, "\"" + Path.Combine(repo, "tool\\lightprobe\\shot_score.py") + "\" \"" + shots + "\" --json \"" + shotJson + "\"", repo, 300);
            Log("实拍打分 → " + (File.Exists(shotJson) ? ReadJsonNumber(shotJson, "count") + " 帧 / 均值 " + ReadJsonNumber(shotJson, "group_mean") : "无"));

            // ---------- 6) 全量门禁 ----------
            SetStage(s, "全量门禁");
            string gfull = Path.Combine(work, "gate_full.json");
            rc = RunProc("powershell", "-NoProfile -ExecutionPolicy Bypass -File \"" + Path.Combine(repo, "tool\\gate.ps1") +
                         "\" -Vmf \"" + vmf + "\" -Nav \"" + genNav + "\" -Bsp \"" + bsp + "\" -VbspLog \"" + Path.Combine(work, s.Name + ".vbsp.log") +
                         "\" -VvisLog \"" + Path.Combine(work, s.Name + ".vvis.log") + "\" -VradLog \"" + Path.Combine(work, s.Name + ".vrad.log") +
                         "\" -Shots \"" + shots + "\" -Json \"" + gfull + "\"", repo, 1800);
            Log("全量门禁 → " + ReadScore(gfull));
            Post(delegate { lblStage.Text = "完成：" + s.Name; LoadStateFromDisk(); });
        }

        // ---------------------------------------------------------------------
        // 小工具：读 gate json 分数 / 读 json 数字 / 等游戏退出 / 跑子进程 / 写日志
        // ---------------------------------------------------------------------
        private string ReadScore(string jsonPath)
        {
            if (!File.Exists(jsonPath)) return "（未产出）";
            string txt = File.ReadAllText(jsonPath, Encoding.UTF8);
            string sc = Regex.Match(txt, "\"quality_score\"\\s*:\\s*(\\d+)").Groups[1].Value;
            string nm = Regex.Match(txt, "\"counts\"[^}]*\"not_met\"\\s*:\\s*(\\d+)").Groups[1].Value;
            return "score=" + sc + " / not_met=" + nm;
        }

        private string ReadJsonNumber(string jsonPath, string key)
        {
            if (!File.Exists(jsonPath)) return "-";
            string txt = File.ReadAllText(jsonPath, Encoding.UTF8);
            string v = Regex.Match(txt, "\"" + key + "\"\\s*:\\s*([0-9.\\-]+)").Groups[1].Value;
            return v.Length > 0 ? v : "-";
        }

        private bool WaitGameExit()
        {
            // 单实例纪律：等 left4dead2 退出（最多 10 分钟），避免两个实机进程打架
            DateTime dl = DateTime.Now.AddMinutes(10);
            while (Process.GetProcessesByName("left4dead2").Length > 0)
            {
                if (DateTime.Now > dl) { Log("等 left4dead2 退出超时（10 分钟），放弃本次。"); return false; }
                Thread.Sleep(3000);
            }
            return true;
        }

        // 跑一个子进程并把 stdout/stderr 实时打到日志窗口；返回退出码
        // timeoutSec 单位是「秒」（<=0 表示不限时）；内部换算成毫秒喂给 WaitForExit
        private int RunProc(string fileName, string args, string workDir, int timeoutSec)
        {
            Log("> " + fileName + " " + args);
            ProcessStartInfo psi = new ProcessStartInfo();
            psi.FileName = fileName;
            psi.Arguments = args;
            psi.WorkingDirectory = workDir;
            psi.UseShellExecute = false;
            psi.CreateNoWindow = true;
            psi.RedirectStandardOutput = true;
            psi.RedirectStandardError = true;
            psi.StandardOutputEncoding = Encoding.UTF8;
            psi.StandardErrorEncoding = Encoding.UTF8;
            Process p = new Process();
            p.StartInfo = psi;
            p.OutputDataReceived += delegate(object o, DataReceivedEventArgs e) { if (e.Data != null) Post(delegate { Log("  " + e.Data); }); };
            p.ErrorDataReceived += delegate(object o, DataReceivedEventArgs e) { if (e.Data != null) Post(delegate { Log("! " + e.Data); }); };
            p.Start();
            _curProc = p;
            p.BeginOutputReadLine();
            p.BeginErrorReadLine();
            if (timeoutSec > 0 && !p.WaitForExit(timeoutSec * 1000))
            {
                try { p.Kill(); } catch { }
                Log("!! 子进程超时（" + timeoutSec + " 秒）已终止");
            }
            else { p.WaitForExit(); }
            int rc = p.HasExited ? p.ExitCode : -1;
            _curProc = null;
            return rc;
        }

        private void SetStage(MapSpec s, string stage)
        {
            Post(delegate { lblStage.Text = "运行中：" + s.Name + " · " + stage; });
        }

        private void Post(Action a)
        {
            try
            {
                if (this.IsDisposed) return;
                if (this.InvokeRequired) this.BeginInvoke(a);
                else a();
            }
            catch { }
        }

        private void Log(string line)
        {
            Action a = delegate
            {
                rtbLog.AppendText("[" + DateTime.Now.ToString("HH:mm:ss") + "] " + line + "\n");
                rtbLog.SelectionStart = rtbLog.TextLength;
                rtbLog.ScrollToCaret();
            };
            if (this.InvokeRequired) this.BeginInvoke(a); else a();
        }

        private void TryRunUi(Action a) { try { a(); } catch (Exception ex) { Log("!! " + ex.Message); } }

        // 打开选中图的产物目录 / 最新日志
        private void OpenWorkDir()
        {
            MapSpec s = SelectedSpec(); if (s == null) return;
            string w = Path.Combine(txtRoot.Text.Trim(), s.Name);
            Directory.CreateDirectory(w);
            Process.Start("explorer.exe", "\"" + w + "\"");
        }

        private void OpenLatestLog()
        {
            MapSpec s = SelectedSpec(); if (s == null) return;
            string w = Path.Combine(txtRoot.Text.Trim(), s.Name);
            string log = Path.Combine(w, s.Name + ".vrad.log");
            if (!File.Exists(log)) log = Path.Combine(w, s.Name + ".log");
            if (!File.Exists(log)) log = Path.Combine(txtRoot.Text.Trim(), "batch.log");
            if (File.Exists(log)) Process.Start("notepad.exe", "\"" + log + "\"");
            else Log("还没找到日志文件。");
        }

        [STAThread]
        public static void Main(string[] argv)
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            // 用法：L4D2MapGenConsole.exe [工作根目录]（不传则用默认 D:\L4D2_Work\_r563_final）
            Application.Run(new MainForm(argv.Length > 0 ? argv[0] : null));
        }
    }
}