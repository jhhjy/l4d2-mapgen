# =====================================================================
# tool/nav_generate_map.ps1 —— 单图通用 NAV 生成器（生成器主链回流组件）
# =====================================================================
# 来历：把 R269（maze_alone）验证通过的 nav_generate 流程泛化，供
#       tool/build_type_campaign.ps1 作为 -NavGenerate 阶段调用。
#
# 为什么需要它：生成器直出的图没有 .nav，进游戏 BOT 不会走。在此之前
# 只能在每张图上手工跑一次性脚本，这就是"生成器与地图侧脱节"的根因之一。
#
# 固定流程（与 R269 完全一致的成功路径，只是参数化了）：
#   1. 资源闸门：可用内存 < 2200 MB 直接退出，不硬跑
#   2. 单实例闸门：已有 left4dead2 进程先杀掉，不并行启动
#   3. 装 BSP 到游戏目录 + 删除旧 NAV（让引擎按新几何重建）
#   4. 写临时 cfg：绑定 F7 到 sv_cheats 1;nav_generate;nav_save
#      —— 绝不能用 F12：那是 Steam 的全局截图热键，发一次就进一张到截图库（R295 踩过）
#   5. 单窗口 1280x720 -condebug 启动，轮询 console 等 "Map: <map>"
#   6. console 闸门：出现 FATAL/Engine Error/Material not found 等即拒绝键控
#   7. 三次 F7（防丢键），等待 nav_generate 完成
#   8. 校验 NAV 头（magic 0xFEEDFACE / offset12 的 bsp_size）
#      —— nav_generate 会给 BSP 补 stringtable 字典，BSP 可能变大，
#         头部 bsp_size 若仍是旧值，按 R269 的结论补写 offset 12（NAV 数据不动）
#   9. 回写工程 BSP + NAV，双侧 SHA256 核对
#
# 用法示例：
#   pwsh -NoProfile -File tool/nav_generate_map.ps1 -Map metro_c1
#   pwsh -NoProfile -File tool/nav_generate_map.ps1 -Map r149_out_test_c1 -BspPath D:\L4D2_Work\r149_gui_out\r149_out_test_c1.bsp
#
# 注意：本脚本会启动一个游戏实例并做键控。一次只能跑一张图。
# =====================================================================
[CmdletBinding()]
param(
    # 地图名，必须与 BSP 文件名一致（不含 .bsp）
    [Parameter(Mandatory = $true)][string]$Map,
    # 工程侧 BSP 路径；留空则按 maps\campaign\<Map>.bsp → maps\<Map>.bsp 顺序探测
    [string]$BspPath = '',
    [string]$ProjectRoot = 'C:\Users\<user>\Documents\agent-workspace\default-workspace',
    [string]$GameRoot = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2',
    # 发键后等待 nav_generate + nav_save 完成的最大秒数；R666 起默认 420，
    # 并配合 Wait-NavFileReady 轮询 NAV 体积，小图完成即提前返回，大图（island/wheat）不再被 160s 截断。
    [int]$WaitSeconds = 420,
    # 至少等这么多秒才允许键控（等玩家出生、世界实体初始化完）
    [int]$SpawnWaitSeconds = 14,
    # 已有工程 NAV 时是否覆盖（覆盖前一律先备份）
    [switch]$Force,
    # 只做路径推断与前置检查，不启动游戏、不写任何文件（自检/排错用）
    [switch]$DryRun,
    # 保留 addons 里的 VPK 不临时移走（默认会移走，见下方 R308 修正说明）
    [switch]$KeepAddons,
    # 【R338】内部用：第几遍。1=正常跑；2=由第一遍发现「BSP 被引擎改写」后自动重跑的对齐遍。
    # 为什么要第二遍：nav_generate 首次运行会把 BSP 重写（实测 metro c1 从 10,449,344 → 11,941,016），
    # 采回的 NAV 是针对改写前几何算的；旧流程靠「补 NAV 头 bsp_size」把错配掩盖成一致，
    # 结果引擎加载到几何不匹配的 NAV，进图卡死在载入阶段（实测 401 MB / 窗口无响应）。
    # 用改写后的 BSP 再跑一遍，DELTA=0，NAV 头天然对齐，实测可正常进图。
    [int]$NavPass = 1,
    # 【R498 新增，默认关】跑完第一遍后先做「几何是否真的变了」的判定，几何一致就跳过第二遍。
    # 为什么要有它：R498 逐 lump 实测（tool\r498_bsp_lumpdiff.mjs + r498_pass2_gate.mjs，样本
    # all15_cruise_r497_c1）证明 nav_generate 那 1,491,788 B 的 BSP 增量 **全部落在 lump 40 PAKFILE**
    # （265,273 → 1,757,064 B，内容是 cfg/cpu_level_*.ekv、scripts/dsp_presets.txt 这类地图依赖脚本包），
    # 其余 63 个 lump（几何/Lightmap/Vis/实体/刷体）长度与 sha1 全部一字不差；
    # 且第一遍写出的 .nav 头部 bspSize 字段实测就已经等于改写后的 12,005,088 B。
    # 也就是说「首遍 NAV 是针对改写前几何算的」这个前提在本图族上不成立，第二遍没有几何意义，
    # 只是白跑一整轮「启动游戏 + nav_generate」（实测单遍约 400 s，15 图累计 ≈ 100 分钟）。
    # 默认关：R338 记录过「只补 NAV 头 bsp_size 导致进图卡死」，那条结论与本次实测冲突，
    # 在没做「单遍 NAV 进游戏实拍 + BOT 可走」验证之前，不允许悄悄改变现有流程。
    # 【R517 复测，2026-12-12】在 R-P2a 三张裸探针图上复核 R498 的结论，逐 lump 实测如下：
    #   relief_canyon 302,520 B → 引擎改写后 1,838,756 B（+1,536,236 B ≈ +1.465 MB），其中
    #   PAKFILE +1,489,389 B、LEAF_AMBIENT_INDEX(_HDR) 0 → 2,928 B、LEAF_AMBIENT_LIGHTING(_HDR)
    #   0 → 20,496 B（合计 +46,848 B，因为探针图**没跑 vrad**，环境光 lump 原本是空的，被引擎填上），
    #   几何/实体/刷体等 lump 一个字节没变；改写版尾部以 ZIP 条目 `prps` 开头，即增量集中在文件末尾的 pakfile。
    #   第二遍 navgen 实测 DELTA=0（稳定在改写后体积），NAV 头 bspSize 天然等于改写后体积，nav_header_patched=none。
    #   结论：R338 的「首跑改写 BSP + 约 +1.49 MB」成立；R498 的「增量全在 PAKFILE」在跑过 vrad 的图上成立，
    #   未跑 vrad 的裸图上还要额外加上 LEAF_AMBIENT_* 那 46,848 B。
    [switch]$SkipPass2IfGeometrySame,
    # 【R338】保留游戏 maps\ 下的 loose BSP/NAV（默认会清理）。
    # 为什么默认清：navgen 必须把 BSP 复制进游戏 maps\ 才能跑，
    # 但用完不清会留一堆 loose 文件——R338 前累计残留 60 个 / 338.49 MB，
    # 且 loose BSP 会遮蔽 VPK 内容，让「装包 smoke」测到的其实不是包里的图。
    [switch]$KeepLoose,
    # 【R503 新增，默认关】几何未变就复用基线 NAV，**完全不启动游戏**。
    # 基线目录按同名存放 <Map>.bsp / <Map>.nav（放的是「跑过 nav_generate 的成品」，不是裸编译产物）。
    # 依据见下方复用分支注释。
    [switch]$ReuseIfSameGeometry,
    [string]$BaselineDir = 'D:\L4D2_Work\baseline',
    # 【R503】本轮引擎生成成功后，把成品 BSP/NAV 写成新的基线，供下一轮复用。
    [switch]$PublishBaseline,
    # 【R504 新增，默认关】nav 刚落盘、图还在内存里时，在游戏内跑 NAV 体检命令组并把输出落盘。
    # 为什么必须在这一刻跑：这批命令读的是**已加载的 nav mesh**，不是 .nav 文件；
    # 一旦退了游戏就只剩「重新开图再体检」这一条路，代价等于再跑一整轮 navgen。
    [switch]$TroubleReport,
    # 【R511 新增，默认关】不走键盘：把 sv_cheats/nav_generate/nav_save 直接挂在启动命令行。
    # 为什么需要：R511 实测 +exec 的 cfg 已被读到（console 有 NAVGEN285_CFG_EXEC），
    # 但合成按键一个都没进游戏（KEY_ECHO_SEEN=False），焦点回读却是 True。
    # 说明这台机器上 keybd_event 这条路不可靠；命令行 +cmd 由引擎自己顺序执行，
    # 不依赖窗口焦点，是更稳的替代通道。
    [switch]$NavCmdline,
    # 【R511 新增，默认空】改用「纯 cfg 延时链」触发，不走键盘、不走命令行 +cmd。
    # 为什么还要第三条通道：实测本机合成按键被系统吞（SENDINPUT_EVENTS=0、KEY_ECHO_SEEN=False），
    # 而 +nav_generate 挂命令行又早于关卡装载完成（console 只剩 The nav mesh needs a full nav_analyze）。
    # cfg 里的 wait 命令由引擎逐帧推进，可以把 sv_cheats/nav_generate/nav_save 推迟到 map 载入之后执行。
    # 传入的是 cfg 名（不含 .cfg），例如 dsh_navgen（内容见 left4dead2\cfg\dsh_navgen.cfg）。
    [string]$ExecCfg = '',
    # 【R504 新增】只体检、不生成：装好工程侧的 BSP+NAV 直接开图，跳过一次 nav_generate。
    # 用途是给「NAV 已存在、只欠验收」的图批量补体检，单张省掉 ~110 s 的重算与重载。
    [switch]$TroubleOnly,
    # 体检证据落盘目录，空 = 工程 reports\
    [string]$TroubleOutDir = '',
    # 【裁定29 第2步】nav_max_view_distance 对照实验档：>=0 时在生成前显式设置该 cvar。
    # 帮助（selftest console.log:155）："Maximum range for precomputed nav mesh visibility
    # (0 = default 1500 units)"。-1 = 不设置，沿用引擎默认。本参数只改这一个变量，不动其它。
    [int]$NavMaxViewDistance = -1,
    # 【裁定29 第5步】孤立区清理可行性：给一个每行一个区 id 的清单文件时，F7 不跑生成，
    # 改为 nav_edit 1 → nav_clear_selected_set → 逐个 nav_add_to_selected_set_by_id →
    # nav_delete（源码 nav_edit.cpp:1240 批量删选中集）→ nav_analyze → nav_save。
    [string]$OrphanIdsFile = '',
    # 【裁定31-4】孤立区清理固定后处理默认开启；-SkipOrphan 可关掉。
    # 固定工序：nav_generate+nav_save 后，离线 BFS 从刚存的 NAV 挑出主分量之外的孤立区，
    # 生成逐行 exec cfg（nav_clear_selected_set → nav_add_to_selected_set_by_id×N → nav_delete →
    # nav_analyze → nav_save），再 nav_load 回读断言区数下降。
    # 死坑（必须逐行 cfg exec，禁止塞单条 bind）：N 条 add-by_id 塞进单条 bind 会被控制台
    # 命令缓冲截断成 Unknown command 碎片，必须把每条命令各占一行写进 cfg 再 exec。
    [switch]$SkipOrphan
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2.0

$Game = Join-Path $GameRoot 'left4dead2'
$ConsoleLog = Join-Path $Game 'console.log'
$GameBspDir = Join-Path $Game 'maps'
$GameNavDir = Join-Path $Game 'maps\campaign'

# 时间戳用于本轮所有产物的唯一命名，避免覆盖历史证据
$Stamp = (Get-Date -Format 'yyyyMMdd-HHmmss')
# 本轮起始时刻：截图自查闸门以它为界，只清本轮新增的截图
$scriptStart = (Get-Date)
$ReportDir = Join-Path $ProjectRoot 'reports'
$OutLog = Join-Path $ReportDir ("navgen_{0}_{1}.log" -f $Map, $Stamp)
$OutJson = Join-Path $ReportDir ("navgen_{0}_{1}.json" -f $Map, $Stamp)
$CfgPath = Join-Path $Game ("cfg\navgen285_{0}.cfg" -f $Map)

# ---------- 小工具 ----------

# 可用物理内存（MB）。低于 2200 MB 不跑游戏，避免拖垮本机。
function Get-FreeMB {
    $os = Get-CimInstance Win32_OperatingSystem
    return [math]::Round($os.FreePhysicalMemory / 1024, 0)
}

# 取 console.log 尾部若干行；文件不存在返回空串而不是报错。
# 【R328 修正】原实现用 Get-Content -Tail。该命令对「正被引擎持续写入」的
# console.log 会在内部按行反复读取/重试，R327 的 c3 就停在这里——日志停在
# ADDONS_HELD 之后既不往下走也不抛错，轮询计数因此不前进，超时形同虚设。
# 改为自己用 FileStream 以 FileShare.ReadWrite 打开、整读后切尾部 n 行，
# 全程在本地内存完成；任何 IO 异常都吞掉返回空串，保证调用方轮询一定能
# 按时推进到超时分支，而不是被单次读取挂死。
function Get-ConsoleTail([int]$n = 120) {
    if (-not (Test-Path -LiteralPath $ConsoleLog)) { return '' }
    $all = ''
    try {
        $fs = [System.IO.File]::Open($ConsoleLog, [System.IO.FileMode]::Open,
            [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
        try {
            $sr = New-Object System.IO.StreamReader($fs, [System.Text.Encoding]::UTF8)
            $all = $sr.ReadToEnd()
        } finally { $fs.Dispose() }
    } catch { return '' }
    if ([string]::IsNullOrEmpty($all)) { return '' }
    $lines = $all -split "`r?`n"
    if ($lines.Count -le $n) { return ($lines -join "`r`n") }
    return (($lines[($lines.Count - $n)..($lines.Count - 1)]) -join "`r`n")
}

# 【R666】轮询 NAV 是否真正生成完成：nav_save 在开局时会先写 42B 空头，
# 引擎随后异步完成 nav_analyze 并把完整网格写回同一文件；这里等到文件 >=阈值
# 且连续 2 次轮询（间隔 3s）体积稳定才提前结束等待，避免固定 sleep 截断大地图生成。
# 【R691】阈值由 100000 下调到 30000：bridge_c1/bridge_c3 实测完整 NAV 仅 51~72KB，
# 旧门槛永远达不到会把每遍等待硬拖满 WaitSeconds（480s），且 30000 仍远高于 42B 空头。
function Wait-NavFileReady([string]$Path, [int]$MaxSeconds, [long]$MinBytes = 30000) {
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $lastLen = -1L
    $stable = 0
    $lastSeen = 0L
    while ($sw.Elapsed.TotalSeconds -lt $MaxSeconds) {
        Start-Sleep -Seconds 3
        if (Test-Path -LiteralPath $Path) {
            $len = (Get-Item -LiteralPath $Path).Length
            $lastSeen = $len
            if ($len -ge $MinBytes) {
                if ($len -eq $lastLen) { $stable += 1 } else { $lastLen = $len; $stable = 0 }
                if ($stable -ge 2) { return $len }
            } else {
                $lastLen = -1L
                $stable = 0
            }
        }
    }
    return $lastSeen
}

# console 闸门：键控前必须确认没有致命报错，否则拒绝按键（协议硬要求）。
function Assert-ConsoleClean([string]$Stage) {
    $tail = Get-ConsoleTail 160
    # 【R503b 修正】先把「已知无害」的行剔掉，再匹配致命模式，否则正常会话会被误挡在键控之前。
    #   ① Unable to load plugin "addons/metamod/bin/win64/server"
    #      —— 未装/未配 MetaMod 时的固定提示，2026-12-10 22:04 那一轮就是被它挡掉的
    #         （日志里 ERROR_MSG=console 有致命报错，拒绝键控：Unable to load），
    #         而同一台机器 21:24 那一轮没有任何致命行；说明它是环境噪声，不是地图问题。
    #   ② Unable to access ChromeHTMLController —— 内嵌浏览器不可用，纯 UI 层，历史日志常见。
    $benign = '(?im)^.*Unable to load plugin "addons/metamod.*$|(?im)^.*Unable to access ChromeHTMLController.*$'
    $tail = [regex]::Replace($tail, $benign, '')
    $badPatterns = @(
        'FATAL ERROR', 'Engine Error', 'Executable crashed', 'Host_Error',
        'Material not found', 'not precached', 'CModelLoader', 'Unable to load',
        'Failed to load', 'Map coordinate extents are too large'
    )
    $hits = @()
    foreach ($p in $badPatterns) { if ($tail -match [regex]::Escape($p)) { $hits += $p } }
    if ($hits.Count -gt 0) {
        throw ("console 有致命报错，拒绝键控：{0}" -f ($hits -join ','))
    }
    "CONSOLE_CLEAN[$Stage]=true" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
}

# NAV 头校验：magic 必须是 0xFEEDFACE，offset 12 是生成时的 BSP 大小。
# 返回 $null 表示头不合法（不是我们认的 NAV 格式）。
function Read-NavHeader([string]$path) {
    $fi = Get-Item -LiteralPath $path -ErrorAction SilentlyContinue
    if (-not $fi) { return $null }
    $fs = [System.IO.File]::OpenRead($path)
    try {
        $buf = New-Object byte[] 16
        $fs.Read($buf, 0, 16) | Out-Null
    } finally { $fs.Close() }
    return [pscustomobject]@{
        Magic        = [BitConverter]::ToUInt32($buf, 0)   # 0xFEEDFACE = 4277009102
        Version      = [BitConverter]::ToUInt16($buf, 4)
        SubVersion   = [BitConverter]::ToUInt16($buf, 6)
        BspSize      = [BitConverter]::ToUInt32($buf, 12)
        Bytes        = $fi.Length
    }
}

# ---------- 键控用的 Win32 封装 ----------
# 类名带 285 后缀，避免与 r269 等脚本里的同名类型冲突（Add-Type 同类名会报已存在）。
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class NavGen285 {
  // 【R668 根因修复】让 PowerShell 进程按物理像素解释窗口坐标。
  // 本机桌面缩放 150%，PowerShell 5.1 默认 DPI-unaware：脚本里 SetWindowPos(0,0,1280,720)
  // 会被系统虚拟化成 1920x1080 物理像素，而引擎按 -w 1280 -h 720 只渲染 1280x720 的 3D 画面，
  // 结果右/下多出的区域出现「边缘像素被钳制拉长」的水平/垂直条纹（R667/R668 NAV 生成截图）。
  // 调用 SetProcessDPIAware 后 1280x720 就是物理像素，窗口与引擎渲染尺寸一致，条纹消失。
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int w, int hh, uint f);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool c);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  // R511 新增：鼠标点一下窗口中心。个别情况下 SetForegroundWindow 返回真但键盘焦点
  // 仍留在别处（R511 首跑 island_c1：FOREGROUND_OK=True 但 F7 的 echo 一个都没进），
  // 点一下可以同时把「激活窗口」和「键盘焦点」都拉回游戏。
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint dx, uint dy, uint d, UIntPtr e);
  public static void ClickCenter(int w, int hh) {
    SetCursorPos(w / 2, hh / 2);
    System.Threading.Thread.Sleep(60);
    mouse_event(0x0002, 0, 0, 0, UIntPtr.Zero);
    System.Threading.Thread.Sleep(40);
    mouse_event(0x0004, 0, 0, 0, UIntPtr.Zero);
  }
  // R511 新增：SendInput + 扫描码。keybd_event 造的是 WM_KEYDOWN 级事件，
  // Source 引擎走 Raw Input（WM_INPUT），部分会话下整条合成键都被丢弃
  //（R511 实测：cfg 执行成功、焦点回读 True，但 KEY_ECHO 一个都没有）。
  // 用 SendInput 带 KEYEVENTF_SCANCODE 更接近真实键盘路径。
  [StructLayout(LayoutKind.Sequential)]
  public struct KEYBDINPUT { public ushort wVk; public ushort wScan; public uint dwFlags; public uint time; public IntPtr dwExtraInfo; }
  [StructLayout(LayoutKind.Explicit)]
  public struct INPUT { [FieldOffset(0)] public uint type; [FieldOffset(8)] public KEYBDINPUT ki; }
  [DllImport("user32.dll")] public static extern uint SendInput(uint n, INPUT[] p, int cb);
  public static uint TapScan(ushort scan) {
    INPUT[] a = new INPUT[2];
    a[0].type = 1; a[0].ki.wVk = 0; a[0].ki.wScan = scan; a[0].ki.dwFlags = 0x0008;
    a[1].type = 1; a[1].ki.wVk = 0; a[1].ki.wScan = scan; a[1].ki.dwFlags = 0x000A;
    uint r = SendInput(2, a, Marshal.SizeOf(typeof(INPUT)));
    System.Threading.Thread.Sleep(80);
    return r;
  }
  public static void Tap(byte vk, byte sc) {
    keybd_event(vk, sc, 0, UIntPtr.Zero);
    System.Threading.Thread.Sleep(80);
    keybd_event(vk, sc, 2, UIntPtr.Zero);
  }
  public static void Force(IntPtr h) {
    IntPtr fg = GetForegroundWindow(); uint p1 = 0; uint p2 = 0;
    uint tf = GetWindowThreadProcessId(fg, out p1);
    uint tt = GetWindowThreadProcessId(h, out p2);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, true); }
    ShowWindow(h, 9); BringWindowToTop(h); SetForegroundWindow(h);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, false); }
  }
  // R314 新增：先轻敲一次 ALT 解除系统前台锁，再 Force，最后回读 GetForegroundWindow 验证。
  // R313 的失败教训：只调 Force 不看返回值，抢不到前台也照发 F7，结果日志里连 echo 都没有。
  public static bool FocusAndVerify(IntPtr h, int tries) {
    for (int i = 0; i < tries; i++) {
      Tap(0x12, 0x38);
      System.Threading.Thread.Sleep(120);
      Force(h);
      System.Threading.Thread.Sleep(200);
      if (GetForegroundWindow() == h) { return true; }
    }
    return (GetForegroundWindow() == h);
  }
}
"@

# 【R668 根因修复】本进程必须在任何窗口坐标操作前切到 DPI-aware，
# 否则 150% 缩放桌面上 SetWindowPos(1280,720) 会被虚拟化成 1920x1080 物理像素，
# 与引擎 -w 1280 -h 720 的 3D 画面尺寸不一致，NAV 生成时出现边缘钳制条纹。
$dpiAwareOk = [NavGen285]::SetProcessDPIAware()
# 注意：此处不能直接写 $OutLog —— 下面前置闸门第一行会用非追加模式重写日志，先把结果存变量，等 START 落盘后再记录

# ---------- 探测工程侧 BSP ----------

# 显式给了 BspPath 就用它；否则先找 maps\campaign\，再找 maps\ 根。
if ($BspPath -ne '') {
    $ProjBsp = $BspPath
} else {
    $candA = Join-Path $ProjectRoot ("maps\campaign\{0}.bsp" -f $Map)
    $candB = Join-Path $ProjectRoot ("maps\{0}.bsp" -f $Map)
    if (Test-Path -LiteralPath $candA) { $ProjBsp = $candA }
    elseif (Test-Path -LiteralPath $candB) { $ProjBsp = $candB }
    else { throw ("工程侧找不到 BSP：{0}（已试 maps\campaign\ 与 maps\）" -f $Map) }
}
if (-not (Test-Path -LiteralPath $ProjBsp)) { throw ("工程 BSP 不存在：{0}" -f $ProjBsp) }

# NAV 与 BSP 同目录，这是引擎的查找规则。
$ProjNav = [System.IO.Path]::ChangeExtension($ProjBsp, '.nav')
# 【R504】体检总开关：TroubleOnly 隐含 TroubleReport（只体检、不生成）
$DoTrouble = ($TroubleReport -or $TroubleOnly)
$ProjBspDir = Split-Path -Parent $ProjBsp
$ProjBspName = [System.IO.Path]::GetFileName($ProjBsp)

# 引擎侧事实（R285 实测，不再靠猜）：
#   left4dead2\maps\ 根目录承载全部 15 图的 BSP 与 NAV，官方战役（c1m1_hotel.nav 等）同样在根目录；
#   maps\campaign\ 子目录下不存在任何可用的 BSP/NAV。
# 所以"装进游戏"一律走 maps\ 根；工程侧只负责保存，保持它原本的目录结构不动。
# 之前按工程目录反推游戏路径（campaign 图→campaign 子目录）是错的，已废弃。
$GameBsp = Join-Path $GameBspDir ("{0}.bsp" -f $Map)
$GameNav = Join-Path $GameBspDir ("{0}.nav" -f $Map)
# DryRun 自检：只回显推断结果。放在建目录、杀进程、写日志之前，保证零副作用。
if ($DryRun) {
    Write-Host ''
    Write-Host '==== NAV 生成器 DryRun（不启动游戏、不写文件）====' -ForegroundColor Cyan
    Write-Host ("地图        : {0}" -f $Map)
    Write-Host ("工程 BSP    : {0}  ({1:N0} B)" -f $ProjBsp, (Get-Item -LiteralPath $ProjBsp).Length)
    Write-Host ("工程 NAV    : {0}  已存在={1}" -f $ProjNav, (Test-Path -LiteralPath $ProjNav))
    Write-Host ("游戏 BSP    : {0}  已存在={1}" -f $GameBsp, (Test-Path -LiteralPath $GameBsp))
    Write-Host ("游戏 NAV    : {0}  已存在={1}" -f $GameNav, (Test-Path -LiteralPath $GameNav))
    Write-Host ("工程保存    : {0}（工程侧原样不动）" -f $ProjBspDir)
    Write-Host ("游戏装入    : left4dead2\maps\ 根（引擎实际查找位置，R285 实测）")
    Write-Host ("可用内存    : {0:N0} MB（闸门 2200）" -f (Get-FreeMB))
    Write-Host ("等待秒数    : 发键后 {0} 秒 / 出生等待 {1} 秒" -f $WaitSeconds, $SpawnWaitSeconds)
    Write-Host ''
    exit 0
}

# ---------- R503：几何未变则零成本复用（不启动游戏） ----------
# 依据（R500/R501 离线实证）：
#   1. nav_generate 对 BSP 的全部改动只有 lump 40（PAKFILE），其余 63 个 lump 的长度与 sha1 一字不差；
#   2. NAV 只由 brush 几何 + 8 类导航实体决定——源码 nav_generate.cpp 的 16 处采样
#      全用 MASK_ZOMBIESOLID_BRUSHONLY，只和 brush 碰撞，打不到 prop（每图 24 个 prop_physics 不算数）；
#   3. 因此判定「22 个几何 lump + 导航实体」未变，就能把旧成品的 pak 原位搬进新 BSP、复用旧 NAV，
#      实测产物与真跑引擎逐字节相同（BSP/NAV 双 SHA 一致）。
# 代价：省掉一次「启动游戏 + 换关重载」，按实测单图约 160 s 墙钟。
if ($ReuseIfSameGeometry) {
    $baseBsp = Join-Path $BaselineDir ("{0}.bsp" -f $Map)
    $baseNav = Join-Path $BaselineDir ("{0}.nav" -f $Map)
    if ((Test-Path -LiteralPath $baseBsp) -and (Test-Path -LiteralPath $baseNav)) {
        $reuseOut = Join-Path 'D:\L4D2_Work' ("_reuse\{0}" -f $Stamp)
        New-Item -ItemType Directory -Path $reuseOut -Force | Out-Null
        "REUSE_TRY=$baseBsp" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        & pwsh -NoProfile -File (Join-Path $PSScriptRoot 'nav_reuse_or_generate.ps1') `
            -Map $Map -PrevBsp $baseBsp -PrevNav $baseNav -NewBsp $ProjBsp -OutDir $reuseOut
        $reuseCode = $LASTEXITCODE
        "REUSE_EXIT=$reuseCode" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        if ($reuseCode -eq 0) {
            # 复用成功：把产物同时回写工程与游戏 maps\，然后直接收工（不发键、不等地图）
            $reuseBsp = Join-Path $reuseOut ("{0}.bsp" -f $Map)
            $reuseNav = Join-Path $reuseOut ("{0}.nav" -f $Map)
            Copy-Item -LiteralPath $reuseBsp -Destination $ProjBsp -Force
            Copy-Item -LiteralPath $reuseNav -Destination $ProjNav -Force
            New-Item -ItemType Directory -Path $GameBspDir -Force | Out-Null
            Copy-Item -LiteralPath $reuseBsp -Destination $GameBsp -Force
            Copy-Item -LiteralPath $reuseNav -Destination $GameNav -Force
            $navBytes = (Get-Item -LiteralPath $ProjNav).Length
            $navSha = (Get-FileHash -LiteralPath $ProjNav -Algorithm SHA256).Hash
            $bspSha = (Get-FileHash -LiteralPath $ProjBsp -Algorithm SHA256).Hash
            "REUSE_OK nav_bytes=$navBytes nav_sha=$navSha bsp_sha=$bspSha" |
                Out-File -LiteralPath $OutLog -Append -Encoding utf8
            $result = [pscustomobject]@{
                map                = $Map
                success            = $true
                nav_source         = 'reuse'
                proj_bsp           = $ProjBsp
                proj_nav           = $ProjNav
                game_bsp           = $GameBsp
                game_nav           = $GameNav
                bsp_bytes          = (Get-Item -LiteralPath $ProjBsp).Length
                nav_bytes          = $navBytes
                nav_sha256         = $navSha
                bsp_sha256         = $bspSha
                reused_from_bsp    = $baseBsp
                reused_from_nav    = $baseNav
                game_launched      = $false
                log                = $OutLog
                finished_at        = (Get-Date).ToString('o')
            }
            $result | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $OutJson -Encoding utf8
            Write-Host ("  复用成功（未启动游戏）：{0}" -f $ProjNav) -ForegroundColor Green
            exit 0
        }
        # exit 2 = 同名守卫或参数不满足，必须人工处理，绝不悄悄退回跑引擎
        if ($reuseCode -eq 2) { throw '复用的前置条件不满足（地图名/参数不一致），已中止，未启动游戏' }
        # exit 3 = 几何真变了，落到下面正常跑引擎
        Write-Host '  几何已变，按原流程启动引擎生成 NAV' -ForegroundColor Yellow
    } else {
        "REUSE_SKIP=no_baseline" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    }
}

New-Item -ItemType Directory -Path (Split-Path -Parent $GameBsp) -Force | Out-Null
New-Item -ItemType Directory -Path (Split-Path -Parent $GameNav) -Force | Out-Null

# ---------- 前置闸门 ----------

"START=$(Get-Date -Format o)" | Out-File -LiteralPath $OutLog -Encoding utf8
"PROC_PID=$PID" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
"DPI_AWARE_SET=$dpiAwareOk" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
"MAP=$Map" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
"PROJ_BSP=$ProjBsp" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
"FREE_MB_START=$(Get-FreeMB)" | Out-File -LiteralPath $OutLog -Append -Encoding utf8

# 单实例闸门：先清残留，避免两个游戏实例抢 console.log
Get-Process left4dead2, vbsp, vvis, vrad -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

if ((Get-FreeMB) -lt 2200) { throw '可用内存低于 2200 MB，取消 nav_generate（不硬跑）' }

# 已有工程 NAV：不覆盖就退出，防止把已验证的 NAV 冲掉
if ((Test-Path -LiteralPath $ProjNav) -and (-not $Force) -and (-not $TroubleOnly)) {
    throw ("工程侧已有 NAV：{0}。确需重建请加 -Force（会先备份）" -f $ProjNav)
}

# 覆盖前备份到工程 reports 下，保留可回溯副本
if ((Test-Path -LiteralPath $ProjNav) -and $Force) {
    $navBak = "$ProjNav.bak-$Stamp"
    Copy-Item -LiteralPath $ProjNav -Destination $navBak -Force
    "NAV_BACKUP=$navBak" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
}

# 装 BSP、删旧 NAV、删旧 console.log（保证本轮 console 是干净的）
Copy-Item -LiteralPath $ProjBsp -Destination $GameBsp -Force
if ($TroubleOnly -or $OrphanIdsFile) {
    # 只体检 / 第5步孤立清理：NAV 必须留着（删了就没网格可供选中删除），
    # 用工程侧那份已验收的基线 NAV 装进 game maps，供 F7 清理链加载。
    if (Test-Path -LiteralPath $ProjNav) {
        Copy-Item -LiteralPath $ProjNav -Destination $GameNav -Force
        "NAV_INSTALLED_FOR_PROBE=$GameNav" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    } else {
        throw ("需要工程侧已有 NAV（基线网格）：{0}" -f $ProjNav)
    }
} else {
    Remove-Item -LiteralPath $GameNav -Force -ErrorAction SilentlyContinue
}
Remove-Item -LiteralPath $ConsoleLog -Force -ErrorAction SilentlyContinue
$bspBefore = (Get-Item -LiteralPath $GameBsp).Length
"BSP_INSTALLED_BYTES=$bspBefore" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
"BSP_SHA_BEFORE=$((Get-FileHash -LiteralPath $GameBsp -Algorithm SHA256).Hash)" | Out-File -LiteralPath $OutLog -Append -Encoding utf8

# 【R498】开了 -SkipPass2IfGeometrySame 时，先把「引擎改写前」的 BSP 快照下来。
# 为什么不直接用工程侧那份：引擎是就地改写游戏 maps\ 里的 BSP，跑完再回写工程侧，
# 两边都会被覆盖，事后没有任何一份「原始几何」可对比，闸门就成了空判。
$bspPreSnapshot = ''
if ($SkipPass2IfGeometrySame) {
    $snapDir = 'D:\L4D2_Work\_r498pre'
    if (-not (Test-Path -LiteralPath $snapDir)) { New-Item -ItemType Directory -Path $snapDir -Force | Out-Null }
    $bspPreSnapshot = Join-Path $snapDir ($Map + '.bsp')
    Copy-Item -LiteralPath $GameBsp -Destination $bspPreSnapshot -Force
    "BSP_PRE_SNAPSHOT=$bspPreSnapshot" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
}

$navOk = $false
$navBytes = 0
$navSha = ''
# 提前声明，保证 finally 里即使 try 早退也有变量可判（StrictMode 下未声明变量会报错）
$nullIn = ''
$headerPatch = 'none'

# 【R308 修正】记录被临时移走的 addons VPK，finally 里必须还原
$heldVpks = @()
# 【R668】记录本次临时部署到游戏 loose 的加载画面 mission/海报文件与旧文件备份，
# finally 里移入 D 盘归档并还原旧文件（不永久删除）。
$loadingDeployed = @()
$loadingBackups = @()
$loadingArchiveDir = Join-Path (Split-Path -Parent $ProjectRoot) '_navgen_loading_archive'

# 【R308 修正】自愈：万一上一轮被强杀，addons 里会残留 *.vpk.navhold，先还原再继续，
# 否则游戏会认不出那些包（用户侧表现为整类地图消失）。
$AddonDirEarly = Join-Path $Game 'addons'
if (Test-Path -LiteralPath $AddonDirEarly) {
    $staleHolds = @(Get-ChildItem -LiteralPath $AddonDirEarly -File -Filter '*.vpk.navhold' -ErrorAction SilentlyContinue)
    foreach ($s in $staleHolds) {
        $origName = $s.FullName -replace '\.navhold$', ''
        Move-Item -LiteralPath $s.FullName -Destination $origName -Force -ErrorAction SilentlyContinue
    }
    if ($staleHolds.Count -gt 0) { Write-Host ("  自愈：还原了 {0} 个残留的 .navhold" -f $staleHolds.Count) }
}

try {
    # 临时 cfg：只用 F7 一个键位，跑完即删，不污染用户 cfg
    # 【修正 295】原用 F12，但 F12 是 Steam 全局截图热键：游戏收到键执行 nav_generate，
    # Steam 同时截一张图，三关共 27 个文件污染截图库。F7 无全局占用，且先 unbind 清干净。
    # R511 探针：cfg 到底有没有被 +exec 读到。日志里看不到这行 echo，
    # 就说明问题在「cfg 没执行」，而不是「键没打进去」。
    # 【裁定29 第1步】完整 nav_generate 链路：
    #   1) nav_quicksave 0：源码 nav_mesh.cpp:38 该 cvar 在 TERROR 构建默认=1，
    #      会跳过 sniper spot / hiding spot 等耗时分析阶段；这里显式置 0，做完整烘焙。
    #   2) nav_generate（完整 GENERATE_FULL，区别于 nav_generate_incremental 的
    #      GENERATE_INCREMENTAL + nav_quicksave=1 快速保存）；完整生成在状态机末尾
    #      自带 FIND_HIDING_SPOTS→...→PostCustomAnalysis（terrornav.cpp:4855 扫描
    #      info_changelevel 实体打 SPAWN_CHECKPOINT 位），无需另发 nav_analyze。
    #   3) nav_save 落盘。两遍对齐机制（R338/R498）在本脚本末尾，不在此改动。
    # 【裁定31-1】nav_max_view_distance=2000 立即采纳为默认（不再等复判）。
    # 依据 P1 三档实验（6000/4000/2000，每档两遍，仅改此 cvar）：2000 vs 6000 体积 -29.92%、
    # 区数不变(2960)、主连通 0 点变化(2903=98.0743%)、耗时 -46%(147.9s→79.9s)；
    # 六份原始 JSON 见 reports\navgen_navmaxview_{6000,4000,2000}_pass{1,2}.json。
    # 该 cvar 在生成阶段读取，必须在 nav_generate 前设好；显式 -NavMaxViewDistance 可覆盖默认。
    $effectiveView = if ($NavMaxViewDistance -ge 0) { $NavMaxViewDistance } else { 2000 }
    $viewPart = "nav_max_view_distance $effectiveView;"
    ("NAV_MAX_VIEW_DISTANCE=$effectiveView") | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    $bindCmd = 'echo NAVGEN285_KEY;sv_cheats 1;nav_quicksave 0;' + $viewPart + 'nav_generate;nav_save;echo NAVGEN285_DONE'
    # 【裁定29 第5步】孤立区清理：F7 改为 exec 一个「每行一条命令」的清理 cfg。
    # 教训：57 条 add-by_id 塞进单条 bind 会被控制台命令缓冲截断（Unknown command 碎片），
    # 必须走 cfg 文件逐行读取。$OrphanIdsFile 此处即清理 cfg 路径（含 nav_edit/clear/
    # add_by_id×N/nav_delete/nav_analyze/nav_save）。
    # 【裁定31-4】孤立区清理：默认开启，-SkipOrphan 关闭。
    # 固定工序：nav_generate+nav_save 后，离线 BFS 从刚存 NAV 挑主分量之外孤立区，
    # 逐行 exec cfg（nav_clear_selected_set → nav_add_to_selected_set_by_id×N → nav_delete →
    # nav_analyze → nav_save），再 nav_load 回读断言区数下降。
    # 死坑：N 条 add-by_id 塞单条 bind 会被命令缓冲截断成 Unknown command 碎片，必须逐行 cfg exec。
    # 【R619】给可能在 Pass2 跳过块里未赋值的变量一个显式空值，避免 StrictMode 下后续读取未初始化变量报错
    $orphanGenCfg = $null
    if ($SkipOrphan) {
        "ORPHAN_SKIPPED=1(-SkipOrphan)" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    } elseif ($NavPass -eq 2 -and -not $OrphanIdsFile) {
        # 【R619 修复】第二遍只做 BSP 重写后的几何对齐：nav_generate 是异步命令，旧自动流程把
        # exec orphan_clean.cfg 直接跟在 nav_generate;nav_save 同一 bind 后，清理 cfg 会在生成尚未完成时
        # 就清空 NAV 并 nav_save 成 42B 空头（实测 after=0 被落盘防呆拒绝，害得每次第二遍必失败）。
        # 第二遍不再自动清理孤立区，只保留 nav_generate;nav_save，保证工程 BSP/NAV 哈希一致。
        "ORPHAN_SKIPPED_PASS2=1(align_only)" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    } elseif ($OrphanIdsFile -and (Test-Path -LiteralPath $OrphanIdsFile)) {
        # 外部给定 id 清单 cfg（旧行为，保留）
        $cleanName = 'orphan_clean.cfg'
        Copy-Item -LiteralPath $OrphanIdsFile -Destination (Join-Path $Game ('cfg\' + $cleanName)) -Force
        $bindCmd = 'echo NAVGEN285_KEY;sv_cheats 1;exec ' + $cleanName + ';echo ORPHAN_CLEAN_DONE'
        ("ORPHAN_MODE=1 external_cfg={0}" -f $cleanName) | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    } else {
        # 自动模式：用离线 BFS（r517_orphan_ids.py）从刚存的游戏 NAV 生成逐行清理 cfg 并链式 exec
        # 【R668 修复】-Force 重建时工程侧 $ProjNav 是「旧网的 NAV」，其 area id 套到本次新生成的
        # 网上会把新网大量区域误删，实测 nav_delete 把新 NAV 写成 42B 空头（随后 nav_save 落盘失败）。
        # 与 Pass2 的 42B 事故同源：旧 id 清单绝不能和新 nav_generate 挂在同一条 F7 链里，
        # 因此 -Force 时禁用自动孤立清理；确需清理请显式传 -OrphanIdsFile（针对目标网的清单）。
        $cleanName = 'orphan_clean.cfg'
        $orphanPy = Join-Path $PSScriptRoot 'r517_orphan_ids.py'
        $orphanGenCfg = Join-Path $env:TEMP $cleanName
        if ($Force -and (Test-Path -LiteralPath $ProjNav)) {
            "ORPHAN_SKIPPED_AUTO_FORCE=1(旧NAV的id清单不可套用到新生成的网)" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        } elseif ((Test-Path -LiteralPath $orphanPy) -and (Test-Path -LiteralPath $ProjNav)) {
            & python $orphanPy $ProjNav --cfg $orphanGenCfg | Out-File -LiteralPath $OutLog -Append -Encoding utf8
            Copy-Item -LiteralPath $orphanGenCfg -Destination (Join-Path $Game ('cfg\' + $cleanName)) -Force
            $bindCmd = 'echo NAVGEN285_KEY;sv_cheats 1;nav_quicksave 0;' + $viewPart + 'nav_generate;nav_save;exec ' + $cleanName + ';echo ORPHAN_CLEAN_DONE'
            "ORPHAN_MODE=auto_gen_cfg=$cleanName" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        }
    }
    $cfgLines = @(
        '// navgen285 临时 cfg —— 由 tool/nav_generate_map.ps1 生成，跑完即删（裁定29 完整烘焙）',
        'echo NAVGEN285_CFG_EXEC',
        'unbind F7',
        ('bind F7 "' + $bindCmd + '"')
    )
    if ($DoTrouble) {
        # 【R504】体检组只绑 F5：F6/F8/F9-F12 与 Steam 截图、相机热键有历史冲突，F5 干净。
        # 命令名全部来自 server.dll 实测字符串（本轮扫出 7 条 nav_trouble* + nav_check_file_consistency），
        # 不是从网上抄的清单：nav_trouble_report / _invalid / _corner_to_corner / _suggestions。
        $cfgLines += 'unbind F5'
        # 【R504 修正】体检组自己带 sv_cheats 1：只体检模式（-TroubleOnly）不经过 F7 的
        # "sv_cheats 1;nav_generate"，实测会撞 "Can't use cheat command ... in multiplayer"，
        # 五条命令全被拒、抓回来 0 项。这里补上即可，跑完由 finally 退游戏，不留副作用。
        $cfgLines += 'bind F5 "sv_cheats 1;echo TROUBLE_BEGIN;nav_trouble_report;nav_trouble_report_invalid;nav_trouble_report_corner_to_corner;nav_trouble_report_suggestions;nav_check_file_consistency;echo TROUBLE_END"'
    }
    $cfgText = $cfgLines -join "`r`n"
    # 【R668 修正】PowerShell 5.1 的 Set-Content -Encoding UTF8 会带 BOM（EF BB BF），
    # Source 引擎不剥 BOM，会把首行 // 注释当命令执行，console 出现一串 Unknown command。
    # 改为 .NET 写无 BOM 的 UTF-8，保证配置文件干净。
    [System.IO.File]::WriteAllText($CfgPath, $cfgText, (New-Object System.Text.UTF8Encoding($false)))

    # 【R308 修正】addons 里的战役 VPK 会覆盖 maps\ 下的 loose BSP：
    # 引擎的 search path 会优先命中包内 maps\<Map>.bsp，于是 nav_generate 对着
    # VPK 里的旧 BSP 生成 NAV，也不会把 stringtable_dictionary.dct 写进刚编好的新 BSP。
    # 结果：打包后进游戏必报 "Map <name> missing stringtable dictionary, don't ship this way!!!"。
    # R307 的 metro 三关就是这么失败的（日志 BSP_AFTER_BYTES 的 DELTA=0、NAV 头 bsp_size 仍是旧 BSP 长度）。
    # 解决：启动前把 addons 下所有 *.vpk 临时改名（追加 .navhold），跑完在 finally 里还原。
    if (-not $KeepAddons) {
        $AddonDir = Join-Path $Game 'addons'
        if (Test-Path -LiteralPath $AddonDir) {
            foreach ($v in (Get-ChildItem -LiteralPath $AddonDir -File -Filter '*.vpk' -ErrorAction SilentlyContinue)) {
                $heldPath = $v.FullName + '.navhold'
                Move-Item -LiteralPath $v.FullName -Destination $heldPath -Force
                $heldVpks += $heldPath
            }
            ("ADDONS_HELD={0}" -f $heldVpks.Count) | Out-File -LiteralPath $OutLog -Append -Encoding utf8
            if ($heldVpks.Count -gt 0) { Write-Host ("  已临时移走 {0} 个 addons VPK（保证加载 maps 下的 loose BSP）" -f $heldVpks.Count) }
        }
    }

    # 单窗口 1280x720，不切菜单；-condebug 让 console 落盘可读
    # std-in 必须切断继承：R285 实测发现，若父 shell 的输入缓冲被子进程继承，
    # 引擎会把那段文本当 console 命令执行，日志里出现 "Unknown command \"tool/nav_generate_map.ps1\""。
    # 用一个空文件占位即可，不影响游戏读取自身配置。
    $nullIn = Join-Path $env:TEMP ("navgen285_{0}.stdin" -f $Stamp)
    Set-Content -LiteralPath $nullIn -Value '' -Encoding ascii
    # 【R328 观测】R327 的 c3 卡死时日志只到 ADDONS_HELD，之后一片空白，事后无法
    # 判断是卡在 Start-Process 还是卡在轮询地图加载。这里把「stdin 占位文件就绪」
    # 「实际命令行」「Start-Process 已返回的 PID 与耗时」逐条落盘，下一次失败
    # 就能一眼分清阶段，不必再靠推断。
    "STDIN_READY=$nullIn" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    ("LAUNCH_CMD=left4dead2.exe -game left4dead2 -windowed -w 1280 -h 720 -noborder -novid -condebug -nopause -nocef +exec navgen285_{0}.cfg +map {0} coop" -f $Map) |
        Out-File -LiteralPath $OutLog -Append -Encoding utf8
    $launchAt = Get-Date
    # 【R511】ExecCfg 模式下 +exec 指向调用方给的 cfg（延时链），不再用 navgen285_<map>.cfg
    $execName = if ($ExecCfg) { $ExecCfg } else { ("navgen285_{0}.cfg" -f $Map) }
    # 【R666】带 -insecure +sv_lan 1 启动本地 listen server，降低对 Steam 登录态的依赖；
    # 实测仍会打印一行 "STEAMAUTH: Client ... failure code 8"，但 nav_generate 继续执行直到完成。
    # 真正关键的是下面 Wait-NavFileReady 轮询完整 NAV 写完，而不是固定 160s 提前杀进程。
    $launchArgs = @(
        '-insecure', '+sv_lan', '1',
        '-game', 'left4dead2', '-windowed', '-w', '1280', '-h', '720', '-noborder', '-novid',
        '-condebug', '-nopause', '-nocef', '+exec', $execName, '+map', $Map, 'coop'
    )
    if ($ExecCfg) { ("EXECCFG={0}" -f $ExecCfg) | Out-File -LiteralPath $OutLog -Append -Encoding utf8 }
    if ($NavCmdline -and -not $TroubleOnly) {
        # 命令行直发：+map 完成加载后，引擎按顺序执行，不需要键盘。
        # 【裁定29】+nav_quicksave 0 先置完整烘焙（源码默认 1 会跳分析阶段），
        # 再完整 nav_generate，最后 nav_save；与内联 F7 链保持一致。
        $cmdline = @('+sv_cheats', '1', '+nav_quicksave', '0')
        # 【裁定31-1】默认带 nav_max_view_distance 2000（P1三档实验采纳），显式参数可覆盖
        $cmdline += @('+nav_max_view_distance', "$effectiveView")
        $cmdline += @('+nav_generate', '+nav_save')
        $launchArgs += $cmdline
        "NAVCMDLINE=1" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    }
    # 【R668】加载画面条纹修复：L4D2 在没有 mission poster 时会用 3D 实时加载背景，
    # 本机窗口化 1280x720 下实测稳定出现水平/垂直条纹占位（R667/R668 截图）。
    # 启动前临时部署一份只包含当前地图的 mission（poster fullscreen=1）与通用海报
    # LoadingScreen_Doubao.{vmt,vtf}（含 _widescreen）到游戏 loose 目录，让加载画面
    # 显示干净海报；finally 把本次部署文件全部移到 _navgen_loading_archive 归档。
    $posterDir = Join-Path (Split-Path -Parent $PSScriptRoot) 'materials\vgui'
    $posterNames = @(
        'LoadingScreen_Doubao.vmt', 'LoadingScreen_Doubao.vtf',
        'LoadingScreen_Doubao_widescreen.vmt', 'LoadingScreen_Doubao_widescreen.vtf'
    )
    foreach ($pn in $posterNames) {
        $src = Join-Path $posterDir $pn
        if (-not (Test-Path -LiteralPath $src)) {
            throw ("缺少加载海报文件：{0}（先跑 python tool/make_loading_posters.py doubao）" -f $src)
        }
    }
    $loadingBackupDir = Join-Path $loadingArchiveDir ('pre_' + $Stamp)

    # 内联小函数：目标已存在先移到 pre 备份目录并登记，保证用户已有 loose 文件不丢
    function Deploy-LoadingFile {
        param([string]$SourcePath, [string]$DestPath)
        if (-not (Test-Path -LiteralPath $DestPath)) { return }
        if (-not (Test-Path -LiteralPath $loadingBackupDir)) {
            New-Item -ItemType Directory -Path $loadingBackupDir -Force | Out-Null
        }
        $bak = Join-Path $loadingBackupDir (Split-Path -Leaf $DestPath)
        Move-Item -LiteralPath $DestPath -Destination $bak -Force
        $script:loadingBackups += @{ Dest = $DestPath; Backup = $bak }
    }

    $gameMissions = Join-Path $Game 'missions'
    $gameVgui = Join-Path $Game 'materials\vgui'
    New-Item -ItemType Directory -Path $gameMissions -Force | Out-Null
    New-Item -ItemType Directory -Path $gameVgui -Force | Out-Null
    # 【R690 加固】上一次 navgen 若被强行中断（finally 未执行）会遗留 navgen_*.txt 临时任务文件；
    # 实测残留的 navgen_maze_c1.txt 会让下次 +map maze_c1 加载时弹出
    # 「Exceeded limit of number of vpk files supported (512)!」引擎错误框并卡在加载阶段。
    # 启动前把所有历史 navgen_*.txt 统一移入归档目录（不永久删除），保证本次任务文件唯一。
    $staleMissions = @(Get-ChildItem -LiteralPath $gameMissions -Filter 'navgen_*.txt' -File -ErrorAction SilentlyContinue)
    if ($staleMissions.Count -gt 0) {
        $staleDir = Join-Path $loadingArchiveDir ('stale_' + $Stamp)
        New-Item -ItemType Directory -Path $staleDir -Force | Out-Null
        foreach ($sm in $staleMissions) {
            Move-Item -LiteralPath $sm.FullName -Destination (Join-Path $staleDir $sm.Name) -Force -ErrorAction SilentlyContinue
        }
        ("NAVGEN_STALE_MISSION_ARCHIVED=count={0} dir={1}" -f $staleMissions.Count, $staleDir) |
            Out-File -LiteralPath $OutLog -Append -Encoding utf8
    }
    $missionSafe = 'navgen' + ($Map -replace '[^A-Za-z0-9]', '')
    $navMissionText = @"
"mission"
{
    "Name" "$missionSafe"
    "Version" "1"
    "Author" "Doubao + DSH"
    "DisplayTitle" "NAV 生成"
    "Description" "NAV 生成临时任务（仅用于加载画面海报）"
    "poster"
    {
        "posterImage" "LoadingScreen_Doubao"
        "posterImage_widescreen" "LoadingScreen_Doubao_widescreen"
        "fullscreen" "1"
        "posterTitle" ""
        "posterTagline" ""
    }
    "modes"
    {
        "coop"
        {
            "1"
            {
                "Map" "$Map"
                "DisplayName" "1"
            }
        }
    }
}
"@
    $missionDst = Join-Path $gameMissions ("navgen_{0}.txt" -f $Map)
    Deploy-LoadingFile -SourcePath '' -DestPath $missionDst
    # 任务文件必须 UTF-8 无 BOM，避免 Source KeyValues 解析 BOM 失败
    [IO.File]::WriteAllText($missionDst, $navMissionText, (New-Object System.Text.UTF8Encoding($false)))
    $loadingDeployed += $missionDst
    foreach ($pn in $posterNames) {
        $dst = Join-Path $gameVgui $pn
        Deploy-LoadingFile -SourcePath (Join-Path $posterDir $pn) -DestPath $dst
        Copy-Item -LiteralPath (Join-Path $posterDir $pn) -Destination $dst -Force
        $loadingDeployed += $dst
    }
    ("NAVGEN_LOADING_POSTER=deployed mission={0} files={1}" -f $missionDst, $loadingDeployed.Count) |
        Out-File -LiteralPath $OutLog -Append -Encoding utf8

    $gameProc = Start-Process -FilePath (Join-Path $GameRoot 'left4dead2.exe') -ArgumentList $launchArgs `
        -WorkingDirectory $GameRoot -RedirectStandardInput $nullIn -PassThru
    "LAUNCH_RETURNED=pid=$($gameProc.Id) elapsed_ms=$([int]((Get-Date) - $launchAt).TotalMilliseconds)" |
        Out-File -LiteralPath $OutLog -Append -Encoding utf8

    # 等地图加载：轮询 console 里的 "Map: <map>"
    # 【R328 加固】原循环 250×400ms 只是「最多睡 100 秒」的计数上限，一旦单次
    # Get-ConsoleTail 被挂住，计数根本不前进，超时形同虚设。现在用 Stopwatch 记
    # 真实墙钟，并按 10 秒节奏把进度落盘，任何一次迭代超预算都能看到停在第几轮。
    $loaded = $false
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $loadBudgetSec = 150
    for ($i = 0; $i -lt 250; $i++) {
        Start-Sleep -Milliseconds 400
        # 【R668 诊断】先落盘再读 console：万一进程异常退出或卡在读取上，日志能明确显示最后一轮停在哪一步
        if ($i % 25 -eq 0) {
            $csz = 0
            if (Test-Path -LiteralPath $ConsoleLog) { $csz = (Get-Item -LiteralPath $ConsoleLog).Length }
            "WAIT_LOAD i=$i elapsed_s=$([math]::Round($sw.Elapsed.TotalSeconds,1)) console_bytes=$csz" |
                Out-File -LiteralPath $OutLog -Append -Encoding utf8
        }
        if ($sw.Elapsed.TotalSeconds -gt $loadBudgetSec) {
            "WAIT_LOAD_TIMEOUT i=$i elapsed_s=$([math]::Round($sw.Elapsed.TotalSeconds,1))" |
                Out-File -LiteralPath $OutLog -Append -Encoding utf8
            break
        }
        if (Test-Path -LiteralPath $ConsoleLog) {
            if ((Get-ConsoleTail 60) -match ("Map: " + [regex]::Escape($Map))) { $loaded = $true; break }
        }
    }
    $sw.Stop()
    if (-not $loaded) { throw ("地图没加载（console 里等不到 Map: {0}，已等 {1:N1} 秒）" -f $Map, $sw.Elapsed.TotalSeconds) }
    "LOADED_AT=$(Get-Date -Format o) elapsed_s=$([math]::Round($sw.Elapsed.TotalSeconds,1))" |
        Out-File -LiteralPath $OutLog -Append -Encoding utf8

    # 固定等待一段时间再键控：给出生、实体初始化留余量（不依赖某张图特有的标记）
    Start-Sleep -Seconds $SpawnWaitSeconds
    Assert-ConsoleClean 'before_key'

    $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $proc) { throw '游戏进程没起来' }
    # 强制 1280x720 并拉前台，否则键控落到别的窗口
    # R314：抓窗柄前先刷新进程对象，MainWindowHandle 偶发为 0
    $proc.Refresh()
    $hwnd = $proc.MainWindowHandle
    "WINDOW_HANDLE=$hwnd" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    if ($hwnd -eq [IntPtr]::Zero) { throw '窗口句柄为 0，键控无法定位目标窗口' }
    [NavGen285]::SetWindowPos($hwnd, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
    # 【R668 根因修复】回读真实客户区尺寸：必须是 1280x720 物理像素，
    # 与 -w 1280 -h 720 的引擎渲染尺寸一致；若被 DPI 虚拟化成 1920x1080 会再次出现条纹，直接拒绝继续。
    $clientRect = New-Object NavGen285+RECT
    [NavGen285]::GetClientRect($hwnd, [ref]$clientRect) | Out-Null
    $clientW = $clientRect.R - $clientRect.L
    $clientH = $clientRect.B - $clientRect.T
    "WINDOW_CLIENT=${clientW}x${clientH}" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    if ($clientW -ne 1280 -or $clientH -ne 720) {
        throw ("游戏窗口客户区为 {0}x{1}，与引擎渲染尺寸 1280x720 不一致（DPI 虚拟化残留），中止键控以免条纹复发" -f $clientW, $clientH)
    }
    # R314：抢前台必须回读验证，抢不到就明确失败，不再盲发 F7
    $fgOk = [NavGen285]::FocusAndVerify($hwnd, 8)
    "FOREGROUND_OK=$fgOk" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    if (-not $fgOk) { throw '抢不到游戏前台（GetForegroundWindow 不等于游戏窗口），键控已中止' }
    Start-Sleep -Milliseconds 800
    # R511：点一下窗口中心，确保键盘焦点也落到游戏上（见 NavGen285.ClickCenter 注释）
    [NavGen285]::ClickCenter(1280, 720)
    # 顺带把「cfg 有没有被 +exec 读到」落盘，和后面的 KEY_ECHO 组成两级证据
    $cfgSeen = $false
    for ($c = 0; $c -lt 10; $c++) {
        if ((Get-ConsoleTail 200) -match 'NAVGEN285_CFG_EXEC') { $cfgSeen = $true; break }
        Start-Sleep -Milliseconds 300
    }
    "CFG_EXEC_SEEN=$cfgSeen" | Out-File -LiteralPath $OutLog -Append -Encoding utf8

    if ($TroubleOnly) {
        # 只体检：不按 F7、不跑 nav_generate，给实体初始化几秒就直接进体检组
        "PROBE_ONLY=1" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        Start-Sleep -Seconds 5
    } elseif ($ExecCfg) {
        # 【R511】cfg 延时链：wait 指令由引擎逐帧推进，无需按键；这里只等它跑完并检查 NAV
        "KEY_TRIGGERED_AT=execcfg" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        "KEY_ECHO_SEEN=n/a_execcfg" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        $pollBytes = Wait-NavFileReady -Path $GameNav -MaxSeconds $WaitSeconds
        "NAV_POLL_BYTES=$pollBytes" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    } elseif ($NavCmdline) {
        # 命令行已经带了 +nav_generate/+nav_save，这里只等它跑完，不发任何按键
        "KEY_TRIGGERED_AT=cmdline" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        "KEY_ECHO_SEEN=n/a_cmdline" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        $pollBytes = Wait-NavFileReady -Path $GameNav -MaxSeconds $WaitSeconds
        "NAV_POLL_BYTES=$pollBytes" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    } else {
        # 【R511】先用 SendInput 扫描码（更接近真实键盘），echo 不到再退回 keybd_event。
        "TAP_MODE=sendinput_scancode" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        $sent = 0
        for ($t = 0; $t -lt 3; $t++) { $sent += [int]([NavGen285]::TapScan(0x41)); Start-Sleep -Seconds 2 }
        "SENDINPUT_EVENTS=$sent" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        "KEY_TRIGGERED_AT=$(Get-Date -Format o)" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        $echoSeen = $false
        for ($k = 0; $k -lt 24; $k++) {
            Start-Sleep -Milliseconds 500
            if ((Get-ConsoleTail 120) -match 'NAVGEN285_KEY') { $echoSeen = $true; break }
        }
        if (-not $echoSeen) {
            # 退回老路径：keybd_event 三次
            "TAP_FALLBACK=keybd_event" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
            [NavGen285]::Tap(0x76, 0x41)
            Start-Sleep -Seconds 2
            [NavGen285]::Tap(0x76, 0x41)
            Start-Sleep -Seconds 2
            [NavGen285]::Tap(0x76, 0x41)
            for ($k = 0; $k -lt 20; $k++) {
                Start-Sleep -Milliseconds 500
                if ((Get-ConsoleTail 120) -match 'NAVGEN285_KEY') { $echoSeen = $true; break }
            }
        }
        "KEY_ECHO_SEEN=$echoSeen" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        $pollBytes = Wait-NavFileReady -Path $GameNav -MaxSeconds $WaitSeconds
        "NAV_POLL_BYTES=$pollBytes" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    }

    $navOk = Test-Path -LiteralPath $GameNav
    "NAV_EXISTS=$navOk" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    if ($navOk) {
        $navBytes = (Get-Item -LiteralPath $GameNav).Length
        "NAV_BYTES=$navBytes" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    }

    # 【R504】NAV 体检闸门：图还在内存、nav 刚落盘，这是唯一不用重付「开图成本」的窗口。
    # 只做证据采集与粗筛，不把未知格式硬解析成"通过/失败"结论——格式要靠这一轮原始输出定。
    if ($DoTrouble -and ($navOk -or $TroubleOnly)) {
        $trDir = if ($TroubleOutDir) { $TroubleOutDir } else { $ReportDir }
        if (-not (Test-Path -LiteralPath $trDir)) { New-Item -ItemType Directory -Force -Path $trDir | Out-Null }
        $trLog = Join-Path $trDir ("navtrouble_{0}_{1}.log" -f $Map, $Stamp)
        $trJson = Join-Path $trDir ("navtrouble_{0}_{1}.json" -f $Map, $Stamp)
        # 连按两下 F5：单次可能丢键；体检命令都是只读，重复执行无副作用
        for ($t = 0; $t -lt 2; $t++) { [NavGen285]::Tap(0x74, 0x3F); Start-Sleep -Milliseconds 900 }
        Start-Sleep -Seconds 8
        $tail = Get-ConsoleTail 600
        $mm = [regex]::Match($tail, '(?s)TROUBLE_BEGIN(.*?)TROUBLE_END')
        $body = if ($mm.Success) { $mm.Groups[1].Value } else { $tail }
        $body | Out-File -LiteralPath $trLog -Encoding utf8
        $lines = @($body -split "`r?`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ -ne '' })
        # 【R504 实测格式】nav_trouble_report 不带参数时会跑 19 项体检，逐项一行：
        #   "Orphan check passed" / "Missing Battlefield check found 1472 areas"
        # 其中 "Missing Battlefield" 是**信息项**（自定义战役图本来就没有 battlefield 区域，
        # 全图 1472 个区域都“缺”是正常的），不参加通过判定。
        # nav_check_file_consistency 只吐一句话，出现 "built from an old version" 即为异常。
        $checks = @()
        foreach ($ln in $lines) {
            if ($ln -match '^\s*(.+?)\s+check\s+(passed|found\s+(\d+)\s+areas)\s*$') {
                $checks += [pscustomobject]@{
                    name   = $Matches[1]
                    passed = ($Matches[2] -eq 'passed')
                    count  = if ($Matches[3]) { [int]$Matches[3] } else { 0 }
                }
            }
        }
        $hardFail = @($checks | Where-Object { -not $_.passed -and $_.name -notmatch 'Battlefield' })
        $infoOnly = @($checks | Where-Object { -not $_.passed -and $_.name -match 'Battlefield' })
        $staleNav = @($lines | Where-Object { $_ -match 'built from an old version' }).Count
        # 判定分级：只有"硬失败"（19 项体检里除 Battlefield 外任何一项 found）才算 FAIL。
        # "built from an old version of the map" 单独降级为 WARN：实测本图 NAV 头 bspSize 与 BSP
        # 长度完全一致（11,827,000 / 11,827,000）却仍报这句，说明它比对的不只是尺寸，
        # 具体判据未查清前不许让它一票否决（待用官方图做对照实验后再定性）。
        $verdict = if ($hardFail.Count -gt 0) { 'FAIL' }
                   elseif ($staleNav -gt 0) { 'PASS_WITH_WARN' }
                   else { 'PASS' }
        $summary = [ordered]@{
            map          = $Map
            stamp        = $Stamp
            marker_found = $mm.Success
            verdict      = $verdict
            checks_total = $checks.Count
            passed       = @($checks | Where-Object { $_.passed }).Count
            hard_fail    = $hardFail.Count
            info_only    = @($infoOnly | ForEach-Object { "$($_.name)=$($_.count)" })
            stale_nav    = $staleNav
            failed_items = @($hardFail | ForEach-Object { "$($_.name)=$($_.count)" })
            line_count   = $lines.Count
            raw_file     = $trLog
        }
        ($summary | ConvertTo-Json -Depth 4) | Out-File -LiteralPath $trJson -Encoding utf8
        "TROUBLE_MARKER=$($mm.Success) VERDICT=$verdict CHECKS=$($checks.Count) PASSED=$($summary.passed) HARDFAIL=$($hardFail.Count) STALE=$staleNav" |
            Out-File -LiteralPath $OutLog -Append -Encoding utf8
        Write-Host ("  · NAV 体检：{0}（{1}/{2} 项通过，硬失败 {3}，旧版本标记 {4}）" -f
            $verdict, $summary.passed, $checks.Count, $hardFail.Count, $staleNav) -ForegroundColor DarkGray
    }
    # 【修正 295】截图自查闸门：即使键位再撞上截图热键，也不许把图留在库里。
    # 以本轮起始时刻为界，只清本轮新增；清不掉也要在日志里留下明确计数。
    $shotDir = Join-Path $Game 'screenshots'
    $newShots = @()
    if (Test-Path -LiteralPath $shotDir) {
        $newShots = @(Get-ChildItem -LiteralPath $shotDir -File -ErrorAction SilentlyContinue |
            Where-Object { $_.LastWriteTime -ge $scriptStart })
    }
    "SHOT_GUARD_NEW=$($newShots.Count)" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    if ($newShots.Count -gt 0) {
        $sentinel = Join-Path $ProjectRoot 'tool\steam_shot_sentinel.ps1'
        if (Test-Path -LiteralPath $sentinel) {
            & pwsh -NoProfile -File $sentinel -Mode Purge -Since $scriptStart | Out-Null
        }
        "SHOT_GUARD=PURGED_$($newShots.Count)" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        Write-Host ("  ⚠ 本轮多出 {0} 张截图，已按哨兵隔离（键位可能撞了截图热键）" -f $newShots.Count) -ForegroundColor Yellow
    }
    "--- CONSOLE TAIL ---`r`n$(Get-ConsoleTail 180)" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
}
catch {
    # 【R328 补】原来只有 try/finally、没有 catch：异常直接冒泡，日志里只剩半截，
    # 事后分不清是「等地图超时」「抢不到前台」还是「NAV 头异常」。现在先把异常
    # 原文落盘再原样抛出，保持「失败必须非 0 退出」的语义，绝不吞错。
    "ERROR_AT=$(Get-Date -Format o)" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    ("ERROR_MSG={0}" -f $_.Exception.Message) | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    throw
}
finally {
    # 无论如何都关掉游戏进程、删临时 cfg 与 stdin 占位文件
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 3
    # 【R308 修正】把临时移走的 addons VPK 还原回原名
    foreach ($h in $heldVpks) {
        if (Test-Path -LiteralPath $h) {
            $orig = $h -replace '\.navhold$', ''
            Move-Item -LiteralPath $h -Destination $orig -Force -ErrorAction SilentlyContinue
        }
    }
    if ($heldVpks.Count -gt 0) {
        ("ADDONS_RESTORED={0}" -f @($heldVpks | Where-Object { -not (Test-Path -LiteralPath $_) }).Count) |
            Out-File -LiteralPath $OutLog -Append -Encoding utf8
    }
    # 【R668】把本次临时部署的加载画面 mission/海报移到归档目录（不永久删除），并还原旧文件
    if ($loadingDeployed.Count -gt 0) {
        $usedDir = Join-Path $loadingArchiveDir ('used_' + $Stamp)
        New-Item -ItemType Directory -Path $usedDir -Force | Out-Null
        foreach ($lf in $loadingDeployed) {
            if (Test-Path -LiteralPath $lf) {
                Move-Item -LiteralPath $lf -Destination (Join-Path $usedDir (Split-Path -Leaf $lf)) -Force -ErrorAction SilentlyContinue
            }
        }
        ("NAVGEN_LOADING_POSTER_ARCHIVED={0}" -f $usedDir) | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    }
    foreach ($lb in $loadingBackups) {
        if (Test-Path -LiteralPath $lb.Backup) {
            Move-Item -LiteralPath $lb.Backup -Destination $lb.Dest -Force -ErrorAction SilentlyContinue
        }
    }
    Remove-Item -LiteralPath $CfgPath -Force -ErrorAction SilentlyContinue
    if ($nullIn -ne '' -and (Test-Path -LiteralPath $nullIn)) {
        Remove-Item -LiteralPath $nullIn -Force -ErrorAction SilentlyContinue
    }
}

# ---------- 收尾：NAV 头补齐 + 回写工程 ----------

$bspAfter = (Get-Item -LiteralPath $GameBsp).Length
"BSP_AFTER_BYTES=$bspAfter DELTA=$($bspAfter - $bspBefore)" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
"BSP_SHA_AFTER=$((Get-FileHash -LiteralPath $GameBsp -Algorithm SHA256).Hash)" | Out-File -LiteralPath $OutLog -Append -Encoding utf8

# 【R498】几何闸门：在「收尾清理」之前算，否则 loose BSP/NAV 已被删掉，闸门无从对比。
# 只有开了开关、且确实是第一遍、且字节数变了，才值得跑判定。
$pass2GateVerdict = 'not_run'
if ($SkipPass2IfGeometrySame -and $NavPass -eq 1 -and $navOk -and ($bspAfter -ne $bspBefore) -and
    $bspPreSnapshot -and (Test-Path -LiteralPath $bspPreSnapshot) -and (Test-Path -LiteralPath $GameNav)) {
    $gateScript = Join-Path $ProjectRoot 'tool\r498_pass2_gate.mjs'
    if (Test-Path -LiteralPath $gateScript) {
        $gateOut = & node $gateScript --before $bspPreSnapshot --after $GameBsp --nav $GameNav 2>&1
        $gateOut | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        $pass2GateVerdict = if ($LASTEXITCODE -eq 0) { 'SKIP_PASS2' } else { 'NEED_PASS2' }
        "NAV_PASS2_GATE=$pass2GateVerdict" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        Write-Host ("  · 几何闸门判定：{0}" -f $pass2GateVerdict) -ForegroundColor DarkGray
    } else {
        $pass2GateVerdict = 'gate_missing'
    }
}

if ($navOk) {
    # nav_generate 可能给 BSP 补 stringtable 字典使 BSP 变大；
    # head 里的 bsp_size 若仍是旧值，按 R269 结论只补写 offset 12（NAV 数据不动）。
    $hdr = Read-NavHeader $GameNav
    if ($null -eq $hdr) { throw 'NAV 头读取失败' }
    "NAV_HEADER magic=$($hdr.Magic) ver=$($hdr.Version)/$($hdr.SubVersion) bsp_size=$($hdr.BspSize)" |
        Out-File -LiteralPath $OutLog -Append -Encoding utf8

    if ($hdr.Magic -ne 4277009102) {
        # 0xFEEDFACE 才对；不对说明这不是引擎生成的 NAV，不往下走
        throw ("NAV 头 magic 异常：{0}（应为 4277009102 / 0xFEEDFACE）" -f $hdr.Magic)
    }

    if ([uint32]$hdr.BspSize -ne [uint32]$bspAfter) {
        $bytes = [System.IO.File]::ReadAllBytes($GameNav)
        $newBytes = [BitConverter]::GetBytes([uint32]$bspAfter)
        [Array]::Copy($newBytes, 0, $bytes, 12, 4)
        [System.IO.File]::WriteAllBytes($GameNav, $bytes)
        $headerPatch = ("{0}->{1}" -f $hdr.BspSize, $bspAfter)
        "NAV_HEADER_PATCHED=$headerPatch" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    }

    # ---------- 【裁定33 P0.3】落盘防呆：拒绝把空网/错杀网写进工程 ----------
    # 事故背景：本次曾把 3.7 MB 的网写成 42 B（areas=0 空头），靠备份救回，不再靠运气。
    # nav_save 回写工程前必须双条件过闸，任一不满足就拒绝落盘并报错退出（非 0 退出），
    # 绝不静默写空网：
    #   条件1 刚存的 NAV 区数 > 0（拦截 42 B 空头 / areas=0）；
    #   条件2 刚存区数 >= 保存前区数 − 本次选中数（清理只许删选中的孤立区，不得误杀主分量）。
    # 实现：用 nav_count_areas.py 只读区数；基线区数取尚未被覆盖的工程侧 $ProjNav，
    #       选中数取本次实际使用的清理 cfg 里 nav_add_to_selected_set_by_id 的行数。
    $guardPy = Join-Path $PSScriptRoot 'nav_count_areas.py'
    $afterAreas = [int](& python $guardPy $GameNav)

    # 本次选中数：外部给定 cfg（$OrphanIdsFile）优先，否则用 auto 生成的 $orphanGenCfg
    $selCount = 0
    $cfgUsed = $null
    if ($OrphanIdsFile -and (Test-Path -LiteralPath $OrphanIdsFile)) {
        $cfgUsed = $OrphanIdsFile
    } elseif ($orphanGenCfg -and (Test-Path -LiteralPath $orphanGenCfg)) {
        $cfgUsed = $orphanGenCfg
    }
    if ($cfgUsed) {
        # 锚定命令行起点（^\s*），排除头注释里提到该命令的说明行，避免选中数多计 1
        $selCount = @(Select-String -LiteralPath $cfgUsed -Pattern '^\s*nav_add_to_selected_set_by_id').Count
    }

    # 保存前区数：探针/清理模式下 $ProjNav 仍是待清理基线（尚未被覆盖），先读出；
    # 首遍新生成无基线时 $preAreas=$null，此时只做「>0」硬闸，不做减法比对。
    $preAreas = $null
    if (Test-Path -LiteralPath $ProjNav) {
        $preAreas = [int](& python $guardPy $ProjNav)
    }
    $guardMin = if ($null -ne $preAreas) { $preAreas - $selCount } else { 0 }

    "NAV_GUARD after=$afterAreas pre=$preAreas sel=$selCount floor=$guardMin" |
        Out-File -LiteralPath $OutLog -Append -Encoding utf8

    if (-not ($afterAreas -gt 0) -or ($afterAreas -lt $guardMin)) {
        # 拒绝落盘：不覆盖工程 NAV，记明确日志后抛错非 0 退出，绝不静默通过
        "NAV_SAVE_GUARD_REJECT after=$afterAreas pre=$preAreas sel=$selCount floor=$guardMin" |
            Out-File -LiteralPath $OutLog -Append -Encoding utf8
        throw ("【P0.3 落盘防呆】拒绝写盘：刚存区数 after={0}，要求 >0 且 >= 保存前 {1} − 本次选中 {2} = {3}。" +
               "已拒绝覆盖工程 NAV，避免把空网/错杀网落盘。" -f $afterAreas, $preAreas, $selCount, $guardMin)
    }
    "NAV_SAVE_GUARD_PASS after=$afterAreas pre=$preAreas sel=$selCount" |
        Out-File -LiteralPath $OutLog -Append -Encoding utf8

    # BSP 可能被 nav_generate 改过，必须回写工程，否则工程/游戏哈希不一致
    Copy-Item -LiteralPath $GameBsp -Destination $ProjBsp -Force
    Copy-Item -LiteralPath $GameNav -Destination $ProjNav -Force

    $navBytes = (Get-Item -LiteralPath $ProjNav).Length
    $navSha = (Get-FileHash -LiteralPath $ProjNav -Algorithm SHA256).Hash
    $gameNavSha = (Get-FileHash -LiteralPath $GameNav -Algorithm SHA256).Hash
    $projBspSha = (Get-FileHash -LiteralPath $ProjBsp -Algorithm SHA256).Hash
    $gameBspSha = (Get-FileHash -LiteralPath $GameBsp -Algorithm SHA256).Hash
    "NAV_SHA=$navSha" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    "NAV_HASH_EQUAL=$($navSha -eq $gameNavSha)" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    "BSP_HASH_EQUAL=$($projBspSha -eq $gameBspSha)" | Out-File -LiteralPath $OutLog -Append -Encoding utf8

    # 【R503】把这一对成品写成新基线，下一轮同图只要几何没变就能直接复用、不启游戏。
    # 只收「引擎跑过且双侧哈希一致」的成品，避免把半成品当基线。
    if ($PublishBaseline) {
        if (($navSha -eq $gameNavSha) -and ($projBspSha -eq $gameBspSha)) {
            New-Item -ItemType Directory -Path $BaselineDir -Force | Out-Null
            $pubBsp = Join-Path $BaselineDir ("{0}.bsp" -f $Map)
            $pubNav = Join-Path $BaselineDir ("{0}.nav" -f $Map)
            Copy-Item -LiteralPath $ProjBsp -Destination $pubBsp -Force
            Copy-Item -LiteralPath $ProjNav -Destination $pubNav -Force
            "BASELINE_PUBLISHED=$pubBsp" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        } else {
            "BASELINE_SKIP=hash_mismatch" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        }
    }

    # 【R338】收尾清理：navgen 必须把 BSP/NAV 复制进游戏 maps\ 才能跑，用完必须收干净。
    # 为什么放在「哈希比对之后」：上面要拿游戏侧文件算 SHA 与工程侧对照，
    # 提前删会让 Get-FileHash 直接报找不到文件（R338 踩过，island c2 exit=1）。
    # 不清的后果：① 长期占盘（此前累计 60 个 / 338.49 MB）；
    # ② loose BSP 会遮蔽 VPK 里的同名文件，导致「装包 smoke」实际测的是 loose 图、验收结论失真。
    # 只删本图名下的 4 类文件，不动其它任何东西。
    if (-not $KeepLoose) {
        $looseRemoved = 0
        foreach ($ext in @('.bsp', '.nav', '.nav01', '_nav.txt')) {
            $loosePath = Join-Path $GameBspDir ($Map + $ext)
            if (Test-Path -LiteralPath $loosePath) {
                Remove-Item -LiteralPath $loosePath -Force -ErrorAction SilentlyContinue
                if (-not (Test-Path -LiteralPath $loosePath)) { $looseRemoved++ }
            }
        }
        "LOOSE_CLEANED=$looseRemoved" | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    }
} else {
    # 没产出 NAV 也要把 BSP 哈希写清楚，便于判断 nav_generate 是否根本没跑
    $projBspSha = (Get-FileHash -LiteralPath $ProjBsp -Algorithm SHA256).Hash
    $gameBspSha = (Get-FileHash -LiteralPath $GameBsp -Algorithm SHA256).Hash
}

# ---------- 汇总 JSON ----------

$result = [pscustomobject]@{
    map                = $Map
    success            = $navOk
    proj_bsp           = $ProjBsp
    proj_nav           = $ProjNav
    game_bsp           = $GameBsp
    game_nav           = $GameNav
    bsp_bytes_before   = $bspBefore
    bsp_bytes_after    = $bspAfter
    bsp_delta          = ($bspAfter - $bspBefore)
    nav_bytes          = $navBytes
    nav_sha256         = $navSha
    nav_header_patched = $headerPatch
    nav_pass           = $NavPass
    nav_pass2_gate     = $pass2GateVerdict
    wait_seconds       = $WaitSeconds
    free_mb_start      = (Get-FreeMB)   # 结束时再取一次，实际是 end 值，字段名保留便于比对
    log                = $OutLog
    finished_at        = (Get-Date).ToString('o')
}
($result | ConvertTo-Json -Depth 5) | Set-Content -LiteralPath $OutJson -Encoding utf8

# 控制台回显，方便 build_type_campaign.ps1 直接读
Write-Host ""
Write-Host ("==== NAV 生成 {0} ====" -f $Map) -ForegroundColor Cyan
if ($navOk) {
    Write-Host ("NAV OK  {0:N0} B  sha={1}" -f $navBytes, $navSha) -ForegroundColor Green
    # 【R338 修】这里必须复用前面算好的哈希变量，不能重新 Get-FileHash 游戏侧文件——
    # 上面的收尾清理已经把 loose BSP/NAV 删掉，再读会抛「找不到文件」（wheat 三关因此 exit=1）。
    $navSame = ($navSha -eq $gameNavSha)
    Write-Host ("工程/游戏 NAV 同哈希：{0}" -f $navSame)
    Write-Host ("工程/游戏 BSP 同哈希：{0}" -f ($projBspSha -eq $gameBspSha))
    if (-not $navSame) {
        # 不同哈希但文件已被清理 → 需要人看一眼，不要静默通过
        Write-Host ("  ⚠ 游戏侧 NAV 哈希与工程侧不一致（gameNavSha={0}）" -f $gameNavSha) -ForegroundColor Yellow
    }
} else {
    Write-Host 'NAV 未生成（看日志确认 nav_generate 是否真的跑了）' -ForegroundColor Yellow
}
Write-Host ("日志：{0}" -f $OutLog) -ForegroundColor DarkGray
Write-Host ("报告：{0}" -f $OutJson) -ForegroundColor DarkGray

# ---------- R338：NAV 与 BSP 对齐自愈 ----------
# 只有第一遍、且 NAV 成功、且引擎确实改写了 BSP 时才触发；只重跑一次，不会递归。
# 判断依据用「字节数变化」，因为实测改写幅度是 1.4 MB 级，绝不会是噪声级抖动。
#
# 【R498】新增可选前置闸门：字节数变了不等于「几何变了」。
# 实测那 1.49 MB 全在 lump 40 PAKFILE（地图依赖脚本包），其余 63 个 lump 一字不差。
# 开了 -SkipPass2IfGeometrySame 时先跑 tool\r498_pass2_gate.mjs 复核：
#   VERDICT=SKIP_PASS2 → 记 NAV_PASS2_SKIPPED=geometry_same 直接收口（省一整轮 ~400 s）
#   VERDICT=NEED_PASS2 → 照旧跑第二遍
$pass2GateVerdict = 'not_run'
if ($navOk -and $NavPass -eq 1 -and ($bspAfter -ne $bspBefore)) {
    $deltaBytes = $bspAfter - $bspBefore
    if ($pass2GateVerdict -eq 'SKIP_PASS2') {
        ("NAV_PASS2_SKIPPED=geometry_same_delta_{0}" -f $deltaBytes) | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        Write-Host ("  · BSP 改写 {0:N0} B 全在 PAKFILE，几何未变 → 跳过第二遍" -f $deltaBytes) -ForegroundColor Green
    } else {
        Write-Host ("  ⚠ BSP 被 nav_generate 改写 {0:N0} B，首遍 NAV 与最终几何错配，自动重跑第二遍对齐" -f $deltaBytes) -ForegroundColor Yellow
        ("NAV_PASS2_TRIGGERED=bsp_changed_{0}" -f $deltaBytes) | Out-File -LiteralPath $OutLog -Append -Encoding utf8
        $pass2Args = @(
            '-NoProfile', '-File', $PSCommandPath,
            '-Map', $Map,
            '-BspPath', $ProjBsp,
            '-ProjectRoot', $ProjectRoot,
            '-GameRoot', $GameRoot,
            '-WaitSeconds', $WaitSeconds,
            '-SpawnWaitSeconds', $SpawnWaitSeconds,
            '-NavPass', '2',
            '-Force'   # 第二遍必然要覆盖第一遍刚写的 NAV
        )
        if ($KeepAddons) { $pass2Args += '-KeepAddons' }
        if ($KeepLoose) { $pass2Args += '-KeepLoose' }
        # 第二遍不需要再判一次（它是来对齐的，再判只会递归）
        & pwsh @pass2Args
        exit $LASTEXITCODE
    }
}

if (-not $navOk) { exit 2 }
exit 0

