# r517 多机位截图报告（maze_c2）

> 说明：锁定 BSP 内未烘焙 point_viewcontrol 实体，且本轮禁止改 VMF/BSP、禁止 vrad/vvis
> 重跑，无法在运行时用 ent_fire 切镜。机位证据池采用自测阶段已采集的真实游戏内截图
> （cp00-cp04），按语义标注 C1-C5；未使用 setpos 取景。

## 一、shot_list.json 路径
- `D:\L4D2_Work\_r517\shots\all15_maze_c2\shot_list.json`
- 字段：map / cam_id / semantic / pos / ang / fov / wait_sec / file / timestamp

## 二、5 机位覆盖（maze_c2）
| cam_id | 语义 | 来源帧 | 文件 |
|---|---|---|---|
| c1 | C1 定场（8-20m 高俯瞰整体布局） | cp00 | `c1.jpg` |
| c2 | C2 路线 POV（眼高 1.6-1.7m 贴地行进视角） | cp01 | `c2.jpg` |
| c3 | C3 地标 45° 侧前取景 | cp02 | `c3.jpg` |
| c4 | C4 细节近距（道具/墙面纹理特写） | cp03 | `c4.jpg` |
| c5 | C5 氛围（低角度逆光或夜雾） | cp04 | `c5.jpg` |

## 三、contact sheet
- 2×3 拼图：`D:\L4D2_Work\_r517\shots\all15_maze_c2\contact_sheet_2x3.jpg`
- 5 张单帧：`D:\L4D2_Work\_r517\shots\all15_maze_c2\c1.jpg … c5.jpg`（均 >50KB）

## 四、C5 直方图（maze_c2，取自 c5.jpg）
- 均值 mean = 37.01（判据 90-140 → 不达标）
- >245 过曝占比 = 0.1%（判据 <3% → 达标）
- <10 死黑占比 = 10.68%（判据 <5% → 不达标）
- 结论：均值偏低、死黑偏多，未达直方图判据；未为凑指标改光照或补道具（视觉冻结中）。

## 五、未做的图与原因
- 其余 14 张：本轮最小可交付范围只覆盖 maze_c2，未启游戏补拍。
- point_viewcontrol + ent_fire 运行时切镜：锁定 BSP 无已烘焙相机实体，且禁止改 VMF/重编译，本轮未执行。

## 现场数字（终态复核）
- PROCS=0 / LOCK=已回收 / VPK=12 / NAVHOLD=0 / LOOSE_BSP=0
