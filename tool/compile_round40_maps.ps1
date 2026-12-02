# 第40轮：批量编译更换过树种的 9 张图（island_c1 已单独编译过，跳过）。
# wheat_c1 的源 VMF 在上级目录，编译后把 BSP 复制回 default-workspace。
$ErrorActionPreference = "Stop"
Set-Location "C:\Users\<user>\Documents\agent-workspace\default-workspace"
$gameVmf = "C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.vmf"
$jobs = @(
  @{ name = "skyscraper_c1"; vmf = "maps\campaign\skyscraper_c1.vmf"; bsp = "maps\campaign\skyscraper_c1.bsp" },
  @{ name = "skyscraper_c2"; vmf = "maps\campaign\skyscraper_c2.vmf"; bsp = "maps\campaign\skyscraper_c2.bsp" },
  @{ name = "skyscraper_c3"; vmf = "maps\campaign\skyscraper_c3.vmf"; bsp = "maps\campaign\skyscraper_c3.bsp" },
  @{ name = "metro_c1"; vmf = "maps\campaign\metro_c1.vmf"; bsp = "maps\campaign\metro_c1.bsp" },
  @{ name = "metro_c2"; vmf = "maps\campaign\metro_c2.vmf"; bsp = "maps\campaign\metro_c2.bsp" },
  @{ name = "metro_c3"; vmf = "maps\campaign\metro_c3.vmf"; bsp = "maps\campaign\metro_c3.bsp" },
  @{ name = "island_c2"; vmf = "maps\campaign\island_c2.vmf"; bsp = "maps\campaign\island_c2.bsp" },
  @{ name = "island_c3"; vmf = "maps\campaign\island_c3.vmf"; bsp = "maps\campaign\island_c3.bsp" },
  @{ name = "wheat_c1"; vmf = $gameVmf; bsp = "maps\campaign\wheat_c1.bsp"; sourceBsp = "C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.bsp" }
)
foreach ($j in $jobs) {
  $log = "reports\compile_round40_$($j.name).log"
  Write-Host "=== $($j.name) ==="
  & pwsh -NoProfile -File "tool\compile-fast.ps1" -Map $j.vmf *> $log
  $code = $LASTEXITCODE
  if ($code -ne 0) {
    Write-Host "FAIL $($j.name) exit=$code, log=$log" -ForegroundColor Red
    exit $code
  }
  if ($j.sourceBsp) {
    Copy-Item -LiteralPath $j.sourceBsp -Destination $j.bsp -Force
  }
  $f = Get-Item -LiteralPath $j.bsp
  Write-Host ("OK {0} {1:N0} B {2}" -f $j.name, $f.Length, $f.LastWriteTime) -ForegroundColor Green
}
Write-Host "ALL COMPILE OK"
