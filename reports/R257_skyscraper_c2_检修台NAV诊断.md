# R257 skyscraper_c2 检修台 NAV 诊断

日期：2026-12-01  
目标图：`skyscraper_c2`  
结论：**正式 BSP / VMF / NAV 均未改动**；R257 只完成诊断与探针验证，正式写回 0 项。

## 1. 本轮目标

R251 在 `skyscraper_c2` 屋顶加了 24 高检修台（主台 `x -3141..-3055 / y -335..-236 / z376..400`）和北侧 12 高踏步。R256 后全 15 图里，这是唯一“有台面、但 BOT 从未上台”的明确欠账。R257 的目标是让检修台拥有可用 NAV，并让 3/3 BOT 实走上台；如果 NAV 不可用，就不写正式。

## 2. 硬结果

- 正式 `skyscraper_c2.bsp`：`30,585,153 B / 48C8D238C6B9CEB1C7445448E11DB80E3AC498C26CCB1ADA17C1B1658427B41D`
- 正式 `skyscraper_c2.vmf`：`5,424,570 B / 5A18EEFD0D9CB1E414290F806CCAC6AC17B98EF01F1AC16159982A7E57729DDD`
- 游戏 `skyscraper_c2.bsp`：与正式 BSP 同哈希。
- 游戏 `skyscraper_c2.nav`：`3,604,582 B / 8288302D31011EED6A2B3F517D9FBCFBC4C7BD347C7BE74B36D21DA6A17FBB11`，头 offset 12 = `29,321,868`，仍与 BSP `30,585,153` 不匹配。
- 本轮没有把这些候选 NAV 写进正式 `maps/skyscraper_c2.nav`，也没有改正式 VMF/BSP。

## 3. 候选 NAV 与 BOT

第一轮正式 BSP 复制探针：

- `_r257_bot_probe.bsp`：`30,498,469 B / 7B0C78C6F59A355CDCB972E4EE66EA2E38D9045CE6CD1C2902B580FE3F8ECA32`
- 候选 NAV：`3,597,162 B / 0F6440F80D08ABCF8CBCFBDDD35318BC34B1C521F878457A102058B15456979A`
- `nav_generate` 生成 `3,378` 面，耗时约 33.4 秒。
- BOT 审计 `pass=false`、`bots_on_deck=0`；BOT1/BOT2 `max_z=388.031`，只在北踏步；BOT3 `max_z=412.281`，但没有落在严格主台；最终三人回到 `z376.031`。
- 预载候选 NAV 重测仍 `pass=false`、`bots_on_deck=0`、三名 BOT 最终 `z376.031`。
- `setpos` 把本地人类放 `(-3095,-315,400)` 失败，最终落回 `(-2957.71,-151.32,387.453)`；`human_on_deck=false`。

关键 NAV 查询（候选 NAV，`GetNearestNavArea(pos, 300, false, true)`）：

| 查询点 | 最近面 |
| --- | --- |
| ground | `id=283 c=-2912.5,-212.5,376.031` |
| step | `id=283 c=-2912.5,-212.5,376.031` |
| deck_north | `id=283 c=-2912.5,-212.5,376.031` |
| deck_center | `id=283 c=-2912.5,-212.5,376.031` |
| deck_south | `id=683 c=-3100,-425,356.031` |
| deck_east | `id=283 c=-2912.5,-212.5,376.031` |
| deck_west | `id=618 c=-3225,-325,356.031` |

即 **z400 主台和 z388 北踏步没有 NAV 面**，最近面全部是屋顶地面或台下。

## 4. 本轮排除的三个原因

### 4.1 不是“踏步太窄”

把北踏步从 `y -236..-224` 加深到 `y -236..-204`，只跑 `vbsp`，再 `nav_generate`：

- 探针 VMF：`5,197,062 B / 3C79117487D74030E546DFBEBFA04D59C943E0A80B7C582C15DFA19E29BE2F77`
- 探针 BSP：`6,784,006 B / 703C63CBB0FE40E80D284A5A06741A81918FA9C0B7B5149A9106C821F061F6E8`
- 结果仍是 `3,378` 面，最近面与候选完全一致，台面仍无面。

### 4.2 不是空调碰撞

删除 `r251_skyscraper_c2_roof_ac`，只跑 `vbsp`，再 `nav_generate`：

- 探针 VMF：`5,196,822 B / 409353C49AE258C0DD52137627F66683A3BECFB15624105E4FA79C79E8B7BEB2`
- 探针 BSP：`6,783,932 B / 386C48A34918DC583E1E0F2E0BFA09BB847325B4C206EA02CCBA915DC0A6A030`
- 结果仍是 `3,378` 面，查询中心不变，台面仍无面。

### 4.3 不是 func_detail 被 NAV 生成忽略

把主台和三级踏步从 `func_detail` 移到 `worldspawn`，并做三级 8 高 / 16 深踏步：

- 三级踏步：`step1 z384 / step2 z392 / step3 z400`，每级深 16、宽 86。
- 世界 brush 探针 VMF：`5,198,794 B / 350EA1FB171ECCBEC717978116A1E3B4D3B3BC18ECB4659DF85DE1A74BA3F5F0`
- BSP：`6,788,524 B / DEEA9D4BCE99A200CF60D94A115C9D2BE67C5E5A6B4B8E53F17D825F4286A2F0`
- BSP 内 `deck` brush 已确认 `BSPContents.SOLID`，顶面 `z=400`；`step3` 顶面也是 `z=400`。
- 物理碰撞 lump 比正式 BSP 多 `688 B`，说明台面/踏步碰撞确实编译进了 BSP。
- 最终 NAV：`3,597,162 B / FC7BA1A97E91D52C8750C013F9FD398B6C2ECCD705DA23B7BBC32A52740C51F7`。
- 仍然 `3,378` 面；台面/踏步查询全部指回地面。
- 进一步枚举全图：`z > 390` 的 NAV 面有 `56` 个，但检修台 `x -3141..-3055 / y -335..-236` 范围内一个都没有。说明不是整张图不生成高台 NAV，而是**这块台面位置被 NAV 采样跳过**。

## 5. 关键流程修正：nav_save 抢跑

本轮发现之前“`nav_save` 只写 42 B”不是生成失败，而是 **`nav_generate` 异步**：

- 旧绑定 `nav_generate;nav_save` 会在生成刚开始时立刻保存，得到 `42 B` 空壳；
- 控制台随后才出现 `Sampling walkable space...`、`Creating navigation areas...`、`Custom game-specific analysis...`；
- 改成 `nav_generate` 后等 60 秒，再单独 `nav_save`，得到完整 `3,597,172 B / 04BA...`（三级踏步探针）。
- 即使使用这份“生成完成后再保存”的最终 NAV，台面/踏步仍然没有 NAV 面。这个流程修正排除了“只是保存太早”的可能。

## 6. 结论与下一步

R257 的硬结论：

1. `skyscraper_c2` 正式 NAV 仍是旧文件，不能写候选。
2. 台面几何存在、碰撞存在、world brush 存在，但 `nav_generate` 在台面位置不产生 NAV 面。
3. 踏步加深、移除空调、改三级踏步、改 world brush 都不是充分修复。
4. R257 实质正式改动 0/15；15 图覆盖仍是 15/15 已建、15/15 有历史实质优化记录。

下一步只有两条可验证路线：

- **A. 手工 NAV 面**：在候选 NAV 中直接补 4 个台面/踏步 NAV 面并连到屋顶地面，再做 BOT 回归；不再依赖 `nav_generate` 的自动采样。这是 R254 报告里已经写过的“下一轮必须换手工 nav 面”的方向。
- **B. 改台面形态**：把检修台改成贴着现有 NAV 地面的低台（或把主台降到已有 NAV 标高的平台），用现有地面 NAV 直接连通；这会牺牲 24 高检修台的视觉高差，需要用户确认是否接受。

在这两条路线验证前，不建议继续重复 `nav_generate` 探针；也不把候选 NAV 写正式。

## 7. 证据文件

- `reports/r257_skyscraper_c2_bot_audit.json`
- `reports/r257_skyscraper_c2_bot_console.log`
- `reports/r257_skyscraper_c2_retest_audit.json`
- `reports/r257_skyscraper_c2_setpos_audit.json`
- `reports/r257_nav_nearest_audit.json`
- `reports/r257_step_nav_audit.json`
- `reports/r257_noac_probe_audit.json`
- `reports/r257_stair_navgen_audit.json`
- `reports/r257_worlddeck_navgen_audit.json`
- `reports/r257_worlddeck_nav_nearest_audit.json`
- `reports/r257_worlddeck_nav_nearest_console.log`（含 56 个高台面枚举）
- `maps/campaign/_r257_stair_probe.vmf/.bsp`
- `maps/campaign/_r257_worlddeck_probe.vmf/.bsp`

## 8. 信心指数

**5/10**。几何与 NAV 硬证据充分；根因仍未定位到具体 NAV 采样/阻挡机制，手工 NAV 与降台两条路线都未验证。
