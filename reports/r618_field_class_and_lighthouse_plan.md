# R618 田类改造与海岛灯塔计划写入（第一步）

- 时间：2026-12-23
- 用户要求：
  1. “麦田类”更名为“田类”（代码类型键 `wheat` 保留兼容）；
  2. 田类加入梯形水田，且不可与麦田同时出现；
  3. 增加更多种植作物，小麦必须为金色并优化材质；
  4. 每张海岛图都要有灯塔，写进后续精修计划、按计划推进并更新自动巡航计划；
  5. 之后从第一步开始做。
- 主代理裁定：
  - 田类三关作物方案为 `c1=旱作（金色小麦起头 + 轮作玉米/油菜/甘蔗）`、`c2=梯形水田（仅水稻，全图零小麦引用）`、`c3=旱作（金色小麦起头 + 另一轮作序）`；通过 `build_type_campaign.ps1` 的 `$LevelExtraArgs['wheat']` 显式传 `--farm-crop-mode`，不依赖种子奇偶。
  - 水田与麦田互斥为硬门禁：`gen.stats.json` 的 `farm.paddyWheatCoexist` 必须为 `false`；水田图 VMF 中 `coord2map_wheat_s01` 引用数必须为 0。
  - 海岛灯塔口径：每张海岛图必须有可识别灯塔，c3 灯塔终局且至少 c3 可进入；`--island-lighthouse` 默认开启，禁止用 `--no-island-lighthouse` 交付。

## 已落地第一步

### 1. 可复现田类资产脚本
- 新增 `tool/make_r618_farm_assets.py`（全中文注释）：
  - 金色小麦：从 `tool/farm_assets_src/wheat_atlas_base.png`（由旧 `wheatmdl/textures/wheat_clump_atlas.png` 复制入仓，未跟踪）调色重映射，目标不透明像素平均 RGB 实测 `(207.0, 161.1, 62.2)`，`golden_ok=True`（旧游戏材质 VTF 平均约 `(99.2, 82.7, 45.9)`，旧 VMT `$color2 [0.46 0.42 0.31]` 压暗）；
  - 4 套程序化透明背景作物图集：水稻、玉米、油菜、甘蔗（1024² RGBA，4×4 变体，2× 超采样）；
  - 4 套周期无缝地表/水面材质（反照率 + 法线）：`coord2map/farm_soil`、`paddy_mud`、`paddy_levee`、`paddy_water`；
  - 5 套作物 VMT（含 `tree_include_small` 风摆与 `$alphatest/$nocull`）与 5 套透明 VTF；
  - 用纯 Python 写 SMD/QC 并调用 `studiomdl` 编译 5 套静态作物模型 `models/props_foliage/coord2map_{wheat,rice,corn,rapeseed,sugarcane}_s01.mdl`，输出到 `tool/generated/farm/models/props_foliage/` 并同步游戏 loose。
- 材质/模型清单：`tool/generated/farm/preview/r618_farm_assets_manifest.json`；预览图见 `tool/generated/farm/preview/atlas_*_preview.jpg`、`tile_*_2x2.jpg`。
- 产物哈希与颜色统计已由脚本写入 manifest（VTF 仅生成到 D 盘缓存与游戏 loose，按仓库白名单不入 git；VMT 文本入 git 便于审计）。

### 2. `tool/coord2map.mjs` 田类改造
- 新增参数 `--farm-crop-mode auto|wheat|paddy`（默认 auto；显式指定优先）。
- 田类农场块接入资产自动生成：缺失作物模型时调用 `tool/make_r618_farm_assets.py --game <opt.game>`；地图生成后把田类 VMT/VTF/模型复制进 `<map>.assets` 与游戏 loose，VPK 自包含。
- 旱作田：按 `_dryRotation` 铺金色小麦/玉米/油菜/甘蔗透明面片模型，第一片大田与近景田固定小麦；水田图 `_primaryCrop` 为水稻，路肩/近景带也全部使用水稻，不出现任何小麦模型。
- 梯形水田（c2/`--farm-crop-mode paddy`）：每片水田先生成 3 级阶梯台地（外到内 100%/76%/52%，每级 +20u），每级由 `func_brush solid=0 spawnflags=1` 的田埂台体（`paddy_levee`）、湿泥薄层（`paddy_mud`）、浅水面（`paddy_water`）组成，再在各级台面按 150u 间距铺 `coord2map_rice_s01` 水稻丛；不制造碰撞/NAV 阻挡。
- 统计落盘：`.gen.stats.json` 新增 `farm` 字段（`cropMode`、`cropCounts`、`paddyFields`、`paddyTiers`、`wheatFields`、`paddyWheatCoexist`）。

### 3. 显示文案与构建参数
- `tool/build_type_campaign.ps1`：战役名“田类：三关战役”；关卡名“田间入口/农舍推进/信号塔终局”；`$LevelExtraArgs['wheat']` 绑定 c1 wheat、c2 paddy、c3 wheat。
- `tool/pack_campaign_vpk.ps1`：同步“田类：三关战役”与关卡名。
- `missions/wheat_campaign.txt`：`DisplayTitle "锈谷：田类农场"`。
- `tool/L4D2MapGenConsole/Catalog.cs`：`"田类（wheat）"`；`MainForm.cs`：`"田类 farm"`。
- `README.md`、`docs/roadmap.md`、`reports/r617_refinement_plan_all_types.md`：显示名改“田类”，补充梯形水田/多作物/金色小麦硬要求，并写入“每张海岛图必须有灯塔”要求与验收口径。

## 试生成验证（无编译、仅探针）
- 输出目录 `D:\L4D2_Work\_r618_probe\`。
- 旱作 `wheat_c1`（radius 110，seed 2031，`--farm-crop-mode wheat`）：`gen.stats.json.farm` = `cropMode:"dry"`, `fields:2`, `cropCounts:{wheat:650}`, `paddyFields:0`, `paddyWheatCoexist:false`；实体 1073、笔刷 770/4200。
- 水田 `wheat_c2`（radius 110，seed 2032，`--farm-crop-mode paddy`）：`cropMode:"paddy"`, `fields:2`, `cropCounts:{rice:1080}`, `paddyFields:2`, `paddyTiers:6`, `wheatFields:0`, `paddyWheatCoexist:false`；VMF 文本 `coord2map_wheat_s01` 引用 0、`coord2map_rice_s01` 引用 1106、`paddy_water`/`paddy_levee` 各 42；实体 1619、笔刷 758/4200。
- 生成阶段资产复制：`wheat_c2.assets` 共 37 个田类资产（VMT/VTF/模型）。

## 未完成 / 下一步
1. 用正式 `build_type_campaign.ps1 -Type wheat -Compile` 重建 `wheat_c1/c2/c3`（c2 走水田），跑 NAV、门禁、实拍与 VPK 校验；验收“水田/麦田互斥”与金色小麦/材质实拍观感。
2. 海岛三关按更新后的计划逐关检查 `stats.islandLighthouse=1`、灯塔实拍可见性与 c3 可进入性（现有生成器默认 `islandLighthouse=true`，尚未本轮实拍复验）。
3. 本轮未编译、未启动游戏、未产生新截图；待本地提交并尝试 push（网络若超时则保留本地提交）。