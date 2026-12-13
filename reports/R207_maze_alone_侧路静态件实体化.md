# R207 maze_alone 侧路静态件实体化

- 本轮只做一件高价值改动：给 16 个侧路 `prop_static` 里的大体量件补玩家夹具体，让消防栓、木箱、垃圾桶、油桶、报刊箱真正挡住玩家；2 个小轮胎不补，避免卡脚。
- 静态件仍是 20 个，外观和位置不变；新增 14 个 `TOOLS/TOOLSPLAYERCLIP` 包围盒，VMF 里共 84 个夹具体面。
- 最终 BSP `15,827,048 B` `C54480AD7946B974C1345F64ADFA1E4E3D4F6922DA36D9C1390041671AFA07B2`；NAV `259,027 B` `19E36E26361549D110CCD3109604A8720599A61F2EFEBC26705F117D98E6476C`；PVS `614,872 B`；HDR `5,198,652 B`；entities `497`、static_props `20`。

## 夹具体分配

- `garbage_can002` 6 个：半宽 16、高 50。
- `firehydrant` 5 个：半宽 16、高 52。
- `static_crate_40` 1 个：半宽 22、高 44。
- `highway_barrel001` 1 个：半宽 16、高 52。
- `newspaper_dispensers` 1 个：半宽 18、高 48。
- `tire001` 2 个：不补，保留可跨越的小件。
- 夹具体都从 z=0 起，按 `modelscale` 同比缩放。

## 正面顶撞

- 消防栓：起点 `3185 2442`，yaw 180 朝西按住 W 4 秒，终点 `3144.03 2442 62.08`；消防栓在 `3112 2442`，停在约 32 单位外，没有穿过。
- 木箱：起点 `196 878`，yaw 0 朝东按住 W 3 秒，终点 `257.97 878 62.03`；木箱在 `296 878`，停在约 38 单位外，没有穿过。
- 垃圾桶：起点 `610 1664`，yaw 270 朝南按住 W 3 秒，终点 `610 1606.43 62.03`；垃圾桶在 `610 1576`，停在约 30 单位外，没有穿过。
- 证据：`reports/r207_hydrant_walk.log`、`r207_hydrant_clip.png`、`r207_crate_walk.log`、`r207_crate_clip.png`、`r207_garbage_walk2.log`、`r207_garbage_clip2.png`。

## BOT 与发布

- 完整主路 18/40 秒：Ellis、Rochelle、Coach 三人都上到 96 台板，新 NAV 没有被夹具体堵死；console 仍有烧木闸 bad link，但闸门正常打开。
- 最终 VPK 45/90 秒：三名 BOT 均 active，Rochelle、Coach 在画面内，Ellis 在背景跑动，HUD 全存活。
- 独立包 `16,086,736 B` `24481709488AFECDC57C8C2CED67C260ADC6FD1DC9FEA69F08BAAA3493563564`，4 entries；战役包 `80,459,489 B` `66BA88E336570F005B83ADFBEB133CB6E17B2217B5B85ECD0B8237EE9778BC06`，191 entries；两个包变化条目都只有 `maps/maze_alone.bsp`、`maps/maze_alone.nav`。
- 15 图巡检 `75/75`、`all_pass=true`；`maze_alone` 行 `static_props=20`、`pvs=614872`、`game_match=true`、`pack_match=true`。

## 没验证到的

- 只对消防栓、木箱、垃圾桶三个夹具体做了正面顶撞；油桶、报刊箱和其余同类件没有逐个撞。它们走同一套尺寸表和生成逻辑，但还不能当成 14 个全部实测通过。
- 侧路 45/90 秒 BOT 画面里没有 BOT 入镜，只能说明三人没有倒，不能证明侧路 BOT 路径完全无阻；主路完整路线已经证明不被夹具体堵死。

## 证据

- `reports/r207_build.log`、`r207_nav_generate.log`、`r207_vvis_fast.log`、`r207_nav_patch.log`、`r207_repack.log`、`r207_allmaps_audit_run.log`、`r207_pack_bot.log`。
- `reports/R207_allmaps_audit.json`、`reports/r207_repack_audit.json`、`reports/r207_playerclip_validate.json`。
- 备份 `D:\L4D2_Work\r206_final_before_r207`、`r207_addons_hold`、`r207_vpk_hold`、`r207_before_pack`、`r207_stage`。

## 信心指数

- 8/10。发布链、BSP/NAV 数值、15 图巡检和主路 BOT 都是实测；扣分项是 14 个夹具体只正面撞了 3 个，剩余 11 个只按同一尺寸表生成，未逐个验收。
