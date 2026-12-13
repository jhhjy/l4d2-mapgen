# R507 构建提速实测报告（2026-12-11）

## 结论

这一轮先把「算法层」能不动 Valve 闭源二进制就落地的部分做完，再动构建管线。

- **落地**：vrad 从 `-fast -both`（LDR/HDR 两遍）改为 `-fast -LDR` 单遍，再用
  `tool/bsp_ldr_to_hdr.mjs` 把 HDR 块用 LDR 块补齐。实测成品光照块与 `-both` **逐字节相同**。
- **未落地**：GPU 求交、自适应采样、真正的反弹终止。这三项要改 vrad 内部，
  而本机只有 Valve 的闭源 `vrad.exe`，没有源码；强行做等于自研整个 vrad，本轮不做。
- **已否定**：`-bounce 5` / `-bounce 1` 不提速；vvis 三关并发不提速。

## 实测耗时

| 场景 | vbsp | vvis | vrad | 合计 | 原端到端 | 倍数 |
| --- | --- | --- | --- | --- | --- | --- |
| highrise c1 单关（fresh） | 5.4 s | 42.0 s | 30.0 s | 77.4 s | 约 118 s | 1.52× |
| highrise 三关（VisJobs=1） | 15.8 s | 155.6 s | 85.8 s | 257.2 s | 约 355 s | 1.38× |
| island c3 单关（fresh） | 5.0 s | 1.2 s | 48.1 s | 54.3 s | 约 104.7 s | 1.93× |
| maze c1 单关（fresh） | 1.3 s | 0.6 s | 13.7 s | 15.6 s | 未单测 | — |

数据来源：`D:\L4D2_Work\_r507\stage_test\stage_logs\`、`fresh_ldr\`、`fresh_island\`、`fresh_maze\`
下的 `vbsp_*.log` / `vvis_*.log` / `vrad_*.log`；三关合计按逐关日志相加（不是并发墙钟最大值）。

## 质量比对

对 highrise c1 的 fresh 构建（vbsp + vvis + vrad `-LDR` + HDR 补齐）与原 `-both` BSP
逐 lump 比对：

- 64 个 lump 里 **62 个逐字节相同**，包括 LIGHTING、LIGHTING_HDR、FACES、FACES_HDR、
  WORLDLIGHTS、WORLDLIGHTS_HDR、两个 LEAF_AMBIENT_INDEX、两个 LEAF_AMBIENT_LIGHTING；
- 只有 29 PHYSCOLLIDE 与 40 PAKFILE 不同——这两个正是已知会带 vbsp 顺序/时间戳抖动的块；
- BSP 总字节数相同：27,205,564。

island c3、maze c1 同样验证了光照块逐字节相同，BSP 总字节数分别 16,588,168 / 14,622,344。

15 张现役图的 `LIGHTING` 与 `LIGHTING_HDR` 全部逐字节相同（扫描脚本输出 15/15 SAME），
这是能单遍 LDR 的前提。

## 安全回退

补齐器只接受「严格块（FACES / LIGHTING / WORLDLIGHTS）的 HDR 为空或已与 LDR 相同」的情况。
若某张图 HDR 块非空且与 LDR 不同，`--ensure` 返回 1，构建链自动回退 `vrad -fast -both`。
所以未来出现真正独立的 HDR 光照图，不会拿质量换速度。

## 已否定项

- `-bounce 5`、`-bounce 1`：highrise c2 都是 56 秒，与默认一致；耗时不在高阶反弹。
- vvis 三关并发：单关从 57 秒涨到 118–143 秒，墙钟几乎不省；`build_stage_compile.ps1`
  默认 `-VisJobs 1`。
- vrad 三关并发（各 7 线程）：116 秒 vs 串行 168 秒，有 1.45×，但单关光照块仍逐字节相同；
  仅在确认线程数不改变成品的图上才值得开。

## 改动文件

- `tool/bsp_ldr_to_hdr.mjs`：HDR 块补齐器，`--check` / `--apply` / `--ensure`。
- `tool/build_stage_compile.ps1`：按阶段编译一批 VMF，默认 vvis 串行、vrad 单遍 LDR + 补齐。
- `tool/build_type_campaign.ps1`：迷宫与后置重编走 `Invoke-VradFast`。
- `tool/coord2map.mjs`：coord2map 系内部编译改 `-LDR` + 补齐 + 回退。
- `tool/gen_skyisle.mjs`：天空岛编译改 `-LDR` + 补齐 + 回退。
- `docs/roadmap.md`：记录 R507 结论。

## 剩余瓶颈

highrise 三关 257 秒里，vvis 155.6 秒仍占 60%，vrad 85.8 秒占 33%，vbsp 15.8 秒占 6%。
下一步要再快，只能动 vvis（VVIS++ 或自研 portal 可见性）或做构建缓存；
GPU/自适应采样必须自研 vrad，投入远大于收益，暂不启动。
