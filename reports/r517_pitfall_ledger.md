# r517 踩坑总账（唯一权威版）

更新：2026-12-13 17:55
适用：L4D2 随机地图生成器全部工作线（编译 / 进图 / NAV / 光照 / 美术 / 机位 / 自动化 / 留存）
定位：本文件是"哪些坑已经踩过、根因是什么、防呆装在哪"的唯一权威。与旧文档冲突时以本文件为准。

---

## 一、铁律十二条（违反必返工）

1. 编译三件套必须全跑：vbsp → vvis → vrad。只跑 vbsp 的地图没有光照，任何"光好不好看"的判读都无效。
2. 产物落地只有一条路：`left4dead2\maps\`。`-homedir` 改的是 cfg 与存档，不改地图搜索路径。
3. 每次验收先取 `console.log` 行数基线，只看基线之后的行。日志是跨会话累积的，不是每局重写。
4. "跑通了"要三证：日志有标记、目录有文件、Steam 截图库新增为 0。少一证即未跑通。
5. 继电器连线里，目标一侧的输入名是 `Trigger`；`OnTrigger` 是输出名。写错即全链静默，且日志里一点痕迹都没有。
6. 命令通道先验一条 `echo`，再挂业务命令。通道不通时不要怀疑业务逻辑。
7. 进图前必查 leak。实体 origin 落在密封体积外，同样触发 `**** leaked ****`，与几何是否封住无关。
8. 可见面不许用 `TOOLS/TOOLSNODRAW`。顶棚六面 NODRAW 就是"天是黑的"的根因。
9. 关门要四件齐全：框刷、铰链 origin、板在框内、字段补齐。`prop_door_rotating` 计数为 0 时看到的"门"只是洞。
10. 同一时刻只许一个 vbsp、一个 vrad、一个游戏进程。并发写同一份 VMF 会互相覆盖，谁的修改都不算数。
11. 删除一律走回收站。11 MB 的 tga 是源片，jpg 才是交付物。
12. 质量优先，不许分期验收。技术分歧由主代理裁定，不逐项请示。

---

## 二、坑账（按层面）

### A. 编译与产物落地

A1 · 只跑 vbsp 就判光
现象：图里平光、无阴影、无明暗梯度，一度被当成"参数没调好"。
根因：只执行了 vbsp，BSP 里没有烘焙光照数据，引擎退化成近似均匀的环境光。
修法：vbsp → vvis → vrad 三件套；验收读 vrad 日志，必须同时满足 `HDR lightdata` > 0 且 `hdr faces` > 0。
证据：`D:\L4D2_Work\_r517\light_test\vrad_legH.log`；BSP 体积 196,868 B → 617,272 B。

A2 · vrad 参数位置写反，被误判成"不支持"
现象：加 `-both` 或 `-hdr` 一律 `EXIT=1` 并打印用法，一度结论是"这版 vrad 没有 HDR 开关"。
根因：vrad 用法是 `vrad [options] bspfile`，**bsp 必须是最后一个参数**。把 bsp 写在开关前面，开关被当成多余参数，直接打回用法。
修法：`vrad -game <mod> -both <bsp>`。修正后一次成功，HDR lightdata 171,720 B。
证据：同日志 `HDR worldlights 6/8192`、`hdr faces 273/65536`。

A3 · BSP 没进 maps，白改三小时
现象：VMF 改了、编译 rc=0，进游戏毫无变化，日志里连探针 echo 都没有。
根因：把 BSP 复制到了 `homedir\left4dead2\maps\`。这个目录游戏根本不读，只读 `steamapps\common\Left 4 Dead 2\left4dead2\maps\`。
实况：安装目录那份还是 17:17 的旧构建 150,804 B；homedir 那份是 17:26 的新构建 138,908 B；游戏加载的日志里没有本轮新增探针。
修法：BSP 一律覆盖安装目录；homedir 只保留 cfg。落地后做哈希比对，源 BSP 与 maps 内 BSP 必须一致。
证据：三份 BSP 体积/时间对照记录见本节；`console.log` 中 `H_AUTO_PING` 命中 0。

A4 · PowerShell 调用 vbsp 报假错
现象：`Unable to find gameinfo.txt`，看着像 -game 路径错。
根因：`Start-Process` 传含空格的路径不加引号，`Left 4 Dead 2` 被拆成多个参数，vbsp 拿到的 game 路径被截断。
修法：用调用运算符直传：`& $vbsp -game $game $vmf`。补：`compile_vbsp.ps1` 里的 Start-Process 写法必须改掉。
证据：`vbsp_legH.log` vs `vbsp_legH2.log`。

A5 · 实体跑到密封盒外引发 leak
现象：`**** leaked ****`，但肉眼看几何是封住的。
根因：`light_environment` 在 z=3648、`env_tonemap_controller` 在 z=3968、另一盏 `light` 在 x=14620，全在天花板（z 上限 420）之外。leak 判定看的是实体 origin 在不在世界内。
修法：所有功能实体 origin 必须落在密封体积内；本次把两者挪到 z=380 后 leak 消失。
证据：`vbsp_verify.log`（LEAK=False / ERROR=0 / WARN=0）。

A6 · 顶棚六面 NODRAW
现象：旧图顶上是黑底白线怪纹。
根因：顶棚 solid 六面全发 `TOOLS/TOOLSNODRAW`，可见面没有材质。
修法：室内盒顶棚必须发实体材质面；生成器发牌路径加断言：可见面不得出现六面全 NODRAW 的块。
证据：`reports\r517_defect_register.md` D4；`observe\saferoom_door\door_nodraw_check.json`。

A7 · 并发重建互相覆盖
现象：17:26 我改的 VMF 在 17:30 变成另一份 73,624 B 的版本，我加的探针消失；同一目录前后出现 138,908 / 183,040 两份 BSP。
根因：光测试场同时有两条构建线在写同一个 VMF、同一个 BSP 路径。
修法：单实例闸门扩到编辑器侧——同一 VMF 只许一条构建线；构建前写 `_runs\<runid>\status.json` 占位，结束释放。

### B. 运行与命令通道

B1 · `sv_cheats` 被 MP 判定拦死
现象：`fog_start` / `fog_end` / `fog_color` / `r_farz` / `nav_*` 一律 "in multiplayer, unless the server has sv_cheats set to 1"，一度怀疑命令名写错。
根因：启动即被判定 `mode MP`，`sv_cheats` 在建局后被重置；写在 autoexec 里等于没写。
修法：启动参数按顺序给 `+sv_lan 1` `+sv_cheats 1` `+map <map>`。实测拒绝条目从 20 条降到 2 条，fog 真正生效。
证据：`console.log` 本轮新增段（基线 1300 行之后）统计 `Can't use cheat = 2`。

B2 · 把 autoexec 当开关
现象：`homedir\cfg\autoexec.cfg` 里明明写了 `sv_cheats 1`，nav 命令照样被拒。
根因：autoexec 执行时机在建局判定之前，MP 判定会覆盖它。
修法：同上，走启动参数，不靠 autoexec。

B3 · 通道没验就挂业务
现象：截图链一条标记都没有，先怀疑相机、FOV、路径。
根因：链路第一步就断，后面全静默。
修法：任何链先挂一条 `echo` 探针（如 `H_AUTO_PING`），确认进日志再挂 `screenshot`。
本次教训：探针没出现，真正原因是 A3（BSP 没进 maps），不是通道坏。

B4 · 继电器输入名写成输出名
现象：12 个 relay 全部无反应，`console.log` 干净得像没执行。
根因：连线写成 `h0,OnTrigger,,25,-1`。`OnTrigger` 是输出名；目标实体上要调的输入叫 `Trigger`。
修法：目标侧一律 `,Trigger,`；输出侧保持 `OnTrigger`。今日 VMF 19 处已改，后续并发构建版已 49 处。
证据：`D:\L4D2_Work\_r517\light_test\r517_legH_light.vmf` 计数 `,OnTrigger,,` = 0。

B5 · 不存在的命令混在链里
现象：日志 9 条 `Unknown command: mat_screenshot`。
根因：L4D2 没有 `mat_screenshot`。写 jpg 的是 `jpeg`，而 `jpeg` 依赖前一条 `screenshot` 产出的 tga。
修法：链路固定为 `screenshot`（出 tga）→ 延时 1 秒 → `jpeg`（出 jpg）。无效命令一律删，不留"看着像能用"的。

B6 · HUD 关不住
现象：有的图有血条，有的没有，同一份 VMF。
根因：`hidehud 4` 放在 `OnMapSpawn` 阶段设，进图后被重置。
修法：关 HUD 要放在第一次快门之前，并且每张图重进后重设；验收看图上有没有血条，不看日志有没有执行。

B7 · 单边证据误判
现象：曾用"日志里有写文件行"就当拍完，实际目录空；也出现反过来只有文件没有标记。
根因：验收只看一边。
修法：三证齐全（标记 / 文件 / Steam 库新增 0）。

### C. 日志与证据

C1 · 日志是累积的
现象：本轮日志里出现上一轮 `r517_p0_bypass` 的 `P0_B_PING`，一度当成"本轮探针生效"。
根因：`console.log` 跨会话追加，不截断。
修法：启动前记行数基线，读日志先 Skip(基线-1)。

C2 · 空目录 + 零标记 = 链没启动
现象：`screenshots` 目录为空，曾经去找"是不是路径改了"。
根因：链从未触发。
修法：零标记优先查链，不查路径。

C3 · 报告数字不落证据
现象：完成度报告里两处账实不符：`r517_learning_ledger.md` 行 6 仍写 42 B 事故"恢复中"；`r517_criteria.json` 并行上限仍是 4。
根因：回执只发不回写。
修法：数字后面直接跟路径；判据源改动当天回写，不回写视为未完成。

C4 · 结论作废靠"记得"
修法：作废结论不删，加 `[作废 日期]` 前缀移附录；判据只认 `reports\r517_criteria.json`。

### D. 几何与美术

D1 · 门是洞不是门
现象：门板斜躺在地、下沿插地、绕不在门边的轴倾斜，碰撞还在。
根因：`prop_door_rotating` 计数 = 0，两处"门"只是墙洞。
修法：四件齐全（框刷 / 铰链 origin / 板在框内 / 字段补齐）；验收开态、关态、门槛近景各一张。
证据：`reports\r517_saferoom_door_audit.md`、`r517_defect_register.md` D1。

D2 · 平光的真根因
现象：全屋无方向、无影子。
根因两条叠加：没有 vrad（A1）；`_ambient` 148 是 `_light` 85 的 1.7 倍，环境光压过太阳。
修法：先烘 vrad，再压 ambient 到太阳一半以下；判读用同机位对比图。
证据：VMF `light_environment` `_light "86 101 148 85"` / `_ambient "81 94 134 148"`。

D3 · 贴图重复与接缝
现象：墙面竖条纹、地面 2×2 网格一眼假。
根因：纯平铺，无脏污层、无接缝处理。
修法：脏污三件套 + 标识系统 + 接缝避让；不许靠雾遮。
证据：`reports\r517_material_style_spec.md`。

D4 · 天空修法没沿用
现象：顶上是白色块状坏天空。
根因：用了 2D 天空墙。2026-10-25 已实锤：2D 天空墙在 L4D2 渲染成白色块。
修法：3D 天空盒，`sky_camera` scale 0.0625 放密封壳外 +2048，密封壳用 `tools/toolsskybox` hollow -16、边长 2048。
证据：`mem://task/59684923595350530`；本次 VMF `sky_camera` 已从 0 变 1。

D5 · macro 机位拍进墙里
现象：近距图全是灰竖条纹，看不出材质。
根因：相机离面太近或穿进刷子。
修法：macro 距面 ≥ 64u，朝向取该点法线反向；每图至少 2 格 ≤ 64u 贴面，但不许穿模。
证据：`r517_legh_light0005.jpg`（废片）。

### E. NAV

E1 · `+exec` 里 `wait` 是 no-op
现象：`wait 20` 与 `wait 1200` 同在约 6 秒出现，cfg 在地图与 NAV 载入前排空。
根因：该通道不支持等待。
修法：双实例并行 navgen 判死，不再投。

E2 · 命令被 cheat 拦时先修通道
现象：五条 nav 命令全拒。
修法：先解 B1，再谈 nav 逻辑。

E3 · 42 B 空网事故
根因：落盘时选中集为空仍写盘。
修法：落盘前守 `afterAreas > 0` 且不少于"保存前减选中数"；注意 `Select-String` 会把 cfg 头注释计入选中数（曾 404→403）。
证据：`tool\nav_generate_map.ps1` 863–905。

E4 · 旧"15 图连通率"作废
现状口径：可用 6 / 空网 42 B 1（`island_c1`）/ 缺失 8 / 备选 8（不参与判定）。
证据：`reports\r517_nav_inventory_15.md`。

E5 · bands 缺源不是丢文件
根因：`relief` 功能没启用（`relief_tokens={}`、`weapon_autoshotgun_spawn=0`、audit 无 relief/seed/route 字段）。
修法：先启用 relief，再谈补数据。

### F. 资产

F1 · SMD 顶点序
现象：严格解析器拒收我们导出的模型。
根因：自研写入器是 `pos→UV→normal`；官方与 srctools 是 `pos→normal→UV`。studiomdl 容忍，别的工具不容忍。
修法：已改；`tool\r517_smd_writer.py` 头注释写死单位与顺序。

F2 · `.phy` 与 SMD 必须同批
根因：分开编译时碰撞代理不落地。
现状：九变体一次过（rc=0 / errors=0），三族 `.phy` 已进 `assets\models\vegetation\`；仍属"已编译、未实机目视"。

F3 · Blender 插件层不投
结论：BleST / SourceOps / SourceIO 对 5.3 零证据，MCP 需 GUI 常驻。走自研写入器。

### G. 输入与自动化

G1 · 键控路线废弃
`WScript.SendKeys` 三轮零回显；改 `SendInput` 后焦点成立（hwnd 4457772），但每次返回 0、`GetLastError=87`，扫描码与虚拟键同结果。判定为 `INPUT` 结构封送问题，不再投入。
证据：`reports\r517_c32_p02_engine_receipt_v3.md`。

G2 · 单实例闸门
起进程前查 `left4dead2` 进程与 27015/27005 端口，任一不干净不许起；禁 `taskkill` 硬杀。

G3 · 退出三级降级
`quit` → `Stop-Process` 不带 `-Force` 等 15 s → `-Force` 后必须清端口（30 s 重查）＋清本次 run 临时锁＋写 `run.json force_kill`。`PORT_STUCK` 是唯一允许停下等人的状态；每天 `force_kill` 超 3 次视为启动方式有系统问题。

### H. 环境污染（2026-12-13 新增）

H1 · 截图被 Steam 镜像
现象：Steam 截图库里出现 55 张、43 MB，文件名形如 `2026121317xxxx_1.jpg`，与游戏目录 jpg 一一对应。
根因：`screenshot` 走引擎截屏，Steam 截屏钩子会再存一份到 `userdata\<id>\760\remote\550\screenshots`，没有 cvar 能关。
修法：每轮拍完立刻搬走（`tool\r519_shotretain.ps1`），并把"Steam 库新增 = 0"作为拍摄 PASS 条件。根治开关是 Steam 属性页的"启用 Steam 叠加界面"，但默认不动用户账号设置。
证据：`remotecache.vdf` 无 screenshot 条目 → 未上云，不占云配额。

H2 · tga 源片吃空间
一张 11 MB，一轮 9 张近 100 MB。修法：jpg 转完即把 tga 送回收站（今日 27 张 / 284.8 MB）。

H3 · 热目录 500 张上限
只约束 `D:\L4D2_Work\_r517\observe\shots\`；拼版包放 `observe\sheets\`，不计入。超限按最旧优先送回收站，优先级：拼版 > macro 单张 > 必检点 > wide > mid。

### I. 报告与流程

I1 · "测试完成"三证（见铁律 4）。
I2 · 数字必须带证据路径；判据改动当天回写 `criteria.json`。
I3 · 不做没有量具的验收：机位体系是量具，跑不起来就等于没验收。

---

## 三、已作废，不要重开

- "双实例并行 navgen 可行"：`wait` no-op，作废。
- "键控能救"：SendKeys 零回显、SendInput err87，作废。
- "Blender 第三方插件层"：无证据，作废。
- "NAV 体积异常 / PLAYER_START 缺失是缺陷 / 区面积四套数 / extents 崩溃未解 / 坐标超界是顶点问题"：全部撤回。
- "2D 天空墙可用"：已实锤坏，作废。
- "vrad 不支持 HDR"：参数位置错导致的误判，作废（见 A2）。
- "把 BSP 放 homedir 就能生效"：作废（见 A3）。
- "15 图连通率"旧数字：作废，改按 E4 口径。

---

## 四、可机检清单（`tool\r520_preflight.ps1`）

编译 6 问
1. 是否只有 1 个 vbsp / vrad 在跑。
2. vbsp 日志 `leaked` 是否为 False。
3. vrad 日志 `hdr faces` 与 `HDR lightdata` 是否都 > 0。
4. 源 BSP 与 `left4dead2\maps\` 内 BSP 哈希是否一致。
5. VMF 里 `,OnTrigger,,` 是否为 0。
6. VMF 里 `prop_door_rotating` 是否 > 0、`sky_camera` 是否 ≥ 1。

进图 8 问
1. 27015/27005 是否空闲。
2. 启动参数是否含 `+sv_lan 1` 与 `+sv_cheats 1`，且 `+map` 在最后。
3. 已记 `console.log` 行数基线。
4. Steam 截图库是否为 0。
5. 游戏目录 tga 是否为 0。
6. 探针 echo 是否预期可见。
7. `hidehud` 是否在首快门前执行。
8. 本轮 run 目录与 status.json 是否建好。

拍摄 6 问
1. 相机是 `point_viewcontrol`，不是 setpos。
2. 每点 6 向，前/后/左/右/上/下齐全。
3. 远/近/细三档距离达标（≥1024u / 256–1024u / ≤256u）。
4. macro ≥ 64u 不穿模。
5. jpg 命名带 cam_id + tier + 方向。
6. 拍完 Steam 库回 0、tga 回 0。

---

## 五、当前真实状态（截至 17:55）

- 截图链：已跑通三轮，标记 `H_ORIG_B/E`、`H_A_B/E`、`H_B_B/E`、`H_DONE` 齐全，9 张 jpg/轮。
- 光照：vrad 已能出 HDR（171,720 B），地面与顶棚出现真实明暗梯度。
- 已定案：墙面纯红 = 纹理轴退化（见 A8），已修，警告 1015→0，实拍砖墙正常。
- 未解决：HUD 仍时有时无（B6）。
- 未解决：`sv_cheats` 剩余 2 条拒绝（`nav_show_area_info`、`rr_thenany_score_slop`），不影响当前光档。
- 首图 `r517_rp5_first_takeover` 仍未 PASS：主连通 87.32%（<95%）、CHECKPOINT 0.0084%（<0.1%）。

---

## 六、仍未解，别当已解

1. ~~墙面纯红~~ 已定案并修复（A8），不再挂在这里。
2. CHECKPOINT 覆盖率 0.1–5% 是按区数还是按面积，口径未统一。
3. 8 张缺失 NAV 未补；CHECKPOINT 三方案未上机比较。
4. `relief` 启用后 bands 是否可复现，未验。
5. 门四件在生成器里落地后，`prop_door_rotating` 的开合方向与门槛碰撞未验。

## 三十一、r523/r524 新坑（2026-12-13/14，通宵批次实录）

1. **VMF 带 UTF-8 BOM → vbsp 卡死在 `Loading ...vmf`**（实测 4 分钟 100% CPU 无进展、不报错）。根因：`Set-Content -Encoding utf8`（PS5.1）会写 BOM。防呆：一律 `[IO.File]::WriteAllText($p,$t,[Text.UTF8Encoding]::new($false))`，build 后再剥一次 BOM。
2. **抓图黑帧采样越界 → 全站 failed 且不落 PNG**。8×8 采样在 `ix/iy=7` 时 `x/y` 正好等于 `Width/Height`，`GetPixel` 抛错。防呆：采样坐标钳制到 `Width-1/Height-1`，`failed` 必须带平均亮度 reason。
3. **`point_viewcontrol`（HL2 类）在 L4D2 不接管视角**：L4D2 FGD 只收录 `point_viewcontrol_multiplayer`(L92)/`point_viewcontrol_survivor`(L112)/`point_deathfall_camera`(L130)。且 `logic_auto OnMapSpawn` 的 activator 是 NULL（玩家未生成），`logic_relay` 只透传 activator 不造人，故链尾 `Enable` 无人可接管。正解：`point_viewcontrol_multiplayer`（Enable 默认接管全员）或 `point_viewcontrol_survivor` + 玩家 activator。证据：`legO_learn\r524_learn_cam_nav.md`。
4. **trigger brush 三点缠绕错 → `bmodel 1 has no head node (class 'trigger_once')` + leak/huge brush 警告**。`(p2−p1)×(p3−p1)` 必须指向外法向，否则 vbsp 拿到反向/退化平面。定点机位干脆不要 trigger，用 multiplayer 版直接 Enable。
5. **`capture_log.jsonl` 首行 BOM**（`Add-Content` 造成）→ 解析必须用 `utf-8-sig`。
6. **`navhook_timer` 不关 → `nav_generate` 无限重跑**：引擎重载地图后实体状态重置、定时器重跑，每 25s 再刷一次，抢编译/启动槽位。识别引擎自报 `Navigation map '<map>.nav'` 即收工杀进程（chain5 全链约 50s）。
7. **UV 90° 旋转必须 `U'=V、V'=−U`**；写成 `U'=V、V'=U` 会镜像贴图（手性翻转）。`plane`/`lightmapscale`/`rotation` 显示字段一律不动。证据：`legO_learn\r524_learn_geo_mat.md`，chain6 复核 9/9。
8. **`func_nav_blocker` 不能挡 nav 生成**：只按 AABB 在运行时拦 bot 穿越已有区，不删 .nav、不阻止 flood-fill 采样。要"不出 nav"必须封路上行路径重生成，或 `nav_delete`+`nav_save`。证据：`reports\r524_learn_blockers.md` 卡点三。
