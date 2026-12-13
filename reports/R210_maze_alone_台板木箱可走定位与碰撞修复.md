# R210 `maze_alone` 台板木箱可走定位与碰撞修复

## 这轮只做一件事

把台板西侧两只静态木箱，从**护栏外侧不可达装饰带**移到**北段西侧可走台面**，并保留台面以上的玩家夹具体。

## 根因

R208/R209 的木箱顶撞测试，起点本身是无效的：

- `2188 1608` 在台板东缘之外，落点画面里人已经在台下，隔着一道矮墙看台面。
- `2088 1608 / 1704` 是原木箱位置，但它们在护栏外侧装饰带。R210 从 `2088 1790` 向南走，HUD 停在 `2088.03 1742.03`，被矮墙挡住，玩家根本走不到木箱。

所以前三次记录的“木箱下穿到 z=58”，不是夹具体失效，而是**测试起点和木箱位置都不在可走台面**。

本轮还排除了两种错解：

- 夹具体从 `z=104` 起：仍从 `158` 掉到 `58.03`，抬高不解决。
- 夹具体从 `z=0` 起：会在架空台板下形成隐形墙，已放弃。

最终夹具体恢复为 `z=96` 到 `z=140`，只挡台面以上。

## 改动

| 物件 | 旧位置 | 新位置 |
| --- | --- | --- |
| 木箱 1 | `2088 1608 96` | `2080 1836 96`，yaw 0 |
| 木箱 2 | `2088 1704 96` | `2080 1932 96`，yaw 90 |

两只都贴西侧护栏内侧，不占中间主路线；橙锥、烧木闸、侧路夹具体、20 个静态件都没动。

## 碰撞实测

### 从北向南顶 y1932 木箱

- 起点 `2080 2080 300`，yaw 270，按住 W 2 秒。
- 停在 `2080.00 1970.03 158.03`。
- 木箱中心 `y=1932`，停点差 `38`，正好等于半宽 `22` 加玩家半径 `16`。
- 30 秒后 HUD 仍 `2080.00 1970.03 158.03`，没有掉台。

### 从南向北顶同一只木箱

- 起点 `2080 1880 300`，yaw 90，按住 W 1 秒。
- 停在 `2080.00 1895.97 158.03`。
- 与箱心差 `36`，接近理论 `38`，南北双向都停住。

### 结论

`y1932` 那只木箱从南北两侧都能挡住玩家，停点高度保持 `158.03`，没有再出现 `z=58`。`y1836` 那只使用同尺寸、同高度夹具体，本轮未单独顶撞，是唯一未逐件验收项。

## 编译与发布

- BSP `maps/maze_alone.bsp`：`15,829,540 B`，SHA256 `E320BD6EFA9C870D7EAE4B8B8EBD0E5C0DDAB0FCDE40CDC174686B87BAFF47E5`
- NAV `maps/maze_alone.nav`：`259,362 B`，SHA256 `7098FAE90373524466C24CF1A0D617C06809A1BBE8AA18DCA12C211DFBAD9585`
- VMF `maps/maze_alone.vmf`：`1,729,464 B`，`prop_static=20`，`TOOLS/TOOLSPLAYERCLIP` 108 次引用、18 个 brush
- PVS `614,872 B`，HDR `5,198,652 B`，entities `497`
- 独立包 `maps/maze_alone.vpk`：`16,089,563 B`，4 entries
- 战役包 `maps/maze_campaign.vpk`：`80,462,316 B`，191 entries
- 两个包变化条目都只有 `maps/maze_alone.bsp`、`maps/maze_alone.nav`

发布链按顺序跑完：编译 → 复制进游戏 maps → `nav_generate`（出现 `Creating dictionary maze_alone`、`Updated stringtable dictionary saved`）→ 回拷 BSP → `vvis -fast -game` → `r199_nav_patch_header.py` 同步 NAV 头。没有出现 `missing stringtable dictionary`.

## 回归

- console：`bad input/output link` 0、`Extinguish` 0、`Engine Error/0x80000003/Host_Error` 0、`missing stringtable dictionary` 0。
- 完整主路 BOT：18 秒 Rochelle、Coach 在 96 台板，画面仍有 `WOOD GATE BURNED THROUGH`；40 秒 Ellis 在台板；三名 BOT 全部 active，HUD `2400 1935 158.03`。
- 15 图巡检：`75/75`、`all_pass=true`；`maze_alone` 行 `static_props=20`、`pvs=614872`。

## 证据

- `reports/r210_deck_crate_validate.json`
- `reports/r210_build.log`、`r210_nav_generate.log`、`r210_vvis_fast2.log`、`r210_nav_patch2.log`、`r210_repack.log`
- `reports/r210_crate_clip.log`、`r210_crate_clip.png`、`r210_crate_30s.png`
- `reports/r210_crate2_clip.log`、`r210_crate2_clip.png`
- `reports/r210_fullroute.log`、`r196_bot_fullroute_18s.png`、`r196_bot_fullroute_40s.png`
- `reports/R210_allmaps_audit.json`

## 没做

- `y1836` 木箱没有单独做南北顶撞。
- 没做台下穿行验证；夹具体从 z=96 起，理论上不挡台下。
- 台板木箱换位后，没跑静态件机位截图；BOT 画面只确认 `y1932` 木箱入镜。
