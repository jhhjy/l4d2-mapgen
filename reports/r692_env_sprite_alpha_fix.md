# R692：metro / cruise / skyisle 九图 env_sprite alpha=0 遗留清零与正式包收口

日期：2026-12-30（北京时间）｜类型：正式包缺陷修复 + 学习线纠偏 + 全链路实机验收｜执行：本机 Windows

## 1. 结论

- **问题范围**：正式包 9 套 27 图共 69 个 `env_sprite`，开工审计发现 **23 个** 因 3 分量 `rendercolor` 在 VBSP 字母序重排后由 `V_StringToColor32` 把 alpha 清 0 而完全不可见：**metro 11（c1/c2 各 3、c3 5）、cruise 3（每图 1）、skyisle 9（每图 3）**；其余 bridge/maze/city/highrise/island/wheat 0 违规。
- **源码修复**：4 个生成器文件共 5 处改为 4 分量 `rendercolor` 并补中文注释；九图全部重编译。
- **学习线 P1 现场纠偏**：R691 式“4 分量写 alpha=255、renderamt 保留旧值”在 metro_c3 终局导视柱大光晕上造成过曝截白（实拍可见整片白墙）。按 R692 只读学习线结论（L4D2 解析顺序为 rendercolor 覆盖 alpha，Spawn 亮度=alpha，有效 alpha≈A×brightness/255），将两个导视柱光晕统一为 **`rendercolor "255 176 64 190"` + `renderamt 190`**，有效 alpha≈142；重拍后过曝消失，恢复琥珀色相。
- **静态与打包**：VMF/BSP 双层静态审计 **23/23 不违规**（21 个 alpha=255 + 2 个导视 190），全实体仅 `rendercolor` 追加第 4 分量，其余零差异；BSP pakfile 独立审计 9/9 PASS（metro/skyisle 六图保留 DCT，cruise 保持无 DCT）；NAV 九图全部 `VERDICT=REUSE_NAV`，仅对齐头 `+12` 的 `bsp_size`；三套 VPK 以 R692 前正式包为基线仅替换 6 条 BSP/NAV，其余 **140** 条逐字节一致。
- **实机验收**：九图光晕探针 **9/9 PASS**，23 个精灵 NetProps 全部 `fx` 无 `EF_NODRAW`、`rm=5`、`alpha/brightness` 命中目标档位（21×255、2×190），**20 张 1280×720 截图主代理逐张目检**；metro_c1 信标运行时时序换色回归 **PASS**（琥珀→守点红→完成绿，packed 整数精确命中）；九关成品 VPK console 复测 **9/9 PASS**（Missing Hiding Spot=0、Corrupt navigation=0、致命报错 0）。
- **正式包归档**：`final_packages` 三套 VPK、`SHA256SUMS.txt`、`README.md` 已更新；未推送 GitHub。

## 2. 开工审计（只读）

脚本：`_r692_work/audit_env_sprite_vpk_r692.mjs`；日志：`logs/all_env_sprites_audit_r692.json`。

| 战役 | BSP 数 | env_sprite 总数 | 违规数 | 违规构成 |
|---|---:|---:|---:|---|
| metro | 3 | 11 | 11 | c1/c2 各 3（门禁卡琥珀/青、供电闸信标），c3 5（另加东西导视柱光晕） |
| cruise | 3 | 3 | 3 | 每图 `cruise_mech_beacon` 1 个 |
| skyisle | 3 | 9 | 9 | 每图三印 `sky_mech_seal_0/1/2` 各 1 个 |
| bridge/maze/city/highrise/island/wheat | 18 | 46 | 0 | 已在前序轮修复或本来为 4 分量 |
| **合计** | **27** | **69** | **23** | 全部为 rm=5、renderamt>0 但 rendercolor 仅 3 分量 |

说明：L4D2 BSP v21 的 `lump_t` 字段顺序为 `{version,fileofs,filelen,fourCC}`，每项 16B，起始偏移 8。

## 3. 源码修复（5 处，均带中文注释）

| 文件 | 位置/实体 | 修复后 rendercolor |
|---|---|---|
| `tool/lib/metro.mjs` | 门禁卡光晕（`glowColor`） | 琥珀 `"255 190 86 255"`；青 `"110 220 255 255"` |
| `tool/lib/metro.mjs` | `metro_mech_beacon` | `"255 160 48 255"` |
| `tool/coord2map.mjs` | `metro_finale_guide_glow_w/_e` | `"255 176 64 190"` 且 `renderamt=190`（P1 修正后） |
| `tool/gen_cruise.mjs` | `cruise_mech_beacon` | `"255 160 48 255"` |
| `tool/gen_skyisle.mjs` | `sky_mech_seal_0/1/2` | 东印 `"64 196 255 255"`；北/西印 `"255 160 48 255"` |

## 4. 学习线关键结论（只读，不改源码/游戏/repo）

产物：`reports/r692_study_env_sprite_runtime_and_guidance.md`、`reports/r692_study_sources.json`（56 条来源、15 条事实、9 条派生规则、4 套验证方案）。

- VBSP 实体键最终按非字母序逆序保存，`renderamt` 先被解析、`rendercolor` 后解析；**4 分量 rendercolor 的第 4 值会覆盖 renderamt 设置的 alpha**。
- `CSprite::Spawn` 用 `(A/255) × brightness` 作为有效不透明度；`renderamt=190` 配 `rendercolor alpha=255` 时实际仍按 255 画，190 档被吃掉。
- 对终局导视柱大光晕（scale=3.0、亮顶棚前）给出两级方案：同值 190/190（有效 alpha≈142）或 220/220（有效 alpha≈190）；本工程实拍选择 **190/190**，过曝截白消除且仍保持清晰琥珀光晕。
- `rendermode=5 TransAdd` 走 additive、有深度遮挡、无可见性查询/距离衰减；`GlowProxySize` 仅对 rm=3/9 有意义，rm=5 下作为防御值无害。

### 4.1 发现与纠偏记录

首轮按“4 分量 alpha=255 + 保留 renderamt=190”完成后，metro_c3 导视柱探针截图出现大片白过曝（旧截图归档在 `_r692_work/shots_archive_guide255/`）。按学习线 P1 改为 190/190 后仅重建 metro（`run_build_metro_r692b.ps1`，exit 0），重跑 DCT 注入、NAV 复用对齐、静态审计、重打包与 metro_c1/c2/c3 探针，最终包生效。21 个非导视精灵仍为 4 分量 alpha=255。

## 5. 构建 / DCT / NAV / 静态审计逐图结果

| 图 | 精灵数 | 最终 BSP 字节 | 相对基线 BSP 差 | 静态审计 alpha 档 | DCT 处理 | NAV 字节与复用 |
|---|---:|---:|---:|---|---|---|
| metro_c1 | 3 | 16,618,504 | -8 | 255 | 复用基线 PAKFILE 补回（9 条目） | 1,419,664；REUSE_NAV；头 +12：16618512→16618504 |
| metro_c2 | 3 | 17,162,160 | 0 | 255 | 同上（9 条目） | 1,364,191；REUSE_NAV；头不变（17162160） |
| metro_c3 | 5 | 18,113,930 | -6 | 255×3 + 190×2（eff 142） | 同上（9 条目） | 1,700,412；REUSE_NAV；头 +12：18113936→18113930 |
| cruise_c1 | 1 | 10,512,476 | +4 | 255 | 基线无 DCT，保持编译原样 | 918,374；REUSE_NAV；头 +12：10512472→10512476 |
| cruise_c2 | 1 | 10,333,720 | +4 | 255 | 同上 | 837,340；REUSE_NAV；头 +12：10333716→10333720 |
| cruise_c3 | 1 | 10,209,316 | +4 | 255 | 同上 | 624,620；REUSE_NAV；头 +12：10209312→10209316 |
| skyisle_c1 | 3 | 5,275,828 | -8 | 255 | 复用基线 PAKFILE（4 条目含 DCT） | 2,786,928；REUSE_NAV；头 +12：5275836→5275828 |
| skyisle_c2 | 3 | 5,467,607 | -9 | 255 | 同上（4 条目） | 2,786,968；REUSE_NAV；头 +12：5467616→5467607 |
| skyisle_c3 | 3 | 5,145,872 | -12 | 255 | 同上（4 条目） | 2,821,679；REUSE_NAV；头 +12：5145884→5145872 |

- **DCT 注入**（`inject_dct_r692.py` / `logs/dct_inject_r692.json`）：skyisle/metro 六图用 srctools 仅替换 PAKFILE lump，非 PAKFILE lump 逐项不变、DCT 路径引用核对通过、最终 PAKFILE SHA=同图基线；metro 新旧 cubemap 中 `cubemapdefault.hdr.vtf` 与 `c0_0_0.hdr.vtf` 存在同大小字节差，采用基线版避免回归。编译原始 BSP 备份在 `pre_dct_backup/`（旧 metro 备份已归档到 `archive_pre_dct_r692b/`）。
- **静态审计**（`static_audit_r692.mjs` / `logs/static_audit_r692.json`）：`all_ok=true`、`total_maps=9`、`total_sprites=23`、`bad_sprites=0`；VMF 与 BSP 双层校验通过；全实体多重集合对比**仅** 23 个精灵 `rendercolor` 追加第 4 分量，其余实体零差异（另 skyisle/metro 由 DCT 日志证明除 PAKFILE 外 lump 不变）。
- **BSP pakfile 独立审计**（`audit_bsp_pak_r692.py` / `logs/bsp_pak_audit_r692.json`）：`all_ok=true`、`issue_count=0`；metro 9 条目 2+2 cubemap、skyisle 4 条目 1+1 cubemap、cruise 20/20/24 条目 3+3 cubemap，zip CRC 全通过、DCT 哈希与基线一致。

## 6. 实机光晕探针（9/9 图，23/23 精灵，20 张截图）

方法：向临时副本地图注入 `point_viewcontrol` 多机位 + `logic_script r692_spr_probe.nut`；VScript 等待主机就绪并至少 15s 后枚举全部 `env_sprite`，按坐标匹配静态清单，校验 `(fx&32)==0`、`m_nRenderMode==5`、`m_clrRender` 高字节 alpha 与初始 `m_nBrightness` 等于目标档位，再启用相机抓图。所有临时副本/脚本已归档，游戏目录 `*r692*` 残留 0。

| 图 | 精灵数 | 预期/实读通过 | 截图数 | 目检结果 |
|---|---:|---|---:|---|
| metro_c1 | 3 | 3/3 | 2 | 巷道门禁卡琥珀光晕、控制区青蓝光晕清晰可见 |
| metro_c2 | 3 | 3/3 | 2 | 同上 |
| metro_c3 | 5 | 5/5 | 4 | 东/西导视柱琥珀光晕过曝截白消失；门禁卡琥珀/青正常；信标 190 档读回 142 |
| cruise_c1 | 1 | 1/1 | 1 | 走廊尽头信标琥珀光晕清晰 |
| cruise_c2 | 1 | 1/1 | 1 | 同上 |
| cruise_c3 | 1 | 1/1 | 1 | 同上 |
| skyisle_c1 | 3 | 3/3 | 3 | 东印青蓝、北/西印琥珀三印光晕清晰 |
| skyisle_c2 | 3 | 3/3 | 3 | 同上 |
| skyisle_c3 | 3 | 3/3 | 3 | 同上 |

截图位于 `D:\L4D2_Work\_r692_work\shots\*_r692.png`（1280×720）；旧 255 档导视对比图在 `shots_archive_guide255/`。

## 7. 机关信标运行时换色回归（metro_c1）

脚本：`r692_beacon_runtime_probe.py`；日志：`logs/beacon_runtime_probe_metro_c1_r692.json`、`logs/cons_rt_beacon_c1_r692.log`；`ok=true`。

- 隔离 addons，仅挂载 R692 metro 成品 VPK，启动 canonical `metro_c1`；F10 `script_execute r692_beacon_probe`，主机瞬移入守点区并锚定，读回 `metro_mech_beacon` 三态 `m_clrRender`：
  - idle 琥珀 = `-13590273`（255,160,48,255）
  - active 守点红 = `-13612801`（255,72,48,255）
  - done 完成绿 = `-8847520`（96,255,120,255）
- 三态 `fx=80`（不含 `EF_NODRAW` 0x20）、`rm=5`、`br=255` 全部通过；`[R661][METRO] script_loaded` 与 `state=IDLE` 正常，console 致命错误 0。
- 调试记录：首次探针在 loose 副本+旧 addons 下运行，`scripts/vscripts/metro_gameplay.nut` 被旧 `all15_metro` VPK 覆盖且 loose 副本未触发 `OnPostSpawn`，三态均为静态琥珀；改为隔离 addons + canonical VPK 地图后通过。说明最终验证口径必须以成品 VPK 为准。

## 8. 九关成品 VPK console 复测

脚本：`run_console_retest_r692.py`；日志：`logs/console_retest_r692.json`；结果 `all_pass=true`，地图 9/9，残留进程 `[]`，addons 保管/恢复 13/13。

| 战役 | 关卡 | load / pre / post | Missing Hiding Spot | Corrupt navigation | 致命错误 | 截图 | 耗时(s) |
|---|---|---:|---:|---:|---:|---|---:|
| metro | c1/c2/c3 | 全 True | 0/0/0 | 0/0/0 | 0 | 1280×720 PNG ×3 | 33.6 / 33.1 / 33.2 |
| cruise | c1/c2/c3 | 全 True | 0/0/0 | 0/0/0 | 0 | ×3 | 32.8 / 32.1 / 32.8 |
| skyisle | c1/c2/c3 | 全 True | 0/0/0 | 0/0/0 | 0 | ×3 | 32.5 / 32.8 / 32.7 |

校验规则：进图后先读 `console.log` 预检无报错才抓图；抓图校验 1280×720 且非白屏/错误弹窗；每图结束再读最终 console 复核。

## 9. 三套 VPK 重打包与正式包

脚本：`repack_campaigns_r692.mjs`、`update_final_packages_r692.py`；日志：`logs/repack_all_r692.json`、`logs/final_packages_update_r692.json`。

| 包 | 旧条目/字节 | 新条目/字节 | 未变条目 | 新增材质 | 最终 SHA256 |
|---|---|---:|---:|---:|---|---|
| `metro_campaign.vpk` | 92 / 116,191,052 | 92 / 116,191,038 | 86 | 0 | `a0b051c17f06be39dbec0b0133873107df5d4f67815f29fdd9eb47cca6e36dd3` |
| `cruise_campaign.vpk` | 38 / 41,848,575 | 38 / 41,848,587 | 32 | 0 | `eca6ca9d260a7e87e1972e29be5dc5b991cbf356954909dbb6dc63bc8faa43f8` |
| `skyisle_campaign.vpk` | 28 / 27,801,261 | 28 / 27,801,232 | 22 | 0 | `c1e20d081dd60730649af155916793546de8d43d9037f38fe9eed1d8c912a002` |

- 基线为 R692 开工前 `final_packages` 三包（副本在 `_r692_work/original_packages/`）；每套仅替换 3 张 BSP + 3 张 NAV，其余 140 条逐字节一致。
- `final_packages/SHA256SUMS.txt` 与 `README.md` 已同步（三行 SHA/字节/说明），复制后 SHA256 与重打包审计一致。

## 10. 局限与后续

- 本轮仅动 metro/cruise/skyisle 九图的三类精灵字符串；其余 6 套/18 图未重建，但开工审计确认 0 违规。
- 导视柱大光晕 190/190 的亮度档为实拍比较旧 255 白过曝后裁定，若后续玩家反馈偏暗可调至 220/220（有效 190）或重写档位；本轮以当前实拍清晰可辨且不截白为准。
- `r692_spr_probe.nut` 曾在 metro_c3 重跑后残留，已归档到 `game_loose_archive/r692_spr_probe_final_cleanup.nut`；游戏目录 `maps`/`scripts/vscripts`/`cfg` 的 `*r692*` 残留均为 0，无 vbsp/vvis/vrad/left4dead2 进程。

## 11. 产物清单

- 代码：`repo/tool/lib/metro.mjs`、`repo/tool/coord2map.mjs`、`repo/tool/gen_cruise.mjs`、`repo/tool/gen_skyisle.mjs`（未提交部分见 git commit）。
- 报告：`repo/reports/r692_env_sprite_alpha_fix.md`、`r692_env_sprite_alpha_fix_stats.json`、`r692_study_env_sprite_runtime_and_guidance.md`、`r692_study_sources.json`。
- 正式包：`D:\L4D2_Work\final_packages\{metro,cruise,skyisle}_campaign.vpk`、`SHA256SUMS.txt`、`README.md`。
- 工作区：`D:\L4D2_Work\_r692_work\`（脚本、logs、shots、baseline、original_packages、归档）。

**信心指数：9.2/10**（源码/学习线结论有行级来源与实测验证；九图静态/打包/实机探针/console 全通过；导视柱 190 档审美亮度为主代理实拍裁定，存在主观空间）。