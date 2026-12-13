# R229：支撑架换深色铁材质

## 结论

R227/R228 的支撑架沿用了墙面材质 `metal/metalwall003a`，实拍偏粉，和周围粉墙混在一起。本轮只改材质，不新增几何：把两根柱、两块底座板、一根横梁共 5 个 brush 换成 `metal/ironmetal01`。

该材质已从 `pak01_dir.vpk` 提取确认：`materials/metal/ironmetal01.vmt`，类型 `lightmappedGeneric`，`$surfaceprop metal`，不是缺失材质。实拍 `r229_final_check.png` 中支撑架已是深色铁件，和粉墙、白栏杆拉开层次。

## 改动范围

- 支撑柱 2 个、柱脚底座 2 个、门式横梁 1 个，共 5 个 brush。
- 只替换这些 solid 的 `material`，走道板、楼梯、扶手、墙体全部未动。
- 脚本 `tool/r229_support_material.py`，按固定包围盒匹配，匹配数不足会直接报错。
- VMF 中 `metal/ironmetal01` 出现 30 次，对应 5 个 brush × 6 面。

## 编译与 NAV

- `vbsp` 0、`vvis -fast` 0、`vrad -hdr -final -StaticPropLighting -StaticPropPolys` 0。
- 纯光照 BSP `9,844,228 B`；`nav_generate + nav_save` 后 `11,336,124 B`。
- 最终 BSP SHA256 `884FD7563C000C44C6413F48B794B23667F33C6DD49794B7E2E5EE23D06FDF6F`。
- NAV `295,306 B`，SHA256 `DCD51209219DED85805026BDABD29E97B344136D2692E4442C6EF0E3B19F92A9`。
- `console.log` 未见 `Host_Error` / `Engine Error` / `CMapLoaderHelper`。

## 证据

- `reports/r229_final_check.png`：标准机位，深色两柱、底座和横梁清晰，走道与楼梯保持原样。
- `D:\L4D2_Work\r229_matcheck\materials\metal\ironmetal01.vmt`：材质来源与参数。
- 日志：`r229_vbsp.log`、`r229_vvis.log`、`r229_vrad.log`、`r229_nav_generate.log`。

## 未做

- 未跑 BOT 回归；R226 已证明旧 `sb_add` 摆位方法无效。
- 走道栏杆仍是白色木/金属混合观感，本轮未统一。
- VPK 继续冻结，loose 安装。
