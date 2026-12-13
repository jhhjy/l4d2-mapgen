# R202：16 级×6 台阶让 BOT 上 96 台板

## 结论

`maze_alone` 的 BOT 上台板问题已解决。R202 把台板固定为 z=96、每侧 16 级、单级 6、踏步深 32；NAV 首段地面落差 3，全程最大落差 12，90 秒和 180 秒实拍都有人物站上 96 台板。本轮只改这一项。

## 改动

- 台板：6 格，z=96，bounds `2048,1536,2560,2304`。
- 楼梯：两侧各 16 级，共 32 级，rise=6、depth=32。
- 主路：27 格折返，`pathCells=27`，`deckCells=6`。
- 生成器源码仍是 `tool/make_maze_alone.py`，垂直参数在 697 行附近。

## 关键证据

- 原始 vbsp BSP：`13,711,492 B`，`C3539821DA634C9F67C8A8FFC72DE0F56C5BC58493F6BD2E19590BAA3217EB65`。
- 最终 BSP：`15,203,960 B`，`A001BC2EA7166C4EF58B6276809DA6053E0260BA022090B0E7D4A8F5AE8F4C2E`；已含 stringtable 字典。
- NAV：`259,017 B`，`A2E522E3A0F56654EE6E9B4E6088E9F9DD738315B2D5224F5790D71E84954775`。
- VMF：`1,695,793 B`，`9AF78203FB13460AFA26BC671EF6C392AA8CAEB11AEE38D3B66F66B4C9E6F569`。
- NAV 文本：668 个面；台阶中心 z 为 `6,15,24,36,46,48,49,55,57,66,78,90,93`，首段地面 0→3，最大单段 12，台板面 96。
- BOT 90 秒：`reports/r202_bot_deck_90s.png`，Coach 在 96 台板，玩家 HUD `2400.00 1600.00 96.00`。
- BOT 180 秒：`reports/r202_bot_deck_180s.png`，Coach 与 Ellis 两人在台板。
- 结构数据：`reports/r202_bot_deck_validate.json`；运行日志 `reports/r202_bot_deck_run.log`、`reports/r202_nav_generate_run4.log`、`reports/r202_nav_analyze.log`。

## 两个坑

`CModelLoader::FindModel: NULL name` 不是模型缺失。直接用 vbsp 产出的 R202 BSP 会在地图名 `maze_alone` 下报错；把同一份 511 个实体用 srctools 重写后，不改任何实体也能正常生成玩家。删 prop_dynamic 或只删台板/楼梯区 6 个 prop 也能绕过，说明触发点与实体 lump 的写回方式有关。最终 BSP 就是「重写实体 → nav_generate 补字典」这条链路。

`libcef.dll` 会让游戏进图后以 `0x80000003` 退出，Steam 验证重新下载同尺寸文件仍复现。现在该文件已改名为 `bin/libcef.dll.broken`，自动化统一用 `-nocef` 启动；这不是地图问题，但正常双击启动会受影响。

## 未解决

- `static_props` 仍为 0，旧版为 243。
- 180 秒画面只确认 Coach、Ellis 在台板，Rochelle 不在画面内。
- R202 还没重打独立 VPK 和 `maze_campaign.vpk`，15 图巡检仍是 R200 的 `75/75`。

备份：`D:\L4D2_Work\r202_source_bsp_backup.bsp`、`D:\L4D2_Work\r202_deck96_steps6`。

## 信心

8/10。几何、NAV 落差和两人上台板都有实拍与文件哈希；扣分项是第三名 BOT 未确认、静态道具为 0、未重新打包巡检。
