# [DSH-AUDIT-20261118]
# 用途：把 maps\ 下的 bsp/nav + addoninfo + mission 摆进 staging 目录，供 vpk.exe 打包。
# 两个变体：
#   play   -> maps/maze_alone.bsp        missions/maze_alone.txt        玩法全开，给人玩
#   verify -> maps/maze_alone_verify.bsp missions/maze_alone_verify.txt 机关/Boss/锁门全关，给自动验收
# ⚠️ verify 变体要求 maps\maze_alone_verify.bsp 已经存在，否则 L29 直接 throw。
# ⚠️ Set-Content -Encoding UTF8 在 pwsh7 写无 BOM，是对的；换成 Windows PowerShell 5.1 会带 BOM，
#    而 L4D2 读 addoninfo/mission 不吃 BOM，之前修过一次 latin1->UTF-8 的乱码，别回退。

# ---- 变体：play 与 verify 各出一套独立的地图 ID + mission ----
# play   : maps/maze_alone.bsp        missions/maze_alone.txt   (玩法全开，给人玩)
# verify : maps/maze_alone_verify.bsp missions/maze_alone_verify.txt (机关/Boss/锁门全关，给自动验收)
param(
  [ValidateSet('play', 'verify')]
  [string]$Variant = 'play'

)
$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $root
$stage = Join-Path $root 'maps\_maze_stage'
if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
New-Item -ItemType Directory -Force -Path (Join-Path $stage 'maps'), (Join-Path $stage 'missions') | Out-Null

if ($Variant -eq 'verify') {
    $mapName = 'maze_alone_verify'
    $title   = 'Maze Alone (Verify)'
    $desc    = 'Automated acceptance build: no traps, no boss, exit gate unlocked.'
} else {
    $mapName = 'maze_alone'
    $title   = 'Maze Alone'
    $desc    = 'Find the gas cans, power the generator, open the exit gate.'
}

$srcBsp = Join-Path $root ('maps\' + $mapName + '.bsp')
if (-not (Test-Path $srcBsp)) { throw ("缺少 BSP: " + $srcBsp) }
Copy-Item $srcBsp (Join-Path $stage ('maps\' + $mapName + '.bsp')) -Force

$srcNav = Join-Path $root ('maps\' + $mapName + '.nav')
if (Test-Path $srcNav) {
    Copy-Item $srcNav (Join-Path $stage ('maps\' + $mapName + '.nav')) -Force
}

$addon = @"
"AddonInfo"
{
	"addonSteamAppID" "550"
	"addontitle" "$title"
	"addonversion" "1"
	"addonauthor" "coord2map"
	"addondescription" "$desc"
	"addonContent_Campaign" "1"
}
"@

$mission = @"
"mission"
{
	"Name"		"$mapName"
	"Version"	"1"
	"Author"	"coord2map"
	"DisplayTitle"	"$title"
	"Description"	"$desc"
	"modes"
	{
		"coop"
		{
			"1" { "Map" "$mapName" "DisplayName" "1: Maze" }
		}
	}
}
"@

Set-Content (Join-Path $stage 'addoninfo.txt') $addon -Encoding UTF8
Set-Content (Join-Path $stage ('missions\' + $mapName + '.txt')) $mission -Encoding UTF8
Write-Host ("staged " + $Variant + " -> " + $mapName)
