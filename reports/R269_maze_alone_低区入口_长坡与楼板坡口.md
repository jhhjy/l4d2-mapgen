# R269 maze_alone 低区入口：长坡 + 楼板坡口（未闭环）

日期：2026-12-02 07:29–08:12（Asia/Shanghai）
目标图：`maze_alone`
本轮正式改动：1/15（只改 `maze_alone` 的 VMF/BSP/NAV）
发布包：0/15（`maze_campaign.vpk` 未同步本轮 `maze_alone`）
全图巡检：未做（R262 核心 90/90 仍是发布基线）

## 1. 目标与决策

R268 的 `maze_c3` 西台单 BOT 只到 z24 台阶边缘，`maze_c3` 西台同类失败累计 2 次，R269 按 `next_action` 换图，选择 `maze_alone` 低区 z0 入口。

R261/R263 的旧结论：主坡 `6173` 从低区东侧看是一堵随 y 升高的墙；低区 BOT 从 `(2260,1600,1)` 出发会卡在 `(2190,1636,0)`；R263 的 37.96° 侧坡 `6183` 只生成 1 个孤立 NAV 面并吃掉西侧走廊，已回退。R269 改用“低角度长坡 + 主坡接桥 + 楼板西缘坡口”，不再重复 38° 单坡。

## 2. 实际改动

### 2.1 2-solid 长坡

- `func_detail` targetname：`r269_low_entry_ramp`，实体 `6324`；solid `6310`、`6317`。
- 长坡：`x2184..2380 / y1628..1688 / z0..88`；顶面从 `x2184 z88` 斜降到 `x2380 z1`，实测坡度 `23.935°`。
- 接桥：`x2160..2184 / y1644..1656 / z0..93.606`；顶面严格按主坡公式 `z=1+191*(y-1528)/264`，`y1644=84.924`、`y1656=93.606`。
- 材质：坡面/坡顶 `metal/metalfloor001a`，坡底 `tools/toolsnodraw`。

### 2.2 楼板 6159 西缘坡口

第一次 16 宽平顶放在 `6159` 楼板下方，平顶 z88 与楼板底面 z88 重合，NAV 查询 `ramp_top/bridge` 落到远处 `nid=47 c=2375,1950,96.0313` 的 z96 楼板面；确认是净空不足，不是坡面公式错误。

最终把世界 brush `6159`（`x2184..2560 / y1536..2304 / z88..96`）拆成 3 块，保留西缘开口：

- 开口：`x2184..2320 / y1628..1688 / z88..96`（136×60）。
- 北条 `6336`：`x2184..2560 / y1536..1628 / z88..96`。
- 南条 `6343`：`x2184..2560 / y1688..2304 / z88..96`。
- 东条 `6350`：`x2320..2560 / y1628..1688 / z88..96`。

### 2.3 文件与字节审计

- 改前 VMF：`1,870,415 B / EB275862EAC877AA0A89EC5D6032C1694C0A3FBE8548545B1291E4D7920A516A`；CRLF 85,278、LF-only 0。
- 最终 VMF：`1,877,283 B / A6505289AF6AD4D8B3A7E2EC87B70531120689C96BA0D43DD7DFB4C838E9F216`；CRLF 85,575、LF-only 0；比改前 `+6,868 B`（坡体 +3,692，坡口 +3,176）。
- 补丁均为字节级插入/替换，未用文本模式整文件回写；改前备份在 `D:\L4D2_Work\r269_maze_alone_low_entry_20261202-074044` 与 `D:\L4D2_Work\r269_deck_notch_20261202-075707`。

## 3. 编译与安装

- 单图编译：VBSP/VVIS/VRAD 全部 `EXIT 0`，日志无 `leak/ERROR/FATAL`、无 `no visible sides`；证据 `reports/r269_maze_alone_compile.log`。
- 编译中间 BSP `9,154,592 B`；从 `r269_maze_alone_low_entry_20261202-073136` 的旧 BSP 回填 `stringtable_dictionary.dct` 后：
  - BSP `10,820,162 B / C7D73896C83AF1979607392E5710CFD5EDDA5ECE0AC5D31B087067F85FDC02A2`
  - 实体 424、静态道具 92、brush 1,014；PAK 含 `stringtable_dictionary.dct`。
- NAV 单实例生成：`R269_NAV_DONE`、`Navigation map saved`、`Generation complete!`；NAV `325,360 B / 043798332F06C09B231A99196FFC0B2986ABD26E808D149F745B343F3B7019D7`，header `10,820,162`。
- 工程/游戏 BSP、NAV 同哈希；游戏副本已恢复正式文件，无探针 BSP/NAV/NUT 残留。
- 编译/NAV 证据：`reports/r269_maze_alone_compile.log`、`reports/r269_pak_dct.json`、`reports/r269_nav_generate.log`。

## 4. NAV 查询结果

只读探针：`r269_nav_query`，探针 BSP `10,646,523 B / 36CBCC959A5BC67110788AD524E02D3DF591815294B37CCE6792D52B11AFCFCF`，探针 NAV `325,360 B / 4C555DFDE29AC0049A387FF6CA5B8DCF202A18797A43093CFE3A20F1E062BACF`；正式 BSP 未被改，查询后游戏 BSP/NAV 已恢复。证据 `reports/r269_nav_query_audit.json`、`reports/r269_nav_query_console.log`。

关键行：

- `R269_QUERY_COUNT n=722`
- `ramp_low` 最近面 `nid=1698 c=2362.5,1637.5,1.74229`
- `ramp_mid` 最近面 `nid=2044 c=2300,1662.5,36.7441`
- `ramp_top` 最近面 `nid=2043 c=2237.5,1662.5,64.4864`
- `main_join` `nid=2126 c=2137.5,1650,89.6292`
- `deck` `nid=2113 c=2137.5,1925,192.031`
- `mid_to_top ok=true count=1`
- `top_to_main ok=true count=21`
- `low_to_ramp_low ok=true count=0`
- `low_to_deck ok=true count=22`
- `low_to_main ok=true count=17`

解释：坡口加长后，坡体中段到坡顶、坡顶到主坡的 NAV 路径已经成立；但 **低区地面到坡脚仍返回 `count=0`**，说明坡脚与低区地面之间还有断点。`low_to_deck/low_to_main` 的 22/17 不能当作“低区入口已打通”，因为路径可能绕行其它区域，且实际 BOT 未走本坡。

## 5. BOT 测试

测试方式：`_r269_bot_probe` 只加 `logic_script r269_bot_probe`，正式 BSP/NAV 一字节不动；host 钉主坡顶/走道 `(2142,1925,193)`；3 名目标 BOT 从低区 `(2260,1600,1)`、`(2300,1600,1)`、`(2360,1580,1)` 分级释放（10/20/30 秒）。

结果：

- `pass=false`、`bot_pass=false`；`nav_query_ok=true`、`path_ok=true`；`console_bad_pre/post=[]`；`wrong_map=false`；`host_changelevel_count=0`。
- 目标 BOT 1–3 的 `max_z` 分别为 `10.0313`、`9.46087`、`1.0`，均未到 z88 坡顶，更未到 z192 走道。
- 最终位置：BOT1 `(2667.94,1461.62,0.03125)`、BOT2 `(2695.49,1429.58,0.03125)`、BOT3 `(2031.97,1168.05,0.03125)`；`bots_on_westdeck=0`。
- 测试在 t39.25 又出现 3 名额外 BOT（`idx=3..5`），未计入目标判定；这是测试器/生成回显问题，不能算 3 名目标 BOT 的数据。
- 截图：`reports/R269_maze_alone_westdeck_single_a.png`（1,608,851 B / `DCB0130C...`）、`..._b.png`（1,597,685 B / `484D086C...`），1280×720；机位在 host 走道，不是坡体近景，不能作为“坡体视觉验收”。
- 审计：`reports/R269_maze_alone_westdeck_bot_audit.json`。

## 6. 结论与未闭环

- **`maze_alone` 低区入口仍未闭环**：坡顶 NAV 面已生成，中段→坡顶、坡顶→主坡路径成立，但坡脚到低区地面 `count=0`，BOT 实测 0/3 上坡，不能写“已修复”。
- 失败原因：坡脚与低区地面之间仍有断点；可能是坡脚东侧 1 单位台阶/坡体 east face 与低区 NAV 面未连接，也可能是长坡与楼板坡口的接触边产生 NAV 分割。根因未完全确认，不硬猜。
- `maze_alone` 低区同类失败累计 **3 次**（R261 主坡、R263 38° 侧坡、R269 长坡+坡口）；按“同类失败 2 次换方法/换图”，R270 必须换图或换验证方法，不能继续只做 `maze_alone`。
- 视觉：本轮没有做同机位改前/改后对照；BOT 截图是 host 走道视角。**未形成可见坡体验收**，不夸大。
- 发布卫生：`maze_campaign.vpk` 未同步本轮 `maze_alone` BSP/NAV；当前只保证工程/游戏 loose 文件一致，不等于发布包一致。

## 7. 资源与清理

- 开始可用 `5,384.4 MB / 16,010.8 MB`；结束可用 `5,001.8 MB / 16,010.8 MB`。
- C 盘 `134,113,288,192 B` 空闲；D 盘 `195,378,782,208 B` 空闲；无 `left4dead2/vbsp/vvis/vrad` 残留。
- 回收站清理前：C `3,373` 文件 / `1,274,962,334 B`；D `1,593` 文件 / `897,605,640 B`。
- `Clear-RecycleBin C/D` 两个后台作业均超时被停止；复核 C `3,375` 文件 / `1,274,962,849 B`、D `1,593` 文件 / `897,605,640 B`，**C/D 均未清空**，不虚报。
- 临时探针 `_r269_bot_probe.bsp/.nav`、`_r269_nav_query.bsp/.nav`、`maze_alone.prt/.log`、`r269_bot_probe.nut`、`r269_nav_query.nut` 已归档到 `D:\L4D2_Work\r269_probe_archive_20261202-0810`；工作区/游戏无 `_r269` 残留。
- 备份：`D:\L4D2_Work\r269_maze_alone_low_entry_20261202-074044`、`r269_deck_notch_20261202-075707`、`r269_first_attempt_landing_20261202-074105`、`r269_notch66_attempt_20261202-075705`、`R269_bot_backup_20261202-080322`。

## 8. 下一步

R270 不再改 `maze_alone` 低区几何；优先 `maze_c2` 的 BOT 测法复核（只读/分级 BOT，无感染者、无换图、按 NAV 区域 ID 记录），确认 R266 的 0/3 冻结是地图还是测试器；若仍失败，再转 `metro_c1` PVS 解压核验或 `skyscraper_c1` 旧 NAV/smoke。`maze_alone` 回头做时必须先补坡脚与低区地面的连接，并用坡体近景同机位验收。

## 9. 信心指数

6.5/10。编译三阶段 exit 0、BSP/NAV 同哈希、NAV 坡顶面与 `mid_to_top/top_to_main` 成立、BOT 0/3 是硬证据；坡脚 `count=0` 根因未确认、BOT 测试出现额外 3 名 BOT、无同机位视觉对照、发布包未同步、回收站未清空是扣分项。
