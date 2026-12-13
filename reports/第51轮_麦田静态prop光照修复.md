# 第51轮：麦田静态 prop 光照修复

日期：2026-11-26

## 结论

麦田“夜景发光”的根因不是小麦材质，而是 BSP 的 world 光照坏了：地面和墙体全黑，静态 prop 却还按另一套没有遮蔽的光照渲染，所以整片麦子像自发光。重烘 LDR+HDR 并压低太阳/环境光后，三张麦田的地面、房子、谷仓和麦丛回到同一亮度体系，麦穗从发光金黄变成暗橄榄枯草。

## 怎么确认的

先做了一个只重烘、不改光照的对照。旧图同机位整图平均亮度 107.3，低于 12 的暗像素占 18.0%；只跑 `vrad -both -fast`、不改 `light_environment` 后，平均亮度 122.0，暗像素 0.9%，地面和房子已经回来。说明黑地面是烘焙数据问题，不是模型材质。

再做了两组光强：A 太阳 60/环境 10、B 太阳 150/环境 20。A 的麦田区域平均亮度从 96.3 降到 82.4，暗像素 1.3%，整图仍可读；B 更暖更亮，麦穗金色更重。最终采用 A。

## 改动

只改 `light_environment` 的四个键：

- `_light` / `_lightHDR`：`255 200 135 60`
- `_ambient` / `_ambientHDR`：`50 62 88 10`

c1/c2/c3 的 BSP 和 VMF 同步修改，然后用 `vrad -both -fast` 重烘。没有动几何、实体、换关和杂草。三张 BSP 重烘后仍是 177 个 `og_weed_*`，15 图实体校验 15/15 OK。

## 实拍

同机位对比在 `reports/walk_run/r51_light_compare.jpg`：

- 修复前：地面全黑，麦田发光，谷仓逆光成黑块。
- 修复后：草地、房子、谷仓、麦丛可读，麦穗有暗部和金尖。
- c2/c3 也各拍了一组，画面一致。

c1/c2/c3 正式图仍保留 `trigger_changelevel`，直接开会自动换关；截图用的是 `wheat_c1_view`、`wheat_c2_view`、`wheat_c3_view`。

## 包

`wheat_campaign.vpk` 已重打并安装，48,683,267 B，SHA256 `F8DA8C170F283DD8E33AA80B1C50862D71D75AD6D995D9B27FFE225493DC070D`。

三张 VMF 源文件打包为 `wheat_vmf_lightfix_20261126.zip`，321,674 B，SHA256 `52E0F78839BC4FEE767526B35E614B397042A556BBB519D6D533DD4DF29F2C00`。

备份：

- `wheat_c1/c2/c3.bsp.bak-r51-light-20261126-131234`
- `wheat_c1/c2/c3.vmf.bak-r51-light-20261126-131234`
- `wheat_campaign.vpk.bak-r51`

## 未完成 / 风险

- 用的是 `vrad -fast`，不是 `-final`；`-final` 在麦田上曾出现 HDR 黑屏，这轮没有冒险。后续如果追求更干净的 lightmap，可以单独拿一张图做 `-final` 实验。
- 只修了麦田三张，城市/地铁/海岛/迷宫没有重烘；它们的杂草和光照维持上一轮。
- 526 集参考视频仍未逐帧看完，只依据主视频抽样。
- B 组更暖，如果用户更喜欢金色麦穗，可以把太阳改回 150；当前交付是 A 组。

## 验证来源

- 逐项数字、hash、备份名：`reports/r51_lightfix.txt`
- 对比图：`reports/walk_run/r51_light_compare.jpg`
- 最终实拍：`reports/walk_run/r51final_c_fieldW.png`、`r51final_b_barnA.png`
- c2/c3：`r51finalc2v_c_fieldW.png`、`r51finalc3v_c_fieldW.png`
- 光照参数脚本：`tool/apply_wheat_lightfix.py`

信心指数：9/10（三张图有同机位实拍和亮度统计，杂草数量、实体校验、包 hash 都有记录；扣分项是只用了 -fast、没有全量 15 图重烘）。
