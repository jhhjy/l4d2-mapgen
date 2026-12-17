# =============================================================================
# Console\build.ps1 —— 编译 C# 桌面控制台（不依赖 VS / dotnet SDK，直接用 .NET Framework 自带 csc.exe）
#
# 用法：powershell -NoProfile -ExecutionPolicy Bypass -File Console\build.ps1
# 产物：Console\bin\L4D2MapGenConsole.exe（bin/ 不入库，见仓库根 .gitignore）
# =============================================================================
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$csc  = 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (-not (Test-Path -LiteralPath $csc)) { throw "找不到 csc.exe：$csc（需要 .NET Framework 4.x）" }

$bin = Join-Path $here 'bin'
New-Item -ItemType Directory -Force -Path $bin | Out-Null
$out = Join-Path $bin 'L4D2MapGenConsole.exe'
$src = Join-Path $here 'L4D2MapGenConsole.cs'

# /codepage:65001 让 csc 按 UTF-8 读源码（源码里的中文注释/中文界面文字才不会乱码）
& $csc /nologo /target:winexe /codepage:65001 /optimize+ "/out:$out" `
    /r:System.dll /r:System.Core.dll /r:System.Drawing.dll /r:System.Windows.Forms.dll $src
if ($LASTEXITCODE -ne 0) { throw "编译失败（csc 退出码 $LASTEXITCODE）" }
Write-Output ("编译成功：{0}（{1} 字节）" -f $out, (Get-Item -LiteralPath $out).Length)