# R244 `metro_c2` 站台边缘盲道钉材质

## 结论

本轮只改 **`metro_c2`** 一张图：把下层四组站台的 **8 条边缘黄线**（40 个面）从 `concrete/street_overlay_parkingstripe` 换成自制的 `coord2map/metro_tactile_yellow` 做旧盲道钉材质。没有改几何、实体、天气或 NAV 路径。

## 为什么不做轨道/列车

R244 只读审计确认：

- `func_tracktrain=0`、`path_track=0`；`track/train/rail/platform/station` 相关实体只有 6 盏 `platform_strip_light`、3 张 `platform_bench`、垃圾桶、报纸和 3 个无关 trailer。
- 4 组约 320 宽的空槽与 4 条长斜梯相连，是立体换乘/步道，不是可驾驶轨道沟。
- 第一人称画面里能看到钢轨状静态装饰，但没有可驱动的轨道实体。贸然加 `func_tracktrain` 会把玩家路线和 BOT 路径一起搅乱，因此否决。

## 改动

- 目标 brush：`15307, 15314, 16196, 16203, 17089, 17096, 17981, 17988`。
- 8 条下层水平黄线，顶面 `z=-666`、厚 6，位于四组站台内边缘。
- 每条 brush 的 5 个可见面改材质，共 **40 个面**；全图剩余 192 个旧黄线面（32 条上层/墙面黄线）未动。
- 材质：512×512、VTF 7.4、RGBA8888 + 9 级 mip；暗土黄底、较小圆点、局部磨平、脏污与细裂纹；VMT `LightmappedGeneric` + `$surfaceprop concrete`。
- 源文件与游戏 loose materials 同哈希；不新增模型、不新增实体、不新增 BSP 点实体。

## 数据

| 项目 | 改前 | 改后 |
|---|---|---|
| VMF | 5,577,248 B / `1A749B71...` | 5,576,949 B / `AF75A884...` |
| BSP | 24,196,891 B / `A838F8A0...` | 25,327,605 B / `37839969...` |
| 编译 raw BSP | — | 23,835,536 B / `91570619...` |
| 实体 | 712 | 708 |
| 静态道具 | 217 | 217 |
| PAK | 38 条 | 38 条（新 raw 37，补旧 DCT 1 条） |
| NAV | 2,717,964 B / `102CED20...` | 2,717,964 B / `F29AA5FB...` |

- 实体 712→708 只少 4 个旧 BSP 残留的 `r126_detail_bench/can/cup/paper`；当前 VMF 已不含这 4 个，重编译按当前 VMF 移除，不是本轮删除。
- 新 raw BSP PAK 缺 `stringtable_dictionary.dct`；合并改前 38 条 PAK 后补回，全部 `ZIP_STORED`，DCT 1 条。
- NAV 沿用改前 NAV，只同步头 `bsp_size=25,327,605`，**没有 `nav_generate`**。注意改前 NAV 头里的 `bsp_size` 是 `15,074,648`，而改前游戏 BSP 是 24,196,891，本身已是旧的不一致头；本轮只统一头，不代表 NAV 路径重建。

## 编译与安装

- VBSP / VVIS -fast / VRAD -hdr -final 全部 exit 0；无 leak、无 `bounds out of range`、无 `no visible sides`、无 fatal。
- 既有 `unknown light specifier type` 94 条，属于旧灯光参数噪声，不阻断载入；不是本轮新增。
- 正式 BSP 与游戏 `left4dead2/maps/metro_c2.bsp` 同哈希 `37839969...`；游戏 NAV 同哈希 `F29AA5FB...`。
- 临时相机 BSP/NAV、`r244_camera.nut` 已删除；正式文件已恢复。

## 证据

- `reports/r244_metro_c2_tactile.png`：1280×720 / 1,391,716 B；机位 `-3300,-160,-666`，`ang 15 0 0`；沿下层站台边缘向东看，画面可见连续黄色盲道长条、站台面、左侧轨槽/静态钢轨和尽头挡墙。**只覆盖 8 条中的 1 条长条，不是 8 条全景。**
- `reports/r244_metro_c2_default.png`：1280×720 / 1,441,442 B；正式默认出生 smoke，出生房地面/行李箱/队友正常。
- `reports/r244_metro_c2_camera_console.log`：6,333 B，Map 1、DCT 0、fatal 0、`console_bad=[]`、pass=true。
- `reports/r244_metro_c2_final_console.log`：7,852 B，Map 1、extents 0、DCT 0、fatal 0、`console_bad=[]`、`camera_script_remains=false`、pass=true。

## 资源与清理

- 编译开始 4,980 MB，结束 4,736 MB；测试后 4,572/16,011 MB；无 `left4dead2/vbsp/vvis/vrad` 残留。
- 删除 `metro_c2.prt` 2,679,744 B、`metro_c2.log` 96,920 B、坏 VTF 探针目录 699,766 B；备份 `D:\L4D2_Work\r244_metro_c2_tactile_20261201-075521` 保留。
- 回收站：C 17,491→17,556 文件 / 3,045,351,003→3,046,416,220 B；D 8,662→8,661 文件 / 5,241,897,863→5,241,897,734 B。`Clear-RecycleBin` 限时 60 秒任务超时，未清空；不宣称已清理。

## 局限

- 未做 BOT/NAV/战斗/换关回归；NAV 只同步头，未重建。
- 视觉只拍到 1 条长条，未覆盖 8 条；没有录 8–15 秒视频。
- 材质在暗场仍偏黄；当前做旧版比第一版收敛，但没有做 PBR/法线贴图。
- 用户尚未验收 R222–R244。

## 下一步

R245 先只读审计 **`metro_c1`** 是否有同类下层站台黄线；有则复用本材质做三张地铁图一致性，没有则转 **`island_c2`** 岸线/沙岸。R247 前做一次 15 图全量只读巡检；仍只做一张图一个高价值改动。

## 数据来源

`reports/r244_metro_c2_track_audit.json`、`r244_metro_c2_space_audit.json`、`r244_metro_c2_tactile_patch.json`、`r244_metro_c2_bsp_audit.json`、`r244_metro_c2_final_audit.json`、`r244_metro_c2_camera_capture.json`、`r244_metro_c2_final_smoke.json`、`r244_metro_c2_compile.log`、`r244_metro_c2_camera_console.log`、`r244_metro_c2_final_console.log`；材质 `reports/r244_metro_tactile_preview.png`；备份 `D:\L4D2_Work\r244_metro_c2_tactile_20261201-075521`。
