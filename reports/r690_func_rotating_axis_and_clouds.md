# R690：`func_rotating` 轴向实机纠偏、skyisle 云海修复与 maze 回归验证

- 日期：2026-12-30
- 范围：`maze` 三图、`skyisle` 三图重建与 NAV 重烘；`city/highrise` 钟楼指针源码修复；只读学习线 `r690_study_func_rotating_skyisle.md`
- 最终结论：maze 三图与 skyisle 三图重建/NAV/静态审计/实机旋转探针/6 关 console 复测/VPK 重打/正式包更新全部 PASS；本地提交，不推送。

## 1. 关键纠偏：`func_rotating` 默认轴是 yaw（水平旋转）

R689 依据本机源码枚举名把 maze 刀盘写成 `spawnflags 69 = 1 | 4(Z_AXIS) | 64`，并认为 `1` 默认轴会竖直翻滚。R690 用实机基线探针推翻了这个结论：

- `R659` 旧 `skyisle`（`spawnflags 1`，未补 64）：三层云海 2 秒采样 `GetAngles` 只有 yaw 变化（+0.44/+0.60/+0.36°），证明**只设 Start ON(1) 时默认轴就是绕竖直轴 yaw 水平旋转**。
- `R689` `maze_c3` 输出（`spawnflags 69`）：两个刀盘 2 秒采样仅 roll 变化（+162.666/+160.001°），pitch/yaw=0，即绕水平轴竖直翻滚，是 R689 的回归。
- 源码对应：`game/server/bmodels.cpp` 默认 `m_vecMoveAng=QAngle(0,1,0)`；位 4 写 `QAngle(0,0,1)`（roll）；位 8 写 `QAngle(1,0,0)`；`CFuncRotating` 的 `maxspeed` 会取 `fabs`，负速度不反向，反向必须用位 2（Reverse Direction）。

**定案**：水平旋转的视觉/机关件统一用 `65 = Start ON(1) | Not Solid(64)`（不设位 4/8）；需要反向的层写 `67 = 1 | 2 | 64`，`maxspeed` 永远写正数。

| 用途 | 旧值 | 新值 | 实测/说明 |
|---|---|---|---|
| maze_c3 两刀盘 | `69`（roll 翻滚） | `65`，`maxspeed 80` | 2/2 实测 yaw +162.666°/+160.001° 每 2s |
| skyisle 首层云海 | `1`，`maxspeed -0.22` | `67`，`maxspeed 0.22` | 实测 yaw -0.4473° 每 2s（反向生效） |
| skyisle 二层/三层云海 | `1`，`maxspeed 0.30/0.18` | `65`，`0.30/0.18` | 实测 yaw +0.610°/+0.360° 每 2s |
| city 钟楼指针（默认未产出） | `maxrotation 60/start 1/flags 1`，无 origin | `maxspeed 60/flags 65`，补 `origin` | 源码预防；city/highrise 当前默认产出 0 个 func_rotating |

## 2. 源码修改（均带中文注释）

- `tool/make_maze_alone.py`：`maze_blade_*` 的 `spawnflags 69→65`，保持 `maxspeed 80`，注释记录实机纠偏。
- `tool/gen_skyisle.mjs`：
  - 云板由正方形改为 24 边形圆盘，外接半径三层分别 5050 / 5150 / 5150，任意旋转角都不越出 ±5200 天空盒（原正方形半宽 4800/5000 旋转后角半径 6788/7071，约 8 秒即出界）；
  - `maxspeed` 取绝对值，首层用 `67` 追加反向位，三层补 `64 Not Solid`；
  - 三层 origin z 维持 -480/-1400/-2300、-320/-1140/-2180、-600/-1620/-2460（随关卡 cloudDz）。
- `tool/lib/clouds.mjs`：同样改为速度取绝对值 + 反向位 2 + `65/67`（`Start ON | Not Solid`）；`addCloudLayers()` 默认关闭（`opt.clouds=false`），其半宽旋转包络夹紧留作后续启用 `--clouds` 时的专项。
- `tool/coord2map.mjs`：钟楼指针补显式 `origin`（brushEntity 不会自动补 origin，否则绕世界原点公转）、删除无效 `maxrotation/start` 改 `maxspeed 60`、`spawnflags 65`。
- `tool/nav_generate_map.ps1`：启动前把 `left4dead2/missions/navgen_*.txt` 历史残留统一归档到 `_navgen_loading_archive/stale_<stamp>`，防止中断后残留任务文件污染下一次加载。

## 3. 构建、静态审计与 NAV

- 重建：`maze` c1-c3 与 `skyisle` c1-c3 全部 `BUILD_EXIT=0`；NAV 重烘 6/6 `NAVGEN_EXIT=0`，`navgen_r690_all.exit=ALL_OK`。
- 静态审计 `static_audit_r690.json`：`ALL_OK True`，`ISSUES 0`。
  - maze：`func_rotating` 仅 c3 有 2 个刀盘，flags=65、maxspeed=80、origin z=0；`func_brush` solidity=1、`trigger_hurt` spawnflags=1 不回归；c1/c2 0 个。
  - skyisle：三图各 3 个云海实体，flags 按高度为 `65/65/67`（最浅层首层反向），VMF 每个云盘 solid 面数=26（24 侧+顶+底，确认 24 边形）；与 R659 基线相比 origin 与速度绝对值一致。
  - NAV 全部 `bsp_size_match=True`：

| 地图 | VMF B | BSP B | NAV B | NAV 区域数 | 连通分量 | 主分量 | 主分量占比 |
|---|---:|---:|---:|---:|---:|---:|---:|
| maze_c1 | 2,149,993 | 18,819,932 | 290,272 | 495 | 9 | 478 | 96.57% |
| maze_c2 | 2,941,650 | 17,845,432 | 433,571 | 683 | 11 | 664 | 97.22% |
| maze_c3 | 4,922,894 | 27,594,164 | 205,409 | 484 | 12 | 459 | 94.83% |
| skyisle_c1 | 377,391 | 5,275,836 | 2,786,928 | 1,651 | 24 | 894 | 54.15% |
| skyisle_c2 | 377,728 | 5,467,616 | 2,786,968 | 1,651 | 24 | 894 | 54.15% |
| skyisle_c3 | 377,151 | 5,145,884 | 2,821,679 | 1,710 | 24 | 951 | 55.61% |

- skyisle 连通分布与 R659 旧 NAV 对比：c1 旧 22 分量/前五 894,449,154,25,20 → 新 24 分量/前五不变；c3 旧 20 分量/前五 951,451,175,25,21 → 新 24 分量/前五不变；c2 旧 NAV 出现 3,497 区/1,853 主分量（重复切片异常），新烘为标准 1,651 区并与 c1 同构。多出的 1-2 个极小分量来自圆盘边缘 NAV 采样，非主岛退化。

## 4. 实机旋转探针（只读注入 logic_script，不改正式 BSP）

探针每图 5 次×2 秒采样 `GetAngles/GetOrigin`，JSON `logs/fixed_rotation_*_r690.json`，全部 `ok=true / axis_ok=true / script_errors=[] / console_bad=[]`：

| 地图 | 实体数 | 实测主导轴 | 每 2s 变化（按 origin 从低到高） |
|---|---:|---|---|
| maze_c3 | 2 | yaw | +162.666° / +160.001°（刀盘 origin 1280,512,0 与 2560,3328,0） |
| skyisle_c1 | 3 | yaw | -0.4473°（-480 首层反向），+0.610°（-1400），+0.360°（-2300） |
| skyisle_c2 | 3 | yaw | -0.4473°（-320），+0.610°（-1140），+0.360°（-2180） |
| skyisle_c3 | 3 | yaw | -0.4473°（-600），+0.610°（-1620），+0.360°（-2460） |

- 说明：所有实体 pitch=roll=0，只有 yaw 变化；首层负 yaw 证明反向位 2 生效。探针结束后已归档临时 `_r690_*` BSP/NAV 与 nut 脚本，无残留进程。

## 5. 六关 console 回归、截图与异常排查

- 成品 VPK 重打后，用 `run_console_retest_r690.py` 逐图启动 6 关，预检/后检均要求 `Missing Hiding Spot=0`、`Corrupt navigation=0`、致命报错 0、窗口存活、截图 1280×720 且画面非白屏。
- 最终结果 `console_retest_r690.json`：`all_pass=true`，6/6 全 PASS，`residual_process=[]`，`addons_held=13 / addons_restored=13`；截图 6 张均 1280×720，拼板 `_r690_work/preview_r690_console_sheet.jpg` 已目检正常。
- **R690 排查插曲（已根治）**：首轮测试 maze_c1 截图出现 524×218 白底弹窗「Exceeded limit of number of vpk files supported (512)!」；旧版判定只看 console 关键字漏掉了该行。定位为 R690 早先被强杀的那次 navgen 遗留了 `left4dead2/missions/navgen_maze_c1.txt`（重复的任务/加载资源触发引擎 VPK 句柄上限）。处理：
  1. 把残留任务文件移入归档（`_r690_work/logs/archive_game_mission/navgen_maze_c1.txt`）；
  2. 测试器追加 `"Exceeded limit of number of vpk files"` 致命模式，并对抓图校验 1280×720 与非纯白方差；
  3. 用旧 R689 VPK 与新 VPK 分别复现 maze_c1 弹窗、移走残留后即通过；随后重跑完整 6 关全 PASS；
  4. `nav_generate_map.ps1` 增加启动前归档历史 `navgen_*.txt`，避免再次被中断污染。
- 截图均通过 `capture-game.ps1` 抓窗口留存，未使用游戏内 screenshot（不污染 Steam 截图目录）。

## 6. VPK 重打与正式包

基线：maze 以 R689 正式包（SHA `a89922bf...f579711`，21 条）为基线，skyisle 以 R659 正式包（SHA `045028d7...922ca0`，28 条）为基线；逐条解出/校验 CRC，仅替换 6 个 `maps/*.bsp|nav`，其余条目逐字节一致（maze 15 条、skyisle 22 条），无新增材质，打包后全条目 CRC 与替换件逐字节校验 issues=[]。

| 正式包 | 旧字节 | 新字节 | 新 SHA256 | 条目 |
|---|---:|---:|---|---:|
| maze_campaign.vpk | 100,148,173（R689） | 100,147,603 | `4f04b83215fc94444fbf54392246606c80f36e730331aa33ee0cdea260461c37` | 21 |
| skyisle_campaign.vpk | 22,237,814（R659） | 27,801,261 | `6cc379e06f5f3b753ea30e67e3b4ae835541cdddf97a034af6182d45be79ad60` | 28 |

- `final_packages/` 已替换两包，并更新 `SHA256SUMS.txt` 与 `README.md`（保留其他 7 套不变）；旧包/README/校验清单备份在 `_r690_work/original/`。

## 7. 只读学习线

- 产出：`reports/r690_study_func_rotating_skyisle.md`、`reports/r690_study_func_rotating_skyisle_sources.json`（S01-S29）。
- 采纳：负 maxspeed 被 `fabs` 吞掉（须反向位 2）；缺 64 导致实体碰撞（必须 Not Solid）；正方形云板旋转角半径 6788/7071 超出天空盒 ±5200；city 钟楼缺 origin、maxrotation/start 无效键。
- 纠正：学习线依据枚举名推断“默认轴 Y=竖直翻滚、69 才能水平转”，与实机基线/修复探针矛盾，按实机证据改用 65/67 默认 yaw。学习线还认为 `prismEntity` 只支持三点顶底不能做多边形，实测 VMF 输出每个云盘 26 个面（24 侧+顶+底），多边形圆盘可行。

## 8. 已知边界与后续

- `city/highrise` 当前默认生成 0 个 `func_rotating`，钟楼指针 `origin/maxspeed` 修复为源码预防，未做 runtime 触发验证；后续若开启 `opt.clockHands` 需先确认指针几何可见位置。
- `tool/lib/clouds.mjs` 的 `--clouds` 动态云层默认关闭；本轮修复了其 Not Solid/反向位，但云板半宽超出外包壳旋转包络的问题未改，启用该开关前需夹紧尺寸。
- skyisle 云海 24 边形圆盘通过旋转探针与静态审计确认轴、速度方向、Not Solid 与 24 面几何；console 实拍机位位于出生安全屋附近未正对云海，云盘外观最终以探针+静态为准，可后续自由取景补拍。
- 本地提交：提交本报告的源码改动与报告/学习记录/统计文件，不 push。