# R233 wheat_c2 暴雨土路浅积水

## 本轮目标

`wheat_c2` 的土路在暴雨里一直保持干燥，路面只有深色泥和车辙，缺少水洼。全图 1,680 个静态道具里没有一处 puddle，本轮补三片浅积水。

只做一件事：在出生点前方土路追加三片大小不同的浅积水。不改 brush、NAV、PVS、光照、天气和换关。

## 落点

三处都落在 `wheat_r0ad` 或 `wheat_rut` 材质上，不在麦田里。

- 大片：`models/effects/urban_puddle_model03a.mdl`，`origin 6320 6040 521.05`，`angles 0 12 0`，`modelscale 0.80`。
- 中片：`model02a.mdl`，`origin 6255 6125 521.18`，`angles 0 -22 0`，`modelscale 0.75`。
- 小片：`model01a.mdl`，`origin 6390 6150 521.08`，`angles 0 40 0`，`modelscale 0.90`。

三处都是 `prop_dynamic_override`、`solid 0`、`disableshadows 1`。实体名分别是 `r233_wheat_c2_puddle_large/medium/small`。

## 贴地

- 大片：底部 z `521.046`，顶部 `521.846`；地面采样 `521.0–521.2`，最大浮起 `0.046`，最大嵌入 `0.154`。
- 中片：底部 z `521.176`，顶部 `521.926`；最大浮起 `0.176`，最大嵌入 `0.024`。
- 小片：底部 z `521.076`，顶部 `521.976`；地面全为 `521.0`，浮起 `0.076`。

Source 1 unit 约 2.54 cm，所以最大浮起 `0.176` 约 4.5 mm，肉眼不可见；中片落在车辙高处，边缘会压进路面一点。

## 数据

- BSP：`15,917,740 B` / `D3D5917E...` → `15,918,824 B` / `50394A634EE39B9534390E05AD8ACDDF4769DC7457C949F560EA3FBACD779947`，增加 1,084 B。
- 实体：1,031 → 1,034；静态道具仍 1,680。
- VMF：`2,801,588 B` / `F4010063...`，三个实体已同步。
- 原始 BSP 字节比对：只有 `ENTITIES` 变化；PVS `437,259 B`、HDR `5,607,096 B` 未变。
- `wheat_campaign.vpk`：`112,344,072 B` / `6344B749...` → `112,345,156 B` / `7EF8D4DF250DD4C06B9E82547B5DB081B6691849570F386A1A4BE2BCDA3F689F`，202 条，只变 `maps/wheat_c2.bsp`。
- 项目包、游戏 addons、包内 BSP、游戏 loose BSP 四处同哈希。

## 两个排障点

1. 首版注入脚本按“ENTITIES 在 PAKFILE 前面”的旧模板拼接。`wheat_c2` 的 ENTITIES 实际在文件末尾，体积自检得到 `18,212,728 B` 而不是 `15,918,824 B`，脚本在写回前中止，源 BSP 没有被覆盖。改成按 ENT 实际偏移插入后通过。
2. 第一次俯拍用了负 pitch。R204 的 `setang` 负值是抬头，三张图全拍成天空，误以为 puddle 不可见。改成正 pitch 28° 后，大片积水、雨点高光和路缘都出现在画面里。

## 证据

- `reports/r233_wheat_c2_puddles_down2.png`：出生点前方，pitch 28°，左侧大片积水和路面雨点高光可见。
- `reports/r233_wheat_c2_puddle_crop.png`：3 倍裁切，能看到积水边缘、雨滴打出的环状高光和湿泥过渡。
- `reports/r233_wheat_c2_console.log`：6,958 B，`Map: wheat_c2` 1 次，`bad_lines=[]`。
- `reports/r233_wheat_c2_final_audit.json`：22/22，`all_pass=true`。
- `reports/r233_wheat_c2_puddle_inject.json`、`r233_wheat_c2_vpk_audit.json`：注入与打包记录。

## 局限

- `solid 0`，纯视觉，没有碰撞，玩家会直接穿过水面。
- puddle 贴图本身偏暗：全图平均 RGB 约 `16/16/13`、alpha 约 `65`，中心 alpha 约 `179`。所以它读成暴雨里的浑浊浅水，不是镜面水洼。
- 生态默认平视机位下，最近的一片在画面下缘外，需要低头或向前走才看见；这不是模型缺失。
- 没有跑 BOT、尸潮、战斗回归；只验证了静态加载和控制台。

## 收尾

- 游戏与编译器进程已关闭，无 `left4dead2/vbsp/vvis/vrad` 残留。
- 空闲内存约 `4,781 / 16,011 MB`。
- 已删本轮 staging `D:\L4D2_Work\r233_stage_wheat_c2` 与 `...vpk`；重复备份 `...221540` 已删，保留 `D:\L4D2_Work\r233_wheat_c2_puddles_20261130-221611`。
- 回收站 464 项，按用户要求由用户自行清理，本轮未调用 `Clear-RecycleBin`，未删 `$R/$I`。
