# R506 长路线定版（2026-12-11 00:10，Get-Date 实取）

## 主线

从「能批量生成 15 张图」升级为「一条命令可复现、可玩、可看、可交付」。
判据只有一条：别人 clone 仓库，一条命令重建 15 图，双端哈希对得上，进游戏不黑不卡。

## 四段路（按依赖排序，不按喜好排序）

### P1 可复现（前置，1–2 天）
- A1 ✅（R506 已完成）统一 ID 分配器：把 `vmf.mjs` 及各注入脚本各自从 1 发号，改成全局自增 id 源。
  判据：任意产物 VMF 的 `"id"` 唯一率 100%；`vmf_renumber_ids.mjs` 跑一遍 Δ0 字节。
- A2 ✅（R506 已完成）图名稳定化：构建产物名去掉批次后缀，改由 manifest 记录批次。
  判据：同一逻辑图两次构建产物名一致；NAV 复用命中率 100%（现在带后缀必落空）。
- A3 🔶（R506 已完成 BSP 侧）15 图冷构建：`build_type_campaign.ps1` 逐类型三关编译，`tool/scan_artifacts.mjs` + `tool/merge_build_manifests.mjs` 出总账。
  现状：15/15 出 BSP、15/15 VMF id 唯一率 100%（`--check` 逐张验证）；geometry 哈希已入总账；NAV 0/15，等用户在场跑 navgen 再补。
  判据：两次冷构建 `bsp_geometry_sha256` 同哈希率 ≥ 90%（口径见 `tool/bsp_geometry_hash.mjs`：L4D2 lump 表从偏移 12 起，排除光照/PVS/pakfile/PHYSCOLLIDE/GAME_LUMP）。maze 三关已实测 3/3 一致。
- A4 九图 NAV 体检：island×3、metro×3、skyscraper×3 走 `-TroubleOnly`（48.9 s/张）。
  判据：主连通块 ≥ 95%，块数 >8 只报警。

### P2 可玩（2–3 天）
- B1 G-05 cruise 顶层孤岛收口（主块 ≥95%，块数 ≤8）。
- B2 G-06 竖向落差闸门（上行 >75 = 0，全 15 图）。
- B3 G-09 navgen 副作用清零（loose BSP 数量不变、无 .nav01、.navhold 不留）。
- B4 ✅（R506 已完成）V-05 maze c2/c3 `prop_dynamic` → `prop_static`：c2 转 85 个、c3 转 68 个，BSP 15,545,056→15,502,428 / 21,210,112→21,204,720 字节，vbsp 零新拒收。
- B5 BOT 走通 15/15（出生点→终点，换关可用）。

### P3 好看（3–4 天）
- C1 V-01 3D 天空盒：15 图实测 `sky_camera` 全为 0（原先记成 20 关，实测口径见 `reports/r506_p3_audit.md`）。
- C2 V-02 补 `env_sun`：实测缺太阳的是 maze 三关 + highrise c3 + island c3（共 5 关），其余 10 关已有 1 个 env_sun。
- C3 V-04 地形参数体系（只抄 HammeRR 42 个地形工具的参数，不抄实现）。
- C4 V-03 maze 三关夜雾（游戏内 `point_viewcontrol` 验收，不用 HammeRR 雾预览）。

### P4 交付（2 天）
- D1 桌面控制台四键：构建 / 预览（HammeRR 相机 JSON）/ 体检 / 发布。
- D2 仓库脱敏（738 个含本机绝对路径的文件）+ README + 转公开。

## 下一步立即开工

A1 + A2 同一批：统一 id 分配器 + 图名稳定化。
理由：A3 的双哈希表和 A4/B* 的 NAV 复用都压在这两项上；不做，后面每轮都要手工兜底。

## 与旧队列的关系

G-01（cruise 海面）判据③待用户拍板，暂挂；G-10 已闭环，转 A2 的复用验收。
V-01..V-05 全部并入 P2/P3，不再单独插队。


## R507 构建提速（2026-12-11）

### 已落地
- **vrad 单遍 LDR + HDR 块补齐**：15 张现役图的 `LIGHTING` 与 `LIGHTING_HDR` 逐字节相同，
  `-fast -both` 等于同一份光照算两遍。改为 `-fast -LDR` 后调用
  `tool/bsp_ldr_to_hdr.mjs --ensure` 补齐五个 HDR 块；若某图 HDR 真有独立数据（严格块非空且不同），
  自动回退 `-fast -both`。实现见 `tool/build_type_campaign.ps1`、`tool/coord2map.mjs`、
  `tool/gen_skyisle.mjs`、`tool/build_stage_compile.ps1`。
- **实测质量**：fresh vbsp+vvis+vrad(-LDR)+补齐 与 原 `-both` 产物比对，
  highrise c1 / island c3 / maze c1 的 LDR、HDR、FACES、WORLDLIGHTS、环境光块全部逐字节相同，
  BSP 总字节数也相同（高 27,205,564 / 海岛 16,588,168 / 迷宫 14,622,344）。
- **实测耗时**：vrad 单关耗时约减半（高楼 c1 56→30 秒，海岛 c3 48 秒）；highrise 三关
  vbsp 15.8 s + vvis 155.6 s + vrad 85.8 s = 257.2 s，原端到端约 355 s，约 1.38 倍。
- **阶段并行器** `tool/build_stage_compile.ps1`：默认 `-VisJobs 1`。实测 vvis 自己吃满 20 线程，
  三关并发 3 时每关从 57 秒涨到 118–143 秒，几乎不省墙钟；保留该参数只给少核/小图场景用。

### 已否定
- **减少反弹次数不提速**：`-bounce 5`、`-bounce 1` 与默认（能量阈值停在 10 次）实测都是 56 秒，
  说明 vrad 的耗时在直接光/最终采样，不在高阶反弹；不要接 `-bounce` 进链。
- **vvis 并发**：三关并发把单关 vvis 拖到 118–143 秒，没有收益。

### 质量闸门
任何改 vrad 参数的提速都必须过：LDR/HDR 五个块逐字节相同；否则回退 `-both`。

## R507b VVIS++ 实验（2026-12-11）

- VVIS++（Tools++ 2026-10-26）支持 L4D2，`-fast` 在 highrise c1 把 vvis 从 43.2 s 降到 0.8 s，
  高楼三关 vvis 155.6 s → 3.1 s，三关总构建 257.2 s → 104.6 s（2.46×）。
- 但 VVIS++ 输出不是逐字节等价：maze c1 上 VVIS++ 全量相对 stock 全量漏 73 个 PVS 簇（FAIL）；
  VVIS++ `-fast` 漏 0 簇，是 stock 全量的保守超集（PASS）。
- 因此只做成可选 `-VisPP`：`build_stage_compile.ps1`、`build_type_campaign.ps1`、`coord2map.mjs`、
  `gen_skyisle.mjs` 支持；默认仍用 Valve vvis。质量闸门 `tool/bsp_vis_compare.py`。
- 高楼 stock 全量基线 20+ 分钟未跑完，高楼质量闸门仍缺；未过闸前不得把 `-VisPP` 设为默认。
