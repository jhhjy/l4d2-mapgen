# r523 首图「学习结论 → 判据 → 构建参数」链审计报告（只读）

> 审计时间：2026-12-13；审计方式：纯只读（未启动 left4dead2、未跑 vbsp/vvis/vrad、未改 tool 目录任何代码）。
> 唯一判据源：`D:\L4D2_Work\repo_heavy\reports\r517_criteria.json`（19,273 B）。
> 学习文档：`D:\L4D2_Work\repo_heavy\reports\r517_learn_*.md`（36 份）。
> 本轮产物：`D:\L4D2_Work\_r523\`（各 leg 子目录 audit.json / *.log；`_build\` chain 编译摘要）。
> 首图对象：`r517_rp5_first_takeover`（c32 城市接管补丁链，非 coord2map 新生成图），成品链 chain1→chain4。

## 0. 单位口径声明（含冲突指出）

- 本报告长度判据统一采用 **r517_criteria.json L4 既定口径：1 u = 1 inch = 0.0254 m = 2.54 cm**；面积 1 u² = 0.00064516 m²。`r517_field_schema.json` 描述块同此口径。
- **冲突指出**：`D:\L4D2_Work\_r523\legJ_mat\r523_mat_audit.json` 的 `unit` 块与 `D:\L4D2_Work\repo_heavy\reports\r523_legJ_mat.md` L40 采用另一套纹理铺出口径：`16u=1ft=12in；1in=1.3333u；1m≈52.49u`（即 1u≈1.905cm）。该口径只用于 UV 平铺周期/texel 换算，**本报告长度与面积判据不采用**，两处不得混用。
- `r523_legB_door.md` §二 采用 1u=1inch（112u=2.8448m），与 criteria.json 一致。

---

## A) relief 地形参数接入链 —— 判定：未接入（三层全断）

**学习文档**：`D:\L4D2_Work\repo_heavy\reports\r517_learn_relief_probe.md`
- §2 实测表（L24–28）：relief_terraced Z 跨度 14.224m / 密度 54.85%；relief_canyon 15.215m / 50.48%；relief_settlement 18.923m / 57.08%，三变体 vbsp 0 error 0 leak。
- §3 逐条核对表（L36–42）、§11.3（L193–194）：terraced/settlement 允许接入 R-P2b，canyon 候选。

**判据键**：`hard_gates_每图.地形层Z跨度`（≤22.0 m，口径=reliefField 设计地形层真跨度，criteria.json L202–206）。

**本轮实测**：relief 未启用，无 reliefField 输入。
- `C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\coord2map.mjs` L233：`relief: str(args.relief, "off")`（默认 off，已逐字复核）。
- 门控 L994（纯计算提前块）`if (opt.relief && opt.relief !== "off")`、L9181（笔刷装配块）同一门控，opt.relief=off 时两个块均不进。
- `C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\build_type_campaign.ps1`：全文 grep `relief` = 0 命中；`$Common`（L445–449）、`$TypeArgs` island/wheat/highrise/metro（L452–479）、argv 拼装（L856–879）均无 `--relief`。
- 侧车 schema `D:\L4D2_Work\repo_heavy\reports\r517_field_schema.json`：grep `relief|seed|shortSide` = 0 命中（仅有 `site.terrain` 高度场与 `shoreline.boardwalk` 字段，无 relief/seed/shortSideM 三键）。
- 旁证：`D:\L4D2_Work\_r523\legH_accept\r523_accept_baseline.json` ③_地形层Z跨度 `实测=null / 状态=未判定`（L90–95）。

**判定：未接入。** 断点三环齐备：①coord2map.mjs L233 默认值 off 覆盖；②批量脚本 build_type_campaign.ps1 全程 0 传参；③侧车 schema 无 relief 相关键，无字段可写。

**最小改动点清单（仅建议，不实施）**——推荐草案 B（不改默认值）：
1. `build_type_campaign.ps1`：在 `$Common`（L445–449）追加 `'--relief','terraced'`（或按图型在 `$TypeArgs` 各分支 L452–479 分别给档位）；argv 拼装段（L856–879）无需改，`$Common` 已并入。
2. `r517_field_schema.json`（或侧车写盘处）补 `relief / seed / shortSideM` 三键，与 coord2map.mjs L995–997 的读取字段对齐。
3. `coord2map.mjs` L233 默认值保持 off 不动；L994/L9181 门控无需改。
（备选草案 A：仅把 L233 默认改 `terraced`，但脚本不传参时不同图型会共用同档，不推荐。两套草案原文见 `D:\L4D2_Work\_r523\legG_nav\r523_relief_patch.md`。）

---

## B) 门洞净宽 55u —— 判定：NOT_MET（部分接入：门框构件端 PASS，几何净宽端 NOT_MET）

**学习文档**：36 份 r517_learn_*.md 中**未检索到「门洞净宽 55u」固定标准**（grep `55u / 55 u / 净宽 / 门洞宽` 无命中）。最近邻为 `D:\L4D2_Work\repo_heavy\reports\r517_learn_structural_geometry.md` §B.3（L135–188）：官方门宽估算代理 P10–P90 = 39.6–94.2u（c5m5 P10=52.1u），是分布区间，不是 55u 固定标准。55u 官方样本出自 SDK `tutorial06_complete.vmf` 刷子 id 2798/2810/2811（净宽 55u、净高 104u、墙厚 16u），记载于本轮报告 `D:\L4D2_Work\repo_heavy\reports\r523_legB_door.md` §二「官方口径来源表」L37（容差 ±2u，目标区间 53–57u）。

**判据键**：r517_criteria.json **未收录 55u 净宽键**；仅有 `设计约束.门实体完整性`（门板落框/铰链/字段，不含净宽）。

**本轮实测**（`D:\L4D2_Work\_r523\legB_door\r523_c32_doors.audit.json`，未抄旧轮）：
- 门A（x 2269.17→2381.17）：`opening_net_width=112.0 u`，`opening_clear_height=128.0 u`；
- 门B（x -2634.75→-2522.75）：`opening_net_width=112.0 u`，`opening_clear_height=128.0 u`；
- 标准 55u = 1.3970 m（55×0.0254）；实测 112u = 2.8448 m；对名义值超 +57.0u（1.4478 m / 144.78 cm），对容差上限 57u 超 +55.0u（1.397 m / 139.7 cm）。
- 门框构件端：`fields_complete=true` ×2、`hinge_deviation_u=0.0`、`panel_in_frame=true`、`errors=[]`、实体 1057→1057（同 JSON）。

**判定：NOT_MET（净宽）。** 断点在**几何生成端**：开口是上游生成器留下的 112u 既有 solid，本腿纪律「禁删改既有 solid」无法收口，归生成器侧（`r523_legB_door.md` L10/L72 同判）；**不在门框构件选择端**（门板包络在框内、铰链偏差 0、字段齐全均 PASS）。
（旁证：`D:\L4D2_Work\_r523\legB_door\r523_legh_doors.audit.json` 测试场两门 `opening_net_width=80.0u`，同样偏离 55±2u，非本项主证据。）

---

## C) island 栈桥 / 沙滩 —— 判定：未接入（缺口原样保留；未发现冒充证据）

### C1 栈桥（木栈道/板宽/板缝/桩距）

**学习文档**：`D:\L4D2_Work\repo_heavy\reports\r517_learn_island_boardwalk.md`
- §结论 L168：`props_swamp\boardwalk01_standalone` 仅 1 样本；板宽/板缝/桩距低置信；**沙滩全池未补**。
- §与方向书冲突 L182：方向书要求沙滩，本池 0 候选。
- §缺口 L183–184：桩距/板宽低置信、木甲板仅 Death Toll 1 段。

**判据键**：criteria.json 无栈桥构件键；`r517_field_schema.json` L276 有 `shoreline.boardwalk` 字段定义，但生成器未读取。

**本轮实测**：`D:\L4D2_Work\_r523\` 全产物 grep `props_swamp|props_docks|pontoon|boardwalk|plank001|dock02|sand|beach|沙滩|栈桥` = 0 命中；`legJ_mat\r523_c32_mat.vmf` 内无 water/sand/beach/swamp_/dock/boardwalk 材质；43 个 `props_foliage/swamp_rock01/02(_grass)` 为继承自基底的装饰岩石，非栈桥构件。

**判定：未接入。** 缺口保留，未写「已补齐」；首图为城市接管图，未发现用室内/屋顶结构冒充栈桥的证据（无对应模型/材质/水面实体）。断点：生成器无栈桥构件选择逻辑，shoreline.boardwalk 字段悬空。

### C2 沙滩 / 礁石

**学习文档**：`D:\L4D2_Work\repo_heavy\reports\r517_learn_island_seashore.md` §1（L6–11）补到 2 图（波罗的海故事海岸线、马尔代夫沙滩/潟湖），§5（L43）**礁石 0 张**；马尔代夫为景点展示图非战役走图，波罗的海仅核 0–180s。

**判据键**：无（criteria.json 未列沙滩/礁石判据）。

**本轮实测**：同上 grep = 0；首图无沙质地表、无滨水带。

**判定：未接入（缺口保留）。** 未发现冒充；无沙滩/礁石构件。

---

## D) 走廊重复块占比（同 solid 同材质 ≥3 面）→ 目标 ≤30% —— 判定：NOT_MET

**学习文档/口径来源**：≤30% 阈值在 36 份 learn 文档与 criteria.json 中**未取证到成文键**（`r517_material_style_spec.md` 仅要求平铺错位/接缝规避，无 30% 数值；`r517_defects.md` D2 为定性缺陷单）。实测口径出自 `D:\L4D2_Work\repo_heavy\reports\r523_legJ_mat.md` §4（L108–110）：同 solid 同材质 ≥3 面重复块面积 / 可见总面积；走廊带 x∈[-2700,2450]、|y+540|≤450、z∈[1100,1500]（§3 L68）。

**判据键**：criteria.json 未收录该键；最接近条目为 `视觉三项.材质规范落地`（无量化阈值）。

**本轮实测**（`D:\L4D2_Work\_r523\legJ_mat\r523_mat_audit.json` band 块 L1415–1423，c32 首图基线）：
- 改前：73 块 / 5,108,752.6 u² / **38.4%**（最大块 6 面 / 508,144 u²）；
- 改后：71 块 / **4,719,156.2 u² / 35.4%**（最大块 5 面 / 508,144 u²）；走廊带池面积 pool_area = 13,312,887.7 u²。
- 校验：4,719,156.2 / 13,312,887.7 = 35.45% ≈ 35.4%；5,108,752.6 / 13,312,887.7 = 38.37% ≈ 38.4%。

**判定：NOT_MET。** 35.4% > 30%，差 **5.4 个百分点**；按池面积折算超标 725,290 u² ≈ 467.93 m²（criteria 口径 1u²=0.00064516m²）。本轮仅降 3.0pp（−389,596.4 u²）。
- 差异标注：`D:\L4D2_Work\_r523\_build\r523_mat_audit.json` 记 38.5%→35.6%，那是 chain3 叠加后的二次审计、输入不同，**不作首图口径**；首图以 legJ_mat 的 38.4%→35.4% 为准。
- 断点：材质层错缝/换面只能小步降比；远景包围壳墙（8177 等）与全图 83.6% 重复块在本次范围外（r523_legJ_mat.md L130），几何级去重未做。

---

## E) 自选取证判据（四段式）

### E1 主连通率 ≥0.95 —— NOT_MET(FAIL)

- 学习文档：`r517_learn_relief_probe.md` §11.1 表 L168（主连通 ≥95% PASS 口径）。
- 判据键：`hard_gates_每图.主连通率`（≥0.95，四向 connect+ladder_conn BFS，最大分量/总区域，criteria.json L195–199）。
- 本轮实测：`D:\L4D2_Work\_r523\legH_accept\r523_accept_baseline.json` ①_主连通率：总区域 3177、主区域 2774、连通块 25、孤立 403，**实测 0.8732，状态 FAIL**（L64–74）；旁证 `D:\L4D2_Work\_r523\legG_nav\r523_chain4_navcheck.json`：3174 区 / 25 块 / 主 2771 / share 87.3%（0.8730），同向。
- 判定：NOT_MET。距 0.95 尚缺约 244 个区域（0.95×3177−2774=244.15）。断点：#2（222 区）/#5（21 区）剥离旧刷后仍无 ≥16u 进深的空箱，补连通几何手段未落（r523_all_lines_report.md L45）。

### E2 地面层可走密度 ∈[50.18%, 79.59%] —— PASS（已接入）

- 学习文档：`r517_learn_relief_probe.md` §2 L30–31（200×200m 脚印、16u 栅格、分母 40000m²、cos40° 可走判据）。
- 判据键：`hard_gates_每图.地面层密度`（criteria.json L208–213）。
- 本轮实测：`r523_accept_baseline.json` ②：**61.18%**（ground_cells 148170，窗口质心(-53.6, 527.2)u），状态 PASS；上层命中 35.57% 仅登记（L75–89）。
- 判定：PASS，落在带内。

### E3 vbsp 0 Error / 0 LEAK —— PASS（已接入）

- 学习文档：`r517_learn_relief_probe.md` §3 L40（vbsp 0 error 0 leak PASS 列）。
- 判据键：`hard_gates_每图.vbsp`（criteria.json L215–219）。
- 本轮实测：`D:\L4D2_Work\_r523\_build\r523_chain1_summary.json`、`r523_chain2_summary.json`、`r523_chain3_summary.json`、`r523_chain4_summary.json` 均 `vbsp_rc=0 / log_error_count=0 / log_leak_hits=0 / leak_pointfile=false / studio_model_errors=0`；`r523_accept_baseline.json` ④：Error=0 / LEAK=0（L96–105），`D:\L4D2_Work\_r523\_build\r523_doorchk_vbsp.log` grep error|leak = 0 命中。
- 判定：PASS。（注：chain4 仅跑 vrad 未跑 vvis，非本判据项；平行面警告 10 条只登记不判定。）

### E4 地形层 Z 跨度 ≤22.0m —— 未接入（未判定）

- 学习文档：`r517_learn_relief_probe.md` §2 L24–28（terraced 14.224m / settlement 18.923m）。
- 判据键：`hard_gates_每图.地形层Z跨度`（≤22.0m，reliefField 真跨度）。
- 本轮实测：`r523_accept_baseline.json` ③：**实测=null / 状态=未判定**（L90–95，离线输入不含 reliefField，复测器不拿整 BSP 64.211m 跨度顶替）。
- 判定：未接入，与 A 同源断点（relief 未启 → 无地形层 → 判据无输入）。

### E5 门实体完整性（文件级）—— 部分接入

- 学习文档：无专章；判据见 criteria.json `设计约束.门实体完整性`。
- 判据键：`设计约束.门实体完整性`（门板落框/铰链/字段；实机三图待拍，criteria.json L302–309）。
- 本轮实测：`r523_c32_doors.audit.json`：fields_complete=true ×2、hinge_deviation_u=0.0、panel_in_frame=true、errors=[]、实体 1057→1057。
- 判定：部分接入（文件级 PASS；实机三图未拍，未闭环）。

---

## F) 汇总

### 三类计数（共 10 条）

| 分类 | 条目 | 计数 |
|---|---|---|
| 已接入（PASS，证据闭环达标） | E2 地面层密度 61.18%；E3 vbsp 0/0 | **2** |
| 部分接入（一端通、一端未达/未验） | B1 门洞净宽（构件端 PASS / 几何端 NOT_MET）；E5 门实体完整性（文件级 PASS / 实机未验） | **2** |
| 未接入 / NOT_MET | A1 relief 三层未接；C1 栈桥未接；C2 沙滩礁石未接；D1 走廊重复块 35.4% NOT_MET；E1 主连通 0.8732 FAIL；E4 地形 Z 跨度未判定 | **6** |

### 最大结构性断点（一句话）

**relief 地形参数三层未接（coord2map.mjs L233 默认 off 覆盖 + build_type_campaign.ps1 全程 0 传参 + r517_field_schema.json 无 relief/seed/shortSideM 键），它同时锁住「地形层 Z 跨度 ≤22m」判据使其无输入，是这条链上唯一一条「学习探针已验证几何可行、但构建参数一层都没挂上去」的断点。**

证据：coord2map.mjs L233/L994/L9181；build_type_campaign.ps1 L445–479/L856–879（grep relief=0）；r517_field_schema.json（grep relief=0）；r523_accept_baseline.json ③ 实测=null。

### 未取证登记

- 55u 门洞净宽标准：r517 学习文档未取证（来源为 SDK tutorial06 VMF，经 r523_legB_door.md 转记）。
- 走廊重复块 ≤30% 阈值：criteria.json / 学习文档未取证成文键，按任务给定材质线 30% 核对。
- CHECKPOINT 是否被引擎写进 NAV：未实机验证（legI_cp 仅离线注入，r523_cp_audit.json L4 自述）。
