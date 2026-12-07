# -*- coding: utf-8 -*-
# R426：给 build_type_campaign.ps1 加「按关卡追加参数」表（M2-15 需要单关压曝光，不整类同值）
import os
p = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\build_type_campaign.ps1'
with open(p, 'rb') as f:
    t = f.read().decode('utf-8')

anchor1 = "    'maze' { @() } # 迷宫单独走 Python，不走 coord2map\n}\n"
add1 = anchor1 + """
# 【R426 M2-15】按关卡追加的生成器参数：同类型里只有个别关过曝时才用，表里没有的关保持原样。
# 为什么：曝光下限是逐张 BSP 的 tonemap 实体参数，整类给同一个值会把本来正常的关一起压暗。
# 目前配置：metro c1/c2 出生视角过曝（普查 171.4/20.20%、168.8/15.94%），探针定 0.80（c1 实测
# 162.9/19.69%→150.2/6.19%）；c3 基线 131.3/4.55% 本就不亮，保持默认不压。
$LevelExtraArgs = @{
    'metro' = @{
        1 = @('--tone-min', '0.80')
        2 = @('--tone-min', '0.80')
    }
}
"""
assert t.count(anchor1) == 1, t.count(anchor1)
t = t.replace(anchor1, add1)

anchor2 = """        $argv += $Common
        $argv += $TypeArgs
        if ($L.Next -ne '') { $argv += @('--next-map', $L.Next) }
"""
add2 = """        $argv += $Common
        $argv += $TypeArgs
        # 【R426 M2-15】按关卡追加参数（单关压曝光用；表里没有该关就完全不变）
        if ($LevelExtraArgs.ContainsKey($Type) -and $LevelExtraArgs[$Type].ContainsKey($L.Id)) {
            $argv += $LevelExtraArgs[$Type][$L.Id]
        }
        if ($L.Next -ne '') { $argv += @('--next-map', $L.Next) }
"""
assert t.count(anchor2) == 1, t.count(anchor2)
t = t.replace(anchor2, add2)

with open(p, 'wb') as f:
    f.write(t.encode('utf-8'))
print('POST_BYTES=', os.path.getsize(p))
