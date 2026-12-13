# R517 学习笔记 ④：PCG 2D 布局原型（r517_pcg_prototype）

更新：2026-12-11（UTC+8）
范围：只做「PCG 2D 布局原型」一条线。2D 网格/节点图，不做 3D、不生成 VMF、不写 BSP、不编译、不启游戏、不写进 addons、不新增下载。
服从：`reports\r517_north_star.md`（三条硬底线、四条质量轴、六条设计法、五段管线）。
依据：
- `reports\r517_learn_pcg_fields.md`（笔记② §5 八组字段表，字段名对齐）
- `reports\r517_learn_route_combat.md`（S3 六张路线卡）、`reports\r517_learn_route_resolution.md`（S6 裁定：Single-File ≤1200u、宽 96–160u、intensity 0–8 整数、pinch 绕行 ≥96u）
- `reports\r517_learn_level_scale_baseline.md`（硬闸门：官方 23 图 1–99 分位 X 中位 340.2m、Y 中位 322.1m、面积中位 119,631 m²/Q1 74,134；本机 15 图仅 27%）

产物：
- 脚本 `D:\L4D2_Work\repo_heavy\tool\r517_pcg_prototype.py`（repo_heavy 下原本无 tool 目录，按任务新建；`D:\L4D2_Work\tools` 为空、`tools_plusplus` 为外部 C++ 包，均非本项目脚本目录）
- 产物 JSON 落 `D:\L4D2_Work\_r517\pcg_proto\pcg_seed_<seed>.json`（3 个 seed）

流程：场地边界 `site.extent_m` → 路线节点（5 个：Open / Funnel-In / Single-File / Crescendo / Finale）→ 3 个 pinch → 2 条退路 → 1 个 finale。两层重采样：外层 C1–C3 骨架不过整骨架重抽；内层 C4 地标+遮挡在骨架不动的前提下重抽。

---

## A. 约束 → 拒绝记录表

合计：候选 110 次，拒绝 104 次，拒绝率 94.5%（104/110）。四条约束全部有真实拒绝记录（非全部候选通过）。

| 约束 | 触发次数（三 seed 合计） | 拒绝原因样例（真实日志行，逐字摘自 `meta.rejection_log`） |
|---|---|---|
| C1 `site.extent_m`：area ≥70,000 m² 且 x ≥224m 且 y ≥119m | 32（面积不足 27、x<224 共 5、y<119 共 0） | `[seed=517002 candidate=4] REJECT C1 site.extent_m: area=43726.19 m2 < 70000 (extent_x_m=348.8, extent_y_m=125.36)`<br>`[seed=517002 candidate=7] REJECT C1 site.extent_m: extent_x_m=212.44 < 224 (area=80383.07 m2, extent_y_m=378.38)` |
| C2 `route.segments` single_file 长 ≤1200u | 31 | `[seed=517002 candidate=1] REJECT C2 route.segments.single_file: length=1251.22u > 1200u`<br>`[seed=517002 candidate=2] REJECT C2 route.segments.single_file: length=1565.08u > 1200u` |
| C3 每个 pinch 绕行走道净宽 ≥96u | 26（P1/P2/P3 均被拒过） | `[seed=517002 candidate=8] REJECT C3 pinch P3: detour.width=79.82u < 96u`<br>`[seed=517002 candidate=16] REJECT C3 pinch P2: detour.width=88.68u < 96u`<br>`[seed=517002 candidate=19] REJECT C3 pinch P1: detour.width=61.19u < 96u` |
| C4 主地标从 spawn 可见（2D 视线不被 blocker 挡） | 14 | `[seed=517001 candidate=2] REJECT C4 landmark.sightline_spawn: spawn→landmark [15172.33, 8804.09, 719.88] 视线被 blocker 矩形/横墙挡住`<br>`[seed=517002 candidate=63] REJECT C4 landmark.sightline_spawn: spawn→landmark [8772.24, 8566.02, 639.0] 视线被 blocker 矩形/横墙挡住` |

分 seed 命中：
- seed=517001：total=3，rejected=1（C4×1）
- seed=517002：total=76，rejected=74（C1×23、C2×18、C3×20、C4×13）
- seed=517003：total=31，rejected=29（C1×9、C2×13、C3×6、C4×0、S0 几何越界×1）

另：S0（非四条硬约束的内部几何 sanity：节点越出场地盒）1 次，不计入 C1–C4：
`[seed=517003 candidate=21] REJECT S0 geometry: node out of site box [8779.57, 9779.69, 40.0]`

---

## B. 三个 seed 布局差异（节点坐标 / 地标坐标 / 段长，全部给数）

单位：节点/地标/段长为 Source units（u），extent 为 m。

### B.1 三 seed 落点

| 项 | 517001 | 517002 | 517003 |
|---|---|---|---|
| extent_m | 456.83×370.56，169,282.13 m² | 449.96×268.13，120,648.06 m² | 535.91×429.11，229,960.74 m² |
| N1 (spawn) | (256, 592.81) | (256, 2025.74) | (256, 8066.57) |
| N2 (CP1) | (4207.02, 317.96) | (2495.51, 2191.08) | (4330.23, 8106.14) |
| N3 (Single-File 末端) | (6203.40, 423.34) | (4459.26, 2055.78) | (5688.81, 8197.67) |
| N4 (CP2) | (7064.20, 582.64) | (5271.29, 2470.46) | (6618.70, 8154.73) |
| N5 (Finale) | (8478.26, 256.00) | (6811.20, 2827.73) | (7967.98, 7671.11) |
| exit | (9491.56, 497.19) | (7753.36, 2358.83) | (9039.91, 7266.94) |
| landmark_main_pos | (9411.78, 1562.56, 465.12) | (6780.73, 9178.24, 421.10) | (19398.81, 13004.35, 723.07) |
| open 段长 | 3960.57 | 2245.61 | 4074.42 |
| funnel_in 段长 | 1999.16 | 1968.40 | 1361.66 |
| single_file 段长 | 875.41 | 911.79 | 930.89 |
| crescendo 段长 | 1451.30 | 1580.82 | 1433.33 |
| finale 段长 | 1041.61 | 1052.39 | 1145.60 |
| 退路 R1 / R2 长 | 1100.45 / 689.82 | 1102.12 / 960.44 | 493.32 / 440.95 |

### B.2 两两差值（Δ = 前 − 后）

517001 − 517002：
- N2 Δx=+1711.51，Δy=−1873.12；N3 Δx=+1744.14，Δy=−1632.44；N4 Δx=+1792.91，Δy=−1887.82；N5 Δx=+1667.06，Δy=−2571.73
- 地标 Δx=+2631.05，Δy=−7615.68，Δz=+44.02
- 段长 Δ：open +1714.96、funnel_in +30.76、single_file −36.38、crescendo −129.52、finale −10.78

517002 − 517003：
- N2 Δx=−1834.72，Δy=−5915.06；N3 Δx=−1229.55，Δy=−6141.89；N4 Δx=−1347.41，Δy=−5684.27；N5 Δx=−1156.78，Δy=−4843.38
- 地标 Δx=−12618.10，Δy=−3826.11，Δz=−301.97
- 段长 Δ：open −1828.81、funnel_in +606.74、single_file −19.10、crescendo +147.49、finale −93.21

517001 − 517003：
- N2 Δx=−123.21，Δy=−7788.18
- 地标 Δx=−9987.03，Δy=−11441.80，Δz=−257.95
- 段长 Δ：open −113.85、single_file −55.48

判读：三 seed 的节点走向、地标方位、五段长度两两不同，不是整体平移（N1 的 x=256 为固定起点边，y 各异；其余节点全变）。

---

## C. 五条可执行规则 + 1 反例 + 1 生成器字段 + 1 图

### C.1 五条规则（每条三段：规则 / 出处 / 支撑设计法）

**R1 尺度闸门先于出图：`site.extent_m` 三项断言不过即整候选拒绝重采样，不进路线与房间。**
- 规则：任一候选先校验 area ≥70,000 m²、extent_x ≥224m、extent_y ≥119m；任一不过记 C1 拒绝并重抽，不许带病进 Route 段。
- 出处：`r517_learn_level_scale_baseline.md` §2（官方 23 图 1%–99% 分位：X 223.7–670.2m 中位 340.2、Y 118.6–520.2m 中位 322.1、面积中位 119,631 m²/Q1 74,134）、§5 字段验收（area≥70000、x≥224、y≥119，不达标直接重采样）。
- 支撑设计法：**1 场地先于物件**（场地尺度断言先立，物件未放标准先定）。

**R2 单列段长硬上限 1200u：single_file 欧氏长 >1200u 即拒绝。**
- 规则：`route.segments` 中 kind=single_file 的 length 必须 ≤1200u（建议带 960–1184u）；超长记 C2 拒绝重抽，长跨须在 pinch/断口切段。
- 出处：`r517_learn_route_resolution.md` §1 裁定1（single_file ≤1200u，建议 960–1184u，物理长跨切段后每段 ≤1200）、§2 字段表 length 行。
- 支撑设计法：**1 场地先于物件**（长度先由路线骨架给定，不许后期拉长凑战斗段）。

**R3 每个 pinch 的 detour 净宽 ≥96u：缺要素或窄于 96u 即拒绝。**
- 规则：3 个 pinch 每个配 detour{width,length,elevation_delta,rejoin}，width<96u 记 C3 拒绝；detour 必须落在可走面、两端接主路、双向可走。
- 出处：`r517_learn_route_resolution.md` §1 裁定2（96u=单人通行下限）、§6 detour 字段（width 96–128u，<96 判生成失败）。
- 支撑设计法：**2 结构先于装饰**（绕行通道与主路的连接是结构层，先于掩体与道具成立）。

**R4 主地标从 spawn 直视：视线被 blocker 挡住即拒绝，Open 段先读剪影。**
- 规则：spawn→`landmark_main_pos` 的 2D 视线被 blocker 矩形/横墙挡住记 C4 拒绝；地标在 Open 段内无遮挡可读，再进 Funnel-In 收窄。
- 出处：八组表 §5.7 `sightline_spawn=true`；`r517_learn_route_resolution.md` R5（切段不得把地标藏进段内）；S3 §4.1 R4（GDC p42 Vista，spawn 到地标直视无墙/高坡遮挡）。
- 支撑设计法：**5 地标先于细节**（先定 1 个主地标并保证三角度可读，细节围绕地标）。

**R5 种子是第一控制旋钮：同 seed 逐字节复现，异 seed 必须改布局本体。**
- 规则：同 seed 同参数两次输出逐字段/逐字节一致；异 seed 的 route_nodes 坐标、landmark_main_pos 必须不同，只改颜色或整体偏移判「复制换色」退回。
- 出处：笔记② §5 R5（pcgbook §1.6.5 确定性复现、§1.5 表达力）；八组表 §5.7 `landmark_variant_id`（三关主地标互不相同）；S6 §8 闸门同。
- 支撑设计法：**6 闸门先于复制**（c1 过闸后 c2/c3 用异 seed 生产真变体，复现是回归前提）。

### C.2 反例（1 个）

**原型不设拒绝会怎样**：四条约束全部关闭、所有候选一次通过，三个 seed 只换随机数标签——节点坐标、地标坐标、五段长度一字不动，仅 seed 数字与点缀随机值变化，三关并排读成同一张图。这正是 pcgbook §1.5 的「非表达」失败：看起来换了种子，实际是同一张关换了个随机数标签；拒绝闸门的存在，就是把「抽样空间里不合格点」在出图前丢掉，而不是让带病布局流进 Blockout。

### C.3 生成器字段（1 个）

`site.extent_m`（尺度基线 §5 提案字段，本原型首次落 JSON）

| 属性 | 内容 |
|---|---|
| 类型 | `{x_min, x_max, y_min, y_max, z_min, z_max, area_m2}`，单位 m |
| 区间 | x ∈ [224, 670]，y ∈ [119, 520]，z 本原型采样 20–160；area_m2 = (x_max−x_min)×(y_max−y_min) |
| 依赖 | world_type（取区间哪一段）、route.segments 总长 |
| 验收 | 出图前校验 area ≥70,000 m² 且 x ≥224m 且 y ≥119m；不过直接重采样，不进 blockout（C1） |

### C.4 图：2D 布局示意（5 节点 + 3 pinch + 2 退路，通用骨架）

```
                        landmark ▲
                          ╱ 直视视线（C4：不得被 blocker 横墙/矩形挡住）
                         ╱
 N1 ●───── P1 ───── N2 ●───── P2 ───── N3 ●───── N4 ●───── P3 ───── N5 ●
(Open/   (Funnel-In)        (Single-File)      (Crescendo)       (Finale 入口)
 spawn)                                                CP2            exit
  │                        │
  └ R1 退路：出 N1 侧，两端开口，回 N2（补给 ammo）
                           └ R2 退路：出 N4 侧，经 P3 绕行回 N5（补给 medkit）

主线顺序：N1(Open/spawn) → N2(CP1/Funnel-In 末端, P1 落点) → N3(Single-File 末端, P2 落点)
        → N4(CP2/Crescendo 末端) → N5(Finale, P3 落点) → exit
pinch：P1@N2（funnel_in 段）、P2@N3（single_file 段）、P3@N5（finale 入口），各带 detour{width,length,elevation_delta,rejoin}
退路：R1 接 N1→N2，R2 接 N4→N5（经 P3），均两端开口、不被特感堵死
```

---

## 闸门自检（逐条 PASS/FAIL）

- **G1 同 seed 复现：PASS。** 三个 seed 连跑两轮，全量 SHA256 前后一致（517001 `D4E5F38E…`、517002 `0BE856D1…`、517003 `72CCE487…`）；另用 `--seed 517001` 单跑出到独立目录，与主文件哈希相等。同 seed 两次输出逐字节一致。
- **G2 异 seed 布局不同：PASS。** §B 节点坐标、地标坐标、五段长度两两差值全部非零，非整体偏移（证据见 B.2）。
- **G3 四条约束均有拒绝记录且拒绝率 >0：PASS。** C1×32、C2×31、C3×26、C4×14；总 104/110≈94.5%；拒绝日志含 seed 与候选序号（§A）。
- **G4 不生成 VMF / 不编译 / 不启游戏 / 不写进 addons：PASS。** 脚本仅 import json/math/os/random/sys，无 VMF/BSP/编译器/引擎调用；`meta.scope` 声明 2D prototype only。
- **G5 脚本 `py -3` 可跑通、输出落在 `_r517\pcg_proto\`：PASS。** `py -3` 直接运行通过，3 个 `pcg_seed_*.json` 落盘；`py_compile` 退出 0。
- **G6 中文注释齐全：PASS。** 全脚本 65 行注释，关键常量/约束/步骤均为中文。

---

## 缺口（3 条）

1. C1 的 y<119 子支本次 0 次触发（采样带 [100,460]m 未在 x 合格时落到 y<119），该子支不能宣称被样本验证，仅代码分支存在。
2. C4 遮挡为 2D 矩形/横墙示意，无视点高度、无 z 遮挡、无坡面/高差，视线判据是原型近似，不等同 Hammer 实墙与 FOV。
3. 全部宽度/长度/面积区间为提案值与基线统计值，未在 Hammer/实机标定；NAV 主连通 ≥95%、bot 可达性、detour 真实 NAV area 本轮不编译不实测。

## 信心指数

**7/10。**
可信部分：四条约束的阈值逐字取自基线 §5 与 S6 裁定 §1/§6；拒绝日志为脚本实跑落盘、可在 JSON `meta.rejection_log` 复核；同 seed 哈希复现与异 seed 差值由实算给出；脚本仅标准库、`py -3` 跑通。
扣分点：①C1-y 子支零触发；②C4 为 2D 示意非真实遮挡；③区间未实机标定；④未做 NAV/编译实测；⑤S0 仅内部 sanity，不属四条硬约束。

---

## 补丁 A（2026-12-11 20:5x，主代理追加）：第 5 条约束 C5「章级太阳参数」

### 为什么要加

新证据 `reports\r517_learn_lighting_baseline.md`（闸门 G-LIGHT **FAIL**）：官方 23 图太阳俯角 21/23 落在 −10°~−20°（中位 −15、最陡 −30），本机 15 图只有 3/15 在区间内、**7/15 比 −30 还陡（−38~−50）**；官方太阳 20/23 暖色（R>B），冷色仅暴雨章 c4m3/c4m4/c5 三张，本机 **5/15 是蓝太阳**；maze 三关 pitch −18/−40/−30、颜色三套全蓝，而官方 c2m1–c2m5 五张 `_light` 全为 `220 170 114 2`——**同章必须同值**。

### 新增内容（已写进 `tool\r517_pcg_prototype.py`）

- 常量：`C5_PITCH_LO=-20`、`C5_PITCH_HI=-10`、`C5_PITCH_HARD=-30`、`C5_COLOR_RB_MIN=60`，暖/冷色样本直接取官方 23 图里读出的 RGB。
- `make_chapter_sky(chapter_seed)`：章级随机源（`chapter_seed*7919+13`，与逐图 seed 解耦）；俯角采样带故意放宽到 **[−40, −5]**，越界即记 C5a 拒绝后重抽；天气取 clear/overcast/rain/night，冷色太阳只配 雨/阴/夜。
- `check_chapter_sky_consistency()`：同章多关逐项比对 `sun_pitch_deg` 与 `sun_color`，不等即 FAIL。
- 逐图校验：每张图先抽一个「本地候选太阳」，与章级值比对，**不同即记 C5c 拒绝并回退章级值**——所以「逐图不同即拒」是每次出图都执行的动作，不是口头规则。
- 新增 `--chapter N` 命令行模式；JSON 增 `sky` 块（`sun_pitch_deg` / `sun_color` / `weather` / `chapter_level=true`）。

### 实跑结果（可复算）

| 跑法 | 结果 |
|---|---|
| `--chapter 7`（三关） | 三关全部 `pitch=-19.2`、`color=(200,225,230,400)`、`weather=overcast` → **C5c PASS** |
| 同章连跑两目录 | 三文件 SHA256 全等（`e5f67024…` / `14fcb99e…` / `58fb95d7…`）→ **同 seed 复现 PASS** |
| 章号 1–8 抽查 | 俯角全部落在 [−20,−10]（−11.3 ~ −19.6）；冷色一律配 overcast/rain/night |
| 拒绝记录 | 每图各 1 次 C5c（本地候选≠章级）；章级采样带会真实触发 C5a 越界拒绝 |

### 仍存的限制

C5 是**参数层**约束：只保证 JSON 里的 `pitch`/`_light` 合法且同章一致，**没有**出 vrad、没有验证影子真的变长。要变成画面层结论，必须走一次带 vrad 的编译对比——本轮不做（只读纪律）。另：`sun_color` 第 4 位 intensity 未归一（官方 2–1000 跨度大，主要靠 `light_spot` 照明），C5 暂不管 intensity 取值，只校验 RGB 关系。

### 补丁 A-2：室内档例外（2026-12-11 21:3x，S11 交叉核对后加）

第六批 S11 量了 8 张官方图后暴露一个边界问题：官方 **c1m3_mall 与 c1m4_atrium 两张室内图的 `pitch` 实测为 −30**（`r517_learn_lighting_baseline.md` §2），而补丁 A 的规则写「晴 [−20,−10]」，会把这两张合法官方图判不合规。

修正（**以实测为准，室外结论不变**）：`make_chapter_sky(..., interior=)` 增加室内档——

| 档 | 俯角允许区间 | 依据 |
|---|---|---|
| 室外（默认） | **[−20, −10]**，硬下限 −30 | 官方 23 图 21/23 在此区间 |
| 室内（`--interior`） | **[−30, −10]**，硬下限 −30 | 官方 c1m3_mall / c1m4_atrium 实测 −30 |

实测验证：室内档 60 个章号中 34 个采到 <−20 的俯角（最低 −29.9，未破硬下限）；室外档 8 个章号全部落在 [−20,−10]；两档的同章三关一致性校验均 PASS。JSON 的 `sky` 块新增 `interior` 字段留痕。
