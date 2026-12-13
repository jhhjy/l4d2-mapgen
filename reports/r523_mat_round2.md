# r523 材质增强 round2 报告（按 v1 方案执行 · 四手段）

生成时间：2026-12-14 00:15（Asia/Shanghai）
判据来源：`reports\r517_criteria.json` + `reports\r523_mat_plan.md`（v1）
输入：`D:\L4D2_Work\_r523\_build\r523_chain4.vmf`
产物：`D:\L4D2_Work\_r523\_build\r523_chain6.vmf`（四手段全开，3,353,366 B）

---

## 1 逐项验收（方案要求格式：手段 → 面数 → 前后占比 → PASS/NOT_MET）

| 手段 | 面数 | 占比变化 | 判定 |
|---|---|---|---|
| 基线（chain4） | — | **35.6%**（79 块 / 4,743,220.2 u² / 池 13,336,951.7 u²） | — |
| **A 变体池扩充** | 换材质 **16 面**（13 面拆块 + 3 面缺陷回修） | 35.6% → **26.7%**（−8.9pp，75 块 / 3,561,394.2 u²） | **PASS**（≤30%） |
| **B UV 旋转/偏移** | UV 偏移+缩放 **63 面**；旋转 **9 面**（180°×4、90°×5） | 不变（材质口径不变） | **PASS**（法线核验 9/9 未变） |
| **C 贴花补齐** | **46 张**（96–128u，密度 0.95 处/百平米） | 不变（贴花不进分子分母） | **PASS**（≤5 处/百平米上限） |
| **D 错缝规则化** | 49 段中 **16 段错位**，涉及 **15 面**（错位 16u） | 不变 | **PASS**（规则入脚本，可复跑） |
| 合计 | — | 35.6% → **26.7%**（余量 3.3pp） | **PASS** |

- 结果双程序交叉确认：构建器自算 26.7%；探针 `r523_mat_round2_probe.py` 读落盘 VMF 复算同值。
- 闸门：solid 1721 = 1721、plane 10112 不变、花括号 15753/15753、overlay 51（≤200）、**方案 A 的 128u 窗口同变体重复违规 0 条**。

## 2 手段 A：变体池（只取 pak01 内官方资产）

| 族 | 成员（实证） | 尺寸 | 方向性 | 同屏上限 | 是否满足"≥3 变体" |
|---|---|---|---|---|---|
| cinderwall（主砖墙） | `cinderwall02` + `cinderwall03b` | 512×512 / 512×512 | 是（禁旋转） | 2 | ❌ **只有 2 个**（VPK 全树无第三块砖） |
| concrete_wall（素板） | `concretewall007a` + `concrete_ext_08` | 512×512 | 否 | 1 | ❌ 2 个 |
| accent（脏污小件） | `rust_metal` / `wheat_soil` / `deck_wet` / `farm_rut` | 256/512/256/512 | 混合 | 2 | ✅ 4 个 |

- **退路触发说明（照方案如实标注）**：cinderwall 族只有 2 个变体，未达"3 个"硬要求 → 按方案 §四退路，该族退到「UV 旋转 + 错缝」组合。但**全局指标没触发 32% 放宽**，因为立面族（brick_night / office_night / facade_concrete 三条自研立面，本图内已在用）把整体拉过了 ≤30%。
- cinderwall 族**逐族判定标 NOT_MET**（不满足 3 变体），全局判定 PASS——两者不混写。
- `blend_concrete_01` / `blend_sidewalk_01` 是 WorldVertexTransition 顶点混合地面 shader，本身没有墙面板纹理，**继续拒收**（见 §4 缺陷回修）。

## 3 手段 B / C / D 的实际落点

**B（UV 旋转偏移）**
- 相位 ±0.30 整贴图、缩放抖动 ±4%（仅面积 ≥40,000 u² 的面，避免碎面相位跳动）。
- 旋转条件：非方向性材质 + 面积 ≥4 平米（≈11,023 u²）；角度 60% 取 180°、25% 取 90°，其余不动。实际 9 面（180°4 / 90°5）。
- 法线安全核验：旋转只改 `uaxis`/`vaxis`，`plane` 行逐面比对未变，**9/9 通过**；方案要求"翻转即单面回退"，本次没有需要回退的面。

**C（贴花）**
- 单张全宽 96–128u（半尺寸 48–64，由 sid 哈希决定）。
- 只落墙面交接（沿 U 靠边，45% 面内偏移）或地面边角（沿 V 靠下，45% 面内偏移），**不放大面积中心**；偏移量受"整张贴花必须落在面内"约束截断。
- 密度：走廊带 4,838.3 m²，实测 0.95 处/百平米，硬上限 5 处/百平米 → PASS。
- **与方案 §一「补到 8–12 处」的差异**：8–12 是按"现有 5 处"推的粗估；按 C 的"每 96–128u 一处"计算，走廊全长约 5,150u 应得 ~40 处，本次 46 处≈每 112u 一处。两条规则冲突时以 C（间距 + 密度硬上限）为准，特此标注。

**D（错缝规则化）**
- 规则写进脚本：走廊竖墙按段（同 solid 分组）沿 x 排序，**每 3 段错 1 段，错位 16u**（折算 `16/(512*scale)` 的相位增量，本图墙贴图 512²）。
- 实测 49 段 → 16 段错位、15 面生效（1 段因该面未进 UV 计划而跳过）。不再需要手改。

## 4 未达标 / 未解决（NOT_MET）

1. **NOT_MET（局部）— cinderwall 族变体不足 3**：见 §2，该族按退路处理。
2. **NOT_MET — 2 个重复块拆不动**：solid 3679（508,144 u² / 4 面）与 solid 4463（304,000 u² / 3 面）。原因这次已定位清楚（可复算）：按"块内面数 ≥3"的定义，4 面块要拆必须搬走 `faces-2 = 2` 面；这两块各自只有 1 面达到"换变体最小面积 20,000 u²"门槛（其余是 8,900–10,560 u² 的薄边/路缘面），故不可解。合计 812,144 u² = 池面积 6.09%，是残余 26.7% 的主体。要处理只能下调最小面积门槛（会产生碎面），本轮不做，留待裁定。
3. **NOT_MET — 40 个生成器原生竖墙面仍用地面混合材质**：`blend_sidewalk_01` 出现在 41 个竖面，其中 1 面是上一轮 D2 铸的错（sid 755/1780/1790 合计 3 面已回修，含 blend_concrete 两面的另计），其余 40 面来自生成器原始几何，属生成端材质选择，本轮手段不覆盖，需裁定改生成器或接受。
4. **已补齐（2026-12-14 00:5x）— 实拍**：23 站 D2 验证照（`shots_chain4`）+ 26 站成品照（`shots_chain6`，含 3 张特写）全部产出，接管成立（无手枪/双手/HUD）。遗留 1 项观感问题：chain4 CAM_01/07/08 目标面过曝（见 §8.3）。

## 5 缺陷回修（额外必要动作，不在四手段内）

上一轮 D2 把两个 WVT 地面混合材质当墙面板，换到了 3 个竖墙面（sid 755 / 1780 / 1790，共 148,625.4 u²）。回修对象不是拍脑袋挑的：直接从 `legJ_mat\r523_mat_audit.json::rescale_plan` 里筛 `sibling ∈ blend` 的 3 条记录，换成 `concrete/concretewall007a`。生成器原生几何上的同类用法未动（见 §4.3）。

## 6 复跑方式（可复核）

```
py -3 D:\L4D2_Work\_r523\legL_mat2\tool\r523_mat_round2.py ^
  -In D:\L4D2_Work\_r523\_build\r523_chain4.vmf ^
  -Out D:\L4D2_Work\_r523\_build\r523_chain6.vmf          # 默认 dry-run
  ... --apply                                            # 落盘 + audit + faces.csv
py -3 D:\L4D2_Work\_r523\legL_mat2\tool\r523_mat_round2_probe.py -In <chain6.vmf>   # 独立复算占比
```
- 所有随机量由 sid 哈希派生，同输入必同输出。
- `r523_mat_round2_audit.json` 内含：baseline/metric_before/metric_after、palette（含 directional）、splits、wall_fix、uv_plan、rotated（角度）、seam_faces、repeat_violations、overlays、gate。
- `r523_mat_round2_faces.csv` 为逐面平表（sid/solid/material/φ/scale/rot/area/in_band），可直接排序复查。

## 7 产物与证据（绝对路径）

| 用途 | 路径 |
|---|---|
| 四手段成品 VMF | `D:\L4D2_Work\_r523\_build\r523_chain6.vmf` |
| 构建器（默认 dry-run） | `D:\L4D2_Work\_r523\legL_mat2\tool\r523_mat_round2.py` |
| 只读探针 | `D:\L4D2_Work\_r523\legL_mat2\tool\r523_mat_round2_probe.py` |
| 审计 JSON（可复跑） | `D:\L4D2_Work\_r523\legL_mat2\r523_mat_round2_audit.json` |
| 逐面清单 CSV | `D:\L4D2_Work\_r523\legL_mat2\r523_mat_round2_faces.csv` |
| 变体池实证（族/成员/尺寸/crc） | `D:\L4D2_Work\_r523\legK_mat2\variant_pool.json` / `.md` / `.csv` |
| 上一轮 D2 审计（回修来源） | `D:\L4D2_Work\_r523\legJ_mat\r523_mat_audit.json` |
| 三手段中间版（供对比） | `D:\L4D2_Work\_r523\_build\r523_chain5.vmf` |

## 8 编译 / 导航 / 实拍（已回填 2026-12-14 00:5x）

### 8.1 编译（chain6 成品 → r523_chain6shot）

| 项 | 结果 | 证据 |
|---|---|---|
| vbsp 返回码 | 0 | `_build\r523_chain6shot_compile_summary.json` |
| BSP | 9.38 MB | 同上 |
| Error 行 | 0 | `_vbsp.log` |
| LEAK 行 | 0 | `_vbsp.log` |
| `no head` / `no visible sides` | 0 / 0 | `_vbsp.log` |
| world solid / side | 1721 / 10112（与 chain4 完全同值） | `_vbsp.log` 计数复核 |
| 花括号配平 | 15889 / 15889 | 构建后自检 |
| vrad | 只跑直射光（无 vvis），与 chain4 同口径 | `_vrad.log` "No vis information, direct lighting only" |

> 说明：机位线跑的是 `r523_chain6shot`（= chain6 + 26 个相机实体），**world 几何与 chain6 同值**，故 solid/side 计数即 chain6 的几何证据。

### 8.2 导航

chain6 几何与 chain4 相同 → 直接复用 `r523_chain4.nav`，仅改头部 `bsp_size`（`r523_nav_reheader.py`）。
- 复用后数据段 2,391,524 B 完全一致，magic/version/sub 未变，进图无 nav 致命行。
- 记录一处小瑕疵：reheader 日志显示改动字节区间 `[12,13,14]`（预期 12–15），属偏移打印口径问题，不影响加载。
- **主连通 87.30% < 95% 的硬门仍未过**，且与材质改动无关（chain4/chain5 nav 逐项同值），属几何/nav 治理线，见 `r523_nav_report.md` 与 `r524_learn_blockers.md` 卡点三。

### 8.3 实拍（全部零键控、全屏 CopyFromScreen、不落 Steam 截图目录）

| 批次 | 站数 | 结果 | 目录 |
|---|---|---|---|
| chain4 D2 验证 | 23 | **23/23 success**，全 2560×1440，failed/黑帧/非前台 = 0 | `legM_shot2\shots_chain4\` |
| chain6 成品 | 26（23 主站 + 3 特写） | **26/26 success**，全 2560×1440，failed/黑帧/非前台 = 0 | `legM_shot2\shots_chain6\` |

- 接管判据：画面**无手枪、无双手、无 HUD**，yaw 与 plan 一致；console 无 viewcontrol 日志行属正常（multiplayer 版 Enable 不打日志）。
- 3 张特写（同一 sid=1857 错缝面，`cinderwall03b`）：`CAM_24` 正视 d≈352u、`CAM_25` 斜视 yaw=125（偏 35°）、`CAM_26` 近景 d≈100u（砖缝可数）。
- **过曝登记（如实）**：chain4 `CAM_01`（过曝像素 24.3%）、`CAM_07`（27.6%）、`CAM_08`（42.4%）目标面中心发白，细节不可判读；其余 20 站可判读，chain6 全批仅 `CAM_26` 近景局部高光（7.1%）。根因是直射光叠加（151 个 light 实体，`_light` 第 4 分量最高 320）在该面饱和，**不是抓图失败也不是材质错误**；如需返工，走"测图降光 0.45 重编 + 重拍 3 站"，不改成品光照。

---

信心指数：**8/10**。四手段面数与占比全部来自本轮落盘实算与探针复算，闸门全绿，退路与差异都已写明；扣 2 分：编译/实拍未回填，且 2 个不可拆块只做到"原因定位"，未解决。
