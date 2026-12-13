# R264 skyscraper_c2 检修灯补光

- 执行时间：2026-12-02 00:31–00:51（UTC+8）
- 目标图：`skyscraper_c2`
- 本轮唯一正式改动：把 R260 检修灯从墙外移到洞口内侧，并提高亮度/照射距离
- 15 图覆盖：15/15 已建、15/15 有历史实质优化记录；本轮正式改动 1/15；发布包 0/15；R264 未跑全量巡检

## 1. 为什么本轮不再做 maze_alone

R261 和 R263 已连续试过 `maze_alone` 低区入口：钢坡、侧坡都在 NAV 上失败，R263 已完整回退。R264 不再连续第三轮只耗一张图，转向 R260 留在 `skyscraper_c2` 的未闭环项。

同时先做只读审计，避免把 BOT 的 z412.281 误判成门楣碰撞：

- `R260_SERVICE_FRAME` 是 `func_detail`，bbox z480..492；
- `R260_ROLLUP_GUIDES` 是 `func_illusionary`，无碰撞；
- `R260_SERVICE_LIGHT` 是 `light`，无碰撞；
- BOT 失败高度是 z412.281，离门楣下沿 z480 还有约 68 单位。

结论：**没有证据表明门楣/导轨导致 BOT 卡 z412**；R260 报告里“视觉收口带来的 BOT 回归”这句话证据不足。z412.281 的承载体本轮没有定位，不能猜成空调或台阶。

证据：`reports/r264_door_audit.json`、`reports/R260_skyscraper_c2_检修口视觉收口.md`、`reports/r260_deck_bot_audit.json`。

## 2. 正式改动

只改 `R260_SERVICE_LIGHT` 三个键：

- origin：`-3025 -280 440` → `-3040 -280 452`，从墙外/墙厚位置移到洞口内侧；
- `_light`：`255 236 200 800` → `255 236 200 1400`；
- `_distance`：`300` → `420`。

没有改几何、碰撞、NAV 面、实体数量或其他实体。VMF 用字节级替换，避免 Python 文本模式把 1,094 个 LF-only 行改成 CRLF：

- VMF `5,437,007 B / E476C827A1A1575158D107C2AB2ED93D6F683F5679646BF917AAC05A59BDB5DA`
- → `5,437,008 B / 83185B2F32710C88BD2128240A5511065D5DBC53C243FDA267569821EC08B916`
- 字节增量 `+1`；CRLF `227,433` 与 LF-only `1,094` 前后完全一致。

证据：`reports/r264_light_patch.json`。

## 3. 编译与安装

单图编译 `vbsp -> vvis -fast -> vrad -hdr -final`，单实例、无并发：

- 编译首版 BSP：`29,184,964 B`
- `VBSP_EXIT=0`、`VVIS_EXIT=0`、`VRAD_EXIT=0`
- 日志只有既有的 `Warning: Fell out of small block heap!`，无 leak/ERROR/FATAL
- 实体 `1,155`、静态道具 `668`、动态道具 `805`，与 R260 相同

vbsp 只产出 2 个 cubemap，按 R260 已验证流程补回 DCT 和自定义 VMT：

- 最终 BSP：`30,763,309 B / 04E5E107B43836DBC9D8533DD0547E5913C34C7EFA3A0200F50E21EE03F22933`
- PAK 4 条：2 个 cubemap、`materials/coord2map/city_asphalt_c3.vmt`、`stringtable_dictionary.dct`
- DCT `1,491,159 B / 64F1DA7B71C2190D75DA87E9ED27F98F631B5A1D8282BE6C64F44BE1DF1F2E82`
- VMT `174 B / AACF0B457D1C6E79ABEB0ABA2DD355BE15C63419F25DF7F5FACF2341B30333D3`
- NAV 沿用 R260 内容，只把 offset 12 对齐到 `30,763,309`
- 最终 NAV：`3,593,603 B / 00A12185323BDEBBE2DF509A0A66EBCBEFD3C9CE4B8F17B355E2E4379392A59F`
- 工程与游戏 BSP/NAV 同哈希。

证据：`reports/r264_skyscraper_c2_compile.log`、`r264_pak_dct.json`、`r264_nav_install.json`。

## 4. 载入 smoke 与实拍

正式图 smoke：

- `loaded=true`
- `pre_console_fatal=0`
- `bad_before_key=[]`、`bad=[]`
- 截图 `r264_skyscraper_c2_formal_smoke.png` 1280×720 / `1,548,814 B / C91639F55971FEF469C747DB51CDF0375CA28064F789FE2210B5ED8C4B74091A`

门洞实拍走了两条路：

1. 第一次正式 smoke 用 F8 传送，但 F8 被用户已有绑定抢走，相机跑到 `-5575,-4300,682` 的旁观机位；`door_cam_seen=false`。该图归档为 `r264_door_failed_f8.png`，**不作为证据**。
2. 改用 VScript 自动相机探针：`_r264_door_probe.bsp` + `r264_door_cam.nut`，相机 `-2895,-280,380`，yaw 180 正西；`loaded=true`、`script_load=true`、`think_start=true`、`cam_pos=true`、`bad=[]`。探针临时件已删除。

同机位对照：

- 改前：`r264_skyscraper_c2_door_before.png`，`1,537,848 B / A28BE5B55F81B14B360CA093F5F499035FC42C9B7C64ACACA2F3A93FAD726875`
- 改后：`r264_skyscraper_c2_door_visual.png`，`1,513,676 B / E8A09EB3025F02D9AE35D53E76DD204677A77FC534317409B04BB74143577CFE`
- 对照拼图：`r264_door_compare.png`，1280×400 / `715,673 B`

静态区域亮度差（同机位、同裁剪；排除角色/武器区块）：

- 背墙：约 `+9`（RGB 三通道均值）
- 顶棚：约 `+7`
- 左门框：约 `+6`
- 地板：约 `+5~+16`，受角色阴影影响较大

判断：补光**确实生效**，但只是把洞口内侧的背墙/顶棚抬亮，没有形成明显的圆形光斑或“灯光池”。不能写“灯效完成”，只能写“补光可用、光斑不足”。

证据：`reports/r264_formal_smoke.json`、`r264_door_cam.json`、`r264_door_before.json`、`r264_door_compare.png`。

## 5. 没有闭环的

- BOT 未重跑。R260 的 3 BOT 结果仍是 `1/3` 到 z400、2/3 停在 z412.281；本轮只改了非碰撞的 light，不能据此说 BOT 改善。
- z412.281 的承载体未定位。门洞附近实体只有空调、路灯、检修灯；没有做承载体 BSP 点测，不能猜。
- 光斑不足：灯是 omni，没有可见灯具外壳；若要“灯光池”，下一轮需要加 `light_spot` 或发光灯具模型，不能继续只抬亮度。
- R260 的 `nav_txt_ok=false`、`skyscraper_c1` 旧 NAV 头、7 图 NAV 头、6 图影子 BSP、6 图无 DCT、`maze_c2` 1/3、`maze_c3` 西台、`metro_c1` PVS 仍未解。

## 6. 清理

- 删除 `maps/campaign/skyscraper_c2.prt`、`skyscraper_c2.log`（可再生成编译中间件）
- 删除临时探针 `maps/_r264_door_probe.bsp`、`maps/_r264_door_before.bsp`
- 游戏目录探针 BSP、NUT、CFG 已删除；无 `left4dead2/vbsp/vvis/vrad` 残留
- 改前备份保留：`D:\L4D2_Work\r264_skyscraper_c2_light_20261202-003751`
- 回收站：本轮开始 C 1,235 文件 / 343,867,844 B、D 606 文件 / 297,828,190 B；清理后复核 C 1,739 文件 / 474,010,206 B、D 642 文件 / 420,586,700 B；`Clear-RecycleBin C` 和 `D` 都在 30–60 秒内挂起后被停止，**不宣称已清空**。

## 7. 下一步

R265 建议做 `skyscraper_c2` 的 **BOT 承载体定位**：用 BSP 点测/NAV 面中心查 z412.281 是空调顶、上层沿还是其他 brush；确认后再决定“加 nav_blocker / 改 BOT 测试判定 / 回退 R259”。不要再先动视觉件。

若 R265 无法定位，则转 `maze_c2` 1/3 BOT 或 `maze_c3` 西台；R266 做发布卫生（7 图 NAV 头 + 6 图影子 BSP + wheat DCT），不编译。

## 8. 证据索引

- `reports/r264_door_audit.json`
- `reports/r264_light_patch.json`
- `reports/r264_skyscraper_c2_compile.log`
- `reports/r264_pak_dct.json`
- `reports/r264_nav_install.json`
- `reports/r264_formal_smoke.json`
- `reports/r264_skyscraper_c2_formal_smoke.png`
- `reports/r264_door_cam.json`
- `reports/r264_door_cam_console.log`
- `reports/r264_door_before.json`
- `reports/r264_skyscraper_c2_door_before.png`
- `reports/r264_skyscraper_c2_door_visual.png`
- `reports/r264_door_compare.png`
- `reports/r264_door_failed_f8.png`（失败机位，不作证据）
- `reports/r264_door_probe_bsp.json`
- `reports/r264_door_before_probe_bsp.json`
