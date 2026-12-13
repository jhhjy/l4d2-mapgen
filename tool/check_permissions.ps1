<#
.SYNOPSIS
    L4D2 流水线「权限自检」脚本。

.DESCRIPTION
    逐项确认本机代理干活所需的权限是否到位，用来替代手机端看不见的授权卡片：
    1) 身份与提权  2) 关键路径读写  3) 工具链  4) 运行时闸门（进程/锁）
    5) 磁盘与回收站  6) 豆包客户端与杀软排除项
    7) 桌面通道（起 GUI 窗口 / 全屏截屏 / 前台窗口）—— 补上"文件能写但 GUI 被拦"这一类争议

    安全原则：默认只读。不改 ACL、不杀进程、不碰自动驾驶锁、不改账号配置。
    -Fix 只补建缺失的目录，不做任何提权或授权改写。

.EXAMPLE
    pwsh -File tool\check_permissions.ps1

.EXAMPLE
    pwsh -File tool\check_permissions.ps1 -NoProbe -JsonOut D:\L4D2_Work\perm.json
    游戏或编译正在跑时用 -NoProbe，避免往工作目录写探针文件。

.EXAMPLE
    pwsh -File tool\check_permissions.ps1 -DeepWrite
    强证据模式：每个目录写满 1 MB 并回读 SHA256，用来回应"到底能不能写"的争议。
#>
[CmdletBinding()]
param(
    # 只补建缺失目录（工程根、工作根、reports），其余一律不动
    [switch]$Fix,
    # 跳过写探测
    [switch]$NoProbe,
    # 跳过桌面通道测试（用户正在用机器、不想被弹记事本时加这个）
    [switch]$NoGui,
    # 跳过流水线演练（vbsp 出包 + maps 落盘），机器忙时加这个
    [switch]$NoRehearsal,
    # 大文件实写模式：1 MB + SHA256 回读校验，用作"能不能真写进去"的强证据
    [switch]$DeepWrite,
    # 自定义 JSON 报告路径
    [string]$JsonOut,
    # 三处关键路径，默认取当前机器的既有布局
    [string]$ProjectRoot = 'C:\Users\<user>\Documents\agent-workspace\default-workspace',
    [string]$GameRoot    = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2',
    [string]$WorkRoot    = 'D:\L4D2_Work'
)

$ErrorActionPreference = 'Continue'
$ProgressPreference = 'SilentlyContinue'

# ---------- 结果收集 ----------
$script:Results = [System.Collections.Generic.List[object]]::new()

function Add-Check {
    param(
        [Parameter(Mandatory)][string]$Name,
        [Parameter(Mandatory)][ValidateSet('PASS', 'WARN', 'FAIL', 'INFO')][string]$Status,
        [string]$Detail = ''
    )
    $script:Results.Add([pscustomobject]@{ Name = $Name; Status = $Status; Detail = $Detail })
    $color = @{ PASS = 'Green'; WARN = 'Yellow'; FAIL = 'Red'; INFO = 'Cyan' }[$Status]
    Write-Host ('[{0}] {1} — {2}' -f $Status, $Name, $Detail) -ForegroundColor $color
}

# ---------- 读探测：只列一个条目，避免扫大目录 ----------
function Test-DirRead {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return @{ Status = 'FAIL'; Detail = '目录不存在' } }
    try {
        $null = Get-ChildItem -LiteralPath $Path -Force -ErrorAction Stop | Select-Object -First 1
        return @{ Status = 'PASS'; Detail = '可列目录' }
    } catch {
        return @{ Status = 'FAIL'; Detail = ('读取失败：' + $_.Exception.Message) }
    }
}

# ---------- 写探测：写 1 字节探针，删探针走回收站 ----------
function Test-DirWrite {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return @{ Status = 'FAIL'; Detail = '目录不存在' } }
    if ($NoProbe) { return @{ Status = 'INFO'; Detail = '已跳过写探测（-NoProbe）' } }

    $probe = Join-Path $Path ('.__perm_probe_' + [guid]::NewGuid().ToString('N').Substring(0, 8) + '.tmp')
    $hash = ''
    try {
        if ($DeepWrite) {
            # 强证据模式：写满 1 MB，再回读算 SHA256，证明不是"文件建出来了但内容写不进"
            [System.IO.File]::WriteAllBytes($probe, [byte[]]::new(1048576))
            $len = (Get-Item -LiteralPath $probe).Length
            $hash = (Get-FileHash -LiteralPath $probe -Algorithm SHA256).Hash.Substring(0, 16)
            if ($len -ne 1048576) { throw "只写到 $len 字节，未达 1 MB" }
        } else {
            [System.IO.File]::WriteAllText($probe, 'x')
        }
    } catch {
        return @{ Status = 'FAIL'; Detail = ('写入失败：' + $_.Exception.Message) }
    }

    # 删探针走回收站，遵守「本机删除一律走回收站」的规矩
    $note = ''
    try {
        Add-Type -AssemblyName Microsoft.VisualBasic -ErrorAction Stop
        [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile($probe, 'OnlyErrorDialogs', 'SendToRecycleBin')
    } catch {
        try { [System.IO.File]::Delete($probe) } catch { $note = '探针残留：' + $probe }
        if (-not $note) { $note = '回收站不可用，探针已直接删除' }
    }

    $okText = if ($DeepWrite) { '1 MB 写入+哈希通过（' + $hash + '）' } else { '1 字节写入通过' }
    if ($note) { return @{ Status = 'WARN'; Detail = ($okText + '，但' + $note) } }
    return @{ Status = 'PASS'; Detail = ($okText + '，探针已回收') }
}

Write-Host ''
Write-Host '========== L4D2 权限自检 ==========' -ForegroundColor White
Write-Host ('模式：' + $(if ($NoProbe) { '只读（不做写探测）' } elseif ($DeepWrite) { '强证据（每目录写 1 MB + SHA256 回读）' } else { '读写探测' }) + $(if ($Fix) { ' + 补建目录' } else { '' } )) -ForegroundColor DarkGray

# ---------- -Fix：只补建目录 ----------
if ($Fix) {
    foreach ($d in @($ProjectRoot, $WorkRoot, (Join-Path $ProjectRoot 'reports'))) {
        if (-not (Test-Path -LiteralPath $d)) {
            try {
                New-Item -ItemType Directory -Path $d -Force | Out-Null
                Write-Host ('[FIX] 已补建目录：' + $d) -ForegroundColor Magenta
            } catch {
                Write-Host ('[FIX] 补建失败：' + $d + ' —— ' + $_.Exception.Message) -ForegroundColor Red
            }
        }
    }
}

# ---------- 1. 身份与提权 ----------
Write-Host "`n--- 1. 身份与权限 ---" -ForegroundColor White
$who = [Security.Principal.WindowsIdentity]::GetCurrent()
$isAdmin = ([Security.Principal.WindowsPrincipal]$who).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
Add-Check '当前账号' 'INFO' ($who.Name + ' @ ' + $env:COMPUTERNAME)
if ($isAdmin) {
    Add-Check '管理员权限' 'PASS' '已提权，可改 ACL / 防火墙 / 系统目录'
} else {
    Add-Check '管理员权限' 'WARN' '普通权限：改 ACL / 防火墙会失败；编译写游戏目录通常不需要提权'
}
try {
    $uac = (Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System' -Name EnableLUA -ErrorAction Stop).EnableLUA
    Add-Check 'UAC 开关' 'INFO' ('EnableLUA=' + $uac + '（脚本不会改它）')
} catch {
    Add-Check 'UAC 开关' 'WARN' ('读取失败：' + $_.Exception.Message)
}

# ---------- 2. 关键路径读写 ----------
Write-Host "`n--- 2. 关键路径（存在 / 读 / 写）---" -ForegroundColor White
$paths = @(
    @{ N = '工程根';        P = $ProjectRoot },
    @{ N = '游戏根';        P = $GameRoot },
    @{ N = 'maps 目录';     P = (Join-Path $GameRoot 'left4dead2\maps') },
    @{ N = 'addons 目录';   P = (Join-Path $GameRoot 'left4dead2\addons') },
    @{ N = '重型工作盘';    P = $WorkRoot }
)
foreach ($item in $paths) {
    if (-not (Test-Path -LiteralPath $item.P)) {
        Add-Check ($item.N + ' 存在') 'FAIL' ('缺失：' + $item.P)
        continue
    }
    Add-Check ($item.N + ' 存在') 'PASS' $item.P

    $r = Test-DirRead $item.P
    Add-Check ($item.N + ' 读取') $r.Status $r.Detail

    $w = Test-DirWrite $item.P
    Add-Check ($item.N + ' 写入') $w.Status $w.Detail
}

# ---------- 3. 工具链 ----------
Write-Host "`n--- 3. 工具链 ---" -ForegroundColor White
$exes = @(
    @{ N = 'left4dead2.exe'; P = (Join-Path $GameRoot 'left4dead2.exe') },
    @{ N = 'vbsp.exe';       P = (Join-Path $GameRoot 'bin\vbsp.exe') },
    @{ N = 'vvis.exe';       P = (Join-Path $GameRoot 'bin\vvis.exe') },
    @{ N = 'vrad.exe';       P = (Join-Path $GameRoot 'bin\vrad.exe') }
)
foreach ($t in $exes) {
    if (Test-Path -LiteralPath $t.P) {
        Add-Check $t.N 'PASS' $t.P
    } else {
        Add-Check $t.N 'FAIL' ('缺失：' + $t.P)
    }
}
foreach ($c in @('python', 'py', 'node', 'git', 'pwsh')) {
    $cmd = Get-Command $c -ErrorAction SilentlyContinue
    if ($cmd) {
        $src = if ($cmd.Source) { $cmd.Source } else { '（' + $cmd.CommandType + '）' }
        Add-Check ('命令 ' + $c) 'PASS' $src
    } else {
        Add-Check ('命令 ' + $c) 'WARN' 'PATH 中找不到'
    }
}

# ---------- 4. 运行时闸门 ----------
Write-Host "`n--- 4. 运行时闸门（进程 / 自动驾驶锁）---" -ForegroundColor White
$running = Get-Process -Name 'left4dead2', 'vbsp', 'vvis', 'vrad' -ErrorAction SilentlyContinue
if ($running) {
    $desc = ($running | ForEach-Object {
            '{0}(PID {1}，启动 {2})' -f $_.ProcessName, $_.Id, $_.StartTime.ToString('HH:mm:ss')
        }) -join '；'
    Add-Check '游戏/编译进程' 'WARN' ($desc + ' —— 正在占用，别的会话不要并发编译')
} else {
    Add-Check '游戏/编译进程' 'PASS' '无 left4dead2 / vbsp / vvis / vrad 在跑'
}

$lockPath = Join-Path $ProjectRoot 'reports\r88_autopilot.lock'
if (Test-Path -LiteralPath $lockPath) {
    $age = [math]::Round(((Get-Date) - (Get-Item -LiteralPath $lockPath).LastWriteTime).TotalMinutes, 1)
    if ($age -gt 90) {
        Add-Check '自动驾驶锁' 'WARN' ('锁已 ' + $age + ' 分钟无心跳，按规矩可接管（脚本不替你删）')
    } else {
        Add-Check '自动驾驶锁' 'INFO' ('有活任务在跑，心跳 ' + $age + ' 分钟前（脚本不碰它）')
    }
} else {
    Add-Check '自动驾驶锁' 'PASS' '无锁文件'
}

# ---------- 5. 磁盘与回收站 ----------
Write-Host "`n--- 5. 磁盘与回收站 ---" -ForegroundColor White
foreach ($d in @('C', 'D')) {
    try {
        $info = [System.IO.DriveInfo]::new($d)
        $free = [math]::Round($info.AvailableFreeSpace / 1GB, 1)
        $total = [math]::Round($info.TotalSize / 1GB, 1)
        if ($free -lt 20) {
            Add-Check ('磁盘 ' + $d + ':') 'WARN' ('可用 ' + $free + ' GB / 共 ' + $total + ' GB，低于 20 GB 阈值')
        } else {
            Add-Check ('磁盘 ' + $d + ':') 'PASS' ('可用 ' + $free + ' GB / 共 ' + $total + ' GB')
        }
    } catch {
        Add-Check ('磁盘 ' + $d + ':') 'WARN' ('读取失败：' + $_.Exception.Message)
    }

    # 回收站目录：删除走回收站的前提
    $rb = Join-Path ($d + ':') '$Recycle.Bin'
    if (Test-Path -LiteralPath $rb) {
        Add-Check ('回收站 ' + $d + ':') 'PASS' '存在，删除可走回收站'
    } else {
        Add-Check ('回收站 ' + $d + ':') 'WARN' ('未找到 ' + $rb + '，删除会退化为永久删除')
    }
}

# ---------- 6. 系统集成 ----------
Write-Host "`n--- 6. 系统集成（豆包客户端 / 杀软）---" -ForegroundColor White
$db = Get-Process -Name 'Doubao' -ErrorAction SilentlyContinue
if ($db) {
    Add-Check '豆包客户端' 'PASS' ('进程在线，共 ' + @($db).Count + ' 个（手机端「本地电脑」接管的通道）')
} else {
    Add-Check '豆包客户端' 'FAIL' 'Doubao 进程不在，手机端的本地电脑授权发不过来'
}

try {
    $pref = Get-MpPreference -ErrorAction Stop
    if ($pref.ExclusionPath -and @($pref.ExclusionPath).Count -gt 0) {
        Add-Check 'Defender 排除项' 'PASS' (@($pref.ExclusionPath) -join '; ')
    } else {
        Add-Check 'Defender 排除项' 'WARN' '无排除项：编译/游戏可能被实时扫描拖慢或拦截'
    }
} catch {
    Add-Check 'Defender 排除项' 'WARN' ('读取失败：' + $_.Exception.Message + '（可能已被第三方杀软接管）')
}

# ---------- 7. 桌面通道 ----------
# 这一节专门回应"文件能写、但 GUI 动作被拦"的争议：
# 起窗口、截屏、读前台标题，这三件是桌面接管类动作的最小可测集。
Write-Host "`n--- 7. 桌面通道（起窗口 / 截屏 / 前台窗口）---" -ForegroundColor White
$script:GuiFail = 0
if ($NoGui) {
    Add-Check '桌面通道' 'INFO' '已跳过（-NoGui）'
} else {
    # 7.1 拉起一个最小 GUI 程序，6 秒内出现带标题的窗口才算通
    # 注意：Win11 的 notepad.exe 只是启动器，真正窗口属于另一个进程，
    # 所以不能只看 Start-Process 返回的那个 pid 的 MainWindowHandle。
    $np = $null
    $winProc = $null
    try {
        # 先记录已有的记事本窗口，避免把"本来就开着的记事本"当成这次测试的结果
        $preIds = @(Get-Process -ErrorAction SilentlyContinue |
            Where-Object { $_.MainWindowTitle -match '记事本|Notepad' } |
            Select-Object -ExpandProperty Id)
        $np = Start-Process notepad.exe -PassThru
        $deadline = (Get-Date).AddSeconds(6)
        while ((Get-Date) -lt $deadline) {
            Start-Sleep -Milliseconds 400
            $winProc = Get-Process -ErrorAction SilentlyContinue |
                Where-Object { $_.MainWindowTitle -match '记事本|Notepad' -and $preIds -notcontains $_.Id } |
                Select-Object -First 1
            if ($winProc) { break }
        }
        if ($winProc) {
            Add-Check '起 GUI 窗口' 'PASS' ('窗口已出：' + $winProc.ProcessName + '(PID ' + $winProc.Id + ') 标题「' + $winProc.MainWindowTitle + '」')
        } else {
            Add-Check '起 GUI 窗口' 'FAIL' 'notepad 起了但 6 秒内没有任何带标题窗口：GUI 类动作可能被会话级授权拦住'
            $script:GuiFail++
        }
    } catch {
        Add-Check '起 GUI 窗口' 'FAIL' ('拉起失败：' + $_.Exception.Message)
        $script:GuiFail++
    } finally {
        # 测试用的记事本自行关掉，不留窗口
        if ($winProc) { try { Stop-Process -Id $winProc.Id -Force -ErrorAction SilentlyContinue } catch { } }
        if ($np -and -not $np.HasExited) { try { Stop-Process -Id $np.Id -Force -ErrorAction SilentlyContinue } catch { } }
    }

    # 7.2 截屏：抓屏幕左上 512×512，采样 64 点算亮度，全黑即判黑帧
    try {
        Add-Type -AssemblyName System.Drawing -ErrorAction Stop
        $bmp = New-Object System.Drawing.Bitmap 512, 512
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        $g.CopyFromScreen(0, 0, 0, 0, $bmp.Size)
        $g.Dispose()
        $lit = 0
        for ($y = 0; $y -lt 512; $y += 64) {
            for ($x = 0; $x -lt 512; $x += 64) {
                $c = $bmp.GetPixel($x, $y)
                if (($c.R + $c.G + $c.B) -gt 12) { $lit++ }
            }
        }
        $bmp.Dispose()
        if ($lit -ge 4) {
            Add-Check '全屏截屏' 'PASS' ('采样 64 点中 ' + $lit + ' 点亮，画面可读')
        } else {
            Add-Check '全屏截屏' 'FAIL' ('采样 64 点只有 ' + $lit + ' 点亮，疑似黑帧或屏幕被会话锁住')
            $script:GuiFail++
        }
    } catch {
        Add-Check '全屏截屏' 'FAIL' ('截屏失败：' + $_.Exception.Message)
        $script:GuiFail++
    }

    # 7.3 读前台窗口标题：桌面上下文可读，是接管类动作的前提
    try {
        if (-not ('PermCheck.Win32' -as [type])) {
            Add-Type -MemberDefinition '[DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow(); [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, System.Text.StringBuilder s, int n);' -Name Win32 -Namespace PermCheck -ErrorAction Stop
        }
        $sb = New-Object System.Text.StringBuilder 512
        [void][PermCheck.Win32]::GetWindowText([PermCheck.Win32]::GetForegroundWindow(), $sb, 512)
        $title = $sb.ToString()
        if ($title) {
            Add-Check '前台窗口' 'PASS' ('当前前台：' + $title)
        } else {
            Add-Check '前台窗口' 'WARN' '读不到前台标题（可能锁屏或桌面会话不可见）'
        }
    } catch {
        Add-Check '前台窗口' 'WARN' ('读取失败：' + $_.Exception.Message)
    }

    # 7.4 边界说明：脚本能证明通道通不通，但证明不了"端上那张卡有没有按钮"
    Add-Check '跨端授权卡' 'INFO' '通道通畅 ≠ 卡片可点：卡片按钮属客户端 UI，脚本无法验证'
}

# ---------- 8. 流水线演练 ----------
# 前七节都是"探测"，这一节是真干一次：拿现成的小 VMF 跑 vbsp，
# 再把产出的 bsp 落进 maps 并回收，证明"编译→落盘"这条链路真的能走通。
Write-Host "`n--- 8. 流水线演练（vbsp 出包 + maps 落盘）---" -ForegroundColor White
$script:RehearsalFail = 0
if ($NoRehearsal) {
    Add-Check '流水线演练' 'INFO' '已跳过（-NoRehearsal）'
} else {
    $vmf = Join-Path $WorkRoot '_r517\light_test\r517_legH_light.vmf'
    if (-not (Test-Path -LiteralPath $vmf)) {
        Add-Check '流水线演练' 'WARN' ('找不到演练用 VMF：' + $vmf + '（换 -NoRehearsal 或补文件）')
    } else {
        $vbsp = Join-Path $GameRoot 'bin\vbsp.exe'
        $mod  = Join-Path $GameRoot 'left4dead2'
        # 先把 VMF 复制到临时目录再编，避免覆盖工程里已有的 bsp 产物
        $tmpVmf = Join-Path $env:TEMP ('perm_rehearsal_' + [guid]::NewGuid().ToString('N').Substring(0, 6) + '.vmf')
        Copy-Item -LiteralPath $vmf -Destination $tmpVmf -Force
        $bsp  = [System.IO.Path]::ChangeExtension($tmpVmf, '.bsp')
        $t0 = Get-Date
        try {
            # 注意：路径里有空格，Start-Process 的 ArgumentList 不会自动加引号，必须手写引号
            $argLine = '-game "{0}" "{1}"' -f $mod, $tmpVmf
            $proc = Start-Process -FilePath $vbsp -ArgumentList $argLine -NoNewWindow -Wait -PassThru -RedirectStandardOutput ($env:TEMP + '\perm_vbsp.log') -RedirectStandardError ($env:TEMP + '\perm_vbsp.err')
            $sec = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)
            if ($proc.ExitCode -eq 0 -and (Test-Path -LiteralPath $bsp)) {
                Add-Check 'vbsp 出包' 'PASS' ('退出码 0，' + $sec + ' 秒，bsp ' + [int]((Get-Item -LiteralPath $bsp).Length / 1KB) + ' KB')
            } else {
                Add-Check 'vbsp 出包' 'FAIL' ('退出码 ' + $proc.ExitCode + '，bsp 是否存在：' + (Test-Path -LiteralPath $bsp))
                $script:RehearsalFail++
            }
        } catch {
            Add-Check 'vbsp 出包' 'FAIL' ('调用失败：' + $_.Exception.Message)
            $script:RehearsalFail++
        }

        # 落盘演练：把 bsp 拷进 maps，核对字节数，再走回收站回收
        if (Test-Path -LiteralPath $bsp) {
            $dst = Join-Path $mod 'maps\__perm_rehearsal.bsp'
            try {
                Copy-Item -LiteralPath $bsp -Destination $dst -Force -ErrorAction Stop
                $same = ((Get-Item -LiteralPath $dst).Length -eq (Get-Item -LiteralPath $bsp).Length)
                if ($same) {
                    Add-Check 'maps 落盘' 'PASS' ('拷贝后字节一致（' + [int]((Get-Item -LiteralPath $bsp).Length / 1KB) + ' KB）')
                } else {
                    Add-Check 'maps 落盘' 'FAIL' '拷贝后字节数不一致'
                    $script:RehearsalFail++
                }
            } catch {
                Add-Check 'maps 落盘' 'FAIL' ('拷贝失败：' + $_.Exception.Message)
                $script:RehearsalFail++
            } finally {
                # 演练产物一律回收站，不在 maps 里留非地图文件
                if (Test-Path -LiteralPath $dst) {
                    try {
                        Add-Type -AssemblyName Microsoft.VisualBasic -ErrorAction Stop
                        [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile($dst, 'OnlyErrorDialogs', 'SendToRecycleBin')
                    } catch {
                        try { [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile($dst, 'OnlyErrorDialogs', 'SendToRecycleBin') } catch { }
                    }
                }
            }
        }
    }
}

# ---------- 汇总 ----------
$pass = @($script:Results | Where-Object { $_.Status -eq 'PASS' }).Count
$warn = @($script:Results | Where-Object { $_.Status -eq 'WARN' }).Count
$fail = @($script:Results | Where-Object { $_.Status -eq 'FAIL' }).Count
$info = @($script:Results | Where-Object { $_.Status -eq 'INFO' }).Count
# 把"桌面通道"的失败单独计数：它属于会话级授权，不能和"缺目录/缺 exe"混成一句结论
$guiFailCount = @($script:Results | Where-Object { $_.Status -eq 'FAIL' -and @('起 GUI 窗口', '全屏截屏') -contains $_.Name }).Count
$hardFail = $fail - $guiFailCount

Write-Host ''
Write-Host '========== 汇总 ==========' -ForegroundColor White
Write-Host ('共 {0} 项：PASS {1} / WARN {2} / FAIL {3}（其中桌面通道 {4}）/ INFO {5}' -f $script:Results.Count, $pass, $warn, $fail, $guiFailCount, $info)
if ($hardFail -gt 0) {
    Write-Host '有硬缺口 FAIL：目录 / exe / 豆包进程，先补齐再干活。' -ForegroundColor Red
} elseif ($guiFailCount -gt 0) {
    Write-Host '只剩桌面通道 FAIL：文件类没问题，GUI 被会话级授权拦。' -ForegroundColor Yellow
} elseif ($warn -gt 0) {
    Write-Host '只剩 WARN：可以干活，但看下黄字的提示再决定要不要处理。' -ForegroundColor Yellow
} else {
    Write-Host '全绿：当前权限对流水线是够用的。' -ForegroundColor Green
}

# 裁决行：把"文件类"和"GUI 类"分开下结论，避免再把两类阻塞混成一句"没权限"
if ($hardFail -gt 0) {
    Write-Host '判定：有硬缺口（目录 / exe / 豆包进程 / 编译落盘演练），先把 FAIL 补齐再干活。' -ForegroundColor Red
} elseif ($guiFailCount -gt 0) {
    Write-Host '判定：文件类权限没问题，GUI / 桌面通道被拦 —— 属于会话级授权，不是 NTFS 权限，也不是用户没给。' -ForegroundColor Yellow
} else {
    Write-Host '判定：文件类与桌面通道两类都通，阻塞不在本机权限。' -ForegroundColor Green
}

# ---------- 落盘 JSON ----------
if (-not $JsonOut) {
    $reportDir = Join-Path $ProjectRoot 'reports'
    if (-not (Test-Path -LiteralPath $reportDir)) { $reportDir = $ProjectRoot }
    $JsonOut = Join-Path $reportDir ('perm_check_' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.json')
}
$payload = [pscustomobject]@{
    生成时间 = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
    主机     = $env:COMPUTERNAME
    账号     = $who.Name
    管理员   = $isAdmin
    汇总     = ('PASS {0} / WARN {1} / FAIL {2} / INFO {3}' -f $pass, $warn, $fail, $info)
    桌面通道失败项 = $script:GuiFail
    检查项   = $script:Results
}
try {
    $payload | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $JsonOut -Encoding UTF8
    Write-Host ('报告已落盘：' + $JsonOut) -ForegroundColor DarkGray
} catch {
    Write-Host ('报告写入失败：' + $_.Exception.Message) -ForegroundColor Red
}

if ($hardFail -gt 0) { exit 1 } elseif ($guiFailCount -gt 0) { exit 2 } else { exit 0 }
