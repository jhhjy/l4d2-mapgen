# R666：island / wheat 室外战役确定性补给与 NAV 重建

日期：2026-12-28（本机 Windows / L4D2 精修自动巡航）
提交边界：仅本地提交，不 push；代码与脚本均带中文注释。

## 1. 背景与裁定

R655 审计显示 island 与 wheat 仍停留在旧版随机补给池：旧成品 BSP 逐图统计为
island 48/51/51 个（含起点 3 枪，下同）、wheat 44/46/44 个；其中通用 `weapon_item_spawn`
占 30~37 个、急救包仅起点 1 个、随机步枪 5 把、随机弹药 3 份、随机止痛药 2 份。
R661 已把 metro 改成确定性补给，island/wheat 是最后两个仍靠导演随机过滤的战役类。
本轮裁定：按“质量优先、可验证、少改几何”原则，把 island/wheat 改为沿真实路线布点的
确定性补给，并重新生成 NAV 与新 BSP，替换最终归档中的旧包。

## 2. 补给设计（每图统一 17 件）

- 起点安全屋保留原有 4 件：`weapon_smg_spawn`、`weapon_pumpshotgun_spawn`、
  `weapon_pistol_spawn`、`weapon_first_aid_kit_spawn`。
- 沿路线折线在起终点各让出约 650u 安全区，均匀布置 6 站共 13 件（交替左右侧，离路中线 72/106/140u）：
  | 站 | 路线位置 | 补给 |
  |---|---|---|
  | 1 | 约 16% | 弹药 + 管状炸弹 |
  | 2 | 约 32% | 自动霰弹枪 + 弹药 |
  | 3 | 约 48% | 急救包 + 止痛药 |
  | 4 | 约 64% | 猎枪 + 弹药 |
  | 5 | 约 80% | 急救包 + 燃烧瓶 + 肾上腺素 |
  | 6 | 约 90% | 沙漠步枪 + 弹药 |
- 合计：6 把枪（起点 3 + T2 三把）、4 份弹药、3 个急救包、2 个投掷物、2 份短效治疗。
- 所有补给刷新实体带 `spawnflags=2`（Must Exist）与 `count=1`，避免导演再次随机过滤；
  落点高度统一 `H(x,y)+8`，全部在路线二维距 ≤140u 的道路走廊内。

## 3. 实现

- 新增 `tool/lib/outdoor_supplies.mjs`：仅对 `opt.island || opt.farm` 生效，在 VMF
  序列化前做实体层后处理：
  1. 移除旧随机补给类 `weapon_item_spawn` / `weapon_rifle_spawn` /
     `weapon_ammo_spawn` / `weapon_pain_pills_spawn`；
  2. 保留其它实体与世界刷体，不触碰任何随机流；
  3. 按 `routePts` 折线布 6 站，写 `stats.outdoorSupplyPlan`。
- `tool/coord2map.mjs`：引入并调用后处理，位置在全部实体生成、terrain 灯光修补之后、
  `doc.toString()` 之前；不改变任何几何生成逻辑。
- 同步修复 `tool/nav_generate_map.ps1` 在本轮暴露的两个问题：
  1. 旧默认 `WaitSeconds=160` 对 island/wheat 不够，`nav_generate` 尚在跑就被杀进程，
     `nav_save` 已写出 42B 空头；现默认 420s，并新增 `Wait-NavFileReady` 轮询：
     NAV 体积 ≥100KB 且连续 2 次 3s 轮询稳定才提前结束等待；
  2. 启动参数补 `-insecure +sv_lan 1`。实测日志仍会出现一行 Steam logon 提示但不影响
     NAV 继续生成完成；真正决定成败的是上述轮询，不再依赖固定 sleep。

## 4. 验收结果

### 4.1 VMF 层（`_r666_work/logs/outdoor_supply_audit_r666.json`）
- 6/6 PASS；每图补给实体精确 17 件；`weapon_item_spawn` 与 `weapon_rifle_spawn` 均 0；
- 路线走廊核验 14 个点位（11 个路线物品 + 起点 3 枪），最大距路线 140.0u（阈值 260u）；
- island 三图 VMF 的 `world` 前缀与改动前基线逐字节一致（3/3 True），证明只改了实体段。

### 4.2 编译后 BSP 层（`_r666_work/logs/bsp_supply_audit_r666.json`）
- 6/6 PASS；每图补给 17 件；新增的弹药/急救包/投掷物/短效治疗 Must Exist 标记齐全；
- 实体总数：island c1/c2/c3 = 288/346/359；wheat c1/c2/c3 = 169/230/297。

### 4.3 实机 NAV（`_r666_work/logs/nav_audit_r666.json`，全部真实 nav_generate 生成）
| 地图 | areas | comps | main_share | hiding spots | issues |
|---|---:|---:|---:|---:|---|
| island_c1 | 2985 | 12 | 0.9782 | 742 | [] |
| island_c2 | 3664 | 23 | 0.9806 | 866 | [] |
| island_c3 | 3472 | 15 | 0.9925 | 829 | [] |
| wheat_c1 | 2793 | 15 | 0.9803 | 414 | [] |
| wheat_c2 | 3027 | 13 | 0.9917 | 349 | [] |
| wheat_c3 | 3090 | 12 | 0.9900 | 625 | [] |

汇总：6 图无 issue，`dangling_spot_total=0`，`bsp_size_mismatch_total=0`。

### 4.4 打包与实机 console 复测
- `island_campaign.vpk`：232,114,861 B，SHA256
  `84786e0af02e0d19de099c9e4b4509b3f68245b5b9f5c262754f91fcc715d300`，65 条目
  （4 BSP + 3 NAV + 素材），CRC 全通过。
- `wheat_campaign.vpk`：202,855,723 B，SHA256
  `f9902ec46fd270451166194e7c63bf5b002860f50a33096b004b3755e0936ac1`，74 条目
  （4 BSP + 3 NAV + 素材），CRC 全通过。
- 实机复测（`_r666_work/logs/console_retest_r666.json`）：6/6 图
  `load_ok/precheck_ok/postcheck_ok=true`，`Missing Hiding Spot=0`、`Corrupt navigation=0`、
  `console_bad=[]`，总耗时 206.9s；13 个正式 addons 全部恢复，无残留进程。
- 抓图亮度（`_r666_work/logs/shot_metrics_r666.json`）：6/6 ok，均值 91.99~137.31，
  过曝占比 ≤0.0151；拼板 `_r666_work/preview_r666_console_sheet.jpg` 已目检，
  六格均为真实游戏内 HUD 场景，无黑片/缺图。

## 5. 边界与后续

- 本轮未做整关 BOT 全程走图与拾取实走；补给坐标通过路线走廊 + BSP 实体表 + 六图实机
  加载三重验证，但不能替代玩家级手感验收。
- 旧 R665 包已备份到 `_r666_work/original/{island,wheat}_campaign_r665.vpk`，
  `final_packages` 已更新 README 与 SHA256SUMS。
- `highrise_campaign.vpk` 仍为 R650 fresh 旧包 + R665 补 NAV；正式城市新结构仍是
  `city_campaign.vpk`，不在本轮改动范围。
- 全部实验/审计证据位于 `D:\L4D2_Work\_r666_work\`（脚本、logs、shots、original）。