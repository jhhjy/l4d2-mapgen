# R92 海岛 c3 植被贴地

时间：2026-11-28 01:05–01:12（Asia/Shanghai）

## 本轮目标

`island_c3`。只处理静态植被/岩石的落点高度，不改几何、天气、光照、换关、mission 文本。

## 关键发现

审计 184 个静态道具时，不能只看“离地高差”：

- 17 个 `props_foliage` 的原始原点离地 ≥40 单位，但其中 6 个其实站在 `planter001_128/192/320` 或岩石模型上，不是悬空。
- 另有 1 个金属梯高差 40.44，不属于植被，未动。
- 剩余 13 个属于明确高差 ≥25 的悬空植被/岩石；再加 6 个花盆/岩石支撑对象，本轮共修正 19 个。
- 8–24 单位的 13 个斜坡候选保留，避免把正常埋深当成悬空。

## 改动明细

花盆/岩石支撑的 6 个：

| 原坐标 Z | 模型 | 下沉 |
|---|---|---|
| 632.03 | `mall_grass_bush01` | 13.49 |
| 682.71 | `mall_grass_bush01` | 13.49 |
| 776.70 | `mall_grass_bush01` | 13.49 |
| 860.25 | `mall_grass_bush01` | 13.49 |
| 632.03 | `urban_fern01` | 11.44 |
| 682.71 | `urban_fern01` | 11.44 |

明确悬空的 13 个，下沉 25.91–56.17 单位：

| 坐标 | 模型 | 下沉 |
|---|---|---|
| 3047.77, 1965.90 | `mall_grass_bush01_dirt` | 27.81 |
| -2228.98, -1269.58 | `urban_bush01` | 53.22 |
| -1854.43, -458.78 | `weed_patch01` | 56.17 |
| -822.02, 506.32 | `urban_bush01` | 50.98 |
| -87.59, 891.15 | `weed_patch01` | 38.48 |
| -218.01, 1040.81 | `urban_bush01` | 40.79 |
| -45.91, -481.61 | `urban_fern01` | 27.29 |
| 445.25, -240.43 | `urban_bush01` | 25.91 |
| -150.41, 1081.42 | `urban_bush01` | 49.79 |
| -242.81, 984.74 | `swamp_rock01_grass` | 52.45 |
| -803.08, 593.51 | `swamp_rock02_grass` | 43.79 |
| -1456.77, -3136.52 | `swamp_rock02_grass` | 26.77 |
| -848.27, 627.61 | `swamp_rock01_grass` | 45.21 |

## 数据校验

- BSP：9,052,141 B，前后不变
- VMF：3,042,765 → 3,042,824 B
- ENTITIES：549，前后不变
- 静态道具：184，前后不变
- LIGHTING / LIGHTING_HDR / VISIBILITY / PAKFILE：前后哈希完全一致
- 新 BSP SHA256：`999C875A8EC008D81FDB94575758847196CC9780FE8C4FD29F4C20D3763AE0A5`
- 游戏 `maps/island_c3.bsp` 与源 BSP 同哈希
- `island_campaign.vpk`：86,731,600 B / `C0CA4EADA8613513BE2B8CEA5D1B96C6961A0C189C3AA13DBB0944488673A762`
- 源 VPK 与游戏 `addons/island_campaign.vpk` 同哈希
- 本轮没有跑 `vbsp/vvis/vrad`，静态道具落点仍在同一片室外亮区；如后续出现接缝，再单独烘焙该图。

## 实拍与 console

- before：`reports/r92_island_c3_before3.png`
- after：`reports/r92_island_c3_after.png`
- 对照：`reports/r92_island_c3_before_after.png`、`reports/r92_island_c3_cluster_compare.png`
- 机位：`setpos -675 321 900;setang 128.5 -12 0`，1280×720
- `console.log`：`Map: island_c3`、`CONSOLE_OK`，无材质缺失、泄漏、`No Steam logon`
- 截图里角色位置有变化，目标簇被高草遮挡；不把这张图说成“所有 19 个点都肉眼确认”，证据以坐标/BSP 数据为主。

## 顺带只读回查（未改）

R91-5 在 `island_c1` 删掉的 12 个植被里，至少 2 个是花盆支撑：

- `1883.8 449.8 705.5` 的 `mall_grass_bush01`，下方 `planter001_128` 顶面 706.5
- `-2532.5 63.2 761.7` 的 `mall_grass_bush01`，下方 `planter001_320` 顶面 746.7

这两个不应该按悬空删除。下一轮优先从 `maps/r91_island_c1_before_floating/` 回补；其余 10 个继续按悬空处理。

## 下一轮

1. 回补 `island_c1` 两个花盆灌木，验证 `island_c1` VPK。
2. 复核 `island_c3` 剩余 8 个低差候选（8–24 单位）。
3. 仍欠：`island_c1` 旧截图高空叶簇来源、`metro_c1` PVS 0、雷声人耳验收。

## 数据源

- `reports/r92_island_c3_prop_audit.json`
- `reports/r92_island_c3_groundfix_result.json`
- `reports/r88_pack_hashes.txt`
- `reports/r83_console_post.txt`
