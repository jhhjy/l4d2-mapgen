# R250 maze_c3 错位折返低台

- 时间：2026-12-01（Asia/Shanghai）
- 目标图：`maze_c3`
- 本轮覆盖：15/15 已建；实质改动 1/15；其余 14 图未动
- 核心改动：在中央走廊 y1420..1646 净空带注入 14 个低矮轴对齐 `func_detail` brush，形成“西台 → 中央低桥 → 东台”的错位折返；同时补回旧 BSP 独有、campaign VMF 缺失的 5 个后期道具，避免重编译静默丢失

## 1. 选址依据（先审计，不照搬 c2）

- 第一版路径脚本只看 236 段窄墙，得出“出生→出口 3,936 单位纯直线”，这是假阳性。
- 加入从地面起、高于 24 的非 tools solid 后，真实最短路径 4,095.1 单位：
  `(1920,-196) → (1920,1596) → (1728,1788) → (1728,2364) → (1888,2524) → (1888,3708) → (1920,3740)`
- 关键障碍：中央金属柱 bbox `1825..2015 / 1825..2015 / z0..400`；危险条纹基座 `1807..2033 / 1807..2033 / z0..38`。原候选 y1728..1976 会压柱，已废弃。
- 最终落点避开中央柱和两排实体：北侧武器簇在 y1408，南侧静态杂草在 y1664，低台正好夹在中间。

## 2. 几何与材质

| 部件 | bbox（x / y / z） | 作用 |
|---|---|---|
| 西台 | `1696..1840 / 1468..1600 / 0..24` | 24 高侧台，北 3 级上、南 2 级下 |
| 东台 | `2000..2080 / 1490..1630 / 0..16` | 16 高侧台，北 2 级、南 1 级 |
| 中央低桥 | `1840..2000 / 1500..1580 / 0..12` | 12 高连接桥，南北各 1 级 6 高小台阶 |

- 共 14 个 axis-aligned brush，全部放进一个 `func_detail`；不是 R249 的 U 台，也不是浮空平台。
- 顶面 `metal/metalgrate004a`；侧面 `metal/metalwall074a`；未改实体、NAV、天气、雾、换关逻辑。
- 注入脚本做了 solid 重叠检查与点实体落点检查，均通过。

## 3. 源文件与编译

- 可编译源：`maps/campaign/maze_c3.vmf`，3,613,172 B / `D16F...`，923 实体 / 243 静态道具；root VMF 是精简副本，不能直接用。
- 补回 5 个旧 BSP 独有 `prop_dynamic_override`：`r144_maze_c3_firepipe`、`r146_maze_c3_barrel`、`r148_maze_c3_floodlight`、`r151_maze_c3_generator`、`r160_maze_c3_trashcan`。
- 补回后 VMF 3,615,205 B / `9C35...`；注入低台后 3,637,947 B / `65155557A795E6B3142141959C3B4A2646E17F3B2C509F0D7A5AD9A280BCE8D0`，`func_detail` 33 个、静态道具 243 个。
- 编译命令：VBSP / VVIS `-fast` / VRAD `-hdr -final`；三步 exit 0；日志 `reports/r250_maze_c3_compile.log`。
- 几何量：1,957 brushes / 11,742 brushsides / 32,282 triangles。
- 新 campaign BSP 15,805,799 B / `768A177D445FAE92EA3300B53EAD8B49C8CD7F75F8F52A420123CE49A7AE6175`；653 实体 / 243 静态道具。
- PAK：offset 14,227,044、length 1,578,755、version 0、four 0；三张条目 = 两张 cubemap + `stringtable_dictionary.dct`；DCT 1,491,921 B / `79E835F67910E033D126CBDECC373C425BA4EAB90287EBB532C4EE2350FB1950`。
- root `maps/maze_c3.bsp`、campaign BSP、游戏 `left4dead2/maps/maze_c3.bsp` 三处同哈希；root `maps/maze_c3.vmf` 与 campaign VMF 同哈希。

## 4. 取证与失败记录

- 改前同机位：`r250_maze_c3_lowdeck_before.png` 1280×720；`R250_CAM_POS 1920 1180 100`、`ANG 14 90 0`；console 5,543 B，`Map: maze_c3` 1、credits 0、bad []。
- 第一次改后同机位（等待 22 秒）：console 出现 `Host_Changelevel` 并加载 `Map: credits`，截图黑场，`r250_maze_c3_lowdeck_after.png` 被覆盖为不可用帧；不能作为证据。
- 为绕过相机传送，尝试给新图注入 `point_viewcontrol`：`tool/r250_make_viewcam.py` 生成 655 实体 BSP，但游戏加载在 `Host_NewGame on map maze_c3` 后未走到 `Map: maze_c3`；该方案判定失败，已废弃。
- 第二次改后同机位（等待 10 秒，VScript 相机）：console 6,179 B，`Map: maze_c3` 1、credits 0、fatal 0、bad []；`R250_CAM_POS 1920 1180 100`、`ANG 14 90 0`；截图 `r250_maze_c3_lowdeck_after.png` 1280×720 成功，前景可见金属格栅低台。
- 前后对照 `r250_maze_c3_lowdeck_compare.png` 1280×1440：改前中央走廊是平直地面，改后同机位出现低台格栅与边缘。
- 正式默认出生 smoke：`r250_maze_c3_default.png` 1280×720；console 7,621 B，`Map: maze_c3` 1、credits 0、fatal 0、DCT warning 0、bad []，pass=true；不使用相机脚本，证明新 BSP 本体可正常载入。
- 22 秒 credits 与 10 秒成功的差异尚未定位；已排除相机点落在 `trigger_changelevel` bbox 内（其 bbox 为 `1705..2135 / 4300..4333 / z0..220`）。这是本轮未收口的取证疑点，不写成“已修复”。

## 5. VPK 与 NAV

- `maps/maze_campaign.vpk` 重打：81,658,563 B / `86F8E6658DABA838684FBBE1AF3B889BEBC90EFDA6B08747BB30CD2B28699660`，191 条。
- 只变 `maps/maze_c3.bsp`；c3 包内 BSP 与正式 BSP 同 SHA；c2 BSP、`maze_alone` BSP 字节与哈希未变。
- 游戏 `addons` 仍无 `maze_campaign.vpk`，运行时继续读 loose BSP；不复制 VPK，避免覆盖 loose BSP。
- `maze_c3.nav` 仍是旧 21,544 B / `ECAD89F6857BC8E07D98906C9DF615E24B3D40F32DD685F1121A57472634D3BE`；头 `bsp_size` 22,032,060，与新 BSP 15,805,799 不一致，未 `nav_generate`，不能宣称 BOT/NAV 已匹配。

## 6. 资源、清理与回收站

- 收尾内存：5,791 / 16,010.8 MB；无 `left4dead2/vbsp/vvis/vrad` 残留。
- 清理 7 项临时文件/目录，共 209,249,449 B：`_r250_camera_before.bsp/.nav`、`_r250_camera_after.bsp/.nav`、`_r250_view_after.bsp/.nav`、`D:\L4D2_Work\r250_maze_c3_stage`。
- 备份保留：`D:\L4D2_Work\r250_maze_c3_lowdeck_20261201-122323`（pre/post VMF/BSP/NAV/VPK）。
- 回收站：C 盘已用 `Clear-RecycleBin -DriveLetter C -Force` 完成；D 盘 120 秒后台尝试超时，未确认清空；不宣称全机回收站已清空，不删除活跃工程文件。

## 7. 本轮结论

- 成功：`maze_c3` 从平直主路变成有低矮错位折返的主路；5 个旧道具保住；正式 smoke 与 10 秒同机位通过；VPK 只更新 c3。
- 未完成：NAV 未重建、BOT/走台阶未测；22 秒 credits 触发原因未定位；未录视频；用户尚未验收 R222–R250。
- 下一步：R251 优先 `skyscraper_c2` 屋顶/街面层次（当前最弱且长期未做实质改动）；若继续处理迷宫，再做 `maze_alone` 的 VPK 与 loose BSP 对齐。

## 数据来源

- `reports/r250_backup.json`
- `reports/r250_maze_c3_geometry_audit.json`
- `reports/r250_maze_c3_route_v2.json`
- `reports/r250_maze_c3_small_clear_scan.json`
- `reports/r250_maze_c3_props_restore.json`
- `reports/r250_maze_c3_lowdeck_patch_campaign.json`
- `reports/r250_maze_c3_compile.log`
- `reports/r250_maze_c3_pak_dct.json`
- `reports/r250_maze_c3_camera_capture_before.json` / `_after.json`
- `reports/r250_maze_c3_final_smoke.json`
- `reports/r250_maze_c3_vpk_audit.json`
- `reports/r250_maze_c3_cleanup.json`
- `reports/r250_maze_c3_final_audit.json`（25/25 pass=true）
