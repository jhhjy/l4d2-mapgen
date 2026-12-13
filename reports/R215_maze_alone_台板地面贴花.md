# R215 maze_alone 台板地面贴花

## 改动

- 只改台板表面：在 96 格抬高台板上新增 12 个 `infodecal`。
- 坐标固定为 `2160 1600`、`2360 1630`、`2260 1720`、`2470 1770`、`2200 1860`、`2390 1900`、`2150 1990`、`2450 2030`、`2250 2110`、`2480 2190`、`2110 2200`、`2320 2250`。
- 贴花 z=`98`，比台板顶面 `96` 高 2，吸附在板面，不贴到下方地面。
- 贴图仍用城市地面表：`decals/dirtfloor012a`、`decals/dirt/dirt1`、`decals/offpapers01`。
- 未动 95 个静态件、31 个动态件、47 个夹具体、96 台板结构。

## 发布链

- BSP `14,351,776 B`，SHA256 `065085E2DCD25922B557344AC767FB16FB0425527C53B4EDDCC7814CF303F2B8`。
- NAV `262,315 B`，SHA256 `B16C4AEA5ECC2E63EF9D8F60CD9E79CADB1A522BB8F25DD6B287D0D0F2B212DE`。
- VMF `1,782,211 B`，SHA256 `5298E843DB4F0326CAFC7849141DEE3264E8344C640CF5F6272E8CB37C76E843`；`prop_static=95`、`prop_dynamic=31`、`infodecal=44`。
- route `17,103 B`，SHA256 `E2C8DA87E5FEF7419C14FD2CA2F596E744380EA79039C294B619186FBC74089B`；`detail.floorDecals` 10 → 22。
- PVS `614,872 B`，HDR `5,197,980 B`；BSP entities 423 → 435，增量正好是 12 个贴花。
- 独立包 `14,614,752 B`，4 entries，SHA256 `964DAEB11F5C71BDE0AE3ADC0F83991907899E4B114A975947D3434B7AD5A83E`。
- 战役包 `78,987,505 B`，191 entries，SHA256 `B14F1AAE85FA6A685798C9DB85A16145402D2D57766E6AA67698EE33E304132F`。
- 两包变化条目只有 `maps/maze_alone.bsp`、`maps/maze_alone.nav`。
- 15 图巡检 `75/75`，`maze_alone static_props=95`，游戏 BSP 与包条目匹配。
- 完整主路 console：bad link 0、Engine Error 0、missing dictionary 0、ResolveStuckSituation 0。

## 视觉

- `r215_deck_decals4.png`：机位 `2520 1935 110`，pitch +30 朝西俯视；台板上多张废纸和成片污渍，全部落地，没有悬空。
- `r215_fullroute_18s.png`、`r215_fullroute_40s.png`：三人完整走位正常；40 秒朝北，新增贴花大多在侧后方，画面里不明显。
- 同机位前两次因 pitch 写成负值实际抬头，画面过曝/只见天空，已判为无效机位，不作为证据。

## 限制

- 12 个贴花坐标固定，不随种子变化。
- 贴花只贴板面，不改碰撞，也不改 NAV。
- 后墙顶 3 根只有杆、没有可读牌面的细白杆仍在，本轮没有处理。
- `route.json detail.staticProps=46` 仍未统计街景 26 件、破车/停车牌/街牌 19 件、台板 4 件。

## 证据

- `reports/r215_build.log`
- `reports/r215_nav_generate.log`
- `reports/r215_vvis_fast.log`
- `reports/r215_nav_patch.log`
- `reports/r215_repack.log`
- `reports/r215_allmaps_audit_run.log`
- `reports/R215_repack_audit.json`
- `reports/R215_allmaps_audit.json`
- `reports/r215_fullroute.log`
- `reports/r215_fullroute_18s.png`
- `reports/r215_fullroute_40s.png`
- `reports/r215_deck_decals4.png`
- `reports/r215_deck_decals.log`
- `reports/r215_deck_decals4.log`
