# R230 metro_c1 出生间吸顶灯

## 目标与轮转

R222–R229 连续 8 轮都落在 `maze_alone`，已经偏离“15 图轮转、不允许长期跳过”的约束。本轮切到 `metro_c1`：它是全图静态道具最少的一张（159 个），且 R177 回滚后一直没有再补出生间细节。15 图只读审计见 `R230_allmaps_audit.json/.md`，15/15 源 BSP 与游戏 loose 同哈希；唯一 `MISMATCH` 是 `maze_alone` 的旧战役包条目，VPK 仍按既定策略冻结。

## 位置核实

- 出生点 `info_player_start`：`-2444.37 4026.01 -736`。
- 现有唯一光源：`light`，`-2444.37 4026.01 -604`，`_light 255 236 200 320`。
- 出生间天花刷体：`x -2644.37..-2244.37 / y 3826.01..4226.01 / z -580..-564`。R220 得出的“出生区没有真实天花板、只有 skybox”不适用于当前这个出生点；本轮先用 `r230_scan_metro.py` 找到实际天花 brush，再从下方实拍确认。

## 改动

只加 1 个实体，不动 brush / PVS / NAV：

- `targetname`：`r230_metro_c1_spawn_lamp`
- `classname`：`prop_dynamic_override`
- `model`：`models/props_urban/ceiling_light001.mdl`（本图已有 4 个 `prop_static` 实例，模型已 precache）
- `origin`：`-2444.37 4026.01 -582`
- `angles`：`0 0 0`
- `modelscale`：`0.75`
- `solid`：`0`

灯具原点比天花底面低 2 单位，避免与天花共面 z-fighting，同时保持“贴顶”的读感。VMF 与 BSP ENT 各 1 个，实体总数从 479 增至 480，静态道具仍 159。

## 三次修正

1. **重编译丢字典**：先按 VMF 编译 `vbsp/vvis -fast/vrad -hdr -final`，BSP 12,574,808 B，但进图控制台报 `Map metro_c1 missing stringtable dictionary, don't ship this way!!!`。已放弃该 BSP（暂存 `D:\L4D2_Work\r230_metro_spawn_lamp_20261130-1648\metro_c1.recompiled-no-dict.bsp`），保留旧 BSP 自带的 dictionary。
2. **ENT 块多了 `entity` 关键字**：第一次往 BSP 的 ENTITIES lump 追加 `entity { ... }`，引擎报 `MapEntity_ParseAllEntities: found entity when expecting {`。VMF 用 `entity {}`，BSP ENT 只接受裸 `{}`；改成裸块后正常进图。这个坑已写入脚本注释，后续不再重复。
3. **灯盘位置**：`z=-580` 与天花共面，斜视几乎不可见；`z=-590` 又像悬空薄片。最终 `z=-582`、`modelscale 0.75`，斜视能看到贴顶灯盘，且不浮空。

## 验证

- BSP：`maps/campaign/metro_c1.bsp` `14,568,445 B`，SHA256 `4E057C91FB9CC9F1DE023801C668B7653FC12A926F46E6196B9372D9D5A8F469`；游戏 loose 同字节同哈希。
- VMF：`2,597,437 B`，SHA256 `B74F612F2B3520F7CEADE46842D7F0AE14553AF7DAEFA9200D42E3B2B1A92E07`。
- NAV：`3,603,919 B`，SHA256 `38AA16C99BB11BEF41C2CAA84D4EDB901CA0027F3E1717A7FE935D291890208C`；未重建，导航面沿用原版。
- 实体解析：BSP ENT 中目标 1 个，classname `prop_dynamic_override`，origin `-2444.37 4026.01 -582`，modelscale `0.75`；VMF 同名 1 个。
- `console.log`：7,574 B，`BAD=[]`；`Map: metro_c1` 正常，无 `Host_Error`、`Engine Error`、`CMapLoaderHelper`、`missing stringtable`、`MapEntity_ParseAllEntities`。
- 实拍：`r230_metro_context_before.png`（旧 BSP，同机位裸天花）、`r230_metro_context_after.png`（新 BSP，同机位灯盘可见）、`r230_metro_spawn_lamp_after.png`（灯盘近景）。A/B 机位均为 `setpos -2444.37 4150 -700 / setang -44 270`。
- 审计：`r230_metro_lamp_validate.json` `all_pass=true`；`R230_allmaps_audit.json` 74/75（15/15 地图存在且源/游戏同哈希，唯一失败为冻结的 `maze_alone` 战役包条目）。

## 局限

- `ceiling_light001` 本身是无框嵌入式灯盘，斜看仍偏薄；如果用户验收时觉得“纸片”，下一步应加一圈薄金属边框（需要编译级 brush，不能再靠 ENT 注入）。
- 未做 BOT/战斗回归；本轮只验证静态进图与光源可见性。
- VPK 继续冻结；`metro_c1` 按 loose BSP 交付。

## 清理与收口

游戏、vbsp/vvis/vrad 均已关闭。临时提取目录 `D:\L4D2_Work\r230_firehose*`、`r230_mdltest`、`r230_mat`、`r230_bspfiles` 已删除；备份 `D:\L4D2_Work\r230_metro_spawn_lamp_20261130-1648\` 保留。回收站本轮 **未清空**：31,643 项，`Clear-RecycleBin` 挂起超过 5 分钟，直接删用户 SID 下的 `$R` 条目被 `Access denied` 拒绝；结果与原因见 `r230_cleanup.json`。

## 下一步

优先转 `island_c2`（173 个静态道具，仍是最弱档），做一处贴地、可见、可解释的海岸/地面细节；如果用户先验收本轮灯盘，则下一轮在 `metro_c1` 给灯盘补薄金属边框，再继续轮转。
