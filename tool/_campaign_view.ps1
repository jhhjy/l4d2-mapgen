# 战役图多机位实拍：高空俯瞰 / 街面平视 / 楼间仰视 / 楼顶视角
# 用法：pwsh _campaign_view.ps1 -Map skyscraper_c1 -Prefix sky -Mode surface
#
# 2026-11-20 重写要点（三个坑各修一次）：
# 1) "四张全落在出生点安全屋内部"不是传送失败，而是机位就选在 info_player_start 上。
#    出生点本身在 400×400 的密封安全屋里，站在那儿朝哪儿看都是墙。
#    现在 street 模式的坐标全部来自 VMF 实测（vmf_bbox 查 metalwall003a 得到路灯杆
#    的 14×14×252 笔刷，再用 --point 逐点确认不在实心体里、脚下有地），不是猜的。
# 2) 等待条件太弱：只等 "Map: xxx" 时服务器还在装载，按键可能被吞。
#    现在改成"按键 8 发 getpos，日志里读到 setpos 行"才算真的可操作，
#    这比等某个字符串靠谱，因为它证明的不只是"图加载了"，而是"命令执行了"。
# 3) 拍了不知道拍到哪：每条 bind 末尾都带 getpos，截图后从 console.log 里
#    读回真实落点写进报告。以后再看废片能立刻分辨是"传错地方"还是"那儿本来就这样"。
param(
  [string]$Map = 'skyscraper_c1',
  [string]$Prefix = 'sky',
  [ValidateSet('surface','underground','metro','metro1','street','shop','c1','farm','edge','fence','farmwalk','extra','probe','maze')][string]$Mode = 'surface',
  [string]$PreCmd = ''   # 【探针】插到每条 bind 最前面的控制台命令，如 mat_fullbright 1
)
$ErrorActionPreference = 'Continue'
$ws    = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir  = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log   = "$gdir\left4dead2\console.log"
$cfg   = "$gdir\left4dead2\cfg\chain.cfg"
$shots = "$ws\reports\walk_run"
$out   = "$shots\campaign_view.txt"
$py    = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

Add-Type @"
using System;using System.Runtime.InteropServices;
public class CView {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a,uint b,bool f);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  public static void ForceForeground(IntPtr h){
    IntPtr fg = GetForegroundWindow(); uint pid = 0;
    uint tf = GetWindowThreadProcessId(fg, out pid); uint tt = GetWindowThreadProcessId(h, out pid);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, true); }
    ShowWindow(h, 9); BringWindowToTop(h); SetForegroundWindow(h);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, false); }
  }
  public static void Tap(byte vk, byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(70); keybd_event(vk,sc,2,UIntPtr.Zero); }
}
"@

$suffix = @('a_street','b_flag','c_up','d_top2')
$ourBinds = if ($Mode -eq 'street') {
    # skyscraper_c3 实测坐标（VMF 里查出来的，不是估的）：
    #   路灯杆 14×14×252：(-1456,2188) (-1237,2043) (-1016,1982) …
    #   垃圾桶 52×52×92 + 盖     沙袋堆 三层 60×48×26
    # 相机 1 从 (-1237,2380) 朝 -Y（yaw 270）看：正前方 337 处就是 (-1237,2043) 那盏灯，
    # 中间 126 处是 (-1156,2254) 的沙袋堆。沿这条线 z=537 逐点采样只有非实体触发体积命中。
    $suffix = @('a_street','b_bags','c_pole','d_air','e_car')
    # 【修正 74】旧机位对应的路灯/沙袋在"街宽收窄"后已被重新随机布置，坐标失效。
    # 现坐标改为按**新 VMF 实测**重取：沥青路面笔刷 (1054,1949,286)~(1176,2748,348) 等 122×799 条带
    # 覆盖 x -1150..+1330 / y 1949..2830，地面顶面约 z=430 → 眼高取 495；
    # 卡车 pickup_truck_2004 在 (-1448,2180,442)，机位站它正南 (-1448,2080,506) 朝北看。
    @(
        # 【修正 77】出生点在起始小屋里，平视全是墙。改用 json 里的真实路线点：
        # (2680,162) → (1313,2342) → (-1136,2433) → (-2683,107)
        # 【修正 205】旧写法每条 bind 都 noclip，等于反复 toggle：第 2 条起变回步行，
        # 第 4 条从 z=2100 直接摔死（c2 d_air 废片就是这么来的）。现在只开一次 + 全程 god。
        'bind 1 "sv_cheats 1;god;noclip;director_stop;setpos 2000 1250 540;setang -4 122 0;getpos"',       # 路线第一段中部，顺街看
        'bind 2 "god;setpos 900 2380 540;setang -4 265 0;getpos"',        # 第二段横街，朝西看
        'bind 3 "god;setpos -1900 1700 540;setang -4 232 0;getpos"',      # 第三段临街，朝西南
        'bind 4 "god;setpos 0 1300 2100;setang 42 0 0;getpos"',           # 街区俯瞰（看路网与店面）
        'bind 5 "god;setpos 1313 2342 900;setang 30 200 0;getpos"'        # 斜俯视街道口
    )
} elseif ($Mode -eq 'metro') {
    # 地铁：机位坐标全部来自 VMF 实测（2026-11-20）。
    # 站厅地面 z=-768，列车包围盒 (-2963,49,-744) ~ (-2403,165,-600)，中心 (-2683,107)。
    # 之前四张全废，不是坐标问题，是 setpos 与日志缓冲的时序问题（已在本脚本修好）。
    # 角度：yaw 0=+X(东)、90=+Y(北)、180=-X(西)、270=-Y(南)。
    @(
        # 【修正 63】前几轮机位都离墙太近（<150），画面被墙面占满。改成**沿月台纵深看**：
        # 站在月台上朝月台方向平视，前景是月台面 + 黄线 + 轨道 + 列车，景深 1000+。
        'bind 1 "director_stop;setpos -3100 330 -610;setang -3 5 0;getpos"',    # 北月台西端朝东：整条月台纵深
        'bind 2 "setpos -2683 300 -610;setang -3 270 0;getpos"',                # 【修正 76】朝北正对售票机排
        'bind 3 "setpos -2500 330 -610;setang -4 265 0;getpos"',               # 北月台正对列车侧面
        'bind 4 "setpos -2683 470 -610;setang -4 20 0;getpos"'                # 站厅东侧回望：闸机 + 导视牌 + 列车
    )
} elseif ($Mode -eq 'metro1') {
    # metro_c1 的站厅按它自己的路线点取位（c1 路线 -3984,-3984 → -1346,-1310 → 678,1978 → 3984,3984）。
    # 站位取第二个路线点 (-1346,-1310)：月台面 -672，眼高 -610。
    @(
        'bind 1 "director_stop;setpos -1346 -1310 -610;setang -3 0 0;getpos"',
        'bind 2 "setpos -1746 -1710 -610;setang -3 45 0;getpos"',
        'bind 3 "setpos -946 -910 -610;setang -3 225 0;getpos"',
        'bind 4 "setpos -1346 -1310 -520;setang 38 0 0;getpos"'
    )
} elseif ($Mode -eq 'shop') {
    # 【修正 99】近景机位：c3 的雨棚/外机集中在 y=-828.71 这面店墙（VMF 实测 origin），
    # 站在墙北 200~500 处朝 -Y（yaw 270）平视，专拍雨棚 + 外机 + 店面。
    $suffix = @('a_awning','b_ac','c_row','d_top')
    @(
        'bind 1 "noclip;setpos -3830 -400 520;setang -3 270 0;getpos"',
        'bind 2 "noclip;setpos -3600 -600 520;setang -3 270 0;getpos"',
        'bind 3 "noclip;setpos -3450 -350 520;setang -3 250 0;getpos"',
        'bind 4 "noclip;setpos -3830 -250 760;setang 18 270 0;getpos"'
    )
} elseif ($Mode -eq 'c1') {
    # 【修正 203】c1 路线与 c2/c3 不同（-3984,-3984 → -1346,-1310 → 678,1978 → 3984,3984），
    # 沿用 c3 机位会掉到世界外。这里按 c1 自己的路线取位。
    # 2026-11-22 补拍发现旧 b/c 机位落在实心体内：用 srctools 对 c1.vmf 的 2479 个 brush
    # 逐点 point_inside 检查后，换成下面两个开阔点；并改成只在第 1 条开 noclip + god，
    # 后面不再 toggle，避免第 2 条起变回步行摔死。
    $suffix = @('a_street','b_bags','c_pole','d_air','e_car')
    @(
        'bind 1 "sv_cheats 1;god;noclip;director_stop;setpos -2500 -2200 700;setang -8 58 0;getpos"',
        'bind 2 "god;setpos -2800 -2600 700;setang -8 58 0;getpos"',
        'bind 3 "god;setpos 2400 2200 700;setang -8 225 0;getpos"',
        'bind 4 "god;setpos 1200 2600 900;setang -10 210 0;getpos"',
        'bind 5 "god;setpos 3000 3000 800;setang -8 225 0;getpos"'
    )
} elseif ($Mode -eq 'farm') {
    # 【修正 114】麦田图机位：地面 z≈519 + 眼高 180 ≈ 700。
    # 三个谷仓（由 silo_01 反推）：A(-3181,-1047) / B(340,-5288) / C(1022,3197)；
    # 田块中心：(-5575,-2931) / (-910,894) / (2872,5632)。
    # yaw 0=+X(东)、90=+Y(北)、180=-X(西)、270=-Y(南)。
    $suffix = @('a_road','b_barnA','c_fieldW','d_over','e_fieldN')
    @(
        # 【修正 115】上一轮 noclip 是 toggle：每条 bind 都按一次，第 2 条起就变回步行，
        # 从 z700 直接摔到地面（b_barn 的 z=581 和 d_over 的"你死了"都是这么来的）。
        # 现在只在第 1 条开一次 noclip，并全程 god；后面只 setpos，不再碰 noclip。
        'bind 1 "sv_cheats 1;god;noclip;setpos 2000 2600 700;setang -5 148 0;getpos"',
        'bind 2 "god;setpos -3181 600 760;setang -5 270 0;getpos"',
        'bind 3 "god;setpos -5575 -1200 760;setang -5 270 0;getpos"',
        'bind 4 "god;setpos 0 0 2600;setang 52 225 0;getpos"',
        'bind 5 "god;setpos 2872 4300 760;setang -5 90 0;getpos"'
    )
} elseif ($Mode -eq 'edge') {
    # 【第57轮】贴地/低角度看田块外缘的枯草带；farm 的相机都在麦穗高度以上，
    # 地面上的草会被麦墙挡住，所以单独给一组离地 100u 的机位。
    # 眼高 z=620，地面 523；pitch -8~-14，正对田块外缘。
    $suffix = @('a_wedge','b_sedge','c_nedge','d_over')
    @(
        'bind 1 "sv_cheats 1;god;noclip;setpos -6500 -2931 620;setang 10 90 0;getpos"',   # 西田西侧，朝东看外缘
        'bind 2 "god;setpos -5575 -4300 620;setang 12 90 0;getpos"',                    # 西田南侧，朝北看外缘
        'bind 3 "god;setpos 2872 4100 620;setang 12 90 0;getpos"',                      # 北田南侧，朝北看外缘
        'bind 4 "god;setpos 2872 4400 1000;setang 45 90 0;getpos"'                      # 北田近俯视
    )
} elseif ($Mode -eq 'fence') {
    # 【修正 119c】栅栏贴脸核验：西侧田中心 (-5626,-2788)，栅栏北边 y≈-1598、西边 x≈-6382。
    # 站到田外 10m 朝田看，确认 2m 栅栏能高出 1.36m 麦丛。
    $suffix = @('a_north','b_northHigh','c_west','d_corner')
    @(
        'bind 1 "sv_cheats 1;god;noclip;setpos -5626 -1150 650;setang -3 270 0;getpos"',
        'bind 2 "god;setpos -5626 -1150 780;setang 14 270 0;getpos"',
        'bind 3 "god;setpos -6900 -2788 650;setang -3 90 0;getpos"',
        'bind 4 "god;setpos -6900 -4300 720;setang 12 115 0;getpos"'
    )
} elseif ($Mode -eq 'farmwalk') {
    # 【修正 120】沿农场走图路线定点补拍：p1 / p1 右侧 / 救援接近 / 救援右侧 / 终点俯瞰。
    # 目的：确认之前画面里"整片水泥地 + 贴脸灰墙"到底是地面材质、农舍还是城市残留道具。
    $suffix = @('p1','p1down','p2','p2right','over')
    @(
        'bind 1 "sv_cheats 1;god;noclip;setpos -1451 -3189 519;setang 80 0 0;getpos"',
        'bind 2 "god;setpos -1420.47 -3167.45 519;setang 80 0 0;getpos"',
        'bind 3 "god;setpos 2740 1045 581;setang -3 34 0;getpos"',
        'bind 4 "god;setpos 3146.41 1441.52 581;setang -3 124 0;getpos"',
        'bind 5 "god;setpos 3146.41 1441.52 1100;setang 45 34 0;getpos"'
    )
} elseif ($Mode -eq 'extra') {
    # 【修正 127c】p1/p2 两个关键机位单独成组：farmwalk 的第 3~5 条 bind 在部分机器上
    # 会被截图/换图时序吞掉，导致 p2 永远拍成 p1。这里只放两条，间隔足够，稳定出图。
    $suffix = @('p1','p2')
    @(
        'bind 1 "sv_cheats 1;god;noclip;setpos -1420.47 -3167.45 521;setang -3 36 0;getpos"',
        'bind 2 "god;setpos 2740 1045 521;setang -3 34 0;getpos"'
    )
} elseif ($Mode -eq 'maze') {
    # 【修正 202】迷宫机位：旧实拍只有灰墙和黑天，先补地面平视 + 高空俯瞰两组。
    # 迷宫 bbox x -640..5504 / y -900..5764 / z -16..512，出生点 (2432,-200,32)。
    $suffix = @('a_corridor','b_corridor2','c_spawn','d_over')
    @(
        'bind 1 "sv_cheats 1;god;noclip;setpos 1552 2100 80;setang -3 270 0;getpos"',
        'bind 2 "god;setpos 1552 2100 80;setang -3 0 0;getpos"',
        'bind 3 "god;setpos 2432 -100 80;setang -3 0 0;getpos"',
        'bind 4 "god;setpos 2432 2200 1400;setang 55 270 0;getpos"'
    )
} elseif ($Mode -eq 'probe') {
    # 【探针】p1 站立点朝右下看，用 mat_crosshair 打出准星下的真实材质名，
    # 用来确认截图右侧那块灰色"水泥台"到底是地形、房屋还是别的 brush。
    $suffix = @('p1right')
    @(
        'bind 1 "sv_cheats 1;god;noclip;setpos -1451 -3189 583;setang -12 116 0;mat_crosshair;getpos"'
    )
} elseif ($Mode -eq 'underground') {
    @(
        'bind 1 "director_stop;setpos -1136 2950 640;setang 8 270 0;getpos"',
        'bind 2 "setpos -1136 1900 640;setang 6 90 0;getpos"',
        'bind 3 "setpos -1136 1900 640;setang 30 90 0;getpos"',
        'bind 4 "noclip;setpos -1700 2433 640;setang 6 0 0;getpos"'
    )
} else {
    @(
        'bind 1 "noclip;z_common_limit 0;director_stop;setpos 0 0 2800;setang 42 0 0;getpos"',
        'bind 2 "setpos -1346 -1309 320;setang 6 20 0;getpos"',
        'bind 3 "setpos -1346 -900 320;setang 34 -20 0;getpos"',
        'bind 4 "setpos -2200 2200 2800;setang 40 45 0;getpos"'
    )
}
$ourBinds += 'bind 8 "getpos"'      # 探针：只打印坐标，用来判断命令通道是否通了
$ourBinds += 'bind 9 "screenshot"'

Copy-Item -LiteralPath $cfg -Destination "$cfg.view.bak" -Force
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $ourBinds -notcontains $_.Trim() -and $_ -notmatch 'TEMP-VIEW' }
# 【修正 59】旧写法只清 bind 1，带引号的 bind "2" 会残留并抢键；这里连引号一起清。
$txt = $txt | Where-Object { $_ -notmatch '^\s*bind\s+"?[0-9]+"?\s' }
if ($PreCmd) { $txt += 'sv_cheats 1'; $txt += $PreCmd }   # 【探针】必须在 exec 阶段就写好，游戏只在启动时读一次 chain.cfg
$txt += '// TEMP-VIEW 战役图多机位实拍'
$txt += $ourBinds
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8
Copy-Item -LiteralPath $cfg -Destination "$ws\reports\walk_run\chain_last.cfg" -Force

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }
Get-ChildItem "$gdir\left4dead2\screenshots" -Filter *.tga -ErrorAction SilentlyContinue | Remove-Item -Force
"VIEW $Map mode=$Mode $(Get-Date -Format o)" | Out-File $out -Encoding utf8

Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
    '-applaunch','550','-game','left4dead2','-novid','+map',$Map,'coop') | Out-Null

# 等 "Map: xxx"（服务端已装载），再靠 getpos 探针确认按键真的能到游戏里
$deadline = (Get-Date).AddSeconds(160)
$ready = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 900
    if (Test-Path $log) {
        try { $t = [IO.File]::ReadAllText($log); if ($t -match ("Map: " + $Map)) { break } } catch { }
    }
}
Start-Sleep -Seconds 10
$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) { [CView]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 1200 }
# 【修正 59】getpos 也是 cheat 命令；之前先探针后开 cheats，偶发 ready=False。
[CView]::Tap(0x56, 0x2F); Start-Sleep -Milliseconds 900

# 探针最多试 12 次：有 setpos 行说明人已生成、命令能落地
for ($i = 0; $i -lt 12 -and -not $ready; $i++) {
    $p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($p) { [CView]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 500 }
    [CView]::Tap(0x38, 0x09)          # 键 8 = getpos
    Start-Sleep -Milliseconds 1500
    try {
        $t = [IO.File]::ReadAllText($log)
        # 引擎实际输出是 "setpos x y z;setang p y r"：分号后**没有空格**，
        # 而且 yaw 会被归一化到 -180..180（270 变成 -90）。第一版正则要求 "; setang" 带空格，
        # 于是明明传送成功却判成 ready=False、落点也全打印成 pos=?。
        if ($t -match '(?m)^setpos (-?[\d.]+) (-?[\d.]+) (-?[\d.]+);setang') { $ready = $true }
    } catch { }
    if (-not $ready) { Start-Sleep -Milliseconds 2500 }
}
"ready=$ready (getpos 探针)" | Out-File $out -Append -Encoding utf8

function GetLanding() {
    try {
        $t = [IO.File]::ReadAllText($log)
        $ms = [regex]::Matches($t, '(?m)^setpos (-?[\d.]+) (-?[\d.]+) (-?[\d.]+);setang (-?[\d.]+) (-?[\d.]+)')
        if ($ms.Count -gt 0) {
            $m = $ms[$ms.Count - 1]
            return "pos=($($m.Groups[1].Value),$($m.Groups[2].Value),$($m.Groups[3].Value)) ang=($($m.Groups[5].Value))"
        }
    } catch { }
    return "pos=?"
}

function Shot([string]$name) {
    $p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($p) { [CView]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 350 }
    [CView]::Tap(0x39, 0x0A)
    Start-Sleep -Milliseconds 1600
    # 关键：截图后再按一次 8(getpos)。console.log 是带缓冲的，拍完立刻读日志，
    # 读到的还是**上一次**的 setpos 行（上一轮四张图全错位一拍就是这么来的）。
    # 再发一次 getpos 会把当前位置刷进日志，此时读到的才是这张图的真实落点。
    [CView]::Tap(0x38, 0x09)
    Start-Sleep -Milliseconds 900
    $tga = Get-ChildItem -Path "$gdir\left4dead2\screenshots" -Filter *.tga |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($tga) {
        & $py -c "from PIL import Image; im=Image.open(r'$($tga.FullName)'); im.convert('RGB').resize((1280,720)).save(r'$(Join-Path $shots $name)')" 2>&1 | Out-Null
        "shot $name <- $($tga.Name)  $(GetLanding)" | Out-File $out -Append -Encoding utf8
    } else {
        "shot $name 失败：没有 tga  $(GetLanding)" | Out-File $out -Append -Encoding utf8
    }
}

function Press([byte]$vk,[byte]$sc){
    $p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($p) { [CView]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 300 }
    [CView]::Tap($vk,$sc)
}

[CView]::Tap(0x56, 0x2F); Start-Sleep -Milliseconds 800     # v = sv_cheats 1
if ($PreCmd) {                                              # 【探针】cheats 开了才发，否则 mat_* 会被静默忽略
    $b0 = 'bind 0 "' + $PreCmd + '"'
    $cfgTxt = Get-Content -LiteralPath $cfg -Encoding UTF8
    $cfgTxt = $cfgTxt | Where-Object { $_ -notmatch '^bind 0 "' }
    ($cfgTxt + $b0) -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8
    Press 0x30 0x0B; Start-Sleep -Milliseconds 900   # 0 = 探针命令
}
Press 0x31 0x02; Start-Sleep -Milliseconds 2200; Shot ($Prefix + "_" + $suffix[0] + ".png")
Press 0x32 0x03; Start-Sleep -Milliseconds 2000; Shot ($Prefix + "_" + $suffix[1] + ".png")
Press 0x33 0x04; Start-Sleep -Milliseconds 2000; Shot ($Prefix + "_" + $suffix[2] + ".png")
Press 0x34 0x05; Start-Sleep -Milliseconds 2400; Shot ($Prefix + "_" + $suffix[3] + ".png")
# 第 5 机位只在 street 模式启用（bind 5 只在那个分支里写过，其它模式按 5 会落到 chain.cfg 里的旧绑定）
if ($suffix.Count -gt 4) { Press 0x35 0x06; Start-Sleep -Milliseconds 2000; Shot ($Prefix + "_" + $suffix[4] + ".png") }

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Copy-Item -LiteralPath "$cfg.view.bak" -Destination $cfg -Force
"END" | Out-File $out -Append -Encoding utf8
Get-Content -LiteralPath $out -Encoding utf8 | Write-Output
