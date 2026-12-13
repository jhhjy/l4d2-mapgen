# R437 源码结论落地：非法实体/键清零 + maze 重建验收

> 目标：把 R435/R436 通读出来的“确定结论”落到生成器和现役 VMF，不再靠试错。
> 本轮只做“有源码证据、可离线验证”的修改；没有证据的一律不动（uniformscale/modelscale 留待 A/B）。

## 1. 源码证据（改动依据）

| 现象 | 源码证据 | 结论 |
|---|---|---|
| `weapon_ammo` 不生成弹药 | `game/server/itemweaponspawn.cpp:1410` 只注册 `weapon_ammo_spawn` | 旧类名是非法实体，必须改名 |
| `nav_mark_walkable` 点实体无效 | `game/server/nav_mesh.cpp:2572` 注册为 ConCommand（控制台命令） | 写成实体永远不会生成导航种子，整块删除 |
| `fadedist` 从不生效 | 源码全仓 grep `"fadedist"` 命中 0；`prop_static_base` 的键是 `fademaxdist/fademindist`（`r436_fgd_catalog.json`） | 键名改成 `fademaxdist` |
| `fogenable2/nearz/maxdistance` 不生效 | `game/server/fogcontroller.cpp:58-68` 只解析 `fogenable/fogstart/fogend/farz/...` | 按实体类型迁移到正确键 |
| `env_sun` 的 `suncolor` 不生效 | `env_sun` 的颜色键是 `rendercolor`（FGD） | 改成 `rendercolor` |
| `shadow_control` 的距离键 | FGD/源码均为 `distance` | `maxdistance` → `distance` |
| `camera` 不是游戏实体 | 源码无 `LINK_ENTITY_TO_CLASS(camera)`；由 `coord2map.mjs` 写入并被 `doc.opts.activeCamera` 引用 | 判定为 Hammer 编辑器机位，保留；校验器标 editor-only |

## 2. 生成器源头修复

- `tool/make_maze_alone.py`：出生区两堆弹药 `weapon_ammo` → `weapon_ammo_spawn`（带中文注释）。
- `tool/coord2map.mjs`：删除电梯上下两处 `nav_mark_walkable` 点实体；
  注释说明电梯楼层连接由 `info_elevator_floor` 自动完成。
- `tool/patch_elevator_gen.mjs`：同步删除注入模板里的两处 `nav_mark_walkable`，避免以后重新打补丁又带回来。
- `fadedist → fademaxdist`：**30 个生产 VMF 的脚本、35 处**（只改真正写 prop 实体的脚本；
  报告/校验脚本里的历史描述保持原样，避免把“问题记录”改错）。
- 新增 `tool/r437_fix_sources.py`（带备份、按允许名单替换）与 `tool/r437_vmf_hygiene.py`
  （构建后 VMF 清洗器：类名替换/整块删除/按实体类型迁键）。

## 3. 16 张现役 VMF 清洗结果

清洗器统计（`reports/r437_vmf_hygiene.json`）：

| 项目 | 数量 |
|---|---|
| `weapon_ammo` → `weapon_ammo_spawn` | 8 |
| 删除 `nav_mark_walkable` 实体块 | 18 |
| `fadedist` → `fademaxdist` | 2,506 |
| 雾键迁移（fogenable2/nearz/maxdistance） | 24 |
| `shadow_control.maxdistance → distance` | 6 |
| `env_sun.suncolor → rendercolor` | 9 |

FGD 复检（`reports/r437_map_entity_check.json`，16 图 18,591 实体）：

- 非法 classname：**38 → 0**（其中 12 个 `camera` 为编辑器实体，按 editor-only 豁免，不删）。
- 非法键：**10,519 → 7,974**；减少 2,545 = 2,506 + 24 + 6 + 9，逐项对得上。
- 实体总数：18,591 → 18,573（删除 18 个假种子）。

剩余 7,974 条“键级不识”主要是：`uniformscale` 3,107、`modelscale` 1,733、
`texture` 980、`item9/10/14/15` 各 418、`solid` 369 等。
其中 `itemN` 已被源码证实为 `CMultiSpawner::KeyValue` 动态解析（合法）；
`uniformscale/modelscale` 在游戏源码里无解析路径，但可能是 VBSP 编译期键，**未改，留 A/B 实拍验证**。

## 4. maze 重建与验收

- 重新生成：`build_type_campaign.ps1 -Type maze -Compile -Package -Install -Force`
- VMF：1,879,440 / 2,739,717 / 3,639,975 B（各 +12 B，正好是 2 处类名各 +6 B）。
- BSP：14,621,648 / 15,544,296 / 21,208,940 B（各 +12 B）。
- 战役包：`maps/maze_campaign.vpk` **60,770,473 B**（旧包 65,242,169 B）；
  已复制到 `left4dead2/addons/maze_campaign.vpk`，VPK 内含 3 张 BSP + 3 张 NAV。
- smoke：`reports/r339_r437_maze_smoke.json`，3/3 `loaded=true`、`bad=[]`；
  截图 `D:\L4D2_Work\shots\r339_maze_c1..c3.png`。
- VPK 体积下降 4.47 MB 的原因尚未逐项核对（maps/nav/materials 条目齐全），记入待查，
  不影响本轮“零非法类 + 3/3 加载”的结论。

## 5. 未完成 / 下一轮

1. 其余 12 张 campaign VMF 已清洗，但 **BSP/VPK 未重编**（island/wheat/metro/skyscraper 四套）。
   下一轮按类型重建并复拍，重点看雾键迁移后的视觉变化。
2. `uniformscale/modelscale` 做单 prop A/B：同一模型 ×1 与 ×2 各拍一张，确认是否 VBSP 期生效。
3. `camera` 保留策略：若确认只影响 Hammer 机位，后续可不再生成，减少 12 个编辑器实体。
4. 每轮构建后建议固定执行 `r437_vmf_hygiene.py --check`，把非法类压成 0 再编译。

## 6. 证据文件

- `reports/r437_vmf_hygiene.json`（逐图清洗计数）
- `reports/r437_map_entity_check.json`（清洗后 FGD 复检）
- `reports/r148_campaign_maze.json`（重建产物）
- `reports/r339_r437_maze_smoke.json`（3/3 加载）
- 备份：`D:\L4D2_Work\R437_src_backup`（30 个脚本）、`R437_vmf_backup`（16 张 VMF）
