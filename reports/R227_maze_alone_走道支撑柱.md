# R227：给悬挑走道补两根落地钢支撑柱

## 结论

R226 从东侧看走道只露出白色栏杆与薄板，墙托被遮住时像悬空栏杆。本轮只做一件事：在走道板外侧下方补两根落地钢柱 + 底座板，让结构从侧面看有真实落地支撑。

实拍 `r227_final_check.png` 已能看到两根柱子和柱脚底座，走道不再只靠墙托“悬”着；楼梯、扶手、走道板均未改动。

## 几何

- 南柱底座：`x2156..2180 / y1854..1886 / z0..8`
- 南柱：`x2160..2176 / y1862..1878 / z8..180`
- 北柱底座：`x2156..2180 / y1994..2026 / z0..8`
- 北柱：`x2160..2176 / y2002..2018 / z8..180`
- 共 4 个 brush，材质沿用 `metal/metalwall003a`；柱位避开墙托（y1820/1920/2016）和南梯（y1528..1792）。
- 脚本：`tool/r227_supports.py`（含中文注释）。VMF solid 块统计 1016。

## 编译与 NAV

- `vbsp` 0、`vvis -fast` 0、`vrad -hdr -final -StaticPropLighting -StaticPropPolys` 0。
- 纯光照后 BSP `9,830,968 B`；再跑 `nav_generate` + `nav_save` 写回字典后为 `11,322,864 B`（+1,491,896）。
- 最终 BSP SHA256 `5A24F8EA7139D68758819FA8D8DA7A7A21A92E56EB9221C2AD34C037B59BCC82`。
- NAV `297,131 B`，SHA256 `18A1C67E76B389E87539E29FCCD7AEDB20E40BA5A2EC13B836D8C364257798C0`。
- `console.log` 未见 `Host_Error` / `Engine Error` / `CMapLoaderHelper`；`ResolveStuckSituation` 为历史残留，已排除。

## 证据

- `reports/r227_final_check.png`：标准机位，两根支撑柱与底座可见，柱子落在庭院地面、顶住走道板。
- `reports/r227_supports_east.png`：从东侧近墙机位被石材柱挡住，不能用于验收，已弃用。
- `reports/r227_supports_court.png`、`r227_supports_north.png`：机位被墙/过曝干扰，未作为主证据。
- 日志：`r227_vbsp.log`、`r227_vvis.log`、`r227_vrad.log`、`r227_nav_generate.log`。

## 未做

- 未跑 BOT 回归；R226 已确认 `sb_add` 的 BOT 不在玩家脚下，旧测试方法无效，本轮不重复盲测。
- 未重打 VPK；VPK 仍按 R223 结论冻结，loose 安装。
- 柱子与墙体共用 `metal/metalwall003a`，实拍偏粉；若要更像深色钢柱，下一轮可单独换材质量。
