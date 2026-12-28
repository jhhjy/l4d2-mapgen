# R671：highrise/city c3 出生房 NAV 缺口修复、六图补给实体修复与 highrise_c1 逐件拾取复测报告

- 日期：2026-12-29（R671 轮，自动巡航）
- 范围：`highrise_c1/c2/c3` 与 `city_c1/c2/c3`（六图同步做补给实体修复；`highrise_c3` / `city_c3` 另做安全屋净空、重编、烘焙与 NAV 重生成）
- 性质：**代码修复 + 六图成品实体修补 + 两套战役 VPK 重打 + `final_packages` 同步 + 六图 console 复测**；本地提交，不 push。
- 统计口径：全部数字来自 `_r671_work/logs/` 审计产物与 `reports/r671_highrise_city_nav_supplies_stats.json`，来源逐项列于 §11。

## 0. 用户要求 / 主代理裁定 / 子代理建议（区分口径）

- **用户要求**：自动巡航按队列推进 R671（先修 `highrise_c3` / `city_c3` 出生房 NAV 缺口，再补六图补给实体、逐件拾取验证、重打包、console 复测、报告与隐私复扫）；只在本机 Windows 执行、代码带中文注释、质量优先、本地提交不推送、不中途请示；每轮至少一条只读学习线。
- **主代理裁定**：① 出生房 NAV 缺口采用“生成器安全屋净空 + 重跑 nav_generate”修复（不改 NAV 文件拓扑，不做手补面片），c3 启用全高细节净空 `roomDetailClearAll`，裁掉压住安全屋地面与种子落点的 `func_detail` 棱柱；② 六图起点三枪统一改为与 metro 一致的原生世界武器 `weapon_smg / weapon_pumpshotgun / weapon_pistol`，其余点生成器补给补齐 `spawnflags=2 / count=1`；③ R671 验收以六图 NAV 可达性 112/112 + `highrise_c1` 逐件冷启动拾取 19/19 作为“可信脚本化逐件拾取”判据；④ 最终 VPK 复测时 `highrise_c3` 暴露的 mission 冲突按“移走遗留 navgen mission 后用同一最终 VPK 补测”闭环，不改变成品包。
- **子代理建议（只读学习线）**：`reports/r671_study_spawn_room_nav.md`（22,557 B，自评 8.5/10）提前锁定根因为出生房内 0.8u 厚旋转 `func_detail` 人行横道覆盖层（顶面 489 截走 `info_landmark` 种子，世界地面 483 无法成面），并指出 `city_c3` 与 `highrise_c3` VMF 字节完全相同、建议“消掉 489 这层多余顶面，重新 nav_generate”，不要优先手补 `.nav`。本轮实现与该建议一致，实测落地 483 地面 area。

## 1. 背景与基线问题

- **c3 出生房 NAV 缺口（R668/R669/R670 遗留）**：R669/R670 中 `highrise_c3` 与 `city_c3` 均有 4 件起点补给只能靠“出生点 96u 贴身可达”例外，出生房地面 NAV 未采样，房内仅存顶面 `area 118`（z=667.03）；基线 areas=6,940、components=83、主分量 97.29%。
- **CWeaponSpawn 补给实体缺陷**：实机逐件拾取探针发现 `CWeaponSpawn` 的 `m_itemCount` 默认 0，主武器/投掷物 spawner 会被 `EF_NODRAW` 且不可拾取，手枪 spawner 在 `Spawn` 时被 `UTIL_Remove`；旧 `urban_supplies.mjs` 生成的路线补给已带 `spawnflags=2,count=1`，但起始急救包、`city_tower` 的 `boss_keycard_f3` 与六图起点三枪 spawner 仍是缺口；`weapon_pistol_spawn` 即便补 `count=1` 实机也不稳定。
- **同源确认**：R671 学习报告比对 R667 `city_c3.vmf` 与 R668 `highrise_c3.vmf` 字节相同（MD5 `7321AA277C22735505AC42ECCF48A002`，12,647,803 B），NAV 同为 6,940 areas、出生房 footprint 内仅 `area 118`。

## 2. 代码修复与六图实体修补

### 2.1 生成器源码改动（全部中文注释，`git diff --numstat`：3 文件 +266/−7）

| 文件 | 增删 | 改动要点 |
|---|---|---|
| `tool/coord2map.mjs` | +254 / −7 | ① `safeRoomRects`、`roomDetailClearAll`（仅 `_c3`）、`carveDetailRoomInteriors` 与旋转棱柱 `carvePrismAgainstBox`：对安全屋净空盒内的 `func_detail` 刷体做棱柱裁切/整件移除，VMF 序列化前执行；② 起点三枪改原生世界武器 `weapon_smg / weapon_pumpshotgun / weapon_pistol`（与 metro R661 同口径），起点急救包补 `spawnflags=2,count=1`；③ 净空区排除触发器等细节实体。 |
| `tool/lib/urban_supplies.mjs` | +9 / 0 | `KEEP_SUPPLY_CLASSES` 增加原生 `weapon_smg / weapon_pumpshotgun / weapon_pistol`（兼容旧 `_spawn` 类名读取）；`SUPPLY_HULL_MIN_Z` 为三类原生武器补同值贴地 hull 下限（−5.60 / −3.04 / −1.92）。 |
| `tool/lib/city_tower.mjs` | +3 / 0 | 3F 老板间 `boss_keycard_f3`（`weapon_first_aid_kit_spawn`）补 `spawnflags=2,count=1`。 |

- c3 冷生成日志 `_r671_work/logs/gen_highrise_r671d.log` 与 `gen_city_r671d.log` 均记录：`安全屋细节净空(R671,c3全高=true)：裁切 10 个 func_detail 棱柱刷体（涉及 1 个实体，整件移除 1 件）`，两图结果一致（同源）。

### 2.2 六图 VMF/BSP 成品实体修补（仅改 ENTITIES，几何/光照/NAV 拓扑不变）

- `_r671_work/patch_supply_count_r671.py`：扫描六图 VMF/BSP，为所有缺 `count` 的 `weapon_*_spawn` 补 `spawnflags=2` / `count=1`；逐 lump 对比确认仅 `ENTITIES` lump 变化。
- `_r671_work/switch_start_raw_r671.py`：把六图起点 3 个 `*_spawn` 改为原生 `weapon_smg / weapon_pumpshotgun / weapon_pistol` 并删除 `count/spawnflags`，同步更新 VMF、BSP `ENTITIES` 与 `gen.stats.json` 统计类名。
- 六图最终 BSP 尺寸（`entity_audit_r671.json` 对应产物）：
  - highrise：c1 66,659,828 / c2 63,048,647 / c3 55,043,097 B；
  - city：c1 66,657,512 / c2 63,046,343 / c3 55,040,711 B。
- 最终 BSP 的 `urban_supplies` 路线落点与 R669/R670 一致（仅起点三枪类名、`count/spawnflags` 与 c3 安全屋净空变化）。

## 3. 实体审计（`logs/entity_audit_r671.json`）

| 地图 | 补给总数 | `*_spawn` 有 count/总数 | 起点原生三枪 | T2 原生三枪 | issues |
|---|---:|---:|---|---|---|
| highrise_c1 | 19 | 13 / 13 | 3（smg / pumpshotgun / pistol） | 3（autoshotgun / hunting_rifle / rifle_desert） | `[]` |
| highrise_c2 | 18 | 12 / 12 | 3 | 3 | `[]` |
| highrise_c3 | 19 | 13 / 13 | 3 | 3 | `[]` |
| city_c1 | 19 | 13 / 13 | 3 | 3 | `[]` |
| city_c2 | 18 | 12 / 12 | 3 | 3 | `[]` |
| city_c3 | 19 | 13 / 13 | 3 | 3 | `[]` |

- 六图 `all_ok=true`、`bad=[]`；分布为每图 19/18/19 件（起点 3 原生枪 + 1 急救包；路线 7 站 14 件；另 3 把 T2 原生枪含在 14 件内）。

## 4. c3 编译、烘焙与 NAV 重建（高图 / 城市各一轮）

- c3 冷生成与编译：`compile_highrise_c3_r671d.out`、`compile_city_c3_r671d.out` 显示 vbsp / vvis / vrad / hdrensure / gamelump 全 `exit=0`，预烘焙 BSP 35,199,316 / 35,197,092 B。
- 烘焙（`logs/bake_highrise_r671.json`、`logs/bake_city_r671.json`）：两图均 `load_ok=true`、`f7_seen=true`、`sample_16_seen=true`、`bsp_grew=true`、`ok=true`、`console_has_error=false`；13/13 addons 保管并恢复、残留进程 `[]`。

| 地图 | 预烘焙 BSP | 烘焙后 BSP | 用时 | 最终 BSP（补实体后） | 结果 |
|---|---:|---:|---:|---:|---|
| highrise_c3 | 35,199,316 | 55,043,076 | 51.9 s | 55,043,097 | PASS |
| city_c3 | 35,197,092 | 55,040,688 | 50.4 s | 55,040,711 | PASS |

- NAV 重生成：`navgen_final_highrise_c3.out` / `navgen_final_city_c3.out` 均 `NAVGEN exit=0`，工程/游戏 BSP 与 NAV 同哈希为 True：
  - `highrise_c3.nav` 20,005,063 B（SHA256 `29B5D0D0…E4091F3F`）；
  - `city_c3.nav` 20,005,043 B（SHA256 `8F42FE06…1B6B8157`）。
- 最终 `highrise_c3` NAV 完整性（`logs/nav_audit_r671.json`，重跑于最终 BSP/NAV 后）：`all_pass=true`，areas **6,959**（较基线 6,940 +19）、components 82、主分量 97.26%、hiding spots 1,547、`spot_dangling=0`、`dangling_spot_refs=0`、`bsp_size_mismatch=0`、`issues=[]`。

## 5. 六图 NAV 可达性审计（`logs/nav_reachability_r671_all.json`）

六图统一口径（同层 `|dz|≤32u`、NAV 邻接、与 `info_player_start` 同连通分量、`xy_tol=1u`）实测 **112/112 补给全部由最终 NAV 直接验证，`spawn_adjacent_only_total=0`**：

| 地图 | BSP 字节 | NAV 字节 | 头 BSP 匹配 | areas | components | 主分量占比 | 补给 | NAV 直接验证 | 最大 &#124;dz&#124; | 结果 |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---|
| highrise_c1 | 66,659,828 | 16,266,441 | true | 6,588 | 86 | 96.66% | 19 | 19 | 2.80u | PASS |
| highrise_c2 | 63,048,647 | 30,937,134 | true | 8,766 | 77 | 97.60% | 18 | 18 | 17.54u | PASS |
| highrise_c3 | 55,043,097 | 20,005,063 | true | 6,959 | 82 | 97.26% | 19 | 19 | 5.97u | PASS |
| city_c1 | 66,657,512 | 16,266,431 | true | 6,588 | 86 | 96.66% | 19 | 19 | 2.80u | PASS |
| city_c2 | 63,046,343 | 30,937,124 | true | 8,766 | 77 | 97.60% | 18 | 18 | 17.54u | PASS |
| city_c3 | 55,040,711 | 20,005,043 | true | 6,959 | 82 | 97.26% | 19 | 19 | 5.97u | PASS |

- c3 出生房修复实证：`info_player_start` 最近 area 从旧 `118 / z=667.03` 变为 **`area 158 / z=483.03`**；出生房 4 件起点补给（三枪 + 急救包）dz 为 `+0.03 / −5.97u` 量级，不再依赖 96u 贴身例外。两图 c3 指标完全一致（同源模板同步修复）。

## 6. highrise_c1 逐件冷启动拾取验证（`logs/pickup_test_r671_highrise_c1_each.json`）

- 方法：`r671_pickup_each.py` 对 `highrise_c1` 全图 19 件补给逐件**独立冷启动**（每件单独起 L4D2 从默认手枪新开局，只靠近/拾取并用 VScript 探针读取前后状态，不用 setpos 拍实拍）；19 件全部完成，总用时 **392.2 s**、均值 **20.64 s/件**。
- 结果：**19/19 ok**；其中 15 件真实拾取（`picked=true`，含原生 `weapon_smg / weapon_pumpshotgun / weapon_pistol`、T2 三枪、急救包/止痛药/肾上腺素/燃烧瓶/管雷等），4 件固定弹药点 `weapon_ammo_spawn` 判定 `stationary_ammo=true, ammo_present=true`（弹药点不可被 `+use` 拾取，按弹药存在即通过）；无失败、无“补 count 后仍不可拾取”残留。
- 该测试关闭了“只修 VMF 文案”的风险，证明六图实体修补与起点原生武器修改后的 `highrise_c1` 全图补给实机可用。

## 7. 打包、VPK 审计与 `final_packages`

- 打包命令：`_r671_work/logs/package_highrise_r671c.log`、`package_city_r671b.log`，均 exit 0、`##PROG|100|三关战役完成（3/3）`，三关状态 `REUSED`，退出时打包前后 VMF/BSP/NAV 未被改写。
- 成品 VPK：

| 包 | 字节 | 条目 | 全条目 CRC | SHA256 | 与磁盘 BSP/NAV 哈希 |
|---|---:|---:|---:|---|---|
| `highrise_campaign.vpk` | 475,809,911 | 150 | 150/150 通过 | `84b73cbad88bbe4b3bfd19d3c86961c604766414796cf39744b9c97ac5fcb97c` | 6/6 文件（3 BSP+3 NAV）逐字节 SHA256 一致 |
| `city_campaign.vpk` | 475,802,797 | 150 | 150/150 通过 | `d5fb4466b0e6b3eed70a16d8a8f638981e12613ab5666c409fdcbc37c249741a` | 6/6 文件逐字节 SHA256 一致 |

- VPK 审计结果：`logs/vpk_audit_r671.json` `all_ok=true`，两包 `issues=[]`、`crc_pass=150/150`、BSP/NAV `sha_match=true`（均含 `maps/credits.bsp` 与 addoninfo/mission）。
- `final_packages/` 已替换为 R671 两个新包，`README.md` 与 `SHA256SUMS.txt` 已更新；清单 9 个包 SHA256 复核失配 0（`sums_entries=9, mismatch=[]`）。旧包备份：`_r671_work/original/{highrise_campaign_r669.vpk,city_campaign_r670.vpk,SHA256SUMS_r670.txt,README_r670.md}`。

## 8. Console 实机复测、抓图目检与 mission 冲突处置

- 脚本 `_r671_work/run_console_retest_r671.py`：临时保管全部 13 个正式 addons，仅加载对应新 VPK；启动带 `-novid -condebug`，先读 `console.log` 预检无错再 `capture-game.ps1` 抓窗口 1280×720 图后复检；各图 `load_ok / precheck_ok / postcheck_ok / alive_after` 全 true。
- 最终结果 `logs/console_retest_r671.json`（`timestamp=20261229_054650+supplemental_070017`）：**`all_pass=true`，六图 `Missing Hiding Spot=0`、`Corrupt navigation=0`、`console_bad_final=[]`，addons 13/13 恢复，`residual_process=[]`**：

| 地图 | 用时 | 加载/预检/复检 | Missing Hiding Spot | Corrupt navigation | 致命告警 | 抓图字节 |
|---|---:|---|---:|---:|---|---:|
| highrise_c1 | 37.5 s | true / true / true | 0 | 0 | `[]` | 2,105,472 |
| highrise_c2 | 35.7 s | true / true / true | 0 | 0 | `[]` | 2,137,723 |
| highrise_c3 | 44.7 s | true / true / true | 0 | 0 | `[]` | 2,015,097 |
| city_c1 | 35.2 s | true / true / true | 0 | 0 | `[]` | 2,158,924 |
| city_c2 | 35.1 s | true / true / true | 0 | 0 | `[]` | 2,144,324 |
| city_c3 | 35.1 s | true / true / true | 0 | 0 | `[]` | 2,020,944 |

- **highrise_c3 首轮挂起根因（已闭环）**：首轮 `console_retest_r671_attempt1.json` 五图通过，仅 c3 黑屏/挂起。诊断中先后排除最终/旧 VPK、松散 BSP/NAV、地图/脚本/模型/元数据子集等原因，最终定位为游戏目录遗留的 `left4dead2\missions\navgen_highrise_c3.txt`（R671 前半段 navgen 部署加载海报时未清理）与 VPK 内 `missions/highrise.txt` 冲突；将该遗留文件移入 `_r671_work/game_tmp_archive/missions_navgen_highrise_c3.txt` 后，用**同一最终 VPK**启动 `highrise_c3`，console 出现 `[urban_random] spawned, think armed`、`doors=8 locked=4`、`Redownloading all lightmaps`、`Game_connected`，抓图 `l4d2_20261229_070100_523.png` 1280×720 brightness=78.74；`c3_live_record.json` 记录 load/pre/post 全 true、44.7 s、addons 13/13 恢复、residual `[]`。最终 `console_retest_r671.json` 已合并该成功记录并注明 `root_cause` 与补测说明；未改成品 VPK。
- 抓图指标 `logs/shot_metrics_r671.json`：`all_ok=true`，六张 1280×720 均值 86.04 / 65.82 / 78.82 / 79.71 / 76.91 / 78.52，过曝占比均 ≤0.0007，无黑片；拼板 `_r671_work/preview_r671_console_sheet.jpg`（431,306 B）已 Read 目检，六格均为真实游戏内 HUD 场景（红砖墙/灰砖地面/走廊/斑马线），无条纹、缺图、黑屏。

## 9. 学习线产物与对照

- 只读学习报告已入库：`reports/r671_study_spawn_room_nav.md`（22,557 B，来源清单 `_r671_study/sources_r671.json`）；全程只读，未启动游戏、未编译、未改锁与仓库工程文件。
- 关键结论：① 缺口只在 c3，出生房内仅 `area 118`（z=667.03），z∈[470,510] 无 area；② 直接肇事者是房内 0.8u 厚旋转 `func_detail` 人行横道覆盖层（顶面 489），`info_landmark` 种子向下打中 489 而非世界地面 483；③ `city_c3` 与 `highrise_c3` VMF 字节相同，同源同缺；④ 首选修复是消掉这层多余顶面/净空后重跑 nav_generate，手补 `.nav` 只作兜底。
- 本轮实测对照：生成器 c3 全高净空裁切 10 个棱柱刷体/移除 1 实体后，NAV 重生成得到 6,959 areas、出生房最近 area 158 z=483.03、6 图 112/112 全部直接验证，与学习报告预测的修复方向一致。

## 10. 隐私复扫 / 提交 / 边界与下一步

- 隐私复扫：`_r671_work/privacy_scan_r671.py` 扫描本轮全部 6 个拟提交文件（`tool/coord2map.mjs`、`tool/lib/urban_supplies.mjs`、`tool/lib/city_tower.mjs`、`reports/r671_highrise_city_nav_supplies.md`、`reports/r671_highrise_city_nav_supplies_stats.json`、`reports/r671_study_spawn_room_nav.md`），命中 0（结果 `_r671_work/logs/privacy_scan_r671.json`）。
- 提交：仅精确 `git add` 上述 6 个文件，不带既有未跟踪的 `reports/navgen_*.json`、`reports/r148_campaign_*.json` 临时文件；提交信息 `R671: 修复 c3 出生房 NAV 缺口与六图补给实体并完成逐件拾取复测`；**本地提交，不 push**（本轮用户明确本地提交不推送）。
- **边界与后续队列建议**：
  1. 逐件冷启动拾取本轮覆盖 `highrise_c1` 19/19；其余五图（highrise_c2/c3、city_c1/c2/c3，合计 93 件）尚未逐件冷启动验证，已新增 **R672 READY**（剩余五图逐件拾取复测 + 至少一图整关 BOT/自动走图复核）；
  2. 整关 BOT 实走本轮未做；c3 已通过最终 NAV 直接验证 19/19，但 BOT 长程寻路仍属后续 R672；
  3. R670 遗留的 c2 H 形站距（286.1u / 1857.1u）、c3 站 2 两件 fallback 与保留屋顶急救包距椅子 31.2u 本轮未改（不在 R671 范围）；
  4. `highrise_c3` console 首轮失败属遗留 navgen mission 文件冲突，已在诊断后移入工作目录归档，游戏目录当前无 `navgen_highrise_c3.txt`、无松散 c3 BSP/NAV、13 个 addons 正常、无 `left4dead2/vbsp/vvis/vrad` 残留进程；
  5. 诊断用临时 staging/测试 VPK 已于 2026-12-29 07:08 清理：将 8 个 `_pack_hi_*_20261229*` 诊断 staging 目录与 8 个 `out_r671\highrise\test_*.vpk` 共 **16 项 / 6,385,007,768 B（约 5.95 GiB 逻辑体积）** 移入 D 盘回收站（16/16 成功、未永久删除，汇总 `_r671_work/logs/recycle_diag_r671.json`）；`_pack_highrise_20261229054616` 等成品打包 staging 与 `_r671_work` 证据日志保留。

## 11. 证据文件索引

- 代码与差异：`_r671_work/logs/git_diff_r671.patch`；冷生成日志 `logs/gen_highrise_r671d.log`、`logs/gen_city_r671d.log`；实体修补脚本 `patch_supply_count_r671.py`、`switch_start_raw_r671.py`
- 编译/烘焙/NAV：`logs/compile_highrise_c3_r671d.out`、`compile_city_c3_r671d.out`；`logs/bake_highrise_r671.json`、`bake_city_r671.json`；`logs/navgen_final_highrise_c3.out`、`navgen_final_city_c3.out`、`navgen_highrise_c3_r671d.log`、`navgen_city_c3_r671d.log`；`logs/nav_audit_r671.json`
- 实体/可达性/拾取：`logs/entity_audit_r671.json`；`_r671_work/audit_nav_reachability_r671_all.py` 与 `logs/nav_reachability_r671_all.json`；`r671_pickup_each.py` 与 `logs/pickup_test_r671_highrise_c1_each.json`
- 打包/VPK：`logs/package_highrise_r671c.log`、`package_city_r671b.log`；`_r671_work/audit_vpk_r671.mjs` 与 `logs/vpk_audit_r671.json`；`_r671_work/update_final_packages_r671.py`；`final_packages/{highrise_campaign.vpk,city_campaign.vpk,README.md,SHA256SUMS.txt}`；旧包备份 `_r671_work/original/`
- 实机：`logs/console_retest_r671.json`、`logs/console_retest_r671_attempt1.json`、`logs/console_highrise_c3_r671.log`、`logs/console_c{ity,highrise}_c*_r671.log`、`logs/live_final_nomission.out`、`_r671_work/c3_live_record.json`、`_r671_work/game_tmp_archive/missions_navgen_highrise_c3.txt`
- 抓图：`_r671_work/shots/highrise_c{1,2,3}_r671.png`、`city_c{1,2,3}_r671.png`；`logs/shot_metrics_r671.json`；`_r671_work/preview_r671_console_sheet.jpg`
- 学习/汇总/隐私：`reports/r671_study_spawn_room_nav.md`（原稿 `_r671_study/R671_学习报告_出生房NAV缺口.md`）；`reports/r671_highrise_city_nav_supplies_stats.json`；`_r671_work/privacy_scan_r671.py` 与 `logs/privacy_scan_r671.json`；诊断 staging 回收站清理汇总 `_r671_work/logs/recycle_diag_r671.json`

---

**信心指数：8.7 / 10**（不低于 7 分；扣分项：逐件冷启动拾取只覆盖 highrise_c1 19/19，其余五图 93 件未逐件实测（−0.6）；未做整关 BOT 实走（−0.4）；c2 H 形站距/fallback 与保留急救包距椅 31.2u 未改（−0.2）；console 复测仅启动加载/告警/抓图层级（−0.1）。）