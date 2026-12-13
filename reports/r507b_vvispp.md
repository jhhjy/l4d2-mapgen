# R507b VVIS++ 实测与质量闸门（2026-12-11）

## 结论先说

VVIS++ 的 `-fast` 是当前看到的最大的管线提速点：高楼单关 vvis 从 43.2 秒降到 0.8 秒，
三关从 155.6 秒降到 3.1 秒。但它**不是逐字节等价**，所以本轮只做成可选开关，默认仍走 Valve 原版；
必须先用 `tool/bsp_vis_compare.py` 过 PVS/PAS 闸门，才能考虑用于成品。

工具来源：ficool2 的 Tools++（`vvis++.exe` / `vrad++.exe`，2026-10-26 版），官方说明支持
L4D2 BSP，识别到 `Detected L4D2 lump format`。下载走 `ghproxy.net` 镜像，原 GitHub 直连超时。

## 实测数据

| 测试 | Valve 原版 | VVIS++ | 倍数 |
| --- | --- | --- | --- |
| highrise c1 `-fast` | 43.2 s | 0.8 s | 54× |
| highrise 三关 vvis 合计 | 155.6 s | 3.1 s | 50× |
| highrise 三关总构建（vbsp+vvis+vrad） | 257.2 s | 104.6 s | 2.46× |
| maze c1 `-fast` | 0.6 s | 0.46 s | 1.3× |
| maze c1 全量（非 fast） | 141.2 s | 35.5 s | 4× |

数据来源：
- 原版：`D:\L4D2_Work\_r507\stage_test\stage_logs\stage_compile_report.json`、`vvispp\vvis_stock_fast.log`、`vvispp\maze_stock_full.log`
- VVIS++：`D:\L4D2_Work\_r507\stage_pp_hr\stage_logs\stage_compile_report.json`、`vvispp\vvispp_hr.log`、`vvispp\maze_pp_full.log`
- 注意：`stage_stock_hr` 那次因同时跑海岛全量 vvis 抢核，vvis 79.7/113.3/96.3 秒不是干净基线，不能拿它算倍数；干净基线用 `stage_test`。

## 质量闸门（关键）

新增 `tool/bsp_vis_compare.py`：逐簇比较 PVS（可见）和 PAS（可听），
候选必须**包含**基线全部可见/可听簇（允许候选多出，绝不允许漏）。

maze c1 结果（基线 = stock 全量 vvis）：

- VVIS++ `-fast`：PVS 漏簇 **0**，PAS 漏簇 **0** → PASS（保守超集）
- VVIS++ 全量：PVS 漏簇 **73**（103 位），PAS 漏簇 0 → FAIL

所以：

1. **不能用 VVIS++ 全量直接替换 stock 全量**——它确实会漏掉 stock 认为可见的 73 个簇。
2. **VVIS++ `-fast` 可以过闸**：它比 stock 全量更保守（多看到 105,245 个 PVS 位、43 个 PAS 位），
   同时比 stock `-fast` 更紧（PVS 平均 337.2 位 vs stock fast 342.8 位），属于「更少过绘、但不漏」。
3. 高楼 c1 的 stock 全量跑了 20+ 分钟仍未完成，已停止；因此高楼目前只验证了
   「pp fast ⊇ pp full」和「pp fast ⊆ stock fast」，**还没有 stock 全量基线**，不能宣布高楼质量闸门通过。

## 集成方式（默认关闭）

- `tool/build_stage_compile.ps1`：新增 `-VisPP <vvis++.exe>`，报告里写 `vis_engine`。
- `tool/build_type_campaign.ps1`：新增 `-VisPP`，迷宫分支、后置重编、coord2map、天空岛都会透传。
- `tool/coord2map.mjs`：新增 `--vvispp <path>`，文件不存在自动回退原版。
- `tool/gen_skyisle.mjs`：新增 `--vvispp`；邮轮 `gen_cruise.mjs` 暂不支持，仍走原版。
- 所有路径的 vrad 仍是 `-fast -LDR + HDR 补齐`，不因 VVIS++ 改变光照口径。

实跑：
- 迷宫三关 `r507b_maze_pp`：Status OK，LDR/HDR 三关全部 SAME。
- 高楼三关 `r507b_hr_pp`：用 `-VisPP` 跑 coord2map 全链，验证透传与编译。

## 下一步

1. 给高楼找一条可接受的 stock 全量基线（或换小图/降簇数），把 `bsp_vis_compare.py` 跑到 PASS。
2. 过闸后做一次游戏内 smoke + 同机位截图 A/B（VVIS++ fast vs stock fast），确认无 pop-in/漏光。
3. 三项都过，才把 `-VisPP` 从实验开关改成默认；否则只用于迭代期的快速预览，成品仍走原版。
