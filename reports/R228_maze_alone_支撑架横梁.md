# R228：走道支撑柱之间的门式水平梁

## 结论

R227 的两根支撑柱是孤立的，从侧面看仍像两根独立柱子。本轮只加一根水平钢梁，把南北两柱连成门式支撑架：

- 梁体 `x2160..2176 / y1878..2002 / z96..112`
- 梁底离地 96，高于玩家/BOT 身高，不挡庭院通行
- 材质沿用 `metal/metalwall003a`
- 只加 1 个 brush，脚本 `tool/r228_tie_beam.py`

实拍 `r228_final_check.png` 能看到两柱之间的横梁，支撑关系从“两根孤柱”变成“门式架”。

## 编译与 NAV

- `vbsp` 0、`vvis -fast` 0、`vrad -hdr -final -StaticPropLighting -StaticPropPolys` 0。
- 纯光照 BSP `9,843,440 B`；`nav_generate + nav_save` 后 `11,335,376 B`。
- 最终 BSP SHA256 `3614D9F9E3D87FB5B0289B787E82C25A18D8A061915502560CC243845A83486E`。
- NAV `295,486 B`，SHA256 `09B1F4DB02C0EAF1A3A08C01643DC9256063BFAA7DF08CCA5819B27A69F8197E`。
- `console.log` 未见 `Host_Error` / `Engine Error` / `CMapLoaderHelper`。

## 证据

- `reports/r228_final_check.png`：标准机位，走道、楼梯、扶手、两柱与新增横梁都在画面内。
- 日志：`r228_vbsp.log`、`r228_vvis.log`、`r228_vrad.log`、`r228_nav_generate.log`。

## 未做与风险

- 未跑 BOT 回归；R226 已证明旧 `sb_add` 测试方法无效。
- 横梁底 96，玩家直立可通过；但若后续在梁下放大型 prop，需要重新量净高。
- 柱子与梁仍偏粉，未换深色钢材质。
- VPK 继续冻结，loose 安装。
