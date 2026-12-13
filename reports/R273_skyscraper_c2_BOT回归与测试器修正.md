# R273 skyscraper_c2 BOT 回归与测试器修正

时间：2026-12-02 11:04–11:23（Asia/Shanghai）
目标图：`skyscraper_c2`
本轮结论：`skyscraper_c2` 的 BOT 2/3 是测试器把真人误算成 BOT 导致的假失败。改用 `IsPlayerABot()` 后，3 个目标 BOT 全部到达 z400 检修台，`bots_on_deck=3`、`bots_on_top=3`。整轮 `pass=false` 仅因 `nav_txt_ok=false`；正式 BSP/VMF/NAV 未改，未编译。

## 1. 开轮前置

- `reports\.r88_autopilot.lock` 不存在；无 `left4dead2/vbsp/vvis/vrad` 残留。
- 开始可用内存 `6,434.1 MB / 16,010.8 MB`；C 空闲 `133,648,883,712 B`，D 空闲 `194,943,905,792 B`。
- 启动前 console `7,096 B / A65B3922...`，阻断模式 `bad=[]`；旧 console 只有 `Map: metro_c1`，无 `FATAL/ERROR/Leak` 阻断行。
- 备份：`D:\L4D2_Work\r273_skyscraper_c2_bot_20261202-110743`，含工程 BSP/VMF/NAV、游戏 BSP/NAV、console 副本。

## 2. 根因：IsBot() 在本机探针抛错

- R265 的 BOT 回归使用 `q.IsBot()`；本机探针里玩家对象调用它返回 ERR。
- 因此 `host` 选择退化到 `GetListenServerHost()`，该句柄可能指向 BOT；测试把真人算进了 3 个“目标 BOT”，并用 `CommandABot` 驱动真人，造成 2/3 或 1/3 的假结果。
- 第一次 R273 复现（旧 `IsBot()`）即出现此现象：
  - `bot_ids=[0,1,2]`，`bots_on_deck=1`、`bots_on_top=1`；
  - 被计为 BOT0 的实体停在 `(-2822.32,-146.314,376.031)`，实际是未响应 `CommandABot` 的本地真人；
  - 1280×720 截图机位在检修房 `(-2784,-208,439)` 附近，不是 z400 检修台，进一步佐证“主机选错”。

## 3. 修正与有效回归

- 修正：用 `IsPlayerABot(q)` 判断 BOT；`GetListenServerHost()` 只有在自身不是 BOT 时才作为 host，否则选第一个 `IsPlayerABot=false` 的真人。
- 同一张正式 BSP、同一份 R260 NAV、同一探针脚本，仅改主机判定后重跑：
  - `bot_pass=true`、`top_surface_pass=true`；
  - `bots_on_deck=3`、`bots_on_top=3`；
  - BOT0 final `(-3097.97,-319.289,400.031)`，54 个台面采样；
  - BOT1 final `(-3079.64,-250.472,400.031)`，54 个台面采样；
  - BOT2 final `(-3095.53,-286.621,400.031)`，54 个台面采样；
  - 三人 `max_z` 均为 `400.031`，全部落在 z400 检修台。
- 路径诊断 `R273_BOTPATH`：三 BOT 在进入台面前，area 283 到 z400 目标 `ok=true count=3`；台面本身没有独立 NAV 面（上台后 `GetNavArea` 返回 null），但几何上可站立，不能据此判定 NAV 失败。
- console：`console_bad_pre=[] / post=[] / after=[]`，`key_seen=true`，无 FATAL/Engine Error/Material missing；BOT 命令 `R257_BOT_CMD ok=true` 三次。
- `nav_txt_ok=false`，`nav_txt_bytes=0`：F9 `nav_analyze` 没有生成文本，这是测试器/按键路径问题，不是 BOT 失败。

## 4. 几何与正式文件

- 只读几何审计 `reports\r273_contact_audit.json`：BOT1 旧停点附近 `near_solids=24`、`near_entities=29`；旧停点落在屋顶地面 brush 顶部，没有被局部 brush/实体墙封死。
- 正式文件未改：
  - 工程 BSP `30,763,309 B / 8E693051BF3FD85E8021F3DD02B16E6A858732D399A6384F6847C33845152DE2`；
  - 游戏 BSP 同哈希；
  - 工程/游戏 NAV `3,593,603 B / 00A12185323BDEBBE2DF509A0A66EBCBEFD3C9CE4B8F17B355E2E4379392A59F`，游戏 NAV 未改；
  - VMF `5,437,011 B / 2E24033C3DB20DA8EE2BDDC3C3CC47348726481CC7127202CBA219D1634CBBFB`。
- 本轮无 VBSP/VVIS/VRAD 启动，无编译退出码；正式地图改动 **0 张**。

## 5. 证据

- 合并审计：`reports\r273_skyscraper_c2_bot_combined.json`
- 有效回归：`reports\r273_skyscraper_c2_bot_audit.json`、`reports\r273_skyscraper_c2_bot_console.log`
- 无效旧法：`reports\r273_attempt1_bot_audit.json`、`reports\r273_attempt1_bot_console.log`
- 截图：`reports\r273_skyscraper_c2_bot_30s.png`、`reports\r273_skyscraper_c2_bot_75s.png`（1280×720；近景被 BOT/道具遮挡，只作实测记录，不作视觉验收）
- 前置 console：`reports\r273_pre_console_2.log`、`reports\r273_pre_console_2_check.json`
- 资源/哈希：`reports\r273_end_resources.json`、`reports\r273_recycle.json`

## 6. 资源、清理与回收站

- 结束可用内存 `5,757 MB / 16,010.8 MB`；C 空闲 `133,398,589,440 B`，D 空闲 `194,577,596,416 B`；无游戏/编译残留，锁已释放。
- 临时 probe BSP/NAV、`r273_formal_nav_no_write.nav`、两次测试驱动备份、无效测试截图已归档到 `D:\L4D2_Work\r273_probe_archive_20261202-112028`，共 15 个文件。
- 回收站：清理前 C/D 合计 `5,552` 文件 / `2,696,142,636 B`；`Clear-RecycleBin C,D` 20 秒超时，复核计数不变，**未清空**，不虚报。

## 7. 下一步

- R274 优先用同一套 `IsPlayerABot` 主机判定重审 `maze_c2` V5 的 0/3；如果旧测试同样把真人算成 BOT，该 fail_count=3 也需降级为“测试器缺陷”，再决定是否改几何。
- 备选：`skyscraper_c2` 改用直接 console `nav_analyze`（不再 F9 按键）补 NAV 文本；但这不是 BOT 债务。

## 8. 信心指数

8.0/10。BOT 3/3、台面采样 54/54/54、console 无阻断、正式哈希未变是硬证据；`nav_txt_ok=false`、截图近景遮挡、只单次有效回归、未做战斗/换关是扣分项。
