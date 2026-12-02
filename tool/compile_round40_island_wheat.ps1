# 第40轮海岛 c2/c3 与农场：编译后把 BSP 收回工作区
$ErrorActionPreference = 'Stop'
Set-Location 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
foreach ($name in @('island_c2', 'island_c3')) {
    Write-Host "=== $name ==="
    & pwsh -NoProfile -File tool\compile-fast.ps1 -Map "maps\campaign\$name.vmf" *> "reports\compile_round40_$name.log"
    if ($LASTEXITCODE -ne 0) { Write-Host "FAIL $name"; exit $LASTEXITCODE }
    "$name $((Get-Item "maps\campaign\$name.bsp").Length) B"
}
Write-Host '=== wheat_c1 ==='
& pwsh -NoProfile -File tool\compile-fast.ps1 -Map 'C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.vmf' *> reports\compile_round40_wheat_c1.log
if ($LASTEXITCODE -ne 0) { Write-Host 'FAIL wheat_c1'; exit $LASTEXITCODE }
Copy-Item -LiteralPath 'C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.bsp' -Destination 'maps\campaign\wheat_c1.bsp' -Force
"wheat_c1 $((Get-Item 'maps\campaign\wheat_c1.bsp').Length) B"
Write-Host 'ISLAND+WHEAT OK'
