# R199：maze_alone 折返主路与 128 台板落地（可玩性未验收）

## 结论先说

- `maze_alone` 已从 15 格中央直线改成 **27 格折返路线**，并新增 **128 高台板 + 两侧各 8 级、共 16 级楼梯**。
- BSP、NAV、独立 VPK、`maze_campaign.vpk` 都已重建并安装；15 图巡检 `75/75`。
- **但 BOT 在 18/40/45/90 秒都没有走上台板**。这一轮只能算“几何和 NAV 已落地”，不能算“路线可玩性通过”。
- 新 BSP 的 `static_props=0`，旧 BSP 是 `243`；视觉细节是否退化，需要下一轮实拍确认。

## 1. 改前 / 改后

改前 `maze_alone`：

```text
pathCells=15
(7,0) -> (7,1) -> ... -> (7,14)
单层，无台板，无楼梯
```

改后：

```text
pathCells=27
(7,0),(7,1),(7,2),(8,2),(9,2),(10,2),(10,3),(10,4),(9,4),(9,5),
(9,6),(8,6),(8,7),(9,7),(9,8),(8,8),(8,9),(9,9),(9,10),(9,11),
(9,12),(8,12),(7,12),(6,12),(6,13),(6,14),(7,14)
```

垂直结构：

| 项 | 值 |
|---|---:|
| 台板格数 | 6 |
| 台板高度 | 128 |
| 台板范围 | `x=2048..2560, y=1536..2304` |
| 楼梯 | 16 级 |
| 单级高 | 15 |
| 单侧级数 | 8 |

## 2. 构建链路

1. 用当前生成器 `make_maze_alone.py` 以 `theme=city, seed=20261112, MAZE_VERTICAL=1` 重新生成 VMF/route。
2. `build_maze_alone.ps1` 编译，但它的 Steam `-applaunch` 启动失败，没触发 NAV。
3. 改用 `r199_nav_generate.ps1` 直接启动 `left4dead2.exe`，先移走旧 `maze_campaign.vpk`，避免游戏读旧包里的 BSP。
4. 游戏内 `nav_generate`：`0 connection blockers found!`，`6.5 seconds elapsed`，`Updated stringtable dictionary saved to maps/maze_alone.bsp`。
5. `vvis -fast` 补 PVS：`0` → `588,288`。
6. 同步 NAV 头 `bsp_size` 到最终 BSP，重打独立 VPK 和 `maze_campaign.vpk`。

## 3. 最终文件

| 文件 | 字节 | SHA256 |
|---|---:|---|
| `maze_alone.bsp` | 15,694,440 | `8976A542...` |
| `maze_alone.nav` | 227,195 | `2B884774...` |
| `maze_alone.vmf` | 1,614,467 | `B8773932...` |
| `maze_alone.route.json` | 15,916 | `D988BA03...` |
| `maze_alone.vpk` | 15,922,296 | `4CAA3D3B...` |
| `maze_campaign.vpk` | 80,216,881 | `C49FF39D...` |

NAV v16 头：`magic 0xFEEDFACE`、`version 16`、`subversion 0`、`bsp_size=15,694,440`。

## 4. 15 图巡检

`reports/R199_allmaps_audit.json`：

```json
{"passed": 75, "total": 75, "all_pass": true}
```

`maze_alone` 行：

| 项 | 值 |
|---|---:|
| 源 BSP | 15,694,440 |
| 实体 | 511 |
| 静态道具 | 0 |
| PVS | 588,288 |
| HDR | 5,206,752 |
| 游戏哈希 | OK |
| 战役包 | OK |

## 5. BOT 实拍

相机在台板 `2400 1935 132`，玩家 HUD z≈190，证明玩家站在 128 台板上。

| 时间 | 画面 | 证据 |
|---|---|---|
| 18s | 台板空，无 BOT | `r199_bot_deck_18s.png` |
| 40s | 台板空，无 BOT | `r199_bot_deck_40s.png` |
| 45s | 台板空，无 BOT | `r199_bot_deck_long_45s.png` |
| 90s | 台板空，无 BOT | `r199_bot_deck_long_90s.png` |

控制台 `status` 显示 Rochelle / Ellis / Coach 三个 BOT `active`，但 90 秒内没有一人进入台板。**不能写“BOT 路线通过”。**

## 6. NAV 覆盖

`nav_analyze` 导出 `maze_alone_nav.txt`，633 个 NAV 面：

- 21 个非台板路线格：都有 z≈0 的 NAV 面，最近中心距离都在 160 内。
- 6 个台板格：NAV 面在 z=124/128；台板中段只有 2 个面，最近中心距离最大 `163.7`。
- 两个台板 NAV 面各有 8 条以上连接。

所以 NAV 层不是完全断路，但 **BOT 实际没走上去**；下一步要把“NAV 有面”和“BOT 真能到”分开查。

## 7. 风险

1. **BOT 未到达**：最需要补的验收。
2. **`static_props` 243 → 0**：旧 BSP 的静态道具没有继承；新 VMF 有 122 个 `prop_dynamic`，但静态细节是否缺失未确认。
3. **视觉未验收**：这轮只拍了台板，没有拍完整折返通道和下层。
4. **PVS 0 已补**：vvis -fast 后 588,288，不是 0 了。

## 8. 下一步

- 先用玩家键盘走一遍出生区→折返段→楼梯→台板，确认物理路线。
- 再把 BOT 生成点放到楼梯脚，分段验证；若仍不上台板，查台板 NAV 面是否被护栏/台阶切断。
- 补拍完整 27 格路线和台板下层，确认 `static_props=0` 是否造成明显视觉退化。
- 备份在 `D:\L4D2_Work\r199_before_shaped`，可回滚旧单层版。

## 信心指数

**6/10，低于 7，标红。** 结构改动、NAV 重建、PVS 修补、15 图 `75/75` 都有证据；但 BOT 90 秒未上台板，`static_props` 从 243 掉到 0，视觉和可玩性都没有验收。
