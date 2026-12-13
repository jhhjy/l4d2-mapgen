# R91 剧情推进：把五套地图串成“碧潮行动”

本轮不是再加天气或道具，而是把 15 张图接成一条调查线：海岛黑礁 → 麦区灰烬公路 → 冷战旧仓 → 地铁封站 → 深潮生物总部。

## 一、故事结构（已写入章节表）

- 第一幕 海岛：四人乘渔船秘密登陆，穿过度假村，进入零号温室；启动基地自毁，再从灯塔电台呼叫接应。
- 第二幕 麦田：基地自毁后，零号样本的短波信号指向麦区；追到空仓，烧掉孢子饲料线，在雷雨信标上传数据。
- 第三幕 旧仓：信号来自冷战旧仓；小队下到水线以下，取回 T-9 母株，从装卸口脱身。
- 第四幕 地铁：母株数据指向城市地铁；穿过封站和隧道，在指挥室打开撤离通道。
- 第五幕 高楼：进入深潮生物总部，合成抗血清，在天台广播解药并撤离。

每关只保留一个明确目标，结尾用样本箱信号、转运单或广播直接指向下一关，避免“打着打着换地图”。

## 二、实际改动

- 重写 5 套 mission：`island_campaign`、`wheat_campaign`、`maze_campaign`、`metro_campaign`、`skyscraper_campaign`。
- 每套都有中文 `DisplayTitle`、剧情 `Description`、三章 `DisplayName`。
- 15 个章节名：
  - island：黑礁登陆 / 绿潮度假村 / 零号基地
  - wheat：断粮公路 / 空仓 / 雷雨信标
  - maze：旧仓 / 水线以下 / 禁闭室
  - metro：封站 / 隧道 / 指挥室
  - skyscraper：雨幕 / 上行 / 天际线
- 5 个 mission 文件已安装到 `left4dead2/missions/`；island/wheat/maze 三套 VPK 内也写入同名 mission，避免只改 loose 文件。
- 没有改任何 BSP 几何、雾、雨、光照或 PVS；换关链保持原样。

## 三、三套 VPK 新值

- `island_campaign.vpk`：86,734,311 B；SHA256 `08AAE81F6DB6CB40DA4031E10FAE7BD0BEA401B9BAFCAD15049B131033E63334`。
- `wheat_campaign.vpk`：105,284,551 B；SHA256 `B84C9D1447FFD6E6F7EE9631DA81B2E575195205F6A2176C999140BFAD58B9ED`。
- `maze_campaign.vpk`：76,677,984 B；SHA256 `941B041BB1A11976142839CEA4E53BD1DAD3B925D7A89B7FC09ADAC651E3BFD9`。
- 三包均已复制到游戏 `left4dead2/addons/`。

## 四、验证与未落地

已验证：
- 三个 VPK 内都能提取到新 mission，`DisplayTitle` 为“碧潮行动 I/II/III”。
- 游戏 `left4dead2/missions/` 里 5 个 campaign 文件长度分别为 861 / 576 / 542 / 799 / 1068 B。
- `island_c1` 的 loose BSP 已还原为 campaign 版本，未把测试实体留在正式地图里。

尝试过但没落地：
- `game_text + logic_auto`：原始实体注入能进 BSP，解析正常，但游戏内不显示。
- 又用 `vbsp -onlyents` 把同一组实体正式编译进 `island_c1` 副本，BSP 实体 1162、`game_text` 1 个，游戏内仍不显示；地图已还原，没有进正式包。
- `point_message`：同样不显示。
- `logic_script + ClientPrint`：新增 `logic_script` 实体没有被地图执行；没有继续硬改。
- 因此本轮没有把“15 张开局任务卡”写进正式地图，也没有把未显示的截图当作验收。

仍未完成：
- 进图内的字幕/对白/语音；要做需要重编译 BSP 或客户端 HUD 插件，不能继续 raw entity 注入。
- 章节菜单的实际截图验收。
- island_c3 自毁倒计时、skyscraper_c3 广播这两处强情绪事件。

## 五、文件位置

- 剧情圣经：`C:\Users\<user>\Doubao\chats\2026-10-08\new-chat-2\R91_碧潮行动_剧情圣经.md`
- mission 源：`maps/_story_missions/`
- 旧 mission 备份：`maps/r91_story_missions_backup/`
- 哈希：`reports/r88_pack_hashes.txt`
- 本报告：`reports/r91_story_round.md`
