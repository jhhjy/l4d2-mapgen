# R628：发布前打包告警、控制台端到端与功能回归收口

> 统计复核源：`reports/r628_release_regression_stats.json`（逐项记录文件路径、字节数、SHA256 与日志计数）
> 证据根目录：`D:\L4D2_Work\_r628_work`、`D:\L4D2_Work\_r628_pack`（二进制 VPK 按 `.gitignore` 不入仓库）
> 生成日期：2026-12-26

## 0. 结论总览

| 验收项 | 结论 | 关键证据 |
|---|---|---|
| 六套 VPK 发布告警 | 通过 | 6 包全部 `ALL_MATCH=True`、`warnings_clean=True`；总计 408 条目、0 冲突、0 缺贴图/材质/模型；4 条已知可合并冲突已规范化处理 |
| city missing_texture_refs | 销项 | `buildings/composite003/005/007` 经官方 `pak01_dir.vpk` 索引确认为官方贴图，不再记缺失 |
| C# 桌面控制台 GUI 端到端 | 通过 | 经 Win+R 启动真实 `L4D2MapGenConsole.exe`，填 island / `r628gui` / `rain` / `dusk` / Compile，107 秒完成三关；显式天气 `rain` 已透传（VMF 命中 115/132/141） |
| R613 电梯/闸门功能回归 | 通过 | city_c1 全流程 26 张实测 JPG 全部 `SHOT_OK`，`READY=True after=19.1s`、`T_F3_ARRIVED=15.6s`、`FUNC_FULL_DONE`，console fatal-like=0 |
| 3 图战役端到端 | 通过（metro 代表包） | 最终 v5 `metro_r628_campaign.vpk` 真实 `changelevel metro_c1→metro_c2→metro_c3`，三图 `Server Number: 1/2/3`，3 张干净实拍，`CAMPAIGN_PASS`；`STEAMAUTH=0`、`Dropped=0`、fatal-like=0 |
| `make_nav_polys.py` 入库评估 | 适合入库 | 恢复版实测 wheat_c2 NAV：`areas=3036 components=1 main=3036`；依赖 `nav_parser` 与 `r494_nav_conn_audit.build_adjacency`，含中文注释与 CLI |
| 隐私复扫 + GitHub push | 通过 | 仅按白名单精确 `git add`；提交前复扫本机用户名/用户目录路径/密钥等隐私串；本地提交后推送 `jhhjy/l4d2-mapgen` |

## 1. 六套发布 VPK（v5）与发布阻断修复

### 1.1 最终 v5 打包结果

来源：`_r628_pack\six_pack_summary_r628.json`、各包 `verify_r628.json`、`_r628_work\logs\pack_six_r628_v5.log`。

| 类型 | VPK 字节数 | 条目数 | 未解决冲突 | 已规范化合并 | 缺贴图 | 缺材质 | 缺模型 | ALL_MATCH |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| island | 222,203,716 | 65 | 0 | 0 | 0 | 0 | 0 | True |
| wheat | 195,461,339 | 74 | 0 | 0 | 0 | 0 | 0 | True |
| maze | 96,450,077 | 21 | 0 | 0 | 0 | 0 | 0 | True |
| metro | 105,927,781 | 79 | 0 | 2 | 0 | 0 | 0 | True |
| bridge | 48,765,314 | 23 | 0 | 0 | 0 | 0 | 0 | True |
| city | 441,592,690 | 146 | 0 | 2 | 0 | 0 | 0 | True |
| **合计** | **1,110,400,917** | **408** | **0** | **4** | **0** | **0** | **0** | **6/6 True** |

- 每个 VPK 均用 srctools 逐条目 SHA256 核对：`missing=0 extra=0 mismatch=0`；报告脚本对 6 个 VPK 文件本体重新计算了大小与 SHA256，`size_sha_match=True` 6/6。
- 六包 `warnings_clean=True`：
  - metro/city 各 2 条 `resolved_conflicts`：三图 `.assets` 内同路径 `scripts/vscripts/urban_random.nut`，规范化后仅 Seed hint 注释与 `SEED_HINT` 行不同、逻辑完全一致；包内统一保留 c1 规范版，未解决冲突计数为 0。
  - city 的 3 条官方贴图引用 `buildings/composite003/005/007` 记入 `official_texture_refs`，`missing_texture_refs=0`；三图 VMT 引用的官方材质/模型依赖同样逐项在官方 VPK 索引核实。
- 各包 SHA256 保存在 `reports/r628_release_regression_stats.json` 与 `_r628_pack\six_pack_summary_r628.json`，最终 v5 旧版已备份为各目录 `vpk_bak_*`。

### 1.2 发布阻断修复记录（v3→v5）

1. **字典缺失修复**：v3 从 VPK 只读包加载时，15 张非 city BSP 报 `missing stringtable dictionary` 卡住。通过临时移走 active addons VPK、将 BSP/NAV 放 maps 松散加载，由引擎完全卸载关卡时回写字典到松散 BSP；随后逐图把 NAV 头 offset12 的 `bsp_size` 同步为新 BSP 大小。校验 `18/18`（15 张修复 + city 3 张）：`has_dict=True`、`nav_size_match=True`，非 city 15 张 BSP 仅 lump[40] 改变、NAV 除 `bsp_size` 外字节完全相同；15 张净增 1,490,792–1,493,336 字节不等。证据：`_r628_work\dictfix\validate_dictfix.json`。
2. **mission `Name` 非法下划线修复**：v4 VPK 进图报 `Only alphanumeric characters allowed in mission name: "metro_r628"` 并卡载入；按仓库旧注释（`build_type_campaign.ps1` L1266-1269）确认 mission `Name` 只能用字母数字。`r628_pack_six_campaigns.py` 将 mission `Name` 与 `addoninfo` 的 `addonName` 同步改为纯字母数字（如 `metror628`），三关继续挂 `coop`/`versus`/`survival` 三模式，随后重打 v5。
3. **暴露的生成内容小缺陷修复**：
   - `tool/coord2map.mjs`：wheat 晾晒亭立柱把材质对象直接传 `brushEntity` 产生 `[object Object]` 非法材质（wheat_c2 共 24 面）；改传 `metal/metalwall035a` 材质名，位置/RNG 不变。
   - `tool/lib/metro.mjs`：Hub 绿植模型路径 `models/props_mall/mall_big_plant01.mdl` 纠正为官方 `models/props_foliage/mall_big_plant01.mdl`，位置/RNG 不变。
   - `tool/build_type_campaign.ps1`：仅在用户显式指定非 `auto` 天气时剔除类型参数里硬编码的 `--weather <x>` 再追加用户值，修复 GUI 选小雨/雷暴被类型默认 `clear` 覆盖的问题。
   - `materials/coord2map/barn_{door,red,roof,white}.vmt`：补齐小麦谷仓四材质定义入库（`.vtf` 按仓库规则忽略）。

## 2. C# 桌面控制台 GUI 端到端

证据目录：`_r628_work\gui_e2e\`（`gui_verify_r628.json`、三张屏幕截图、`process_cmdline.txt`、`island\` 产物）。

- 真实启动 `L4D2MapGenConsole.exe`，在单类三关页填写：类型 `island`、Name `r628gui`、OutDir `_r628_work\gui_e2e\island`、Weather `rain`、TimeOfDay `dusk`、勾选 Compile，点击开始构建。
- `process_cmdline.txt` 记录真实子进程命令含 `-Type island -Name r628gui ... -Weather rain -TimeOfDay dusk`。
- 运行 3 秒截图显示 `[coord2map] 天气：小雨（rain） · 时段：黄昏（dusk）`，证明修复后的显式 Weather/TimeOfDay 透传生效。
- 完成截图：100%、耗时 107 秒、三关全部 `Status=OK`：
  - c1：VMF 8,572,647 B，BSP 22,437,180 B，VMF `rain` 命中 115；
  - c2：VMF 9,022,160 B，BSP 23,218,620 B，VMF `rain` 命中 132；
  - c3：VMF 8,748,004 B，BSP 21,725,152 B，VMF `rain` 命中 141。
- 原始构建报告移出仓库作为证据：`_r628_work\gui_e2e\r148_campaign_r628gui.json`；`r148_campaign_{bridge,island,maze,wheat}.json` 属历史遗留未跟踪文件，本轮未纳入提交。

## 3. R613 电梯/闸门功能回归（city_c1）

证据：`_r628_work\func\c1\logs\func_full\`（26 张 full JPG、13 张 pos 裁切、`contact_sheet.jpg`、`func_full_progress.log`、`archive\`）。

- 测试图：`sgmb_r628func_city_c1`，最终归档 BSP 65,865,516 B、NAV 9,371,796 B，与官方 `r613_func_test.cfg` 的 setpos 坐标完全匹配。
- 进度日志：`READY=True after=19.1s`、`FG_READY=True`、`T_F3_ARRIVED=15.6s`、`SHOT_OK` 26 次、`FUNC_FULL_DONE`；`console_pre_234634.log` 的 fatal-like 计数为 0。
- 目检链路：
  - 轿厢内 f02 z=522.03 → f03 3F z=954.03；f04–f06 3F 厅门自动打开并看到 6 个金色按钮；
  - f07/f08 1F 锁定状态呼梯后，3F 厅门仅露轿厢门、不露内部按钮，锁定生效；
  - f09/f10 gate1 开关后解锁；f11–f15 1F 呼梯 1s 开缝 → 5s 全开 → 9s 自动关；
  - f16–f18b gate2 前置防火门锁定，真实 `+use` 仍关闭；
  - f19–f24 gate2 开关后 1s 滑开 → 8s 全开（见 7F 空间绿植）→ 18s 自动关。
- 遗留说明：f18b 的 W 1.2s 模拟按键 pos 未变化，沿用 R613 判定口径“模拟输入未生效，不据此判通行阻挡”。

## 4. metro 最终 VPK 三图战役端到端

证据：`_r628_work\campaign\metro\campaign_run.log`、`archive\console_after_metro_015633.log`、`ch1_metro_c1.jpg`（477,711 B）、`ch2_metro_c2.jpg`（479,607 B）、`ch3_metro_c3.jpg`（456,021 B）。

- 使用最终 v5 `metro_r628_campaign.vpk`（105,927,781 B）安装到 `addons`，SHA256 安装前核对一致；游戏以 direct exe 启动，仅 `-condebug -novid +sv_cheats 1 +cl_drawhud 1`。
- 真正链路：主菜单先执行 `sv_lan 1; map metro_c1` → `READY_CH1=True after=19.9s` → F9 `changelevel metro_c2` → `READY_CH2=True` → F10 `changelevel metro_c3` → `READY_CH3=True` → `CAMPAIGN_PASS`。
- console 硬证据：
  - `Host_NewGame on map metro_c1`（L38），`Map: metro_c1`、`Server Number: 1`；
  - `---- Host_Changelevel ----`（L117）→ `Map: metro_c2`、`Server Number: 2`；
  - 再 `---- Host_Changelevel ----`（L164）→ `Map: metro_c3`、`Server Number: 3`；
  - `Map:` 行恰为三图；`Host_Changelevel` 2 次；`STEAMAUTH` 0 次、`Dropped` 0 次、`No Steam logon` 0 次、`Disconnect:` 0 次、fatal-like 0 次。
- 三张截图经目检均为干净第一人称游戏画面（无控制台遮挡、无 VAC 警告框），角色出生阵容在各章随机变化，且来自 VPK 内 BSP/NAV/材质/脚本，不依赖松散地图。
- 排障要点：L4D2 build 10097 在本机换关重连会触发已知 Steam 票据缺陷 `failure code 8 / No Steam logon`（Valve Source-1-Games #7758）。最终有效方案是在**主菜单阶段先设 `sv_lan 1` 再 `map`**，使监听服以 LAN 模式启动并跳过重连鉴权踢人，且不触发启动警告框；启动参数 `-insecure` 或 `+sv_lan 1` 反而会弹 VAC 禁用警告框遮住实拍，已移除。未安装任何第三方插件或修改游戏二进制。
- 证据夹具已清理：`ARCHIVE_CLEANUP_DONE`，`left4dead2\addons` 中无 `metro_r628_campaign.vpk`、无 `cfg\r628_campaign_test.cfg`、无 `console.log`，无 `left4dead2.exe` 进程；旧试装包已归档 `campaign\metro\archive\metro_campaign.vpk.old-hold-r628`。

## 5. `tool/make_nav_polys.py` 入库评估

- 恢复版位置：`repo\tool\make_nav_polys.py`，含中文注释、`argparse` CLI、依赖 `nav_parser` 与 `r494_nav_conn_audit.build_adjacency`，口径与 R564 探针一致。
- 实测命令：`python tool\make_nav_polys.py _r628_work\nav\wheat_c2.nav --out _r628_work\logs\nav_polys_wheat_c2_r628.json`。
- 结果：`areas_total=3036`、`components=1`、主连通分量 3036 个 area（`main_component_areas=3036`），与 R613 归档同构。结论：**适合入库**，补充了 NAV 探针缺失的离线转换环节。

## 6. 仓库提交范围与隐私检查

本轮计划入库（精确 `git add`，禁止 `git add -A`）：
- 修改：`tool/build_type_campaign.ps1`、`tool/coord2map.mjs`、`tool/lib/metro.mjs`；
- 新增：`tool/r628_pack_six_campaigns.py`、`tool/r628_campaign_e2e.ps1`、`tool/make_nav_polys.py`、`materials/coord2map/barn_{door,red,roof,white}.vmt`、`reports/r628_release_regression.md`、`reports/r628_release_regression_stats.json`。

不提交：任何 `.bsp/.nav/.vpk/.vtf/.exe` 二进制、`r148_campaign_*.json`、`gui_e2e` 截图、功能/战役截图与日志（全部按白名单留在 D 盘证据目录）。

隐私复扫：`git diff --cached` 与新增文件全文扫描 Windows 用户名、本机用户目录路径、Steam 账号 ID、本机 token/密钥等模式；提交后仅推送 `jhhjy/l4d2-mapgen` 当前分支。

## 7. 复现入口

- 打包：`python tool\r628_pack_six_campaigns.py`（产出 `_r628_pack\<type>\<type>_r628_campaign.vpk` 与 verify/summary）
- 三图战役：`pwsh -NoProfile -File tool\r628_campaign_e2e.ps1 -Type metro`（脚本自行生成临时 cfg 并安装/清理 `_r628_pack` 对应 VPK，运行前确认无残留游戏进程）
- 统计刷新：`python _r628_work\build_r628_stats.py`（生成 `reports/r628_release_regression_stats.json`）
- 剩余边界：仅 metro 做了真实 3 图换关端到端；其余 5 包以 v5 VPK 逐条目 SHA256/引用闭包校验为准，city_c1 另做功能回归。若后续要逐包实机换关，可按同脚本 `-Type <type>` 复跑。