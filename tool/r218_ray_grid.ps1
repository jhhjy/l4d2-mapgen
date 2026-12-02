# R218：在两根白杆像素上打细网格射线，找出比墙更近的刷体
$vmf = 'maps\maze_alone.vmf'
foreach ($px in 311, 313, 315, 317) {
    foreach ($py in 180, 195, 210, 225) {
        $offh = ($px - 640) / 640
        $offv = ($py - 360) / 360
        $out = node tool\raycast_vmf.mjs $vmf 2400 1935 190 -90 10 $offh $offv 2>$null
        $t = ($out | Select-String 't=' | Select-Object -First 1).Line
        Write-Output ("px={0} py={1} -> {2}" -f $px, $py, ($t -replace '\s+', ' '))
    }
}
