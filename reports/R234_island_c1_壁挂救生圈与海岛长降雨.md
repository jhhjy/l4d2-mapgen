# R234 island_c1 壁挂救生圈与海岛长降雨

## 本轮用户反馈

- “允许长时间下雨。降雨太局部了。海岛图没有海？”

本轮先核实海与雨的事实，再改 `island_c1`：出生木甲板东墙补一只壁挂救生圈；海岛天气脚本改成长时间降雨。海面本轮只做只读审计和实拍，不造假海、不加贴图雨。

## 改动一：东墙壁挂救生圈

- 位置：出生木甲板东墙内表面 `x=3026`，救生圈 `origin 3024.15 -300.00 800.00`，`angles 90 0 0`，`modelscale 1.0`，`solid 0`，实体名 `r234_island_c1_wall_lifering`。
- 朝向：pitch 90 把默认平放的 `life_ring001.mdl` 竖成 YZ 平面；模型厚 3.5，背面 `x=3025.9`，与墙面只留 0.1 单位缝，没有悬空。
- 高度：中心 z=800，圈底 z=783，距甲板 732 约 51 单位，约 1.3 m；圈顶 817。
- 模型复用本图已有的 `models/props_urban/life_ring001.mdl`，没有引入新模型、没有新 brush、没有改 NAV/PVS/光照。

## 改动二：海岛长降雨

原 `r88_weather_island.nut` 的阶段是：

- clear 10–22 秒，den 0
- light 12–28 秒，den 35
- mid 16–34 秒，den 80
- heavy 25–45 秒，den 100

改为：

- clear 5–9 秒，den 0
- light 60–100 秒，den 55
- mid 120–200 秒，den 90
- heavy 180–300 秒，den 100

开局从 mid 开始，第一段雨 2–3 分钟；一轮雨幕 6–10 分钟，清空只有 5–9 秒。`renderamt` 仍不超过 100，避免触发 stock 飞叶。实机日志为 `[r88 island] mid renderamt=90 dur=141` 与 `dur=171`。

## 海：不是没有，是出生点看不到、远看像平板

三张 island 图都有同一套海：

- 材质 `liquids/island_ocean`，每图 240 个海面，范围 `x/y -4554.7..4554.7`，`z -72..-2`，水平面 9,109×9,109。
- 水体实体 `func_water_analog`，`targetname island_sea`，包围盒与海面一致。
- `island_c1` 出生木甲板地面 z≈732，海面在脚下约 734 单位；南侧海岸 y≈-3250，地面 z≈500，再往南就是海。默认出生机位在木甲板内侧，看不到海。

海岸实拍 `r234_island_c1_coast_rain.png` 能看到海，但视觉问题是：远看是一条青蓝平板，没有近岸浪线、泡沫、浅滩过渡，和海平线粘在一起，所以很容易被读成“没有海”。这不是缺海面，是海面材质和岸线细节不够。

## 雨：16 个体积覆盖全图，缺的是时长和密度

- 每图 16 个 `func_precipitation`，每个 3,600×3,600，并集 `x/y -7200..7200`，`z -352..4536`，不是只有出生点一小块。
- 原脚本单段雨只有 10–45 秒，远看雨丝稀，容易像局部雨幕；现在改为 6–10 分钟一轮，mid 密度 90。
- 引擎的 `func_precipitation` 仍然只渲染摄像机附近的粒子，远处雨幕不会无限铺开；这是引擎限制，不是体积没覆盖。

## 数据

- BSP：`11,192,332 B` / `4E47512A...` → `11,467,028 B` / `5F9C717C0D7F2797DD892EE9968B91E496004A98B5A651E0AC47606A8A05B62D`。
- VMF：`3,466,920 B` / `C77959A3...` → `3,467,307 B` / `963777A698D9B947F74327AB834AB7F628EEC743EB8B5062CD01BD920926E7CD`。
- 实体：1,166 → 1,167；静态道具仍 606；海面 240；降雨体积 16。
- `island_campaign.vpk`：`103,259,097 B` / `6B32AC41...` → `103,533,793 B` / `1B795BC4...`，191 条，只变 `maps/island_c1.bsp`。
- 项目包、游戏 addons、游戏 loose BSP 全部同哈希。
- 天气脚本 `1,369 B` / `134A3407...`，工程与游戏目录同哈希。

## 关键排障

1. 第一次把 ENT 插到 BSP 文件中部。`island_c1` 的 ENT 在 1,036、PAK 在 9,613,866，中间还有大量 lump；插入后 `GAME_LUMP` 的绝对 file_off 跟着移位，游戏停在 `Host_NewGame`，没有 `Map:` 行。已完整回滚。
2. 第二次改成“ENT 追加到文件末尾”，但只写了新实体，丢了旧实体表，BSP 能解析但世界没有完整实体。修正为“旧 ENT 全量 + 新实体”一起追加，只改 ENT header 指针，其余 lump 偏移不动，加载通过。
3. 救生圈第一版用了 `angles 0 90 0`，yaw 只让平放的圈原地转，实拍是一条白色细弧；改成 `angles 90 0 0` 后才竖起来。

## 证据

- `reports/r234_island_c1_wall_before.png`：同机位改前，东墙空白。
- `reports/r234_island_c1_wall_after.png`：同机位改后，完整救生圈贴在墙上。
- `reports/r234_island_c1_wall_ab.png`：左右对照；`..._after_crop.png` 为 3 倍裁切。
- `reports/r234_island_c1_coast_rain.png`：南侧海岸，长降雨与海面同框。
- `reports/r234_island_c1_console.log`：7,749 B，`Map: island_c1` 1 次，`bad_lines=[]`，`mid renderamt=90 dur=141`。
- `reports/r234_island_c1_coast_console.log`：7,750 B，`Map: island_c1` 1 次，`bad_lines=[]`，`mid renderamt=90 dur=171`。
- `reports/r234_island_c1_final_audit.json`：22 项检查 `all_pass=true`。
- `reports/r234_island_sea_rain_audit.json`：三图海面/降雨覆盖审计。

## 局限

- 救生圈 `solid 0`，纯视觉；没有做金属挂架，近看是贴在墙上的圈。
- 海面仍是旧的 `liquids/island_ocean` 平板，本轮没有改浪线/泡沫；海岸没有沙滩过渡。
- 天气脚本是三张 island 图共享，本轮只实测了 `island_c1`，`c2/c3` 未单独加载。
- 没有跑 BOT/尸潮/战斗回归。

## 收尾

- 游戏与编译器进程已关闭，无 `left4dead2/vbsp/vvis/vrad` 残留。
- 空闲内存约 `4,829 / 16,011 MB`。
- 已删本轮 staging `D:\L4D2_Work\r234_stage_island_c1` 与 `.vpk`；保留备份 `r234_island_c1_lifering_20261130-231813` 与 `r234_island_rain_20261130-234212`。
- 回收站未调用 `Clear-RecycleBin`，未删 `$R/$I`，按用户要求由用户清理。
