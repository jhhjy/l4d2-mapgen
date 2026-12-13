> **数据来源说明（仓库内副本）**：本文件为 `D:\L4D2_Work\reports\r517_texture_audit.md` 的仓库内副本 + 补全；
> 原始测量数据来自 `D:\L4D2_Work\reports\r517_texture_audit.md` 与 `D:\L4D2_Work\_r517\tex_audit\*.json`
> （`audit_vmt.json` / `audit_vtf_loose.json` / `audit_bsp_pak.json`）。D 盘原件保持不动，本副本仅供仓库归档引用。

# r517 材质基线审计报告（只读测量）

测量时间：2026-12-11。本报告只读取数，未改任何材质/贴图，未编译，未启游戏，未删文件，未执行 git add。
审计脚本与原始 JSON 落在 `D:\L4D2_Work\_r517\tex_audit\`（`r517_tex_audit.py` 为主脚本，`audit_vmt.json` / `audit_vtf_loose.json` / `audit_bsp_pak.json` 为原始数据）。

路径简写：
- BUILD = `D:\L4D2_Work\_r511\build_final`（定版构建，15 张 BSP 在此）
- GEN = `C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\generated`（生成器 loose 素材）
- DEP = `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map`（已部署目录，仅作旁证，不计入基线）

---

## 一、结论数字

| 项目 | 实测值 | 说明 |
|---|---|---|
| BUILD 内 VMT 文件 | 48 | 12 图 × 4 名，MD5 逐名一致；maze 三关无 .assets |
| GEN 内 VMT 文件 | 7 | 与 BUILD 不重叠 |
| 全库 VMT 文件合计 | 55 | 48 + 7 |
| 去重 $basetexture | 8 个 | 另 ocean_deep 用 $normalmap，不计 basetexture |
| 空 `"$bumpmap" ""` 引用 | 5 处 | 全在 GEN（deck_wet / fabric_cloth / hazard_stripe / hull_plate / rust_metal） |
| GEN loose VTF | 8 张，5,247,928 B（5.005 MiB） | 全为 BGR888（24bpp），v7.4，mip 链完整，0 张含 alpha |
| 缺 mip 的 loose VTF | 0 | 声明层数 = 落盘层数，消耗到 EOF 无残差 |
| DXT 压缩 loose VTF | 0 | raw32 = 0，raw24 = 8（100%） |
| BUILD loose VTF | 0 | 构建目录无散放贴图 |
| 15 张 BSP pak 内嵌 VTF | 136 张，5,872,480 B（5.600 MiB） | 全部为 32×32 环境贴图（cubemap） |
| pak 内缺 mip | 0 | |
| pak 内 LDR 无绑定 VMT | 7 张 | 全在 island（c1×3、c2×3、c3×1） |
| pak 重复字节条目 | 图内 106 条；跨图全局 129 条 | 136 张仅 7 种不同哈希 |
| loose+pak 合计 | 11,120,408 B（10.605 MiB） | |
| 8 张 loose 全转 DXT1（含链）理论 | 874,944 B（0.834 MiB） | 公式见第 5 节 |
| 8 张 loose 全转 DXT5（含链）理论 | 1,749,888 B（1.669 MiB） | |
| 混合（6 不透明 DXT1 + 2 法线 DXT5） | 1,224,496 B（1.168 MiB） | 已低于 1.25 MiB 目标 |

复核更正：前置估计"256×256 是 32 位直存、无 mip 链"与实测不符。实测文件为 BGR888（24bpp）且带完整 mip 链，字节数恰好等于"逐层求和 + 104 字节头"，残差 0，详见第 2 节。

---

## 1. 全库 VMT 清单

### 1.1 BUILD 定版构建（48 份，4 个唯一名字）

每个名字在 12 个 .assets 目录各一份（highrise c1-c3、island c1-c3、metro c1-c3、wheat c1-c3；maze c1-c3 无 .assets），同名字 MD5 相同。路径模板：
`BUILD\<campaign>\all15_<campaign>_c<n>.assets\materials\coord2map\<名>.vmt`

| VMT 名（4 个） | shader | $basetexture | $bumpmap | $surfaceprop | 空引用 | 份数 |
|---|---|---|---|---|---|---|
| neon_breath.vmt | LightmappedGeneric | coord2map/shopfront | 无此键 | glass | 否 | 12 |
| neon_flicker.vmt | LightmappedGeneric | coord2map/shopfront | 无此键 | glass | 否 | 12 |
| neon_pulse.vmt | LightmappedGeneric | coord2map/shopfront | 无此键 | glass | 否 | 12 |
| window_lit.vmt | UnlitGeneric | tile/yellow02 | 无此键 | glass | 否 | 12 |

注：这 4 个包装的是游戏/部署侧 basetexture（shopfront、tile/yellow02），自身不带像素。BUILD 内无散放 VTF（实测 0 个）。

### 1.2 GEN 生成器 loose（7 份，全部在 `GEN\materials\coord2map\`）

| VMT | shader | $basetexture | $bumpmap | $normalmap | $surfaceprop | 空引用 |
|---|---|---|---|---|---|---|
| deck_wet.vmt（308 B） | LightmappedGeneric | coord2map/deck_wet | `""` 空 | — | metal | 是 |
| fabric_cloth.vmt（115 B） | LightmappedGeneric | coord2map/fabric_cloth | `""` 空 | — | carpet | 是 |
| hazard_stripe.vmt（115 B） | LightmappedGeneric | coord2map/hazard_stripe | `""` 空 | — | metal | 是 |
| hull_plate.vmt（397 B） | LightmappedGeneric | coord2map/hull_plate | `""` 空 | — | metal | 是 |
| rust_metal.vmt（112 B） | LightmappedGeneric | coord2map/rust_metal | `""` 空 | — | metal | 是 |
| ocean_deep.vmt（2097 B） | Water | 无（用水体键） | — | coord2map/ocean_swell_normal | water | 否 |
| sea_gradient.vmt（242 B） | UnlitGeneric | coord2map/sea_gradient | 无此键 | — | 无 | 否 |

ocean_deep.vmt 另引用外部 stock：$flowmap `liquids/c5m4_hflowmap`、$bottommaterial `nature/water_swamp_beneath`、%tooltexture `nature/water_frame01_normal`（位于 VPK，本次未展开校验）。

统计：VMT 文件 55；去重 $basetexture 8 个（shopfront、tile/yellow02、deck_wet、fabric_cloth、hazard_stripe、hull_plate、rust_metal、sea_gradient）；空 $bumpmap 5 处。

---

## 2. 全库 loose VTF 清单（GEN 内 8 张）

VTF 头按 srctools `_HEADER` 偏移核对：magic `VTF\0`，版本 7.4，headerSize=104。逐层消耗法验证（按格式 bpp 逐级求和到文件尾，残差 0 才算通过）。

| 文件（`GEN\materials\coord2map\`） | 宽×高 | 版本 | imageFormat | 声明 mip / 落盘 | alpha | flags | 字节 | DXT1链 | DXT5链 |
|---|---|---|---|---|---|---|---|---|---|
| hull_plate.vtf | 1024×512 | 7.4 | BGR888(24bpp) | 11 / 11 | 无 | 0x40 | 2,097,257 | 349,544 | 699,088 |
| ocean_swell_normal.vtf | 512×512 | 7.4 | BGR888(24bpp) | 10 / 10 | 无 | 0x0 | 1,048,679 | 174,776 | 349,552 |
| ocean_swell2_normal.vtf | 512×512 | 7.4 | BGR888(24bpp) | 10 / 10 | 无 | 0x0 | 1,048,679 | 174,776 | 349,552 |
| deck_wet.vtf | 256×256 | 7.4 | BGR888(24bpp) | 9 / 9 | 无 | 0x40 | 262,247 | 43,704 | 87,408 |
| fabric_cloth.vtf | 256×256 | 7.4 | BGR888(24bpp) | 9 / 9 | 无 | 0x40 | 262,247 | 43,704 | 87,408 |
| hazard_stripe.vtf | 256×256 | 7.4 | BGR888(24bpp) | 9 / 9 | 无 | 0x40 | 262,247 | 43,704 | 87,408 |
| rust_metal.vtf | 256×256 | 7.4 | BGR888(24bpp) | 9 / 9 | 无 | 0x40 | 262,247 | 43,704 | 87,408 |
| sea_gradient.vtf | 4×256 | 7.4 | BGR888(24bpp) | 9 / 9 | 无 | 0x40 | 4,325 | 1,032 | 2,064 |

分类计数（8 张为分母）：DXT 压缩 0 张（0%）；32 位直存 0 张（0%）；24 位 raw（BGR888）8 张（100%）。缺 mip 0 张（0%）；含 alpha 0 张（0%）。

字节复核（证明是 24bpp 带链，而非 32bpp 单层）：
- deck_wet 256×256：链层 196,608+49,152+12,288+3,072+768+192+48+12+3 = 262,143，+头 104 = 262,247，与文件相等。
- hull_plate 1024×512：链层求和 2,097,153，+头 104 = 2,097,257，与文件相等。
- ocean_swell_normal 512×512：链层求和 1,048,575，+头 104 = 1,048,679，与文件相等。

孤儿贴图：ocean_swell2_normal.vtf 无任何 VMT 引用（GEN 内全文检索 "swell2" 0 命中），当前未被使用。

---

## 3. 15 张 BSP 的 pak 内嵌贴图（lump40 / PAKFILE）

用 srctools.bsp 打开，pak 为 ZIP_STORED。136 张全部是 32×32 环境贴图：LDR 为 DXT5（9,832 B/张），HDR 伴随件为 RGBA16161616F（76,528 B/张）。每图固定带 1 个 cubemapdefault（内置默认，不计缺 VMT）。

| BSP（BUILD\<campaign>\） | BSP 字节 | pak VTF | LDR/HDR | pak VMT | VTF 总字节 | 最大单张 | 缺mip | 缺VMT(LDR) | 图内重复 |
|---|---|---|---|---|---|---|---|---|---|
| highrise\all15_highrise_c1.bsp | 27,205,548 | 2 | 1/1 | 1 | 86,360 | 76,528 | 0 | 0 | 0 |
| highrise\all15_highrise_c2.bsp | 30,499,636 | 2 | 1/1 | 1 | 86,360 | 76,528 | 0 | 0 | 0 |
| highrise\all15_highrise_c3.bsp | 29,073,168 | 2 | 1/1 | 1 | 86,360 | 76,528 | 0 | 0 | 0 |
| island\all15_island_c1.bsp | 15,309,148 | 28 | 14/14 | 12 | 1,209,040 | 76,528 | 0 | 3 | 26 |
| island\all15_island_c2.bsp | 16,667,320 | 28 | 14/14 | 12 | 1,209,040 | 76,528 | 0 | 3 | 26 |
| island\all15_island_c3.bsp | 16,683,352 | 28 | 14/14 | 14 | 1,209,040 | 76,528 | 0 | 1 | 26 |
| maze\all15_maze_c1.bsp | 14,622,192 | 2 | 1/1 | 0 | 86,360 | 76,528 | 0 | 0 | 0 |
| maze\all15_maze_c2.bsp | 15,545,056 | 2 | 1/1 | 2 | 86,360 | 76,528 | 0 | 0 | 0 |
| maze\all15_maze_c3.bsp | 21,210,112 | 2 | 1/1 | 0 | 86,360 | 76,528 | 0 | 0 | 0 |
| metro\all15_metro_c1.bsp | 10,537,580 | 4 | 2/2 | 5 | 172,720 | 76,528 | 0 | 0 | 2 |
| metro\all15_metro_c2.bsp | 14,087,964 | 6 | 3/3 | 9 | 259,080 | 76,528 | 0 | 0 | 4 |
| metro\all15_metro_c3.bsp | 13,200,228 | 8 | 4/4 | 13 | 345,440 | 76,528 | 0 | 0 | 6 |
| wheat\all15_wheat_c1.bsp | 11,108,944 | 4 | 2/2 | 2 | 172,720 | 76,528 | 0 | 0 | 2 |
| wheat\all15_wheat_c2.bsp | 24,024,728 | 8 | 4/4 | 10 | 345,440 | 76,528 | 0 | 0 | 6 |
| wheat\all15_wheat_c3.bsp | 25,287,380 | 10 | 5/5 | 13 | 431,800 | 76,528 | 0 | 0 | 8 |
| **合计** | — | **136** | **68/68** | **95** | **5,872,480** | 76,528 | **0** | **7** | **106（图内）** |

缺 VMT 的 7 张 LDR（pak 内无 patch 材质的 $envmap 绑定）：
- island_c1：c2764_3480_136、c-2188_3834_136、c-2843_3429_136
- island_c2：c3462_2921_136、c-2325_3717_136、c-2787_3541_136
- island_c3：c3075_-3075_120

pak 内 VMT 分两类：wvt_patch（$basetexture 指向 stock：concrete/concrete_floor_02、nature/ground_grass02、Nature/rockwater、concrete/rubble_floor_01）和 envmap patch（`include materials/concrete/cinderwall02.vmt`、`materials/glass/urban_glass_03.vmt`、`materials/glass/offwndwb_break.vmt`、`materials/metal/metal_corrugated03a.vmt`，include 目标在 VPK，未展开校验）。

重复哈希：136 张仅 7 种 sha256。LDR 68 张同一种（f842e272…），主 HDR 57 张同一种（44cbd42c…），其余 5 种各 1-4 张；图内重复合计 106 条，跨图全局重复 129 条。HDR 伴随件按命名约定自动加载，不计缺 VMT。

---

## 4. 材质家族覆盖表（生成器当前输出集）

基线口径 = BUILD 4 名 + GEN 7 名。DEP 部署目录另有完整家族，仅列旁证。

| 家族 | 基线已有（名） | 基线数量 | DEP 旁证数量 | 基线缺口 |
|---|---|---|---|---|
| neon | neon_breath / neon_flicker / neon_pulse | 3 | 3 | 无 |
| window | window_lit | 1 | 含于 glass 类 | 自有窗口贴图缺 |
| metal_rust | rust_metal / hull_plate / deck_wet | 3 | 23 | 无 |
| signage | hazard_stripe | 1 | 3 | 无 |
| fabric | fabric_cloth | 1 | 1 | 无 |
| water/ocean | ocean_deep（挂 ocean_swell_normal） | 1 | 10 | 无 |
| sky/gradient | sea_gradient | 1 | 2(clouds) | 独立天空盒缺 |
| concrete | 无 | 0 | 5 | 缺 |
| brick | 无 | 0 | 5 | 缺 |
| asphalt/road | 无 | 0 | 18 | 缺 |
| wood_plank | 无 | 0 | 7 | 缺 |
| plaster | 无 | 0 | 3 | 缺 |
| glass（自有） | 无（neon/window 挂 stock） | 0 | 10 | 缺 |
| tile | 无 | 0 | 4 | 缺 |
| grass/soil | 无 | 0 | 8 | 缺 |

基线自有像素只有 GEN 7 张 VMT 对应的 7 张在用 VTF（ocean_swell2_normal 为孤儿）；BUILD 4 名是 stock 包装。要让每个家族在生成器输出集里至少 1 个，concrete / brick / asphalt / wood_plank / plaster / glass / skybox / grass_soil 等需要新增 VMT+VTF 配对。

---

## 5. 体积基线与 DXT 理论估算

### 5.1 现状构成

- GEN loose VTF：5,247,928 B（5.005 MiB）= 8 张。其中 hull_plate 2,097,257（占 39.97%），两张 ocean_normal 各 1,048,679（合计 39.97%），四张 256² 各 262,247（合计 19.99%），sea_gradient 4,325（0.08%）。
- GEN VMT：3,386 B；GEN 目录合计 5,251,314 B（VTF+VMT，与目录实测一致）。
- pak 内嵌：5,872,480 B（5.600 MiB），136 张，图均 391,498.7 B，最大单张 76,528 B（HDR cubemap）。
- loose 最大单张 top：hull_plate 2,097,257；ocean_swell_normal 1,048,679；ocean_swell2_normal 1,048,679；deck_wet / fabric_cloth / hazard_stripe / rust_metal 各 262,247；sea_gradient 4,325（仅 8 张，无第 9-10 名）。

### 5.2 DXT 公式（仅理论推算，未转换文件）

单层字节：DXT1 = 0.5 B/px（每 4×4 块 8 B），DXT5 = 1 B/px（每块 16 B）；mip 链逐级减半，链系数 ≈ 4/3（Σ 1+1/4+1/16+…）。脚本按逐级块数精确求和，未用近似。

- 全 DXT1（6 不透明 + 2 法线都压 DXT1）：874,944 B（0.834 MiB）
- 全 DXT5：1,749,888 B（1.669 MiB）
- 混合：6 张不透明 DXT1（deck_wet/fabric/hazard/hull_plate/rust_metal/sea_gradient = 43,704×4 + 349,544 + 1,032 = 525,392）+ 2 张法线 DXT5（349,552×2 = 699,104）= 1,224,496 B（1.168 MiB）。

---

## 二、优化建议的量化目标

1. 压到 ≤1.25 MiB（1,310,720 B）：混合方案 1,224,496 B 已达标，余量 86,224 B。需要转换的张数：6 张不透明转 DXT1，2 张法线转 DXT5（法线不建议 DXT1，需保留法线细节）。
2. 去重/裁剪：删除孤儿 ocean_swell2_normal.vtf（raw 省 1,048,679 B；若按 DXT5 省 349,552 B）。删掉后混合体积降到 874,944 B（=全 DXT1 口径），raw 降到 4,199,249 B。
3. pak 内 cubemap 不建议当普通贴图压缩对象：68 张 LDR 内容全同、57 张 HDR 全同，是引擎按摆放位生成的环境采样位，去重收益在 pak 打包层而非贴图格式；图内 106 / 全局 129 条重复是占位默认 cubemap，属正常。
4. 补家族：基线缺 concrete、brick、asphalt、wood_plank、plaster、glass(自有)、skybox、grass_soil 等；每个家族至少 1 组 VMT+VTF，按当前 256² DXT1 单张 ≈43,704 B（含链）估算，新增 N 组约 43.7 KB×N（512² 法线约 349.6 KB/DXT5）。
5. 空 $bumpmap 5 处：要么补法线，要么删键，留空字符串在部分编译链会告警。
6. 待办核对（未做）：ocean_deep 的 $flowmap / $bottommaterial、BUILD 的 shopfront / tile/yellow02、pak include 的 cinderwall02/urban_glass_03/offwndwb_break/metal_corrugated03a 均在 VPK 或 DEP，本次未展开校验是否真实存在。

---

## 附：产物

- 主脚本：`D:\L4D2_Work\_r517\tex_audit\r517_tex_audit.py`
- 原始数据：`audit_vmt.json`、`audit_vtf_loose.json`、`audit_bsp_pak.json`、`facts_pak.txt`、`deployed_family.json`（同目录）
- 校验/辅助：`final_assert.py`（数字对账，0 失败）、`final_calc.py`、`final_facts.py`、`extract_summary.py`、`table_dump.py`、`scan_deployed.py`（DEP 旁证）、`probe_vtf_header.py`、`probe_consume.py`、`inspect_pak.py`、`debug_vmt.py`

## 信心指数

**8 / 10。**
扣分点（-2）：
- pak 内 include 的 VPK 材质与 DEP 侧 stock 引用未展开校验存在性（-1）；
- 家族归类按文件名关键词判断，glass/window 边界有主观性（-1）。
全部字节数、宽高、mip、格式、哈希、VMT 键值均由脚本实测并通过残差=0 复核，无估算冒充实测。
