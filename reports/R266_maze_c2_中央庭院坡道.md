# R266 maze_c2 中央庭院坡道

日期：2026-12-02（Asia/Shanghai）
目标图：`maze_c2`
本轮正式改动：1 张图（`maze_c2`）
结论：坡道几何与 NAV 连通性已建立，正式 smoke 通过，VPK 已同步；3-BOT 回归仍 0/3，`bot_pass=false`。本轮不宣称 BOT/NAV 闭环完成。

## 1. 改动

- 中央庭院原 4 级 8 高台阶（R266 第一次改动）NAV 只生成一个 z16 面，地面到台阶是 16 高跳变；3 个 BOT 全部停在 z0，未形成可走梯级。
- 改为连续混凝土坡道：实体 `func_detail`，`targetname r266_center_ramp`，solid id `1000120`，bbox `x1880..1960 / y1580..1640 / z0..32`；北端顶面 z8、南端顶面 z32，run 60、rise 24，坡度 21.801°。
- 材质：侧面 `concrete/cinderwall02`、坡面 `concrete/concrete_floor_01`、底面 `tools/toolsnodraw`。
- 用 `make_prism` 建 6 面箱体后改北端顶面两个顶点 z32→z8，保留正确绕序；先前 `Side.from_plane` 拼楔形被 VBSP 判“no visible sides”，已废弃该做法。
- VMF 字节级插入，未整文件回写：`1,831,114 B / 2B4F599C...` → `1,832,851 B / 4F96AE53...`，+1,737 B；LF-only 88,402、CRLF 0。
- 工程 `maps/campaign/maze_c2.vmf` 与 `maps/maze_c2.vmf` 同哈希。

## 2. 编译与安装

- 单图编译：VBSP / VVIS -fast / VRAD HDR final 全部 exit 0；日志无 leak/ERROR/FATAL，无 `no visible sides`；实体 638、静态道具 243。
- 编译中间 BSP `12,799,988 B`；补 DCT 后正式 BSP `14,465,951 B / 587656D7...`；PAK `1,665,963 B`，DCT `1,492,171 B / B8999EE0...`。
- 正式 BSP：工程 root、campaign、游戏 `left4dead2/maps/maze_c2.bsp` 三处同哈希。
- 正式 NAV：`204,973 B / 34F3238E...`，头 `14,465,951`；root 与游戏同哈希；`maps/campaign/maze_c2.nav` 仍不存在。
- 探针 BSP `14,292,343 B / 9C5BCF74...`（639 实体，仅多 `logic_script`）；探针 NAV `204,973 B / 99862BE3...`，头 `14,292,343`。

## 3. NAV / BOT 验证

- 坡道版 NAV `NAVCOUNT=619`。
- 面中心：地面 id181 `(1912.5,1425,0.03125)`；坡道低段 id865 `(1925,1587.5,8.12248)`；坡道高段 id406 `(1925,1625,24.1225)`；南横台 deck id1257 `(1962.5,1675,32.0313)`。
- 路径：`c_ground_to_deck ok=true count=3`，面序列 id406→id865→id1257；`c_ground_to_step2 count=1`、`c_step2_to_deck count=2`、`c_step4_to_deck count=1`。NAV 连通性成立，已不再是单个 z16 跳变面。
- 3-BOT 回归：3 人各 55 个采样，`max_z=0.03125`，最终 BOT1 `(1983.97,1519.87,0.03125)`、BOT2 `(1946.54,1500.45,0.03125)`、BOT3 `(1895.69,1507.49,0.03125)`；host `(1920,1680,32)`。`pass=false / bot_pass=false`；`nav_done=true / sb_add_done=true / console_bad_pre=[] / console_bad_post=[]`。
- 轨迹显示 t=15.25 到 t=55.25 三个 BOT 位置完全不变；停点 y1450..1580 除坡道外未找到实体 brush 阻挡，console 无 BOT/NAV 报错。**“为什么冻结”尚未确认**：不能断言是几何、NAV、AI 还是测试投放；本轮只确认 NAV 路径本身成立。
- 同类失败：4 级台阶与连续坡道两版 BOT 均 0/3，`maze_c2` BOT/NAV 失败累计 2 次；按规则下一轮不再连续第三轮只做该图，换 `maze_c3` 西台或改测法。

## 4. 正式 smoke 与视觉

- 正式 `+map maze_c2 coop` smoke：`loaded=true / bad=[]`；1280×720、单窗口、无菜单。
- 坡道改后几何视图：`reports/R266b_maze_c2_ramp_view.png`，1,266,723 B / `9F334316...`；`r_drawentities 0` 隐藏草与僵尸，只留 brush：可见坡道左右 `cinderwall02` 侧壁与中间连续坡面。该图不是正常材质完整视图，也不能替代同机位改前/改后对照。
- 同机位改前对照：**未完成**。此前 `R266_maze_c2_bot_75s.png` 主机在 U 台南横台朝北，坡道在镜头后方，不能作为坡道视觉证据；不夸大“视觉已完成”。

## 5. VPK 同步

- `maps/maze_campaign.vpk`：`76,693,096 B / 144FC503...` → `76,875,312 B / C92F0B34...`；191 条条目；只变 `maps/maze_c2.bsp` 与 `maps/maze_c2.nav`，`maze_c3.bsp` 未变。
- 包内 c2 BSP `14,465,951 B / 587656D7...`、NAV `204,973 B / 34F3238E...`，与正式文件一致。
- 改前包备份：`D:\L4D2_Work\r266b_maze_c2_vpk_20261202-050025\maze_campaign_pre.vpk`。

## 6. 资源与清理

- 开始：可用内存 5,830.9 MB / 16,010.8 MB；C 134,796,054,528 B、D 197,119,512,576 B 空闲。
- 结束：可用内存 5,095.5 MB / 16,010.8 MB；C 134,543,233,024 B、D 196,565,401,600 B 空闲；无 left4dead2/vbsp/vvis/vrad 残留。
- 回收站：开始/结束 C 2,853 文件 / 1,082,860,337 B，D 1,074 文件 / 640,257,031 B；`Clear-RecycleBin C` 挂起超过 45 秒被停止，计数未变，**未清空**；D 未执行。
- 清理：删除临时探针 BSP/NAV/NUT/CFG、游戏临时脚本、`.prt/.log`、VPK staging；保留改前与坡道 scratch 备份。
- 锁：`reports/.r88_autopilot.lock` 本轮创建于 04:19:42（pid 28168），结束时释放。

## 7. 证据

- `reports/R266_maze_c2_bot_audit.json`：`pass=false / bot_pass=false`、3 BOT z0、正式/探针 NAV 哈希。
- `reports/R266_center_nav_query.json`、`R266_center_nav_query_console.log`：619 面、z8/z24 面、路径 count。
- `reports/r266b_maze_c2_ramp_patch.json`：VMF +1,737 B、`4F96AE53...`。
- `reports/r266b_maze_c2_ramp_audit.json`：坡道几何 `pass=true`，仅 `maze_center_panic` 非实体重叠。
- `reports/r266_maze_c2_compile.log`：VBSP/VVIS/VRAD exit 0，无 leak/ERROR/FATAL。
- `reports/r266_maze_c2_pak_dct.json`：DCT/PAK、638 实体、243 静态道具。
- `reports/r266b_formal_hash_audit.json`：VMF/BSP/NAV 三处同哈希。
- `reports/r266b_maze_c2_vpk_audit.json`：VPK 191 条、只变 c2 BSP/NAV。
- `reports/R266b_maze_c2_ramp_view.json` + `R266b_maze_c2_ramp_view.png`：正式 smoke 与几何视图。
- 备份：`D:\L4D2_Work\r266_maze_c2_stair_20261202-042130`（改前）、`D:\L4D2_Work\r266_maze_c2_stair4_20261202-0445`（4 级台阶版）、`D:\L4D2_Work\r266b_maze_c2_vpk_20261202-050025`（VPK 改前）。

## 8. 下一步

- R267 换图：`maze_c3` 西台控制面（或 `maze_alone` 低区入口），不再连续第三轮只做 `maze_c2`。
- 若回头做 `maze_c2`：先改测法，确认 BOT 冻结是 AI/投放还是几何；不要直接第三次重编译同一坡道。
- 发布卫生仍欠：7 图 NAV 头、6 图影子 BSP、6 图 DCT、`metro_c1` PVS、雷声人耳。

信心指数：6.5/10（VMF/编译/哈希/VPK/NAV 路径/正式 smoke 是硬证据；3-BOT 0/3、冻结原因未确认、同机位改前对照缺失、回收站未清空是主要扣分项）。
