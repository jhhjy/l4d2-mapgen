$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$game = $env:L4D2_GAME
if (-not $game) { $game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2' }
$official = Join-Path $game 'left4dead2\maps\c1m1_hotel.nav'
$nav = Join-Path $root 'maps\maze_alone.nav'
if (-not (Test-Path $official)) { throw "缺少官方 nav：$official" }
$off = [IO.File]::ReadAllBytes($official)
$gen = [IO.File]::ReadAllBytes($nav)
$h = New-Object byte[] 36
[Array]::Copy($off, 0, $h, 0, 36)
$cnt = [BitConverter]::ToUInt32($gen, 20)
$bspSize = [BitConverter]::ToUInt32($gen, 12)
[BitConverter]::GetBytes($cnt).CopyTo($h, 32)
[BitConverter]::GetBytes($bspSize).CopyTo($h, 12)
[Array]::Copy($h, 0, $gen, 0, 36)
[IO.File]::WriteAllBytes($nav, $gen)
Write-Host ('hybrid nav areas=' + $cnt)
