# R268 maze_c3 西台单 BOT 分级释放诊断

日期：2026-12-02
目标图：`maze_c3`
模式：正式 BSP 追加 `logic_script` 的只读探针；**正式 VMF/BSP/NAV/VPK 未改，未编译**。

## 结论

R268 没有形成“西台已修复”的结论，也没有拿到干净的 3-BOT 0/3。测试器三次都受到换图/感染群污染，能站住的证据只有第二次测试中 BOT1 的单一个体窗口：

- BOT1 于 t11 释放，t18.25..t30.25 停在 `(1809.66,1445.94,24.0313)`；
- 该点在 z24 台阶边缘，`y=1445.94 < 1468`，没有进入 `west_deck` 的 y1468..1600 区域；
- 因此 **单 BOT1 未通过西台**，但不能把 BOT2/BOT3 的结果当成有效判定。

NAV 侧证据是干净的：三个出生点都属于 `ground_west id270`，西台是 `west_deck id223`；三组 `GetNavAreasFromBuildPath` 都返回 `ok=true / count=2`。所以问题不是“没有 NAV 路径”，而是 BOT 没有沿路径跨过台阶边缘。这个判断比 R267 更窄：R267 只证明了 3-BOT 1/3，R268 证明单一个体也会卡在同一 z24 边缘。

## 测试器失败记录

1. 第一次：F12 后玩家数组顺序变化，`R268_POS i` 编号漂移；拖到 t102.25 触发地图自带 `Host_Changelevel` 到 `credits`。审计：`reports/R268_first_invalid_audit.json`。
2. 第二次：改为稳定 `idx`，但 host 被普通感染者击杀，镜头离开西台；BOT1 的 t11..t30.25 窗口仍可读，BOT2/BOT3 被增员/死亡污染。审计：`reports/R268_second_invalid_audit.json`。
3. 第三次：增加 `god 1`、`z_common_limit 0`、停 horde 后，t1.25 即触发 `Host_Changelevel` 到 `credits`，无 `R268_BOT_RELEASE`。审计：`reports/R268_third_invalid_audit.json`。

三次测试共用一个游戏实例序列，未并行；每次结束均关闭游戏，未启动编译。第三次的提前换图原因未定位，不能断言是 `god`/`z_common_limit` 哪条命令导致。

## 关键证据

- BOT1 有效窗口：t11 释放；t18.25 起 z24.0313；t30.25 仍在 `(1809.66,1445.94,24.0313)`；`on_westdeck=false`，`on_westdeck_samples=0`。来源：`reports/R268_second_invalid_audit.json` 的 BOT1 采样，按 `t<=30.25` 截取。
- NAV：`R268_NAVAREA ground_center/east/outer id=270 c=1787.5,1350,0.03125`；`west_deck id=223 c=1762.5,1537.5,24.0313`；三组路径 `count=2`。来源：`reports/R268_second_invalid_audit.json`。
- 第二次 console：`console_bad_pre=[]`、`console_bad_post=[]`、`wrong_map=false`、`host_changelevel_count=0`；已知噪声 `Invalid counterterrorist spawnpoint=7`、`ChromeHTMLController=17/23`，未当作致命错误。来源同上。
- 最终汇总：`reports/R268_maze_c3_westdeck_bot_audit_final.json`。
- 截图：`reports/R268_second_invalid_a.png` 1280×720 / 1,773,127 B / `21110F53510387A2DBC8FFE4A0DEB94120483FE2B626DC25BA2FB29DC10D9CF6`；画面是感染群/角色死亡，只证明测试实际运行，**不是西台视觉验收**。

## 正式文件与基线

| 文件 | 字节 | SHA256 |
|---|---:|---|
| `maps/maze_c3.vmf` | 3,637,947 | `65155557A795E6B3142141959C3B4A2646E17F3B2C509F0D7A5AD9A280BCE8D0` |
| `maps/maze_c3.bsp` | 15,805,799 | `768A177D445FAE92EA3300B53EAD8B49C8CD7F75F8F52A420123CE49A7AE6175` |
| `maps/maze_c3.nav` | 211,177 | `43FFF28092FD45D69676EB8F19CC1323DBD226BCC4F67D5A011DA4780018DE77` |

- BSP 实体 653、静态道具 243；NAV header 15,805,799。
- 工程 BSP 与游戏 `left4dead2/maps/maze_c3.bsp` 同哈希；工程 NAV 与游戏 NAV 同哈希。
- 正式 VMF/BSP/NAV 本轮均未改；VPK 未动。

## 资源与清理

- 开始可用内存 6,053.5 MB / 16,010.8 MB；结束约 4,986 MB / 16,010.8 MB。
- 结束 C 124.9 GB、D 182.52 GB 空闲；无 `left4dead2/vbsp/vvis/vrad` 残留。
- 探针 `_R268_bot_probe.bsp/.nav` 已归档到 `D:\L4D2_Work\r268_probe_archive_20261202-063150`，工作区/游戏无 `_R268` 残留。
- `maze_c3.prt` 683,376 B、`maze_c3.log` 36,645 B 已归档到 `D:\L4D2_Work\r268_old_build_logs_20261202-0632` 并从工作区移走。
- 改前备份：`D:\L4D2_Work\r268_maze_c3_westdeck_20261202-061948`（VMF/BSP/NAV/VPK/游戏副本/console 前日志）；测试备份：`D:\L4D2_Work\R268_bot_backup_20261202-062117`、`...062540`、`...062907`。
- 回收站：清理前 C 3,043 文件 / 1,162,301,246 B、D 1,515 文件 / 873,895,243 B；尝试 `Clear-RecycleBin C/D` 因后台作业参数错误/超时未完成；复核 C 3,053 文件 / 1,162,314,392 B、D 1,515 文件 / 873,895,243 B，**C/D 均未清空**，不虚报。

## 判定与下一步

- `single_bot1_westdeck_pass=false`；`three_bot_pass=false`；`maze_c3` 西台同类失败累计 **2 次**（R267 3-BOT 1/3、R268 单 BOT1 台阶边缘）。
- 不能写“西台已修复”，也不能写“3-BOT 0/3”；BOT2/BOT3 的两次结果均受污染。
- R269 必须换图，避免连续第三轮只做 `maze_c3`。优先在 `maze_alone` 低区入口做只读 NAV/几何审计，或在 `maze_c2` 先用无感染者、无换图干扰的单 BOT 测法复核 0/3 冻结；不要直接开第三版几何。
- 回头做 `maze_c3` 西台时，先修测试器：无感染者、无 `changelevel credits`、稳定实体编号；再考虑把西台北侧三级台阶改连续坡道（R266 `make_prism` 方法），单图编译 + NAV 查询 + 分级 BOT 回归。

信心指数：6/10（NAV id223/id270、三组 count=2、BOT1 台阶边缘、正式同哈希是硬证据；只有单一个体窗口、BOT2/3 污染、未改图未编译、换图原因未定位、回收站未清空是扣分项）。
