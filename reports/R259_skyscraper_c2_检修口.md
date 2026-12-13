# R259 skyscraper_c2 检修口与主台连通

## 本轮结论

R259 把挡在 area 283 与 R251 屋顶检修台之间的建筑外墙 brush 2090 拆开，做成一个 111 宽、104 净高的检修口，并补了一段 33 宽、111 深的混凝土上步。正式 VMF 已重编译，正式 BSP、正式 NAV 已安装到游戏；BOT 从 area 283 真实地面起步，3/3 上到 z400 主台。

一句话结论：**物理门洞 + 引擎自动 NAV + 手工 z400 主台面，第一次让 3 个 BOT 从地面全部走上主台。**

## 改动内容

- 原墙：world brush `2090`，bbox `x -3045.4..-3029.4 / y -460.8..-60.8 / z352..544`。
- 检修口：`y -335..-224`、`z376..480`，宽 `111`、净高 `104`。这覆盖主台东缘，不再是 48 宽、只能碰到北踏步一小段的小门。
- 墙体拆成 4 段 world brush：北段、南段、门楣、门槛，保留 world 密封。
- 上步：`R259_DOOR_STEP` func_detail，`x -3055..-3022 / y -335..-224 / z376..388`；顶面 z388，与北踏步同高。
- VMF：`5,431,483 B / 39E44EED80B732A23E7CC2E78AB90FA352D448313FAD0F516EA71B1A21C76683`。
- solid 计数 `2,563`，func_detail `38`。

## 编译与安装

- 编译：VBSP + VVIS fast + VRAD HDR final，耗时约 1 分 21 秒；编译后 BSP `29,100,772 B / 0986BD0B...`。
- DCT/VMT 回填：从 R258 正式 BSP 补回 `stringtable_dictionary.dct` 与 `materials/coord2map/city_asphalt_c3.vmt`；最终 BSP `30,679,117 B / 1C871EE4C7260CA82F546AA762611601DFF741A4B2912630BBC2148FADBA0F5D`。
- 实体：`1,153` 个；静态道具 `668`；动态道具 `805`。func_detail 在编译时并入 world，所以实体数没有增加。
- 正式 BSP、正式 NAV 均已安装到 `left4dead2/maps`；工程 `maps/campaign` 的 BSP/NAV 同哈希。
- 改动前正式文件备份：`D:\L4D2_Work\r259_formal_install_20261201-202312`。

## NAV 与 BOT

### 自动 NAV

新实体几何下运行一次 `nav_generate`，得到 `3,593,730 B / 9F648E7059659ED07EE25D6570D3AB1396F26E91895A359671002F7E0A35D7FE`。自动 NAV 已经包含 z388 踏步面 `id=3086`，并出现：

- `ground_to_step ok=true count=4`
- `step_low id=3086 c=-3087.5,-225,388.031`

这一步证明门洞和 z388 上步在物理上已经接通，之前手工 NAV 接不上的问题被实体几何解决了。

### 手工补主台面

`nav_generate` 仍未生成 z400 主台面，于是只导入一张与实体主台完全重合的 NAV 面：

- `id=10650`，`x -3141..-3055 / y -335..-236 / z400.031`
- 南侧连 `3086`

合并后候选 NAV `3,593,603 B / 180534D27A3CD51D257F3F57800D018CC440FF936244DEE891318D34889019DB`；正式 NAV 头部对齐到新 BSP 后：

- 正式 NAV `3,593,603 B / 30A9C800E5D7B94CBD43A61AF4153D0EDA760C38A1524EA243396B602E57F921`
- 头部 `30,679,117`，与新 BSP 完全对齐

最终 NAV 路径查询：

- `R257_NAVCOUNT n=3386`
- `ground_north id=283 c=-2887.5,-212.5,376.031`
- `step_low id=3086 c=-3087.5,-225,388.031`
- `deck_north/center/south id=10688 c=-3098,-285.5,400.031`
- `ground_to_step ok=true count=4`
- `ground_to_deck ok=true count=3`
- `step_to_deck ok=true count=1`
- `deck_control ok=true count=0`

### BOT 结果

BOT 仍从 area 283 真实地面 `(-2920,-210)`、`(-2950,-180)`、`(-2980,-200)` 起步，主机钉在 `(-3095,-315,400)`。释放后显式下发 `BOT_CMD_MOVE` 到 z400 主台中心：

- `bot_pass=true`
- `top_surface_pass=true`
- `bots_on_deck=3`
- `bots_on_top=3`
- BOT0 final `(-3116.19,-228.262,400.031)`，on_top 49 samples
- BOT1 final `(-3063.6,-277.969,400.031)`，on_top 49 samples
- BOT2 final `(-3097.33,-266.931,412.281)`，on_top 6 samples
- 三人 max_z 均为 `412.281`

注意：审计 JSON 的顶层 `pass=false`，原因不是 BOT 没上，而是 `nav_txt_ok=false`（`nav_analyze` 文本导出为 0 B）；控制台路径查询与 BOT 实体位置都证明 3/3 已经上台。这个口径必须保留，不能把顶层 `pass` 直接写成 true。

## 实拍

- 正式图 smoke：`r259_skyscraper_c2_formal_smoke.png`，1280×720，`1,523,245 B / F0CE7BD8...`；`loaded=true`、`bad=[]`。
- 门洞相机：`r259_skyscraper_c2_door_visual.png`，1280×720，`1,448,285 B / D6AABDFE...`；脚本打印 `R259_CAM_POS x=-2900 y=-230 z=376`，画面里砖墙已开出大检修口。
- 门洞相机探针由正式 BSP `30,679,117 B / 1C87...` 复制，只追加 `logic_script` 相机实体，不重编译几何；探针 `30,592,443 B / FABDBEB9...`。因此画面中的墙、洞口、上步与正式 BSP 同一份几何。
- BOT 30 秒：`r259_deck_bot_30s.png`，1280×720，`1,319,417 B / 1541BCF6...`。
- BOT 75 秒：`r259_deck_bot_75s.png`，1280×720，`1,344,505 B / 3E2E824F...`。
- 门洞实拍只能证明开口存在，**不能证明上步在画面里“好看”**：开口内侧偏暗，z388 上步在画面里不明显。这是 R260 的视觉收口点，不是本轮物理失败。

## 风险与未完成

- 111 宽开口是按“必须让玩家/BOT 过墙”倒推出来的，视觉上像整段外墙被切掉；需要补门框、卷帘/双开门或检修口警示框，避免像缺失墙面。
- 开口内侧没有新增照明，z388 上步在实拍里太暗；R260 可加一盏低强度 roof service light 或给上步换更亮的混凝土材质。
- `nav_generate` 的 `step_low id=3086` 只报一个中心 `y=-225`；门洞 111 宽、上步 111 深，NAV 面是否覆盖整个上步仍建议下一轮用 `nav_show_area_info`/面中心枚举再核。
- `nav_merge_mesh` 仍会带出 `10649 (0,0,0)` 退化面，本轮未清理；不影响 BOT，但正式 NAV 里仍有冗余。
- 顶层 BOT 审计 `pass=false` 是 `nav_txt_ok=false` 的 harness 口径；不能写成“完整 pass”。
- R262 前仍需一次全图巡检；R247 只读巡检仍是 `89/90`，不能写 `90/90`。

## 下一轮建议

R260 优先做 `skyscraper_c2` 检修口的视觉收口：给 111 宽开口加非实体门框/卷帘导轨/警示条，并补一盏低强度检修灯，让 z388 上步在门洞里可见。物理连通与 BOT 已经通过，不再继续在 NAV 层打补丁。

## 证据

- `reports/r259_cut_wall_step.json`
- `reports/r259_skyscraper_c2_compile.log`
- `reports/r259_bsp_entity_audit.json`
- `reports/r259_pak_dct.json`
- `reports/r259_door_navgen_audit.json`
- `reports/r259_deck_merge_audit.json`
- `reports/r259_deck_bot_audit.json`
- `reports/r259_deck_bot_console.log`
- `reports/r259_formal_smoke.json`
- `reports/r259_door_cam.json`
- `reports/r259_door_cam_console.log`
- 正式文件哈希见上文；备份见 `D:\L4D2_Work\r259_formal_install_20261201-202312`。

## 信心指数

- 物理门洞/上步：8/10。VMF、编译、BSP 实体、实拍都有硬证据；开口偏大偏暗是已知视觉缺陷。
- NAV 连通：9/10。自动 NAV 生成 z388，手工主台面路径 `ground→deck count=3`；`nav_txt` 空是导出问题。
- BOT 3/3 上台：8/10。三人实体位置和截图都在 z400 以上；顶层 `pass=false` 仅因 `nav_txt_ok=false`，口径已保留。
- 正式图可载入：8/10。`loaded=true`、`bad=[]`，BSP/NAV 头部对齐；尚未做长时间玩法回归。
- 综合：8/10。
