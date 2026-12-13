# R204 maze_alone：台板补静态陈设，三名 BOT 全部上台板

本轮只做一件事：把 `maze_alone` 的 `static_props=0` 补起来，同时验证补静态件后台板走线没有被挡。

## 做了什么

1. 在生成器台板段加 4 个 `prop_static`，全部贴东西两侧护栏内侧，避开中间走线。
2. 第一次用木托盘、纸箱、木箱，vbsp 直接拒绝：这些模型是动态专用，不能做 `prop_static`。
3. 从已有地图的 staticprop lump 里取已验证可静态化的模型，改成 2 只 `static_crate_40` 木箱 + 2 只 `orange_cone001_reference` 锥桶。
4. 重新编译、nav_generate、vvis、同步 NAV 头、重打两个 VPK、15 图巡检。
5. 用松散 BSP 和最终 VPK 分别跑 45/90 秒 BOT。

## 静态件位置

- 木箱：`2088 1608 96`、`2088 1704 96`，西侧护栏内侧。
- 锥桶：`2520 2172 96`、`2520 2240 96`，东侧护栏内侧。
- 四个件的 origin z 都是 96，模型底面直接贴台板顶面，不悬空、不埋进 8 厚顶板。

## 数据

- `static_props`：0 → 4。
- BSP：`15,819,180 B`，SHA256 `94347E4AC655A2E5A4FC7311CFE183DAB3C0FBDD31D2F09B463F7DF5B7FB3705`。
- NAV：`259,012 B`，SHA256 `73025749FCFF5DCEDF1A80D5DA389856B567649640C8020333D9557630916E07`；头 `bsp_size=15,819,180`。
- PVS：`614,872 B`；entities `511`；HDR `5,198,652 B`。
- 独立包 `maze_alone.vpk`：`16,078,853 B`，4 个条目，SHA256 `4909D8CB0422AE4334648A68817D35418BFBDE5B654BBEF49723B0026F63FEAE`。
- 战役包 `maze_campaign.vpk`：`80,451,606 B`，191 个条目，SHA256 `8211745A07E727A57785F0F5363056CAE9E0199D2C4E0BC6F6C6B6369C314E09`。
- 两个包的变化条目都只有 `maps/maze_alone.bsp` 和 `maps/maze_alone.nav`。
- 15 图巡检：`75/75`，`all_pass=true`。

## BOT

松散 BSP 45 秒、90 秒：

- Coach、Rochelle 全身可见，Ellis 在画面右下局部入镜；三人 HUD 全部存活，且都在 96 台板上。
- 这轮 Rochelle 第一次进入画面，前几轮“第三名 BOT 未确认”的问题闭环。

最终 VPK 45 秒、90 秒：

- 三名 BOT 均 active，Rochelle 全身可见；Coach、Ellis 未同时入画，但 HUD 未倒，说明没有摔下台或死亡。

## 视觉

- 西侧两只木箱贴地码在护栏边，能从台板东侧看到箱顶和箱底阴影。
- 东侧两只锥桶底座落在台板上，没有浮空；Rochelle 站在锥桶左侧。

## 风险与未解决

- 这次只补了 4 个静态件，旧版是 243；密度还远没恢复，但至少 staticprop lump 不再是 0。
- 4 个件都在台板边缘，主路中间仍空；下一步可以沿走廊墙脚批量加静态小件，但需要逐格避让 NAV。
- `maze_alone_install.vpk` 仍在 `D:\L4D2_Work\_vpk_disabled`，没有放回游戏。
- `bin\libcef.dll` 仍是 `libcef.dll.broken`，自动化继续用 `-nocef` 且不带该 DLL。

## 证据

- 数据：`reports/r204_static_validate.json`、`reports/r204_repack_audit.json`、`reports/R204_allmaps_audit.json`。
- 编译：`reports/r204_build_static2.log`、`r204_nav_generate2.log`、`r204_vvis_fast.log`、`r204_nav_patch.log`。
- 打包：`reports/r204_repack_rerun.log`。
- BOT：`reports/r204_deck_45s.png`、`r204_deck_90s.png`、`r204_pack_45s.png`、`r204_pack_90s.png`、`r204_bot_deck.log`、`r204_pack_bot.log`。
- 静态件实拍：`reports/r204_static_west.png`、`r204_static_east.png`。
- 备份：`D:\L4D2_Work\r203_final_before_r204`、`r204_before_vvis`、`r204_before_pack`、`r204_vpk_hold`。
