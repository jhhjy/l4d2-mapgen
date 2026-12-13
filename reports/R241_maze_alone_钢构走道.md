# R241 · maze_alone 钢构走道材质分层

## 结论（1 个改动 / 1 张证据 / 1 个下一步）

- **1 个改动**：`maze_alone` 西侧悬挑走道 + 南端 12 级钢梯的 45 个 `metal/metalwall003a` brush，按构件分层改为花纹钢板 / 灰钢栏杆 / 深铁立柱；不动几何、实体、NAV 节点。
- **1 张证据**：`reports/r241_maze_alone_steel_walkway.png`，1280×720，第一人称，走道踏板与楼梯已呈花纹钢板，立柱/扶手为深色钢构。
- **1 个下一步**：R242 优先审计 `metro_c3` 或 `skyscraper_c3` 的最弱项；`maze_alone` 的 `env_cubemap` 非致命警告列入已知项，后续单独做 cubemap 重建。

## 1. 目标选择

R229 已给 `maze_alone` 补了西侧悬挑走道、12 级钢梯、支撑柱和横梁，但走道板、踏步、栏杆仍是 `metal/metalwall003a`。该材质是浅灰竖纹压型钢板，在暖光下偏粉白，放大后像纸片/塑料，正是 R229 留下的“走道栏杆仍白/粉”未收口问题。R241 只做这一张图的这一处高价值视觉统一，不新增几何，避免影响 NAV 与内存。

## 2. 改动明细

| 构件 | 数量 | 旧材质 | 新材质 | 视觉作用 |
|---|---:|---|---|---|
| 走道板 + 12 级踏步 | 13 | `metal/metalwall003a` | `metal/metalfloor001a` | 菱形防滑花纹钢板，踩面有真实防滑纹 |
| 上/下横杆 + 楼梯扶手 | 14 | `metal/metalwall003a` | `metal/stairrail01_clean` | 灰色水平栏杆，替代粉白板条 |
| 走道立柱 + 楼梯立柱 + 底部支撑 | 18 | `metal/metalwall003a` | `metal/ironmetal01` | 深色锈铁，压住结构重心 |
| 合计 | **45** | `metal/metalwall003a` | 三种钢构 | 区域 45 个旧材质全部移除 |

区域为 `x 2060..2200 / y 1480..2080 / z -10..320`。改前区域 51 个 brush：5 `ironmetal01`、45 `metalwall003a`、1 `prodventa`；改后：23 `ironmetal01`（18 新增 + 5 原有）、14 `stairrail01_clean`、13 `metalfloor001a`、1 `prodventa`，`metalwall003a` 为 **0**。全图其余 83 个 `metalwall003a` 墙体未被波及。

VMF：`1,881,620 B / B42BFDCF…` → `1,881,818 B / C37F260E…`（只改 45 处材质字符串）。

## 3. 编译与两处关键修复

- 编译链路：`vbsp` → `vvis -fast` → `vrad -hdr -final`，VBSP/VVIS/VRAD 退出码全 0，无 leak；VRAD final 前 BSP `9,071,860 B`。
- **PAKFILE 修复**：VBSP 重编译会丢弃旧 PAKFILE；本轮从 R241 改前备份把 `2,379,050 B` 的 PAKFILE 移植回来，最终 PAKFILE 95 条 = 2 个 cubemap + 92 个 `sp_hdr_*.vhv` + `stringtable_dictionary.dct`。不移植会丢 DCT 与静态道具 HDR 顶点光照。
- **NAV 修复**：只改材质，几何/NAV 节点未变，因此不重跑 `nav_generate`。旧 NAV v16 头 `bsp_size` 实际是 `9,844,228`，已落后于旧 BSP `11,336,124`；本轮把它同步到新 BSP `11,364,143`，并校验 magic/version `0xFEEDFACE / 16.0`。NAV 仍为 `295,306 B / 85201B24…`。
- 最终 BSP `11,364,143 B / 48D09FC4…`，424 实体 / 92 静态道具；游戏 loose 副本同哈希。`maze_campaign.vpk` 当前不安装，maze 仍走 loose BSP，不碰 VPK。

## 4. 验证

| 项目 | 结果 | 来源 |
|---|---|---|
| VMF 区域改动 | 45 个 brush；13/14/18 分层 | `reports/r241_maze_alone_material_patch.json` |
| BSP 区域材质 | 51 brush；0 `metalwall003a`、13 `metalfloor001a`、14 `stairrail01_clean`、23 `ironmetal01`、1 `prodventa` | `reports/r241_maze_alone_final_audit.json` |
| BSP 结构 | 424 实体 / 92 静态道具；95 PAKFILE 条目；92 vhv；DCT 1 | 同上 |
| NAV | 295,306 B；`bsp_size=11,364,143`；v16 头合法 | 同上 |
| 编译 | VBSP/VVIS/VRAD 0；无 leak | `reports/r241_maze_alone_compile.log` |
| 终包 console | 7,698 B；`Map: maze_alone` 1；fatal 0；`missing stringtable dictionary` 0；camera 脚本残留 false | `reports/r241_maze_alone_final_console.log` / `.json` |
| 实拍 | 1280×720；`pos 2140 2040 323.71`；`ang 45 -90`；新钢构可见 | `reports/r241_maze_alone_steel_walkway.png` |

## 5. 取证踩坑（已解决，后续不要重复）

- `SetAngles(QAngle)` 只改服务器实体角，客户端视角仍是出生视角；必须 `SnapEyeAngles(QAngle(...))`。第一次用 `Vector` 直接报 `QAngle argument expected`。
- `AddFlag(32)` 在 L4D2 player scope 不存在；不要用 FL_GODMODE。可每 tick `SetHealth(100)` + `SetVelocity(0)` 维持，但 `2380,1450,274` 仍会死亡，已放弃该机位。
- `SetOrigin` 设的是脚底原点；`cl_showpos` 的 `pos` 是眼位，约 `+64`。最终机位脚底 `264`，眼位 `323.71`。
- 相机机位 `2140,2040,264`、yaw 270（客户端显示 -90）朝南，pitch 45 才能看到走道板与楼梯；yaw 180 会看西侧空地。
- 临时 `logic_script` 只通过 staging VMF 的 ENTITIES lump 注入；截图后已从游戏 BSP 移除，正式 BSP 再无 `r241_camera`。

## 6. 已知限制

- console 有 1 条 `env_cubemap used on world geometry without rebuilding map. . ignoring: metal/metalfloor001a`。这不是加载失败；原因是新材质未重新烘 cubemap。R241 保留旧 cubemap，不把这条当成已修复。后续可单独做 `buildcubemaps`。
- `Invalid counterterrorist spawnpoint` 是地图既有噪声，不影响本地 coop smoke。
- 画面偏暗：新钢板/深铁本身反射率低，且该区域是暖光/夜景照明；未为了截图好看去改光照。
- 未做 BOT/NAV/战斗/换关回归；只做材质与载入 smoke。NAV 未重生成，仅同步头。

## 7. 15 图覆盖

见 `reports/r241_15map_coverage.md`。本轮 `maze_alone` 为实质改动；`metro_c2`、`skyscraper_c1` 只读审计；15/15 已建。R232 基线 74/75 项 `all_pass=false`，下一次全图巡检仍排 R247 前。

数据来源：`reports/r241_maze_alone_material_patch.json`、`reports/r241_maze_alone_final_audit.json`、`reports/r241_maze_alone_camera_capture.json`、`reports/r241_maze_alone_compile.log`、`reports/r241_maze_alone_final_console.log`、`reports/r241_maze_alone_final_console.json`、`reports/r241_15map_coverage.md`、`reports/R232_allmaps_audit.json`；备份 `D:\L4D2_Work\r241_maze_alone_steel_20261201-052612`。
