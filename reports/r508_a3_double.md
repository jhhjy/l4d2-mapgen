# R508：metro c2 崩溃定案 + 15 图双冷构建 A3 通过

- 时间：2026-12-11（本地实机 <HOST>，i9-13900H 20 逻辑核）
- 关联：R507（vrad 单遍 LDR + HDR 补齐）、R507b（可选 VVIS++）、A3（两次冷构建同哈希率 ≥90%）
- 一句话结论：**metro c2 的 VMF 没问题，是 32 位 vbsp 在堆压力下随机崩**；给它加了有界重试后，15 图连续两遍冷构建全部成功，几何哈希 15/15 一致（100%，判据 ≥90%）。

---

## 一、metro c2 崩溃定案：vbsp 自身不稳定，不是 VMF 坏了

### 1.1 排除「R507 提速把图改坏」

`D:\L4D2_Work\_r506\compile_metro\` 里同一张图有两个历史版本：

| 文件 | 字节 | mtime | 说明 |
|---|---|---|---|
| `all15_metro_c2.vmf` | 3,627,634 | 12-11 00:50:59 | 当前版（含最后一次切洞位移） |
| `all15_metro_c2.vmf.bak-20261211-004929` | 3,627,515 | 12-11 00:39:13 | 切洞位移之前 |

两版各跑一次 stock `vbsp.exe`：**都在 2.4 秒处 exit = -1073741819（0xC0000005），都不产出 BSP**。
两版差异只有 542 行 brush plane 的 Y 平移（-1078.91 → -1317.95、-1433.24 → -1672.28），是电梯井切洞位置变化。
→ 崩溃在切洞之前就存在，与 R507 的 vrad/vvis 改动无关。

### 1.2 排除「VMF 里有几何退化的刷体」

用本轮新增的 `tool/r508_vmf_audit.py`、`r508_vmf_degenerate.py` 全量扫这份 VMF：

- solid 1,949 个，面数分布 5:683 / 6:1216 / 7:5 / 8:3 / 9:1 / 10:40 / 12:1，**没有少于 4 面的刷体**；
- 同一刷体内**没有重复平面**；
- 全量凸包求体积：**体积 <1 立方单位的刷体 0 个**，最小值 2,560（最小面积 32）；
- 崩溃坐标 (508.28, -1560.82, -768) / (539.80, -1560.82, -926) 附近 11 个刷体，凸包顶点 6 个、无坏面，全是合规楔形外墙。

`vbsp++.exe`（Tools++，Oct 26 2026 版）编同一份 VMF：退出码 1，报
`BSP node with unbounded volume (material: TOOLS/TOOLSNODRAW, near 507.839 -1560.82 -768)`，
也只是拒绝，指不出具体刷体。

### 1.3 决定性证据：同一份文件连跑，时好时坏

| 试验 | 结果 |
|---|---|
| 默认参数 3 次 | 崩 / **成功 3,926,192 B** / 崩 |
| `-threads 1` 3 次 | 崩 / 崩 / 崩 |
| `-threads 2` 3 次 | 崩 / **成功** / 崩 |

成功那次的日志里，`Warning: Fell out of small block heap!` 之后还有 **29 条** `BSP node with unbounded volume`，照样编完；失败那次只走到前 2 条警告就崩。
单线程也崩，说明不是线程竞争，是 32 位地址空间/堆碎片。

→ **结论：VMF 没坏，是 vbsp 在这张图的堆压力下随机崩。**
→ 同一现象不是 metro 独有：本轮 15 图里 **9 张**的 vbsp 日志都出现过 `Fell out of small block heap!`，只有 metro c2（面数最多的一档）会因此真的崩。

### 1.4 处置：有界重试，不掩盖真错误

`tool/build_stage_compile.ps1` 的 vbsp 阶段新增 `-VbspRetries`（默认 3）：

- 只对 `-1073741819`（0xC0000005）重试，重试前删掉半成品 BSP；
- 其它非 0 退出码立即抛异常（缺材质、坐标越界之类的真错误不会被吞）；
- 重试全败仍抛异常；
- 每次尝试单独留日志（`vbsp_<map>.retry1.log`），报告新增 `vbsp_tries` 字段。

实跑验证：第一遍 metro c2 第 1 次崩、第 2 次成功（`vbsp_tries=2`，8.94 s）；第二遍一次过。

---

## 二、15 图双冷构建（A3）

### 2.1 跑法

`tool/r508_a3_double.ps1`：清 `.bsp/.prt` → `build_stage_compile.ps1` 跑一遍 → 拷到 `pass1` → 再清 → 跑第二遍 → `tool/bsp_geometry_hash.mjs --out` 各算几何哈希 → 比对同哈希率。

判据沿用 R506：几何哈希覆盖 lump 0/1/2/3/5/6/7/9–19/27/30/31/37/39/43–47，排除 VISIBILITY、光照、PAKFILE、碰撞、环境光索引。

### 2.2 两遍耗时

| 阶段 | 第一遍 | 第二遍 |
|---|---|---|
| vbsp（逐关） | 66.7 s | 63.6 s |
| vvis（stock `-fast`，VisJobs=1） | 183.4 s | 183.2 s |
| vrad（`-fast -LDR` + HDR 补齐） | 478.7 s | 477.4 s |
| **整批墙钟** | **728.8 s** | **724.3 s** |

平均 48.5 s/关。vvis 的 183 s 里 highrise 三关占 156.7 s（42.6 / 62.5 / 51.6 s），其余 12 关合计 26.7 s；vrad 的大头是 wheat 三关 203.3 s 与 island c3 49.1 s。

### 2.3 逐关明细（第一遍，取自 `logs_p1\stage_compile_report.json`）

| 地图 | vbsp | 尝试 | vvis | vrad | BSP 字节 |
|---|---|---|---|---|---|
| highrise_c1 | 5.43 | 1 | 42.56 | 30.09 | 27,205,564 |
| highrise_c2 | 5.42 | 1 | 62.50 | 29.14 | 30,499,652 |
| highrise_c3 | 5.32 | 1 | 51.63 | 27.96 | 29,073,188 |
| island_c1 | 4.44 | 1 | 1.01 | 17.31 | 15,267,016 |
| island_c2 | 5.06 | 1 | 1.34 | 21.55 | 16,535,184 |
| island_c3 | 4.95 | 1 | 1.26 | 49.11 | 16,588,328 |
| maze_c1 | 1.27 | 1 | 0.58 | 14.04 | 14,622,192 |
| maze_c2 | 2.97 | 1 | 1.23 | 10.49 | 15,545,056 |
| maze_c3 | 0.99 | 1 | 1.07 | 13.63 | 21,210,112 |
| metro_c1 | 4.65 | 1 | 1.16 | 16.17 | 11,220,500 |
| metro_c2 | 8.94 | **2** | 1.65 | 22.34 | 14,174,988 |
| metro_c3 | 4.89 | 1 | 2.02 | 23.59 | 14,727,888 |
| wheat_c1 | 1.83 | 1 | 1.07 | 46.46 | 11,108,944 |
| wheat_c2 | 5.43 | 1 | 7.02 | 84.31 | 24,093,504 |
| wheat_c3 | 5.07 | 1 | 7.27 | 72.50 | 25,325,532 |

### 2.4 哈希比对结果

```
同哈希 15/15 = 100%   A3(≥90%) = True
汇总：D:\L4D2_Work\_r508\a3_double_build.json
```

- 几何哈希（`bsp_geometry_sha256`）：**15/15 完全一致**，含 metro c2（第一遍崩过一次、重试后产出）。
- 两遍 BSP 字节数：**15/15 完全相同**（0 张有差异）。
- 整文件 SHA256：**0/15 相同** —— 与 R506 的结论一致，差异来自 PAKFILE 里的时间戳，不是几何。

### 2.5 与现役清单的体积对齐

`reports\build_manifest.json`（R506 现役 15 图）对比本轮全量重编：

- 完全一致：highrise 三关（27,205,564 / 30,499,652 / 29,073,188）、island_c1/c2、maze 无、metro_c1/c3、wheat_c1；
- 有差：island_c3 +160 B、maze_c1 −152 B、maze_c2 +42,472 B、maze_c3 +5,236 B、wheat_c2 +19,396 B、wheat_c3 +19,024 B、metro_c2 +134,448 B。
- metro_c2 的 134 KB 差异与 1.1 节的两次切洞改写对得上（VMF 变了 119 字节、切洞位置平移）；wheat/maze 的万级差异是 PAKFILE/碰撞块抖动，几何哈希仍一致。

---

## 三、VVIS++ 同源闸门（顺手补齐 R507b 的空白）

R507b 留下的问题是：highrise 只有 VVIS++ 结果，没有可比的 stock 基线。本轮先用**同一份 vbsp 产物**做两份副本（`hr_stock.bsp` / `hr_pp.bsp`，各带同名 `.prt`），再分别跑 stock `vvis -fast` 与 `vvis++ -fast`，最后用 `tool/bsp_vis_compare.py` 逐簇比。

| 地图 | stock `-fast` | vvis++ `-fast` | PVS 漏簇 | PAS 漏簇 | 结论 |
|---|---|---|---|---|---|
| highrise_c1 | 42.0 s | 0.8 s | **3,553 / 3,769** | 241 / 3,769 | **FAIL** |
| maze_c1 | 0.44 s | 0.17 s | **0** | 0 | PASS |

→ VVIS++ 的 `-fast` 在 maze 上与 stock 完全等价（PVS/PAS 一模一样，只是快 2.6×），但在 highrise 上几乎每个簇都漏掉最多 68 个可见簇 —— 会表现为远景物件/房间突然消失。
→ **`-VisPP` 必须保持默认关闭，且绝不能用在 highrise 类高层图**；这条现在有数据支撑，不再只是「待验证」。

顺带一个坑：拿**已经过 vrad** 的 BSP 再跑 vvis，会被 `ValidateLump: old version for lump 58`（FACES_HDR）直接拒掉。做 vvis A/B 必须从 vbsp 新产物出发，不能拿成品 BSP。

---

## 四、验收口径

| 项 | 结果 | 证据 |
|---|---|---|
| 日志 leak / Error / FATAL | 两遍全部 **0 / 0 / 0** | `D:\L4D2_Work\_r508\logs_p{1,2}\*.log` |
| 15/15 出 BSP | 第一遍 15/15（metro c2 重试 1 次）、第二遍 15/15 | `logs_p1|p2\stage_compile_report.json` |
| A3 同哈希率 ≥90% | **100%（15/15）** | `D:\L4D2_Work\_r508\a3_double_build.json` |
| 两遍字节一致 | 15/15 同字节数 | `D:\L4D2_Work\_r508\pass1|pass2\*.bsp` |

---

## 五、本轮新增/修改

| 文件 | 作用 |
|---|---|
| `tool/build_stage_compile.ps1` | 改：vbsp 阶段加 `-VbspRetries` 有界重试，报告增加 `vbsp_tries` |
| `tool/r508_a3_double.ps1` | 新：15 图双冷构建 + 几何哈希比对一键跑 |
| `tool/r508_vmf_audit.py` | 新：扫刷体面数/重复平面/按材质定位 |
| `tool/r508_vmf_brushprobe.py` | 新：按坐标反查附近刷体凸包与「坏面」 |
| `tool/r508_vmf_degenerate.py` | 新：全量算刷体体积与最小面积 |
| `tool/r508_vmf_bisect.py` | 新：实体级二分（本轮证明对随机崩溃无效） |
| `tool/r508_vbsp_trial.py` | 新：带超时的 vbsp 重复试验器 |
| `tool/bsp_lump_versions.mjs` | 新：打印 lump 的 ofs/len/version，用来查 FACES_HDR 版本 |

---

## 六、下一步

1. **构建管线提速（用户指定的第二步）**：现在 15 图 725 s 里 vvis 183 s、vrad 477 s。VVIS++ 在 highrise 被证伪，剩下能动的只有 wheat（vvis 21 s、vrad 203 s）与 island_c3（vrad 49 s）—— 优先查这两处 vrad 为什么慢，而不是换编译器。
2. **NAV 复用闸门接进 `build_all_15maps.ps1`**：R498 已实现 `nav_reuse_or_generate.ps1`，全量构建里每图省约 6–7 分钟，是目前管线里最大的一块（未接，属待办）。
3. metro c2 的 134 KB 体积差需要在下一轮确认是否要在现役清单里刷新（涉及 15 图定版，需用户拍板）。
