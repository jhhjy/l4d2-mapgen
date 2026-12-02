# 第40轮剩余：地铁 3 图（删除越界根块后重编译）+ 海岛 c2/c3 + 农场。
$ErrorActionPreference = "Stop"
Set-Location "C:\Users\<user>\Documents\agent-workspace\default-workspace"
$gameVmf = "C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.vmf"
$jobs = @(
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
  if ($code -ne 0) { Write-Host "FAIL $($j.name) exit=$code"; exit $code }
  if ($j.sourceBsp) { Copy-Item -LiteralPath $j.sourceBsp -Destination $j.bsp -Force }
  $f = Get-Item -LiteralPath $j.bsp
  Write-Host ("OK {0} {1:N0} B" -f $j.name, $f.Length) -ForegroundColor Green
}
Write-Host "REMAINING COMPILE OK"
