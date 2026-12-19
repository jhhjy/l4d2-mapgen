# R571f 城市三图同步：北/东立面玻璃围护修复 + city_c1/c2 重建

日期：2026-12-19　状态：city_c1/c2/c3 三张城市图均已用 R571 真立面重建、编译、NAV 对齐并部署；未 push。

## 1. 本轮发现与裁定

| 来源 | 内容 |
| --- | --- |
| 实拍目检 | `R571e1`（city_c3 东侧高位 `sky_aerial_east`）显示主塔朝东上半段仍是一整块米灰实体墙，与“四面玻璃幕墙”不符。 |
| 主代理裁定 | 根因在 `buildRooftop` 的维保楼梯围护：`addBox(-784,776,Z0,784,784,Z3,wallMats)`（北外缘）与 `addBox(776,-784,Z0,784,784,Z3,wallMats)`（东外缘）是 z 1152–2220、宽 1568 的整面世界实墙，正好盖住 R571 北/东玻璃幕墙。将两面外缘改为与幕墙同材质的透明玻璃世界刷（顶/底 NODRAW，`uv=GLASS_UP.uv=0.5625`，保留密封/防坠），P1 西端仍保留实墙；不改刷数、不改碰撞。 |
| 玻璃反射调档 | `make_r571_glass.py`：`$envmaptint` 由 `[0.55 0.65 0.78]` 收至 `[0.34 0.43 0.55]`，`$envmapcontrast` 0.55→0.75，新增 `$envmapsaturation 0.65`，避免掠射角反射把玻璃洗成浅色块；VTF alpha 仍为均值 87.2、flags=EIGHTBITALPHA。 |

## 2. 三图重建结果

| 图 | seed | VMF 刷审计 | 编译 BSP | NAV 文件 | NAV 面积/连通块/主连通率/outside |
| --- | --- | --- | --- | --- | --- |
| city_c1 | 2001 | solids 7686 / dupPlanes 0 / boundsOut 0 | 36,684,152 B | 15,265,575 B | 7885 / 62 / **98.03%** / 155 |
| city_c2 | 2002 | solids 7546 / dupPlanes 0 / boundsOut 0 | 35,561,456 B | 14,833,245 B | 7822 / 66 / **98.20%** / 141 |
| city_c3 | 3004 | solids 7526 / dupPlanes 0 / boundsOut 0 | 35,598,228 B | 14,423,862 B | 7964 / 66 / **98.28%** / 137 |

- 三图均含：R571 真立面（`buildRealFacade`）+ 5 栋配景高层（最高 topZ 3597）+ 30 件广场家具 + 4 暖灯；塔心均为 (-3404.409,-3370)，gz=483。
- city_c1/c2 的 NAV 均经 `_r571_c1/_r571_c2` 夹具 BSP → `r511_navharness_run.ps1 -Dedicated -KeepLoose` 游戏内生成（c1 NAV_READY 74.3s、NAV_BYTES 15,265,575；c2 NAV_READY 日志见 `_r571_c2/navharness_run.log`），再经 `r512_nav_patch_bspsize.mjs` 把 bsp_size 对齐最终 BSP（静态几何未变，只改实体/光照/材质，NAV 有效）。
- 游戏目录已部署干净最终文件：`sgmb_city_c1.bsp 36,684,152 / .nav 15,265,575`、`sgmb_city_c2.bsp 35,561,456 / .nav 14,833,245`、`sgmb_city_c3.bsp 35,598,228 / .nav 14,423,862`。

## 3. 实拍证据

- city_c3：`_r571_c3/shots/facade5` 5 站（`sky_sw_hero / sky_south_hero / glass_f8_w / glass_bridge_in / sky_aerial_east`）全 ok；`preview/contact_facade5.jpg` 目检：东侧上半段现在整面为蓝灰玻璃，可见铝分格与内部维保楼梯斜段；南/西玻璃带与廊桥无回归。
- city_c1：`_r571_c1/shots/glass3` 4 站全 ok（hero/south/glass_f8_w/bridge_in，`preview/contact_glass3_c1.jpg`）；`shots/east` 东侧高位 1 站 ok（亮度 143.1）。
- city_c2：`_r571_c2/shots/glass3` 4 站全 ok（`preview/contact_glass3_c2.jpg`）；`shots/east` 东侧高位 1 站 ok（亮度 116.6）。
- c1/c2 东侧预览合图：`_r571_c1/preview/contact_east_c1c2.jpg`，两图东立面均已统一为蓝灰玻璃幕墙。
- 注意：c1/c2 首轮直接对最终 BSP 调用 `r526_shoot36.ps1` 未注入相机链，出现 4 张出生点第一人称废片；已按 `mk_chain36.py --markers` → `r512_nav_patch_bspsize.mjs` → 覆盖 `sgmb_city_c*` → 拍摄 → 恢复干净最终 BSP/NAV 的标准流程重拍，contact 为有效成片。

## 4. 仍未完成

- 216 全量实拍与 `r564_city_probe.py` 的 P10b/X3/P11（需 `--nav-polys` 与完整电梯实拍序列）尚未复跑。
- qprobe/navtool 的 `_r526` 目录仍缺失，`gate.ps1` 屋顶平证维持 UNKNOWN。
- 其余非 city 类地图（metro/island/wheat/maze）无 T1 塔楼，不涉及 R571 立面；安全门 R572 热修保持生效。
- Github 未 push（按约定 R564 精修全部完成后再统一上传）。