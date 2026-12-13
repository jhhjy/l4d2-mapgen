# R232 island_c2 沙地旧轮胎

## 本轮目标

`island_c2` 只有 173 个静态道具，出生屋西墙已经连续补过毛巾架、救生圈、消防水带箱和急救柜。本轮不再堆墙挂件，转到室外胎堆，给撤离点补一处“风暴把旧轮胎从堆上吹落”的贴地痕迹。

只做一件事：在胎堆南侧沙地追加一只平放轮胎。不改 brush、NAV、PVS、光照、天气和换关。

## 落点

- 胎堆 `models/props_de_prodigy/tirestack3.mdl` 中心：`-2347.9 -1710.8 1205.2`。
- 新轮胎 `origin`：`-2313.00 -1841.20 1228.10`，距胎堆中心约 135 单位。
- 角度：`90 62 0`。pitch 90 让轮轴竖起，轮胎平躺；62 度偏航避开正面重复。
- 实体：`r232_island_c2_loose_tire`，`prop_dynamic_override`，模型 `models/props_urban/tire001.mdl`，`solid 0`。

## 贴地核算

轮胎局部 hull 为 `(-5.5,-17,-17)..(5.5,17,17)`。pitch 90 后，垂直厚度取局部 X 的 ±5.5：

- 世界 z 范围：`1222.6..1233.6`。
- 落点地面：均值 `1223.465`，最低 `1222.902`，最高 `1224.006`。
- 相对均值埋深 `0.865`，相对最低点埋深 `0.302`，相对最高点 `1.406`。
- 胎面顶部高出地面均值约 `10.1`。

结论：轮胎是陷进沙面一点点的平放状态，不是悬空，也不是整只埋没。

## 数据

- BSP：`12,002,372 B` / `45BA8D93...` → `12,002,736 B` / `86F3E6CEB6B4E1C1668ED037FA46ECF06BD06679421545D3F91A954B76F03201`，增加 364 B。
- 实体：569 → 570；静态道具仍 173。
- VMF：`3,128,265 B` / `67F0CDAD...`，已同步同一实体，不是只改 BSP。
- 变化 lump：只有 `ENTITIES`。PVS `933,379 B`、HDR `3,441,044 B` 均未变。
- `island_campaign.vpk`：`103,258,733 B` / `608BE504...` → `103,259,097 B` / `6B32AC41C432C0BC245D5532E072A1ECCA7A7DD63A21A7E33F6F741CD4E9217A`，191 条，只变 `maps/island_c2.bsp`。
- 项目包、游戏 addons、包内 BSP、游戏 loose BSP 四处同哈希。

## 事故与修正

这一轮在 18:14–18:39 已经完成改动和 A/B 拍摄，但没有收口报告。22:00 复核时发现两处不一致：

1. `r232_shoot2.py before` 把游戏 loose BSP 覆盖回旧版，之后没有恢复；
2. 工程里的 `island_campaign.vpk` 也被换回旧包。

结果是“工程是新版，游戏和包里是旧版”。已重新运行 `r232_repack_island.py`，把终版 BSP 打进包并同步游戏，再重拍验收。这个事故写进报告，避免下一轮误判“轮胎没生效”。

## 证据

- `reports/r232_island_c2_tire_closeup3.png`：北侧机位，轮胎平放在皮卡与草丛之间的沙面。
- `reports/r232_island_c2_tire_closeup3_crop.png`：4 倍裁切，能看到轮胎上沿、内圈和接触阴影。裁切图左侧蓝色高亮来自该点位附近的随机拾取物，不是轮胎本体。
- `reports/r232_island_c2_tire_final.png`：原宽机位；轮胎被白色皮卡挡住，只作场景对照，不作为轮胎可见性主证据。
- `reports/r232_island_c2_tire_console.log`：7,463 B，`Map: island_c2` 1 次，`bad_lines=[]`；11 条 `Invalid counterterrorist spawnpoint` 是原图既有噪声。
- `reports/r232_island_c2_tire_final_audit.json`：22/22，`all_pass=true`。
- `reports/R232_allmaps_audit.json` / `.md`：74/75，15/15 源/游戏同哈希；唯一 `MISMATCH` 仍是冻结的 `maze_alone` 战役包条目。

## 局限

- `solid 0`，纯视觉，没有碰撞；玩家会直接穿过轮胎。
- 没有跑 BOT、尸潮、战斗回归；只验证了静态加载和控制台。
- 没有从 VMF 重编译，采用 BSP 追加 ENTITIES + VMF 同步，原因是这条链路在本图已验证稳定。
- 宽机位被皮卡遮挡，验收依赖近景机位；下一轮如果再做这个点，先移机位再落子。

## 收尾

- 18:37 启动的遗留 `left4dead2` 测试进程已关闭；当前无 `left4dead2/vbsp/vvis/vrad` 残留。
- 空闲内存约 `3,920 / 16,011 MB`。
- 回收站 218 项，按用户要求由用户自行清理，本轮未调用 `Clear-RecycleBin`，未删 `$R/$I`。
