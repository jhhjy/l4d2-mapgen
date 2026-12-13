# R91-3 五套独立战役与海岛 c2 地图修正

用户明确两点：

1. 五套战役不要同一条证据链，要分开。
2. 剧情是地图/关卡的设计底稿，不要用直白字幕或简介把故事讲完，玩家应自行探索。

## 一、campaign 文本

- 五套 mission 仍各自独立，不共享样本箱、组织、反派或上一套结局。
- `Description` 已从完整剧情说明收成不剧透的环境钩子：
  - 黑礁：灯塔还亮着，岛上没有人回应。
  - 锈谷：雨没有停，公路尽头没有车灯。
  - 旧仓：地下传来回声，泵房早已停转。
  - 封站：广播仍在重复同一句话。
  - 天际线：灯还亮着，电梯停在半空。
- 五个 mission 已写入游戏 `left4dead2/missions/`。
- island/wheat/maze 三套 VPK 已重打；metro/skyscraper 走游戏目录 loose mission。

## 二、地图修正

- 目标：`island_c2` 高处悬浮植被簇，坐标约 X 1100–2500、Y -1600–-950、Z 1250–1700。
- 删除 14 个 `prop_static` / `props_foliage` 模型，保留地形、雨、雾、光照、PVS、换关触发器和其他道具。
- VMF：3,130,760 → 3,125,924 B。
- BSP：10,247,450 → 10,245,754 B；静态道具 187 → 173；实体数 565 不变。
- HDR lump 与 VIS lump 哈希前后一致，未重烘焙、未改 PVS。
- 实拍：`reports/r91_island_c2_no_floating.png`；改动前对照 `reports/r88_island_c2_restored.png`。

## 三、没有改什么

- 没有新增剧情字幕、对白、语音。
- 没有改 `metro_c1/c2`、`skyscraper_c1/c2` 的换关链，仍保持回滚后的原始终点。
- 没有把五套战役合并成一个 15 关总战役。
- 没有对其他 14 张图做同类悬浮植被全图清扫。

## 四、三套 VPK 新值

- `island_campaign.vpk`：86,732,502 B；SHA256 `2C95D9479FD729BFD1E79EDE4F4E352087C1C78D436DDB9BC0523458A7911975`。
- `wheat_campaign.vpk`：105,284,440 B；SHA256 `A02030019BC2BEC66B80DA0159B5B9595EC4565601C87A14486DBD5248CC247F`。
- `maze_campaign.vpk`：76,677,903 B；SHA256 `07253997496B3D7287DB76B54D34D3A17C8FE2F5E1E902CE041D0F6BA88A8188`。
- 三包均已复制到 `left4dead2/addons/`。

## 五、校验

- 从三套 VPK 内分别提取到新 mission，标题与章节未被破坏。
- `island_c2` 新 BSP 的 HDR/VIS lump 与旧版哈希一致，说明只动了实体与静态道具 lump。
- 实拍时 `console.log` 未出现 `Error reading material`、`Material not found`、`No Steam logon`、`Host_Error`、`Engine Error`。
- 游戏进程已关闭，`chain.cfg` 的临时 R83 绑定已清理。

## 六、文件

- 设计底稿：`C:\Users\<user>\Doubao\chats\2026-10-08\new-chat-2\R91_五套独立战役剧情.md`
- 地图报告：`C:\Users\<user>\Doubao\chats\2026-10-08\new-chat-2\R91_海岛c2_悬浮植被清理.md`
- mission 源：`maps/_story_missions/`
- c2 改动前备份：`maps/r91_island_c2_before_floating/`
- 换关回滚备份：`maps/r91_transition_backup/`
- 哈希：`reports/r88_pack_hashes.txt`
