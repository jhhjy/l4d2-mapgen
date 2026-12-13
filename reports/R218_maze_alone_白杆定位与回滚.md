# R218 maze_alone 两根白杆：定位失败与回滚

## 结论

本轮目标是清掉主路墙顶剩余两根白杆，**未完成**。所有可删除实体层、角墩高度/材质、墙端包角都试过，两根杆位置像素不变。为避免把 17.7 MB 级别的无效装饰几何带进发布包，已把工程 BSP、NAV 回滚到 R217 终版，addons 两个包也已移回原位。

- 工程 BSP：`15,846,327 B`，SHA256 `CC645B3BD30F3726FAA4DCE6997BCE7716EFDE620B85F1CBB2029CB93CE66D53`（R217 终版）
- 工程 NAV：`262,400 B`，SHA256 `66292CB54837C64B33A63C01B5BED88E74B0679F94E20FD99444DF2813819501`（R217 终版）
- VMF 重新生成后：`prop_static=92`、`prop_dynamic=19`，与 R217 对齐
- addons 已恢复：`maze_alone.vpk=16,109,388 B`、`maze_campaign.vpk=80,482,141 B`
- 证据汇总：`reports/r218_probe_validate.json`

## 根因缩到哪一层

两根杆在画面左约 `(314,200)`、右约 `(1053,200)`，白色管身加黑色卡箍，底部从墙顶起。射线从相机 `2400 1935 190`、yaw -90、pitch 10、FOV 90 反查，穿过杆像素后命中的是墙顶 `(1813,794,318)`、`(1821,794,290)`，不是杆本身。

VMF 最近的可疑几何是 `solid id117`：`(1792,742,0)-(1832,794,424)`，40×52×424，材质 `concrete/cinderwall02`；同一区域还有高 400 墙和 z408-424 压顶。近距离机位 `1700 742 330` 实拍（`r218_rod_close.png`）显示这里是一根带深色竖带的角墩，确实不是远处两根白杆。

因此当前最接近的解释是：**两根杆属于低墙后方高墙交接处的世界刷体断面或 1–2 单位缝隙**，不是实体，也不是 addon 覆盖。这个判断尚未最终证实，只能算最可能方向。

## 已排除项

| 试验 | 证据 | 结果 |
|---|---|---|
| `r_drawstaticprops 0` | `r218_noprops.png` | 杆仍在，cvar 隐藏效果不可靠 |
| `ent_remove_all prop_static` | `r218_remove_props.png` | 报 “No prop_static found” |
| `ent_remove_all prop_dynamic` | `r218_remove_props.png` | 只删 11 个动态件，杆仍在 |
| `sign_street` / `light_construction` / `stopsign01` | R217 已清零 | 杆仍在 |
| `warehouse_vent_pipe01` 全清零 | `r218_no_vents.png`（`15,846,097 B`） | 杆仍在 |
| 城市配电箱删除 / 落地 z=0、0.75 | `r218_final_clean.png`、`r218_grounded.png` | 杆仍在 |
| 角墩柱头 ACCENT | `r218_pier_caps.png`（`17.67 MB`） | 画面无变化 |
| 墙端护角 | `r218_wall_guards.png`（`17,377,894 B`） | 杆仍在 |
| 角墩换 ACCENT / 瓦楞 / 地面混凝土 | `r218_dark_piers.png`、`r218_corrugated_piers.png`、`r218_dark_floor_piers.png` | 三种材质都不影响杆 |
| 角墩封顶 300 | `r218_capped_piers.png`（`15,728,150 B`） | 杆仍在 |
| 高墙 4 厚深色端板 | `r218_end_plates.png`（`16,444,655 B`） | 近景出现深色包角，杆位置不变 |
| 移走两个 maze addon，仅 loose | `r218_loose_only.png` | 杆仍在，排除 R217 两包覆盖 |
| `ent_remove_all func_detail` | `r218_no_detail.png` | 报 “No func_detail found”，不能作为分类证据 |

## 回滚原因

端板版 BSP 从 `15,846,327 B` 涨到 `16,444,655 B`，画面收益只有墙脚一条深色竖带，两根目标杆完全没有变化。继续保留等于用 598 KB 无效几何换一个次要细节，不符合“每轮只做一个高价值改动”。

已撤回生成器中的 R218 端板代码，`tool/make_maze_alone.py` 恢复 R217 基线；BSP/NAV 用 R217 独立包内文件还原，哈希与 R217 终版完全一致。

## 下一轮建议

1. 从正上方俯视配合 `mat_wireframe 1` 截图，直接定位两根杆对应的 brush id，不再靠斜视射线猜。
2. 只对 `x≈1792` 一带的墙体交接做 1–2 单位缝隙封堵，不再叠加端板、护角、柱头。
3. 若确认是刷体断面，改生成器里墙段的起止坐标，从源头消掉，而不是事后遮。

## 信心

8/10。回滚哈希与 VMF 计数已实测；白杆“世界刷体断面/缝隙”是当前证据下最合理的方向，但尚未用 brush id 最终坐实。
