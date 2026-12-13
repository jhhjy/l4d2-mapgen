# 第68轮：VMF 静态道具全量对齐

日期：2026-11-26

## 结论

15 张图全部通过 `vbsp -onlyprops` 全量重编审计：每一张都是 `before == after`、没有 `Error`、没有地图外道具告警。15 个 VMF 解析 15/15，15 个 BSP 实体校验 15/15。

本轮实际修掉了三类问题：

1. 麦田三图 VMF 少了 662 条编译结果：VMF 972 条，BSP 1634 条。现在三张麦田 VMF 已按 BSP 精确重建为 1634 / 1635 / 1636 条，复编 1:1。
2. 城市、海岛、地铁里残留的无效 `prop_static`：包括路径写错、模型不支持 `prop_static`、只能做动态实体的模型。累计清掉 61 条。
3. 第67轮遗留的 `floor_rubble1` 路径问题继续有效：迷宫三图复编均为 221 条，其中 111 条碎石 + 110 条杂草。

## 关键修复

### 麦田

- 现象：`wheat_c1` 编译前 1634、编译后 972，少 662 条；`wheat_c2`、`wheat_c3` 同样少 662 条。
- 原因：VMF 里是旧版 `wheat_field_s01` 557 条，BSP 里是 `wheat_field_s01` 273 条 + v2/v3/v4 共 890 条 + 杂草 56 条；VMF 既保留了 427 条 BSP 已不存在的旧道具，又完全缺了 1089 条新道具。
- 处理：清空三张麦田 VMF 的 `prop_static`，按当前 BSP 逐条重建：
  - `wheat_c1`：972 → 1634
  - `wheat_c2`：972 → 1635
  - `wheat_c3`：972 → 1636
- 复编结果：三张均 `before == after`，`only_before={}`，零错误。

### 无效静态道具

- 城市三图：清掉 32 条（12 / 9 / 11）。
- 海岛三图：清掉 26 条（13 / 6 / 7）。
- 地铁三图：清掉 3 条（1 / 1 / 1）。
- 合计 61 条。典型模型：
  - `models/brokenglass_piece.mdl`：模型存在，但没有 `$staticprop`，不能做 `prop_static`。
  - `models/props_de_prodigy/concretebags*.mdl`：VMF 路径少下划线，实际是 `models/props/de_prodigy/`。当前 BSP 里没有这些道具，本轮先清掉；以后要恢复需要改路径并重新烘焙光照。
  - `models/props_junk/plasticcrate01a.mdl`：只能做动态实体。
  - `models/props_de_prodigy/wood_pallet_01.mdl` 与 `models/props/de_prodigy/wood_pallet_debris_01.mdl`：路径错/只能做动态实体。
  - `models/props_unique/generator_switch_01.mdl`：不能做 `prop_static`。

## 15 图复编结果

- 城市：`skyscraper_c1 666 / c2 644 / c3 715`
- 地铁：`metro_c1 137 / c2 195 / c3 197`
- 迷宫：`maze_alone 221 / c2 221 / c3 221`
- 海岛：`island_c1 594 / c2 165 / c3 162`
- 麦田：`wheat_c1 1634 / c2 1635 / c3 1636`
- 15 图静态道具总数：`9,043`
- 审计 JSON：`reports/compile_test/r68_audit.json`，`mismatch=0`，`maps=15`
- 编译日志目录：`reports/compile_test/r68_all/`

## 尚未做

- 城市/海岛 VMF 里仍有“同一模型同一原点、不同角度”的重复 `prop_static` 记录；编译时会被合并，所以不影响当前 15/15 结果。本轮没有强行按位置裁剪，避免误删有效角度，后续可以单独做安全去重。
- 没有跑全量 vrad，也没有本轮实机实拍；验收仍停在编译层。
- 被清掉的 56 条 `concretebags` 目前是“路径错误 → BSP 不存在 → VMF 清理”；若想恢复成街头沙袋，需要改回 `models/props/de_prodigy/...`、重编 BSP 并重新烘焙光照。

## 备份

- `maps/r68_wheat_vmf_backup`：麦田重建前 VMF
- `maps/r68_invalid_props_backup`：清无效道具前 VMF
- `maps/r68_brokenglass_backup`、`maps/r68_brokenglass_backup2`：地铁碎玻璃清理前 VMF
- `maps/r68_static_prune_backup`：裁剪实验前 VMF（已恢复，仅留档）
- `maps/r68_weed_backup`、`maps/r68_weed_backup_vmf`：第67轮地图外杂草清理备份

信心指数：9/10（15/15 编译审计与 VMF/BSP 校验均有日志；尚缺实机光照验证）
