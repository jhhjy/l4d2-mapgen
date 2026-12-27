# R653 实验类（邮轮/天空岛）自包含素材闭包、统一部署编译链与三关实机基线

- 轮次：R653（2026-12-27）
- 范围：实验类型 `cruise`（邮轮：船尾登船/中段舱厅/船首舰桥）与 `skyisle`（天空岛：外环台地/阶梯花园/空中神殿），各三关，共 6 关。
- 口径说明：14:08 用户追加“继续推进地图精修，尤其是后面几个”“含实验”，未点名具体图；主代理按长期“质量优先、由主代理直接裁定”原则，先补齐实验类从干净仓库可复现构建与实机验收的底座，再进入下一轮正式尾部材质债与实验类视觉/导航精修。本轮不宣称实验类已按六类正式 18 图门禁全部通关。

## 1. 起点与问题（先证据后改动）

1. **实验类在干净仓库无法 `-Compile -Package`**。以 `_r653_work\iso_game_clean` 冷构建前基线：
   - 邮轮 `build_cruise_baseline.log`：生成器内部编译后进入打包闭包，报 `custom_materials` 缺件，`编译前自制资产缺件 5 项`（`coord2map/ocean_deep`、`hull_plate`、`deck_wet`、`rust_metal`、`fabric_cloth` 的 `.vmt` 均不在仓库）；打包 staging 失败，未产出 VPK。
   - 天空岛 `build_skyisle_baseline.log`：报缺 `coord2map/rock_cliff`、`clouds_drift`、`clouds_drift2`，打包 staging 失败，未产出 VPK。
   - 原因：R615 仓库瘦身后只回填了六类正式图循环用到的材质，实验类自制材质（VMT/VTF）留在本机松散目录，未被仓库白名单收录。
2. **实验类生成器绕过了“真实游戏只读”写入门禁**。`gen_cruise.mjs` 直接向 `GAME/left4dead2/materials/skybox` 写天空盒；`gen_skyisle.mjs` 直接向 `GAME/left4dead2/materials/coord2map` 写云材质、向 `materials/skybox` 写天空盒。使用默认真实游戏根运行时，哪怕没加 `-DeployAssets` 也会写真实游戏目录，且松散文件优先于 VPK，会掩盖包体缺件。
3. **实验类编译早于资产部署**。`tool/build_type_campaign.ps1` 原先在实验分支把 `--compile` 交给生成器，生成器在没有任何 `deploy_compile_assets` 的情况下自己调用 vbsp/vvis/vrad；之后才做打包资产 staging。干净目录里编译时材质未部署，会导致 vbsp 收到缺材质输入（天空岛基线 BSP 明显偏小：c1 2,794,432 / c2 2,859,692 / c3 2,658,904 B）。
4. **实验类近轮无实机验收**。R640/R644 只做过 `node --check`/源码静态核对，未实跑；旧 `all15_cruise_r472v_campaign.vpk`、`all15_skyisle_r354full_campaign.vpk` 仍留在游戏 addons 根目录，未参与近期回归。

## 2. 本轮实际改动（3 个源码文件 + 15 个材质文件）

### 2.1 补回 15 个实验自制材质（`materials/coord2map`，按原字节入库，合计 4,460,829 B）

| 类型 | 文件 | 字节 |
|---|---|---:|
| 邮轮 | `ocean_deep.vmt`、`ocean_swell_normal.vtf` | 2,097 / 1,048,679 |
| 邮轮 | `hull_plate.vmt`、`hull_plate.vtf` | 397 / 2,097,257 |
| 邮轮 | `deck_wet.vmt`、`deck_wet.vtf` | 308 / 262,247 |
| 邮轮 | `rust_metal.vmt`、`rust_metal.vtf` | 112 / 262,247 |
| 邮轮 | `fabric_cloth.vmt`、`fabric_cloth.vtf` | 115 / 262,247 |
| 天空岛 | `rock_cliff.vmt`（引用官方 `nature/cavewallsa`，无需自制 VTF） | 286 |
| 天空岛 | `clouds_drift.vmt/.vtf`、`clouds_drift2.vmt/.vtf` | 171 / 262,247、172 / 262,247 |

逐文件 SHA256 与字节数见 `reports/r653_experiment_pipeline_stats.json` 的 `materials_added.files`。

### 2.2 `tool/gen_cruise.mjs`（+3/-4）

- 删除直接写 `GAME/left4dead2/materials/skybox` 的第二份落盘；天空盒只落到 `OUTDIR/<name>.assets/materials/skybox`，由构建器统一部署/进 VPK。
- 同步改写中文注释，明确生成阶段真实游戏只读与权限开关边界。

### 2.3 `tool/gen_skyisle.mjs`（+6/-5）

- 云材质改落 `OUTDIR/<name>.assets/materials/coord2map`（每关 `.assets` 自动随 VPK 打包并参与资产闭包），不再直接写 `GAME`。
- 天空盒删除直接写 `GAME` 的分支，只保留 `.assets/materials/skybox`。
- 保留生成器自身 `--compile` 作为独立命令行兼容入口；正式构建入口（下一节）不再调用它。

### 2.4 `tool/build_type_campaign.ps1`（+8/-7）

- 实验分支不再追加 `--compile`；生成器只出 VMF/.assets，归一化后走正式统一入口：
  `Invoke-BspCompile $vmf $bsp $L.Name` → 先 `Invoke-DeployCompileAssets`（缺失=0 才放行）→ `vbsp` → `vvis -fast` → `vrad -fast -LDR` + HDR ensure + game lump/光照块校验。
- `-SkipUnchanged` 缓存模式继续复用 `Invoke-StageCompileCached`（先部署、再按 VMF+assets 指纹判定）。
- 不改六类正式图分支与参数，不降低门禁。

## 3. 隔离重建与包体核验（`_r653_work\r653_verify.json`，PASS=True，errors=[]）

### 3.1 干净隔离环境与构建

- `_r653_work\iso_game_clean`：147 个硬链接文件、5,153,461,898 B，不含 `left4dead2\materials` 与自定义 `scripts`（避免旧 loose 掩盖缺件）。
- 冷构建命令（PS5.1，`-Force`，统一部署链）：`build_type_campaign.ps1 -Type cruise|skyisle -Name ... -OutDir ... -GameDir iso_game_clean -Compile -Package -Force`。
- 耗时：邮轮 78.5 s（exit=0），天空岛 38.9 s（exit=0）。
- 构建日志：`build_cruise_r653.log`、`build_skyisle_r653.log`；`vbsp OK=3/3`、`光照块校验 OK=3/3`、`game lump 闸门 OK=3/3`、部署/打包 `缺失=0`（邮轮 6 段、天空岛 6 段检查全为 0），错误关键词命中 0。
- 修复生效的直接证据：天空岛三关 BSP 从基线（未部署即内编）的 2,794,432 / 2,859,692 / 2,658,904 B 变为 3,740,348 / 3,931,960 / 3,611,120 B（+33.9% / +37.5% / +35.8%），说明编译现在确实吃到了已部署的 rock_cliff/云/天空资产；VMF 字节数保持一致（360,312 / 360,650 / 360,072 B）。

### 3.2 两套自包含 VPK

| 类型 | VPK 字节 | 条目 | 条目分类 | SHA256 |
|---|---:|---:|---|---|
| cruise | 39,459,412 | 34 | maps 4（三关+credits）、materials 27（含 12 天空盒文件与 coord2map 相关材质）、missions 1、root 1、scripts 1 | `53F0C0A0F1B47BDAB776869B6C939145D76394AEF0BA9DA8F89F1F9A88B0397C` |
| skyisle | 14,789,843 | 24 | maps 4、materials 17（含 12 天空盒 + clouds_drift/2 + rock_cliff）、missions 1、root 1、scripts 1 | `251A30A04D3FFAB399950700914B769198114CF35F510CEB191C762E42AD3122` |

- 两包均为 `nav_entries=0`（沿用当前正式包同口径，尚未生成 NAV）；三关 BSP 在包内与输出文件逐字节 SHA 一致（c1/c2/c3 均 `VBSP` 魔数）。
- `missions/<type>.txt` 与 `addoninfo.txt` 均无 UTF-8 BOM；coop 模式关卡顺序均为 `c1→c2→c3`；打包含 `maps/credits.bsp` 夹具。
- 邮轮必需自制材质 10 项、天空岛必需自制材质 5 项在 VPK 中全部存在（缺失清单为空）。
- VMF 独立统计（终版，含可见材质种数 / 材质面 top3 占比）：

| 地图 | 笔刷 solid | 可见材质种数 | 材质面 top3% | 实体数 | prop_static | prop_physics | 光源 |
|---|---:|---:|---:|---:|---:|---:|---:|
| cruise_c1 | 431 | 15 | 66.30% | 210 | 92 | 24 | 24 |
| cruise_c2 | 386 | 14 | 71.32% | 229 | 83 | 54 | 24 |
| cruise_c3 | 366 | 15 | 75.64% | 148 | 53 | 0 | 27 |
| skyisle_c1 | 202 | 8 | 89.84% | 210 | 107 | 0 | 26 |
| skyisle_c2 | 202 | 8 | 89.84% | 210 | 107 | 0 | 26 |
| skyisle_c3 | 202 | 8 | 89.84% | 210 | 107 | 0 | 26 |

> 注：这三张天空岛 VMF 的几何/实体/材质面统计完全相同，仅出生点/换关点与光照配置不同；材质集中度 89.84% 偏高，属下一轮精修项。邮轮 c3 top3 75.64% 也略高于六类正式图 75% 口径；本轮只披露，不把它算作已过门禁。

## 4. 真实游戏三关实测（`run_campaign_r653.ps1`，官方 capture-game.ps1，禁 setpos）

- 实机前真实游戏整树快照：84,441 文件、SHA `CF86970F…E327`，`console.log` 不存在，运行进程 0；旧六个 `all15_*` 实验/正式包与 `zz*` 等 11 个原有 addon 文件全部暂存，跑完恢复。运行时 8 文件（addonlist/demoheader/04.vmt/vtf/serverconfig/steam_appid/voice_ban/stats）有原始字节+mtime 备份。
- 两轮独立启动（每类型一轮，每轮单游戏实例，新建 `c1` 后 F9→c2、F10→c3，全程只键盘移动+鼠标观察，无 `setpos`；c3 后 F12 正常退出）：

| 类型 | c1 ready | c2 ready | c3 ready | 换关 | 抓图 3/3 | console fatal / 缺材质 / auth / bogus solid | PASS |
|---|---:|---:|---:|---|---|---|---|
| cruise | 19.2 s | 14.4 s | 14.5 s | cl1/cl2 均 True（Map/Server Number/Host_Changelevel 全匹配） | 3/3（F12 quit） | 0 / 0 / 0 / 0 | True |
| skyisle | 18.5 s | 14.4 s | 14.1 s | cl1/cl2 均 True | 3/3（F12 quit） | 0 / 0 / 0 / 0 | True |

- 官方抓图（853×480，逐张 Read 目检）：
  - cruise c1 640,333 B bright=89.56（甲板烟囱/天空，材质正常）；c2 890,015 B bright=54.55（舱厅木色横梁/浅色顶板，材质正常、偏暗属抬头角）；c3 938,149 B bright=161.4（舰桥白/锈金属墙，材质正常、偏亮但非烧白）。
  - skyisle c1 582,030 B bright=81.61（仰视天空/檐角绿植，偏暗属仰拍角）；c2 1,013,965 B bright=113.87（石砌台地/草地，材质正常）；c3 1,173,479 B bright=83.57（草地/灌木/混凝土廊柱，材质正常）。
  - 本轮为三关加载/换关 smoke 机位，不等同于 216 机位全量实拍艺术验收；截图原始路径见 stats JSON 的 `shots`。
- console 归档：cruise 9,132 B/169 行/SHA `B8E67B18…8997`；skyisle 10,517 B/192 行/SHA `D2163FD3…E6EA`。均无缺材质/fatal/bogus solid/掉线。
- 如实保留的 console 现象：两类型每关各 1 条 `The nav mesh needs a full nav_analyze`（各 3 条）；skyisle 仍出现 25 条 `Invalid counterterrorist spawnpoint`（c1/c2/c3 相同地点，疑与 NAV 未生成/出生点与地形关系有关），本轮未静默过滤，列为下一轮精修项。

## 5. 真实游戏恢复与收尾核验

- 跑后运行时 8 文件恢复成功（`runtime_files_restored=True`），原有 addons 11 文件、`_old_builds`、无 `console.log` 状态恢复；`real_game_snapshot_after.txt` 与 before 逐字节相同（84,441 行，`Compare-Object diff=0`，两地 SHA 均 `CF86970F…E327`）。
- 结束进程：`left4dead2/vbsp/vvis/vrad` 均为 0。
- 证据文件：`_r653_work\{r653_verify.json, r653_build_manifest.json, build_*_r653.log, build_*_baseline.log, campaign_*_stdout.log, logs\campaign_*\archive\console.log, result_*.json, runtime_backup_meta.json, real_game_snapshot_*.txt, snapshot_*_meta_r653.json}`；完整索引在 `reports/r653_experiment_pipeline_stats.json`。

## 6. 遗留债与下一轮（R654 候选）

1. **正式尾部残债（优先）**：`maze_c1`/`maze_c2` 的 `mat.top3<=75%` 为 88.50%/89.16%（R627 明确转后续专项），本轮不动正式图；R654 以真实建筑材质分区做迷宫材质多样化并重跑生成/NAV/编译/实拍/门禁。
2. **实验类设计/材质**：天空岛三关材质 top3 89.84%、可见材质仅 8 种，且三关 VMF 几何与道具统计完全相同（仅台阶切片/光效不同）；邮轮 c3 top3 75.64% 略超线。下一轮按“先学后做、质量为先”做分区材质/地标小规模设计升级，不靠空壳材质刷指标。
3. **实验类 NAV**：当前两包 `nav_entries=0`，引擎提示需 `nav_analyze`；需另做导航生成、连通率与出生点有效性专项，不能把 `changelevel` 成功等同完整可玩。
4. **实验类艺术验收**：本轮只有每关 1 张 smoke 抓图；待导航/材质升级后补多机位实拍与曝光/材质种数门禁。

## 7. 信心与来源

- 信心指数：**9.2/10**（结论均来自本轮实际构建日志、srctools 独立核验与两轮真实游戏三关实机；扣分项为尚未做实验类 NAV/多机位艺术验收，且截图存在仰/俯角导致单张亮度极端值）。
- 所有数字来源：`reports/r653_experiment_pipeline_stats.json`（从 `_r653_work\r653_verify.json` 与本轮原始日志/快照/VPK 自动汇总）；报告引用的文件 SHA、字节、行数均可按 stats 内路径复核。