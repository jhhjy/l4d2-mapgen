# R605 city 三图门厅统一（胡桃木格栅 4 刷）+ 冷灰空调外机材质升级与全链验收报告

> 时间：2026-12-23 03:50 ~ 05:25（Asia/Shanghai）
> 范围：city_c1 / city_c2 / city_c3
> 原则：只在本机 Windows 执行；本地提交不 push；全部代码中文注释；质量优先；判据零改动。

## 1. 结论摘要

| 项目 | 结果 |
|---|---|
| 门厅统一方案 | 删除 `gatePlain`/`grille` 分叉，三图南门墙统一为 **4 刷整板**贴自建 `coord2map/walnut_fluted`（512×512、32 道竖向半圆棱+深槽+法线）；门洞 192u 净宽、左翼拉丝钢标识牌、洗墙灯保留 |
| 空调外机升级方案 | **loose 覆盖官方同名 VMT 不生效**（预检实测仍棕黄），改为派生模型 `models/coord2map/ac_outdoor_clean001`（官方几何/碰撞四件套，MDL 内 36B 材质名等长替换）+ 新材质 `materials/models/coord2map/ac_outdoor_clean001.vmt` → 冷灰金属贴图 `coord2map/ac_outdoor_clean`（1,048,796 B，MD5 `C03902AFCC290005EC45B8894C3945CC`） |
| 三图刷子 | c1 **8141**（旧 8167，-26）、c2 **7938**（旧 7964，-26）、c3 **8187**（旧 8187，不变；同为 4 刷胡桃木格栅，距 8192 上限余 5） |
| 三图全链 | 生成 → 编译（vbsp 6 次重试历史已知 / vvis / vrad -both）→ NAV 补丁 → qprobe → 54/54 实拍 → gate → drawings → r564 city 探针 |
| 三图 gate | c1/c2/c3 均 **QUALITY_SCORE=100/100**、**23 PASS + 1 历史 `fog.end>=0.55*短边` NOT_MET（0.487，未改判）+ 1 INFO**，0 UNKNOWN / 0 MISMATCH；drawings 25/25；r564 probe 15/16（仅历史 P10） |
| 三图实拍 | 各 **54/54**、判废 0、暗片 0；`RESTORED final ... bsp match=True`；c1/c3 各 9 张拼板全部 Read 目检，c2 关键 3 张（s1/s3/s8）Read |
| 遗留 | Q5 其余项（安全屋红砖墙、metro 逐站目检、M26 真锁钥/第二废车厢、env_cubemap、Q6 216 全量、最终 VPK 重打）仍保持 OPEN；历史 F8 后向偏暗/航拍边缘历史问题未改判 |

## 2. 门厅统一：3D 木条 / plain 平板 → 4 刷胡桃木格栅

### 2.1 动因与裁定

- R604 现状：c1/c2 南门厅门墙用 26 根独立木条刷（`grille` 分支），c3 因 8192 刷子硬上限用 `--lobby-gate-style plain` 回退 4 刷平板，三图大堂门面风格不统一，且 26 根木条占用宝贵刷子额度。
- 主代理裁定（质量优先，不改判据）：三门墙统一为 **4 刷整板 + 竖棱法线/反照率贴图**，既统一三图风格，又把 c1/c2 刷子各降 26；c3 维持 8187 刷不溢出。`--lobby-gate-style` 仅保留兼容解析，不再影响几何。

### 2.2 材质与代码落地

- 新增 `tool/make_r605_walnut_fluted.py`（全中文注释）：
  - 512×512 可上下/左右无缝平铺胡桃木 32 棱反照率 + 配套法线（BGR888 `VTFFlags.NORMAL`）；
  - 反照率均值 RGB `[91.8, 59.8, 37.6]`，p95 亮度 81.33；法线 nx span `-0.956..0.956`；
  - albedo MD5 `AAD6F80878E16B8E3FAE725C7B180C16`，normal MD5 `49AA0E433B4C97767ABD588EA59D33C2`；
  - VMT `materials/coord2map/walnut_fluted.vmt`：`$bumpmap "coord2map/walnut_fluted_normal"`、wood/phong 34/0.12；
  - 同步 repo 与游戏 loose `materials/coord2map/{walnut_fluted.vtf,walnut_fluted_normal.vtf,walnut_fluted.vmt}`。
- 修改 `tool/lib/city_tower.mjs`：
  - 删除 `gatePlain`/`grille` 分叉，统一 `gateFlutedM={top:MAT.wallAlt,side:"coord2map/walnut_fluted",bottom:"TOOLS/TOOLSNODRAW",uv:0.242}`；
  - `uv=0.242` 使 512×0.242≈124u 正好铺满一扇 124u 翼墙；翼墙 x−220..−96 / 96..220、门楣、左翼拉丝钢标识板保留。
- 修改 `tool/coord2map.mjs`：`--lobby-gate-style` 注释改为仅兼容解析；city 资产落盘阶段新增 `cityPropAssets`（胡桃木贴图+法线、空调新贴图/新 VMT、派生模型四件套）复制进 `<map>.assets`，并把打包条件从 `if (opt.neon && existsSync(localMaterials))` 放宽为 `if (existsSync(localMaterials))`，确保本地材质/模型随 VPK 打包。
- 离线预览：`D:\L4D2_Work\_r605_walnut_diag\walnut_fluted_albedo.png`、`_normal.png`、`_tile2x2.jpg`（已生成）。

## 3. 空调外机：官方棕黄盒 → 派生冷灰金属外机

### 3.1 第一版失败与根因证据

- 初版尝试：直接重绘 `ac_outdoor_clean.vtf` 并在 loose `materials/models/props_urban/airconditioner001.vmt` 覆盖官方同名 VMT。
- c1 R605 预检实拍（`shots\key54_r605pre\`，12 张判废 0）目检：墙上空调外机仍是棕/土黄色，与旧版相近；`console.log` 无材质缺失报错。
- 诊断：官方 VPK 内 `models/props_urban/air_conditioner001.mdl`（1728 B）的材质名字符串位于 `0x699`，内容 `models/props_urban/airconditioner001`（36 B）；loose 同名 VMT 未抢占引擎材质解析。失效覆盖文件已移至 `_r605_ac_diag\failed_override\` 保留（未删除）。

### 3.2 最终方案（派生模型 + 新材质路径）

- 重写 `tool/make_r605_ac_material.py`（全中文注释）：
  - 从本机官方 VPK 读取 `materials/models/props_urban/airconditioner001.vtf`（512×512 图集，暖米黄外壳），按亮度重映射为冷灰喷漆金属：保留 UV 图集布局、黑色风扇口/百叶阴影，叠加轻微竖向拉丝；
  - 亮区(>30)均值：原图 RGB `[122.9,120.6,115.3]` / 亮度 119.6 → 新图 `[123.6,132.3,141.1]` / 亮度 132.3；对照 `_r605_ac_diag\ac_before_after.jpg`；
  - 生成 `coord2map/ac_outdoor_clean.vtf`（1,048,796 B，MD5 `C03902AFCC290005EC45B8894C3945CC`）；
  - 复制官方 `air_conditioner001.{mdl,vvd,dx90.vtx,phy}` 为 `models/coord2map/ac_outdoor_clean001.*`，MDL 内 36B 材质名等长替换为 `models/coord2map/ac_outdoor_clean001`（同为 36B，不移动偏移）；新模型 MD5：mdl `8A6DE52803CF982FE80C9463F47E31B1`、vvd `F0DAD10AE95D9F68BB8FBC98E6CCCEDB`、vtx `4763CB624BE86B9C98DE48CE099958CF`、phy `0EC8B9690E6E318319877D433DEBDF80`；
  - 新 VMT `materials/models/coord2map/ac_outdoor_clean001.vmt`（VertexLitGeneric + `$basetexture "coord2map/ac_outdoor_clean"` + `$model 1` + phong），不再与 VPK 同名；
  - 派生模型落 `tool/generated/models/coord2map/`（gitignore）并同步游戏 loose；打包阶段由 `coord2map.mjs` 将 `assetDir/models` 复制进 stage/VPK。
- 修改 `tool/coord2map.mjs`：新增 `CITY_AC_MODEL = isCityTheme ? "models/coord2map/ac_outdoor_clean001.mdl" : "models/props_urban/air_conditioner001.mdl"`，城市立面挂件与街道家具 `_furn` 全部切新模型；`tool/lib/city_tower.mjs` 屋顶 4 台外机（`addProp` 及 `MODELS.equipment/roof`）同步切新模型。
- 预检复验：c1 `shots\key54_r605pre2\` 12 张判废 0；`preview\key54_r605pre2\s1_entry_close.jpg` + 放大裁剪 `_r605_ac_diag\pre2\l_ac_zoom.jpg`、`r_ac_zoom.jpg` 目检：外机由棕黄变冷灰金属，黑色百叶/风扇口保留，无缺失材质棋盘格；`console.log` 无模型/材质报错。

## 4. 三图全链验收

| 项目 | city_c1 | city_c2 | city_c3 |
|---|---|---|---|
| 种子 / 关键参数 | 2001（默认门厅，wash-light 默认） | 2002（默认门厅，wash-light 默认） | 3004（`--wash-light 720`，门厅已统一，不再需要 plain） |
| VMF 大小 | 14,282,902 B | 13,912,554 B | 14,365,809 B |
| solids / faces | 8,141 / 48,574 | 7,938 / 47,356 | 8,187 / 48,850 |
| 编译耗时（vbsp/vvis/vrad） | 6.69s(6 次) / 13.85s / 371.63s | 6.16s(6 次) / 9.44s / 315.93s | 6.7s(6 次) / 14.4s / 384.8s |
| 最终 BSP | 40,981,668 B | 38,103,964 B | 42,100,148 B |
| patched NAV 大小 | 15,286,622 B | 16,601,674 B | 16,182,346 B |
| NAV 主连通（areas/comps/outside） | 97.54%（8944/96/220） | 97.68%（8886/91/206） | 97.14%（8993/95/257） |
| qprobe | faces 48574 / distinct 55 / roof_flat 0/214 | 47356 / 56 / 0/168 | 48850 / 55 / 0/218 |
| gate | **100/100**，23 PASS+1 历史 fog NOT_MET+1 INFO | **100/100**，同口径 | **100/100**，同口径 |
| drawings | 25/25 | 25/25 | 25/25 |
| r564 city 探针 | 15/16（唯一 FAIL=P10 历史口径） | 15/16（同） | 15/16（同） |
| 实拍 | 54/54，判废 0，暗片 0，过曝 worst 1.79%，最暗 mean 42.06 | 54/54，判废 0，暗片 0，过曝 1.48%，最暗 42.38 | 54/54，判废 0，暗片 0，过曝 2.59%，最暗 42.00 |
| 材质 | 主导 13.95% / 前三 39.87% / 种类 55 | 13.52% / 40.26% / 56 | 13.36% / 39.86% / 55 |
| portals / 刷面亮度 | 14920 / 零 12.9%·均亮 127.6 | 13055 / 零 13.4%·均亮 126.8 | 15267 / 零 12.4%·均亮 127.2 |
| 门净宽 | 56.0u（3 门） | 56.0u（3 门） | 56.0u（3 门） |

- 编译历史已知：三图 vbsp 均在第 6 次重试后成功产出 BSP，与 R603/R604 历史 `0xC0000005` 重试模式一致；vrad 均走了 `-both` 回退。
- 三图 `gate_r605.json` 关键值：
  - c1：`shot.overexposed` worst 1.79%（54 张，整组 mean 80.4）；`shot.too_dark` 0/54 最暗 42.06；nav 97.54%；drawings 25/25。
  - c2：overexposed worst 1.48%（54 张，整组 mean 79.97）；too_dark 0/54 最暗 42.38；nav 97.68%；drawings 25/25。
  - c3：overexposed worst 2.59%（54 张，整组 mean 79.85）；too_dark 0/54 最暗 42.00；nav 97.14%；drawings 25/25。
- 探针 P10 仍 FAIL 原因不变：`nav≥0.95 / gate=100 / not_met=0`，实际 `gate=100` 且 `not_met=1`（历史 fog NOT_MET 未改判），历史同口径。

## 5. 实拍目检结论

- c1：`preview\key54_r605\s1_main_street.jpg`、`s2_hero_plaza.jpg`、`s3_entry_close.jpg`、`s4_west_facade.jpg`、`s5_neon_hotel.jpg`、`s6_east_aerial.jpg`、`s7_west_aerial.jpg`、`s8_lobby.jpg`、`s9_f8_obs.jpg` 全部 Read；大堂南门墙 4 刷胡桃木格栅连续竖棱清晰，门洞净宽与左翼拉丝钢牌保持，外机为冷灰/深灰机壳不再棕黄；无黑屏/白线框/过曝误判。
- c2：`s1_main_street.jpg`、`s3_entry_close.jpg`、`s8_lobby.jpg` 已 Read（其余同目录已生成）；大堂门墙与 c1 同为 4 刷胡桃木格栅；外机冷灰；夜景蓝空/晚霞正常。
- c3：`s1_main_street.jpg`、`s2_hero_plaza.jpg`、`s3_entry_close.jpg`、`s4_west_facade.jpg`、`s5_neon_hotel.jpg`、`s6_east_aerial.jpg`、`s7_west_aerial.jpg`、`s8_lobby.jpg`、`s9_f8_obs.jpg` 全部 Read；大堂南门墙已由 R604 的 `plain` 平板改为与 c1/c2 完全一致的 4 刷胡桃木格栅（门洞净宽 192u、左翼拉丝钢牌、洗墙灯保留）；外机冷灰深色机壳；无黑屏/白线框/异常过曝。west_aerial 仍见历史暗蓝灰边缘雾面（R604 已确认真因天空 `dn`，非本轮回归）。
- 三图预检：c1 `key54_r605pre2` 12/12 通过；`key54_r605pre` 第一版因旧覆盖未生效被替换为派生模型方案，保留为失败证据。

## 6. 资产、图片与清理

- 本轮新增/修改已本地提交 `b8e9026`（不 push）：
  - `tool/make_r605_ac_material.py`（新）、`tool/make_r605_walnut_fluted.py`（新）
  - `tool/lib/city_tower.mjs`（门厅统一 + 屋顶外机模型）、`tool/coord2map.mjs`（`CITY_AC_MODEL`、资产复制、打包放宽）
  - `materials/models/coord2map/ac_outdoor_clean001.vmt`（新，tracked）、`materials/coord2map/walnut_fluted.vmt`（新，tracked）
  - `reports/r605_city_lobby_ac.md`（本报告）
- gitignored 本地生成物：`materials/coord2map/ac_outdoor_clean.vtf`、`walnut_fluted.vtf`、`walnut_fluted_normal.vtf`、`tool/generated/models/coord2map/ac_outdoor_clean001.{mdl,vvd,dx90.vtx,phy}`。
- 游戏 loose：`left4dead2/models/coord2map/ac_outdoor_clean001.*`、`left4dead2/materials/models/coord2map/ac_outdoor_clean001.vmt`、`left4dead2/materials/coord2map/{ac_outdoor_clean,walnut_fluted,walnut_fluted_normal}.vtf`、`left4dead2/materials/coord2map/walnut_fluted.vmt`。
- 未调用删除/回收站操作；旧 R603/R604 实拍、预检归档共 20 个目录已用 `Move-Item` 移至 `D:\L4D2_Work\_archive_pre_r605\` 保留，等待用户统一清理；活动目录实点图片：c1 104 + c2 75 + c3 75 = 254 张，加 `_r605_ac_diag` 17 + `_r605_walnut_diag` 3 共 **274 张 < 500 上限**（旧目录 `shots\key54` 等历史引用见归档区同名路径）。

## 7. Q5 剩余与下一步

- Q5 仍 `IN_PROGRESS`；本轮已关闭：c3 门墙 plain 与 c1/c2 样式不统一、棕色空调外机原模型/材质升级。
- 剩余（按队列）：metro 安全屋红砖墙（可改 `_shedWallMat` 为站厅白瓷砖材质）、metro 行李/长椅逐站目检、M26 第二废车厢/第二组真锁钥、env_cubemap 独立 spike、Q6 216 全量实拍、最终 VPK/战役打包重打。
- 历史未改判：`fog.end>=0.55*短边` NOT_MET 0.487；r494 严口径 comps>8 FAIL（以主连通≥95% 硬指标为准）；F8 后向偏暗；航拍历史灰板问题已由 R604 修复，但边缘雾面仍属观感遗留。

## 8. 复现入口与证据

- 材质生成：`python tool\make_r605_ac_material.py`、`python tool\make_r605_walnut_fluted.py`（均支持 `--no-deploy` 仅诊断）。
- c1/c2/c3 生成：`D:\L4D2_Work\_r603_city_cX\run_gen_r601.ps1`（c3 已移除 plain 参数，三图同代码路径）。
- 编译：各图 `run_compile_r601.ps1`（`build_stage_compile.ps1 -VbspRetries 6`）。
- NAV/qprobe：各图 `run_patch_nav_r601.ps1`、`python tool\qprobe.py <vmf> --out <logs>\qprobe_r605.json`。
- 实拍：各图 `run_shoot_r601.ps1 -Prefix r605final -Expect 54 -ShotsSub key54_r605 -PreviewSub key54_r605`。
- 门禁/探针：各图 `run_gate_probe_r605.ps1`。
- 证据根：
  - `D:\L4D2_Work\_r603_city_c1|c2|c3\{gen\city_cX.vmf,gen\city_cX.bsp,gen\patched\city_cX.nav,gen\stage_logs\stage_compile_report.json,logs\compile_r601.log,logs\qprobe_r605.json,nav_stats.json,nav_gate.json,nav_polys.json,gate_r605.json,drawings_r605.json,city_probe_r605.json,shots\key54_r605\run_wide.json,preview\key54_r605\s1..s9.jpg}`
  - `D:\L4D2_Work\_r605_ac_diag\`（原图/对照、派生模型诊断、失败覆盖归档、预检压缩帧与放大裁剪）
  - `D:\L4D2_Work\_r605_walnut_diag\`（albedo/normal/tile2x2 离线预览）

## 9. 信心指数

- **9.3/10**：三图全链数字来自本轮亲自读取的 `gate_r605.json`、`city_probe_r605.json`、`nav_stats.json`、编译报告与实拍日志；c3 9 张拼板已逐张 Read、c1 9 张已逐张 Read、c2 已 Read s1/s3/s8（其余同目录已生成）；扣分项为历史 fog NOT_MET 与 P10 探针口径未改判、历史 F8/航拍边缘观感遗留仍在、c2 未逐张 Read 全部 9 张拼板（如实披露）。