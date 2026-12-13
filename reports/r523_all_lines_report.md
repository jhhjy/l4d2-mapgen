# r523 首图验收 · 八线并行收口报告

- 生成时间：2026-12-13 22:20（Get-Date 实取）
- 组织者：o_000BAyM0J1n（本报告为离线并行的总账；所有数字均来自脚本实测或日志行号，未做估算）
- 首图对象：`r517_rp5_first_takeover`（relief=terraced + 裁定7 接管），验收四项 = 主连通 ≥95% / 地面层密度 ∈[50.18%,79.59%] / 地形层 Z ≤22 m / vbsp 0 error 0 leak

## 一 · 总账（结论先行）

| 线 | 交付 | 关键数字 | 状态 |
|---|---|---|---|
| A 台阶补丁 | `r523_c32_navhook_steps.vmf` 3,457,020 B | #4 两级踏级落盘（12829 升 16u、12842 中转 11u，AABB 相交 0）；#2/#5 剥离旧刷后宽窗 16u 栅格仍 0 空闲格 | PARTIAL |
| B 门实体 D1 | `r523_c32_doors.vmf` / `r523_legh_doors.vmf` | 4 处门三件套齐全；铰链偏差 0.0u；实体 1057→1057；净宽=官方值一项 NOT_MET | PASS（除净宽） |
| C 光测试场 | `r523_legH_fix.vmf` 84,115 B | 222 面全显式 UV（缺 scale 面 0）；+2 光源；vrad 平行面警告 **733 → 0** | PASS |
| D L2 叙事图 | `r523_L1_floorplan.png` / `r523_L2_narrative.png` / `r523_l2_sample.json` | 主块 87.32%；路网 220.481 m、直线 124.647 m、方位 180.4°；choke 7 处（25–100u） | PASS |
| E 零键控 nav 链 | `r523_p0_seq2.vmf` + 构建/校验脚本 | s1→s5 时序 0/2/182/302/312 s，校验 9 项全 OK | PASS |
| F 机位与配额 | 24 机位 cfg + 修复版配额器 | 空目录 count=0（三用例全过）；dupcheck PASS（最小夹角 2.25°、最小距离 0.0u 不触发） | PASS |
| G NAV/relief 核查 | 15 图清单 CSV + 排队 JSON + relief 补丁草案 | 可用 6 / 空网 1 / 缺失 8；relief 未启三因定位（coord2map.mjs L233 默认 off、批量脚本 0 传参、侧车无键） | PASS |
| H 四项复测器 | `tool\r523_accept.py` + 两份 JSON | c32 基线主连通 0.8732（精确复现）、密度 61.18%、vbsp 0/0、Z 未判定 | PASS |
| I CHECKPOINT | `r523_c32_navhook_cp.vmf` 3,462,618 B | 东/西安全室满高区域盒各 1（spawnflags 2048 / 0x800），贴合差 0.000u | PASS（未实机） |
| J 材质 D2 | `r523_c32_mat.vmf` | 17 面重算 UV + 8 面错缝 + 6 面换材 + 5 贴花；走廊重复块 38.5%→35.6% | PASS |

## 二 · 合并链（组织者实跑，非离线）

叠加顺序：`535_navhook` → [剥离 12808/12815/12822 + #4 两级踏级] → 门框刷 → CHECKPOINT 区域 → 零键控 nav 序列 → 材质/UV/贴花。

| 阶段 | 产物 | 字节 | vbsp |
|---|---|---|---|
| chain1（台阶+门） | `_build\r523_chain1.vmf` → `r523_chain1_*.bsp` | 3,325,372 → BSP 3,998,452 | RC 0 / Error 0 / LEAK 0（6.6 s） |
| chain2（+CHECKPOINT） | `_build\r523_chain2.vmf` | 3,476,378 → BSP 4,001,112 | RC 0 / 0 / 0（6.9 s） |
| chain3（+nav 序列） | `_build\r523_chain3.vmf` | 3,478,255 → BSP 14,477,152（vvis 85 s + vrad 47 s） | RC 0 / 0 / 0 |
| **chain4（+材质，成品）** | `_build\r523_chain4_r523_chain4.bsp`，已装 `left4dead2\maps\r523_chain4.bsp` | 3,478,… → **BSP 9,340,844** | RC 0 / Error 0 / LEAK 0，vrad RC 0（40 s），平行面警告 10 |

零键控序列校验（`r523_p0seq_verify.py`）：注入实体齐全、无重名、timer→s1、旧直连串已移除、命令顺序与 manifest 一致、时序单调 0/2/182/302/312 s、白名单全过、6 个 grep 标记齐全 → **PASS**。

注意：chain4 只跑了 vrad 未跑 vvis，故体积小于 chain3；进游戏拍图前需要补 vvis（`-WithVis -WithRad`）。

## 三 · 实机闸门（唯一阻塞项）

- 游戏实例被占：22:15:50 起 pid 5668 在跑 `r535_navhook`，且其 navhook 计时器每 25 s 重触发 —— console.log 里 `Generation complete` 21 次、`NAVHOOK_FIRED` 26 次（22:16 读数），nav 文件被反复重写。按单实例纪律不抢不杀。
- 已备好排队脚本 `tool\r523_navrun.ps1`：先单实例闸门 → 装 BSP → 起图 → 等 420 s → 逐标记判读（NAVSEQ_START/NAVGEN_START/NAVANALYZE_START/NAVSAVE_START/NAVHOOK_FIRED/Generation complete）→ 三级退出。**未执行**。
- 顺带修法：navhook 重触发的根因正是「timer 没有先 Disable」；p0_seq2 的 s1 第一步就 `navhook_timer.Disable`，落地后即不会再循环。

## 四 · 还没过的那三项（如实登记）

1. 主连通：c32 基线 87.32%，r535 未 analyze 样本 94.28%（**不作判定**）。#2（222 区）/ #5（21 区）在剥离旧刷后仍无 ≥16u 进深的空箱，需换手段（改层高/接一整段楼梯，或按裁定17 封顶）。
2. 密度：地面层 61.18% 在带内；上层命中 35.57% 只登记。
3. 地形层 Z：离线无 reliefField 输入，复测器显式「未判定」，未拿整 BSP 跨度顶替。
4. CHECKPOINT 是否真被引擎写进 NAV：只能实机验证，本批未验证。
5. 门洞净宽：既有 112u/80u 对官方样本 55u，受「禁删改既有 solid」约束，归生成器侧。

## 五 · 下一步（按优先级）

1. 等实例空出 → 跑 `r523_navrun.ps1` → 用 `tool\r523_accept.py` 出四项 → 主连通若仍 <95%，按裁定17 对 #2 封顶或补整段楼梯。
2. chain4 补 `-WithVis` 重编，再走 24 机位（`r523_c32_cams.cfg`）+ L1/L2 图复核。
3. 15 图全量前先落 relief 启用补丁（`r523_relief_patch.md` 两套草案），否则 15 图仍无地形。
