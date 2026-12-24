# R621 迷宫类轮廓蒙版（L / 十字 / 回字）与三关曝光收口

- 日期：2026-12-25 凌晨
- 范围：`tool/make_maze_alone.py`（轮廓蒙版/封边/固定点位吸附/主题材质与灯光修正）、`tool/build_type_campaign.ps1`（三关形状绑定与无 BOM 写盘）；`maze_c1 / maze_c2 / maze_c3` 三关全链验证
- 基线：R620（本地 commit `809934e`，未 push）
- 结论：三关从 15×15 满方图改为 **L 形 / 十字形 / 回字形** 轮廓，有效格分别为 **176 / 161 / 177（共 225 格）**，切掉 **21.78% / 28.44% / 21.33%** 无效格，全部落在 20%~35% 验收带内；独立离线路线审计三关 `pass=true`（单连通、主路连续且起于出生止于出口、油桶均在有效格且距主路 6/10/10、10/10/8、16/14/10 步、障碍均在主路）；三关独立 NAV 主连通 **100% / 100% / 100%**（areas 444 / 633 / 464，comps 均为 1、outside 均为 0）；三关各 **66/66** 实拍、判废 0，18 张拼板全部 Read 目检；正式门禁三关均为 **85/100**（结构化扣分项为独立生成器固有材质种类/家族/屋面字段，非形状蒙版回归）；本地提交（不 push）。数字来源见第 3、4 节。

## 一、目标与根因

- 用户 2026-12-23 要求：「所有图都只有方形，实际上有部分根本利用不到，可以合理规划一下地图形状。」R617/R619 已规划迷宫类为 R621 重点。
- 既有 `make_maze_alone.py` 把 15×15=225 格全部铺成可玩房间、走廊、广场、道具与装饰，占满 3840×3840 包围盒，轮廓永远为正方形；玩家实际任务主路只走中央与近邻若干格，四角/两角大量格只增加外轮廓与无效绕行空间，缺少 L / 十字 / 回字这类一眼可辨的建筑平面。
- 本轮同时暴露并修复三关首轮实拍问题：c1 城市主题地面/墙/钢构反照率过高叠加高亮灯导致大面积过曝；c2 洞窟 BRANCH 站纯红滑墙灯+地刺灯叠加整面饱和红；c3 机关 BRANCH 支路暗金属吞灯导致黑场。均按「先量测材质/定位光源，再做主题专属收敛」处理，未牺牲其他主题。

## 二、代码改动（两文件均带中文注释）

### 1. `tool/make_maze_alone.py`（+485 / -79 量级，核心如下）

- **轮廓蒙版**：新增 `MAZE_SHAPE` 环境变量（`square` 默认，兼容旧回归；`l / l-shape / cross / plus / 十字 / ring / 回 / 回字` 别名），由 `ACTIVE_CELLS` 统一裁决有效格：
  - `l`：底边 8 行 + 右侧 8 列，切掉左上 7×7=**49 格**；中央 5×5 大厅整体平移到两臂交叠区 `_HALL_I0=N-8`，保证大厅/台地/中轴均在轮廓内；
  - `cross`：横竖各 7 格宽带，切掉四角 4×4×4=**64 格**，大厅留在中央交叉区；
  - `ring`：外圈 3 格环带 + 中央 5×5 大厅 + 四条 1 格宽连接颈，切掉环带与核心之间的 **48 个角袋**；环带广场改为四段 3 格宽环带专属布置；强制打开中轴列，使出生→出口主路穿中央大厅台地（实测避免绕外环、pathCells 从 29 回落到 19）；回字中央台地贴左墙 `_HALL_I0`。
- **生成链全面受蒙版约束**：DFS 起点改 `(_mid0,0)` 且只走有效格，硬校验 DFS 覆盖全部有效格；额外回路、广场裁剪、岩室/庭院、主路/任务路径、垂直台地/楼梯、跨街梁、固定道具/车辆/灯/地刺/刀盘/节奏地刺/单向闸门/警报按钮/Tank-Witch 刷怪点/手动刷怪点/油桶均只在 `ACTIVE_CELLS` 内生成或先吸附到最近有效格（`_active_cell_nearest / _active_point_near`）；蒙版外不生成任何内部房间、道具或装饰。
- **轮廓封边墙**：新增 `_mask_row_runs / _merge_x_intervals / _split_gate_x`，南北外墙只在蒙版顶/底行有效段砌筑并保留原有门洞宽度；其余每个有效格朝图外或非有效格的边，按 24u 厚常规墙体+墙裙+压顶封闭，外圈背景地面仍作安全垫层但不含可玩内容。
- **侧车统计**：新增 `SHAPE_META`（name/label/gridN/total/active/removed/coverage/removedPercent/footprintAreaU2/bboxAreaU2/hall/maskRows），并写 `.gen.stats.json`（含 cells/quest/detail），供构建器搬运与门禁/报告读取。
- **c1 城市材质与灯光收口**：用 `srctools` 直接读取游戏 `pak01_dir.vpk` 的 VTF 并解码实测基础亮度，确认原 `concrete_floor_01`（均值 131）、`metalwall003a`（163）、`cinderwall03b`（193）反照率过高；城市主题改为 `floor=concrete/concretefloor008a`（93）、`wall=concrete/cinderwall02`、`wall_w=concrete/sewer_concretewall02a`（73）、`wall_e=concrete/concretewall040a`、`support=metal/metalwall035a`（88）、`accent=metal/prodventa`（123）；灯光 `main/fill/ambient/ambient2` 从 260 档降至 `255 205 145 120` / `115 140 185 105` / `85 100 135 100` / `45 55 78 52`；删除中央台地上方三盏 900 强度冷白顶灯；喘息平台去掉地面信标、顶灯 420→260；仅城市主题变化。
- **c2 洞窟专属收敛**：滑墙灯 `255 30 20 420 / dist700` → `255 90 45 100 / dist460`；地刺灯 `255 40 20 220 / dist420` → `255 85 40 75 / dist300`；机关与其他主题保持原值。
- **c3 机关专属补光**：每个油桶增加 `(gx,gy,88)` 局部暖色信标 `_light="255 170 95 200" _distance="460"`，既照亮暗金属支路也作为取油提示；其他主题不变。

### 2. `tool/build_type_campaign.ps1`（16 行变更）

- maze 三关新增 `$shapes = @('l','cross','ring')` 与 `MAZE_SHAPE` 环境变量设置/恢复；c1→`l`、c2→`cross`、c3→`ring`。
- 将生成器产出的 `maze_cN.gen.stats.json` 一并搬入 `Out`，供门禁/统计直接读取。
- 修正 VMF 写盘：`Set-Content -Encoding utf8`（WinPS5 会写 BOM，实测 vbsp 遇 BOM 会停在 Loading VMF 空转）改为 `[IO.File]::WriteAllText(... UTF8Encoding($false))`，PS5/PS7 均无 BOM。

## 三、轮廓与逻辑审计

数字来源：`D:\L4D2_Work\_r621_work\gen\maze_cN.gen.stats.json`、`logs\route_audit_r621.json`（独立脚本 `verify_route_r621.py`，直接解析 VMF/route/stats）、`reports\r621_maze_shape_mask_stats.json`。

| 项 | maze_c1（L） | maze_c2（十字） | maze_c3（回字） |
|---|---|---|---|
| 总格 / 有效格 | 225 / **176** | 225 / **161** | 225 / **177** |
| 切掉格数 / 比例 | 49 / **21.78%** | 64 / **28.44%** | 48 / **21.33%** |
| 覆盖率 | 78.22% | 71.56% | 78.67% |
| footprint / bbox (u²) | 11,534,336 / 14,745,600 | 10,551,296 / 14,745,600 | 11,599,872 / 14,745,600 |
| 广场 / 庭院数 | 2 / 6 | 3 / 3 | 4 / 5 |
| 垂直台地格 / 机关 | true / 9 格 | true / 9 格 | true / 9 格 |
| 主路 pathCells | 21 | 25 | 19 |
| 纯 BFS 最短格数 | 17 | 21 | 15 |
| 单连通 / 可达格 | true / 176 | true / 161 | true / 177 |
| 主路全在有效格 / 连续 / 起止正确 | true / true / true | true / true / true | true / true / true |
| 三油桶距主路（步） | 6 / 10 / 10 | 10 / 10 / 8 | 16 / 14 / 10 |
| 两路障均在主路 | true / true | true / true | true / true |
| 独立审计 `pass` | **true** | **true** | **true** |

- 轮廓示意（`maskRows` 高位在上，`#` 有效）：c1 为左上 7×7 缺角的大 L；c2 为四角各 4×4 缺口的十字；c3 为 3 格外环 + 四颈 + 中央 5×5 大厅的回字。
- 解读：三关切掉的都是 21.3%~28.4% 外围无效格，未切主路/台地/油桶/障碍格；回字主路被强约束穿中轴大厅，保留垂直台地玩法；油桶支路 6~16 步可达，不会有油桶被封在轮廓外。

## 四、三关全链结果（最终版）

数字来源：`D:\L4D2_Work\_r621_work\{gen\maze_cN.{vmf,bsp,nav,gen.stats.json}, logs\nav_gate_r621.json, logs\gate_r621_cN.json, shots\maze_cN\key66\run_wide.json}`；汇总 `reports\r621_maze_shape_mask_stats.json`。

| 项 | maze_c1 | maze_c2 | maze_c3 |
|---|---|---|---|
| 主题 / 轮廓 | city / L | cave / 十字 | mechanism / 回字 |
| seed | 20261129 | 20261146 | 20261163 |
| VMF 大小 (B) | 2,071,223 | 2,826,476 | 4,836,707 |
| VMF SHA256（前 12…后 8） | `97228D1C2732…E5C17D14` | `0890C1BFD639…A1636B57` | `EBD548568791…42B7D7D8` |
| 正式 BSP (B) | **15,099,716** | **15,515,568** | **25,297,324** |
| BSP SHA256（前 12…后 8） | `4DE5EA3DA316…73A4F3F8` | `60304C7D57A2…851513FF` | `F4811B3CC60A…E9F5BE74` |
| NAV (B) / SHA256 前 12 | 137,836 / `6B710BB543AD` | 195,433 / `9AD2824A537B` | 108,758 / `D111A94CFC45` |
| 独立 NAV areas / comps / outside | 444 / 1 / 0 | 633 / 1 / 0 | 464 / 1 / 0 |
| 独立 NAV 主连通（判定线≥95%） | **100.00%** | **100.00%** | **100.00%** |
| 材质主导（≤45%） | 40.60% `concretefloor008a` PASS | 43.46% `blendrockcavewall` PASS | 26.31% `metalfloor001a` PASS |
| 材质前三（≤75%） | 89.04% NOT_MET | 89.66% NOT_MET | 69.23% PASS |
| 材质种数（≥18） | 9 NOT_MET | 9 NOT_MET | 8 NOT_MET |
| corridor repeat 相邻 / 最大组 | 4.50% / 0.11% PASS | 1.83% / 0.10% PASS | 5.29% / 0.07% PASS |
| brush_luma 零 / 面均亮 / 面数 | 4.3% / 120.4 / 7,610 PASS | 5.1% / 107.8 / 9,153 PASS | 5.8% / 113.4 / 15,227 PASS |
| numportals（≤32768） | 6,199 PASS | 9,097 PASS | 10,744 PASS |
| 门禁 `gate_r621_cN.json` | **85/100**（13 PASS/4 NOT_MET/3 UNKNOWN/1 INFO） | **85/100**（同口径） | **85/100**（14 PASS/3 NOT_MET/3 UNKNOWN/1 INFO） |
| 实拍 `run_wide` | 66/66 ok，判废 0 | 66/66 ok，判废 0 | 66/66 ok，判废 0 |
| 官方过曝 worst（≤25%） | 15.08% PASS | 0.80% PASS | 4.88% PASS |
| 官方暗片 / 最暗 mean（≥40） | 0/66 / 52.40 PASS | 0/66 / 46.72 PASS | 0/66 / 53.81 PASS |
| 整组 mean | 96.27 | 74.28 | 80.30 |
| determinism.golden | match=3 mismatch=0 | match=3 mismatch=0 | match=3 mismatch=0 |
| vbsp dup/bounds/notloaded | 0/0/0 PASS | 0/0/0 PASS | 0/0/0 PASS |

- 编译链：三关均经 `build_type_campaign.ps1` 生成→vbsp→vvis→vrad→NAV 补丁写盘；正式 BSP 与拍摄用注入相机 BSP 分离，三次实拍日志均 `FORMAL_BSP_UNCHANGED=True`，正式 BSP SHA 与实拍/门禁对应同一产物。
- 独立 NAV：三关 `logs\nav_gate_r621.json` 均 `pass=true`、`components=1`、`main_share=1.0`、`outside_main=0`；`patched\maze_cN.nav` 与 `gen\maze_cN.nav` 同步。
- 门禁口径说明：门禁仍读取统一的 21 项；本生成器为独立 Python 脚本，不产出 coord2map 的 `brushAudit/fogend/farz/door` sidecar 字段，故 `geometry.door_clear`、`fog.*`、`gen.brush_planes_unique` 三项为 UNKNOWN；`visual.family_ok`（仅 structure 1 类）与 `visual.roof_form`（室内迷宫无屋脊/坡面）是统一城市/建筑指标在纯室内迷宫上的固有项，本轮不伪造字段；c3 因材质前三已达标，NOT_MET 少一项。**主代理裁定**：以形状/逻辑/NAV/实拍硬指标及独立审计为本轮验收核心，不将上述结构项伪装成 PASS，85/100 如实披露。

## 五、实拍与目检

- 实拍工具：`D:\L4D2_Work\_r621_work\shoot_r621_one.ps1`，每关 11 个关键站（ENTRY/GATE1/PLAZA_A/HALL_A/DECK/HALL_B/PLAZA_B/CONCAVE/BRANCH/EXIT/PATH_TURN）×6 向=66 机位；计划 `plans\maze_cN_plan66.json`，拼板 `make_preview_r621.py`。
- c1 地面为暗褐/灰色混凝土、墙砖与锈蚀暗钢分区清楚，仰拍大面不再发白；GATE1 入口/保安室可读，PLAZA_A/HALL_A 柱网石砖与室内陈设正常，DECK/HALL_B 纸屑与暖光细节可读，BRANCH/EXIT 蓝门、油桶与暗墙可辨，PATH_TURN 六向无黑屏，上向仍有局部高光但官方 worst 15.08% PASS。
- c2 洞穴岩壁/地面/石笋与木栈道纹理清晰；ENTRY/GATE1/PLAZA_A/HALL_A/DECK/PLAZA_B/CONCAVE 六拼板曝光正常无白化；BRANCH 六个方向由首轮整面饱和纯红收敛为暖橙岩壁+深木栈道，地面、油桶、出口双门与暗处细节均可读，官方 worst 仅 0.80%，**残留观感**：BRANCH 暖橙红灯氛围仍偏重（非过曝/非无信息），列为后续可选审美微调。
- c3 机关金属格栅地面、黄黑警示条、粉白瓦楞板与暗锈金属柱分区清晰；ENTRY/GATE1 走廊纵深与黄黑闸板可读，PLAZA_A/HALL_A 货架/金属墙/黄色顶格无死黑，DECK/HALL_B/PLAZA_B/CONCAVE 台阶、平台、管道与警示条正常；BRANCH 六个方向由首轮黑场（mean 8.4~22.7）恢复为暖金局部光，油桶红色模型在 BRANCH 下向与出口站清晰可见；PATH_TURN 与 EXIT 六向无黑洞，官方 worst 4.88%、最暗 53.81 PASS。
- 三关共 **18 张拼板**（`preview\maze_cN\key66\s1..s6.jpg`）均由主代理逐张 `Read` 目检；无黑屏、白线框、漏天、穿模或整面不可读过曝。
- 首轮失败尝试（c2 三张整面饱和红、c3 四张黑场）的 66×2 图、旧拼板与日志已完整归档到 `D:\L4D2_Work\_archive_pre_r621\r621_c2c3_attempt1\`，未删除、未作为最终证据。

## 六、证据、清理与工作区

- 最终证据：`D:\L4D2_Work\_r621_work\gen\maze_cN.{vmf,bsp,nav,raw.nav,route.json,gen.stats.json,log,prt}`、`logs\{route_audit_r621.json,nav_gate_r621.json,gate_r621_cN.json,gate_r621_cN.log,build_maze_r621f.log,build_maze_r621g.log,shoot_wrap_c1f.log,shoot_wrap_c2.log,shoot_wrap_c3.log}`、`shots\maze_cN\key66\`（66 PNG + `run_wide.json`）、`preview\maze_cN\key66\`（6 JPG）。
- 归档（`Move-Item`，未删除）：`_r621_work\gen\*.vmf.bak*` 移至 `_archive_pre_r621\r621_vmf_backups\`；构建副产物 `repo\reports\r148_campaign_maze.json` 移至 `_r621_work\logs\r148_campaign_maze_r621g.json`，仓库不保留生成副产物。
- 活动证据图片：`_r621_work` 243 张（198 实拍 + 18 拼板 + 27 材质/诊断探针）+ `_r620_work` 216 张 = **459 ≤ 500**。
- 进程与游戏目录：`left4dead2 / vbsp / vvis / vrad` 进程 0；游戏 `left4dead2\maps` 无 `maze_c*` 松散残留；三关实拍结束日志均核验正式 BSP 未变。
- 仓库仅两处跟踪改动：`tool/make_maze_alone.py`、`tool/build_type_campaign.ps1`，另新增本报告与 `reports/r621_maze_shape_mask_stats.json`；本地提交不 push。

## 七、偏差、遗留与下一步

- 偏差：未改统一门禁阈值/口径；c2/c3 曝光修正按主题隔离，c1 的旧实拍/灯光实验归档在 `_archive_pre_r621\r621_*` 多轮目录中，最终仅保留修正版证据。
- 遗留（不阻断本轮）：① 迷宫独立生成器材质种类偏少（8~9 种）、family 仅 structure、无屋顶形态字段，若未来要求统一 100 分需扩展材质库与 sidecar，不在形状蒙版范围；② c2 BRANCH 暖橙红氛围仍重，可后续降低雾/红材质反照率；③ c3 粉白瓦楞板大面积偏亮但已无过曝（worst 4.88%）；④ 门禁三项 UNKNOWN 继续如实保留。
- 队列：R621 DONE；下一项 **R622 桥类**（两岸背景块收窄并测量桥轴/包围盒占比），其后 R623 海岛有机轮廓+灯塔、R624 18 图全量回归与 Q5/Q6。

## 八、信心指数

- 几何/路线/NAV/门禁/实拍数字均直接取自最终构建文件、独立脚本输出与正式 gate JSON，且 18 拼板逐张目检：**9/10**。
- 唯一主观项为 c2 BRANCH 暖色氛围是否还需审美微调（不影响可读性与曝光门禁），已在报告披露：**8/10**。