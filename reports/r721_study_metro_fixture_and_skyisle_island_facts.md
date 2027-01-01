# R721 只读学习线报告：metro 守点机关实机探针夹具设计 & skyisle / island_c1 静态事实

- 轮次：R721 自动巡航「只读学习线」（门禁锁 token `16b347e97d0a`，本轮不启动游戏、不编译、不改 `repo/`、`autopilot/`、`final_packages/`）。
- 产物目录：`D:\L4D2_Work\_r721_study\`；本报告所有数字均带验证来源（`sources.json` 的 `Sxx` 行号引文 / `Exx` 证据摘录，或 `evidence\*.json`）。
- 生成日期：2027-01-01。
- 本轮新写/更新的工具与证据（全部在本目录内）：
  - `tools\r721_pkg_entities.py` → `evidence\entities_scan_r721.json`（9 包 28 图实体普查，含 skyisle / island 事实）
  - `tools\r721_metro_fixture_audit.py` → `evidence\metro_fixture_audit.json`（metro c1/c2/c3 守点机关 + NAV + 69 盒 + 补给候选静态核对）
  - `tools\r721_island_panic_bbox.py` → `evidence\island_panic_bbox.json`（island c1/c2/c3 最终 BSP lump14 `dmodel` 触发盒包围盒）
  - `tools\r721_sources.py` → `sources.json`（43 条行号引文、29 个文件 SHA256、10 组证据摘录）
  - 另有 `evidence\metro_vpk_scripts.json`（metro 正式包脚本与 R720/R721 脚本哈希对比）、`evidence\git_state_r721.json`（R721 工作区状态）、`evidence\skyisle_vpk_summary.json`（skyisle 包 28 条目/脚本哈希）

---

## 0. 结论速览（先看这 6 条）

1. **metro 正式包内的脚本 = R720 快照逐字节一致**：`final_packages\metro_campaign.vpk` 的 `scripts/vscripts/metro_gameplay.nut` 为 18,630 B、SHA256 `844fe3ba745276e9bf9f63943b36dfe1f94102232ef7620c1d85a9289ed8d21e`，与 `_r720_work\candidate_scripts\metro_gameplay.nut` 完全相同；当前 `repo\tool\vscripts\metro_gameplay.nut` 是未提交的 R721 版（19,314 B、`7675d3bf…`，多 `r721_fix=1` 与一次性 fallback 日志、ACTIVE/RESET 清零 `R719_SAFE_SINCE`）。实机探针要先覆盖与正式包一致的 R720 版脚本，再按需用 R721 版复测（`E02`、`S12`–`S15`）。
2. **metro c1/c2/c3 守点区与 0x40 盒完全隔离**：守点区中心到最近 0x40 盒的 x/y 距离分别为 **3456.6 / 4065.6 / 3259.8u**；把 4 名幸存者钉在守点区内时全员既不进任何 0x40 盒、也一直留在区里，R719 安全闸的两波节流不会压波（`E04`、`S10`）。
3. **正式包 metro 三图在奖励半径 160u 内本来就没有任何「非模板」补给**（模板成员 `metro_mech_reward_1..4` 属 `point_template`，运行时基线实测为 0）；要让方案 B 的 `base_reward>0`，必须在探针 BSP 副本额外注入 ≥1 个落在半径内的补给实体（本报告给出三图精确坐标，`E04`、`S17`）。
4. **skyisle 三图正式包仍缺 `info_director.targetname`**：`skyisle_c1/c2/c3` 的 `info_director` 均为 `origin 0 0 608`、`targetname=None`；但 **R721 工作区已经把 `gen_skyisle.mjs` 改好**（L478 加 `targetname: "director"`，尚未提交，也尚未重编/重打包），HEAD 版本 L476 仍无 `targetname`（`E01`、`E03`、`S26`、`S34`）。skyisle 三图 `trigger_finale=0`，因此两波失效的表现只是「该放的尸潮没放」，不会触发 0x40 空刷怪集。
5. **island_c1 的 `city_manual_panic` 不在出生点，而在市中心/守点锚点一带**：最终 BSP `trigger_once`（model `*107`）包围盒是 x/y `[-420, 420]`、z `[627.01, 887.01]`；`info_player_start (-2407.81, -1558.72, 419.62)` 在盒外，而 `outdoor_mech_zone (2.77, -45.58, 772.14)` 在盒内（`E05`）。R719 报告里「起点原生」的措辞不准确，应更正为「市中心/守点锚点原生手动尸潮盒」。
6. **`repo\8\island_c1\island_c1.vmf` 是过期的生成中间物**：其 `city_manual_panic` 平面 z 为 696.96..956.96，与最终包 BSP 的 627.01..887.01 相差约 69.95u；`info_director`、`info_player_start`、mob 坐标也全部与最终 BSP 不一致。最终事实一律以 `island_panic_bbox.json`（BSP lump14）为准，VMF 只用于追溯生成器来源（`E05`、`S35`–`S39`）。

---

## 1. 主题一：metro 守点机关实机探针夹具设计

### 1.1 静态基线（已核对，可直接当夹具坐标依据）

#### 1.1.1 三关守点核心数据（来源：`evidence\metro_fixture_audit.json` → `E04`；坐标来源 `S16`、`S17`）

| 关卡 | `metro_mech_zone` origin（=玩家守点原点高度） | `floor_z = zone.z-36` | 守点区 x 范围（±120） | 守点区 y 范围（±110） | 玩家 z 判定窗（floor+36±70） | NAV 区数 | NAV 头 `bsp_size` 与 BSP 一致 |
|---|---|---|---|---|---|---|---|
| metro_c1 | `276.63, 1524.56, -508.0` | -544.0 | `[156.63, 396.63]` | `[1414.56, 1634.56]` | `[-578, -438]` | 1635 | 是 |
| metro_c2 | `-388.93, 1664.43, -508.0` | -544.0 | `[-508.93, -268.93]` | `[1554.43, 1774.43]` | `[-578, -438]` | 1576 | 是 |
| metro_c3 | `1258.78, -44.66, -508.0` | -544.0 | `[1138.78, 1378.78]` | `[-154.66, 65.34]` | `[-578, -438]` | 1773 | 是 |

- 生成器公式 `mechX = hx-HW+round((HW-K(506))/2)`、`mechY = hy-K(230)`、`mechZ = z2`，`metro_mech_zone.origin = mechZ+36`（`S16`，metro.mjs L2924–2928）；三关 floor 均为 -544.0，zone origin z 均为 -508.0，与生成器公式闭合。
- 守点区判定代码：`x∈BX±120`、`y∈BY±110`、`z∈(FLOOR_Z+36)±70`（`S01`、`S03`）。
- 奖励模板 4 件实测偏移与生成器逐项一致：`weapon_rifle dx=-72`、`weapon_ammo_spawn dx=-24`、`weapon_first_aid_kit_spawn dx=+24`、`weapon_molotov_spawn dx=+72`，`dy=0`、`dz=-28`（即 z=-536=floor+8）；`point_template metro_mech_reward_tpl`、`env_entity_maker metro_mech_maker`、`logic_script metro_mech_script`（vscripts=`metro_gameplay`）都在 `zone.z-4=-512`（`E04`、`S17`）。三个 spawner 的键为 `spawnflags=2, count=1`（`E04`、`S17`）。
- 奖励计数函数 `R661_CountReward` 的 6 个类名：`weapon_rifle / weapon_ammo_spawn / weapon_first_aid_kit_spawn / weapon_molotov_spawn / weapon_molotov / weapon_first_aid_kit`，条件 `dx²+dy²≤160²` 且 `z∈[floor-40, floor+120]`（`S04`）。
- **既有补给基线核对**：三关在半径 160/z 带内都只能找到 4 个模板成员 `metro_mech_reward_1..4`（它们由 `point_template` 持有，开图不在世界实体表内，正式运行基线为 0）；**除模板外既有补给数 = 0**（`E04` 的 `preexisting_other_count`）。

#### 1.1.2 与其他实体的关系

- `trigger_finale` 只在 `metro_c3` 存在 1 个（`c1/c2=0`）；metro 脚本内 69 个 0x40 守护盒坐标范围 x 3500–4950、y 1900–3475、z -767.97..-717.97（盒表见 metro_gameplay.nut L174–244，`S05`），距守点中心最近盒见上表（3456.6/4065.6/3259.8u）。
- 脚本对 `metro_mech_zone` 的引用只有 `Entities.FindByName(null,"metro_mech_zone")` 一处；`vscripts\*.nut` 与 `lib\mechanisms.mjs` 中没有其它脚本依赖这个实体名，因此探针副本里**改名 `targetname` 是安全的**（grep 结果：metro_gameplay.nut L305；`S07`）。

### 1.2 方案 A：无 `metro_mech_zone` 注入局（验证 10s 后 `DISABLED` 且不再刷帧）

**目标**：在 `metro_c1`（推荐；无 `trigger_finale`，与 DISABLED 路径解耦；c2/c3 同样有效）的**探针 BSP 副本**中让 `Entities.FindByName(null,"metro_mech_zone")` 返回 null，验证首帧等待 10s 后只打印一次 `state=DISABLED reason=missing_zone`，随后 `R661_MetroThink` 每 0.5s 空转但不再输出任何状态/波次/奖励行。

#### A-1 夹具注入步骤（复用 R720/R719 已验证的 srctools 范式）

> 注意：srctools 只装在 **Python 3.12（`py -3`，3.12.8）**；默认 `python` 3.13 无 srctools（本轮实地确认）。所有脚本应统一用 `py -3` 运行。

1. 从 `final_packages\metro_campaign.vpk` 取 `metro_c1.bsp/.nav` 到探针临时目录（只写本学习/后续探针工作目录，不动 final_packages）。
2. `BSP(tmp_bsp)` 打开；遍历 `bsp.ents.entities`，找 `classname=="info_target"` 且 `targetname=="metro_mech_zone"` 的实体，断言恰好 1 个；把 `ent["targetname"] = "metro_mech_zone_removed_r721"`（**改名而不是删除**：srctools 的实体键赋值 API 已在 R719 补丁脚本 L30–32 实测可用，删除实体的 API 未在本项目验证，不需要冒险）。`bsp.save()`。
3. 同一 BSP 追加探针 logic_script（见 A-2）；
4. 用 `node repo\tool\r512_nav_patch_bspsize.mjs --nav <原.nav> --bsp <改后.bsp> --out <patched.nav>` 对齐 NAV 头 `bsp_size`，断言返回 0 且 stdout 含 `NAV_PATCH_OK=1`（`S25`；R720 runner L92–97 同用法 `S21`）。
5. 覆写游戏 loose 目录的 `maps\metro_c1.bsp/.nav` 与 `scripts\vscripts\metro_probe_r721.nut`；把 `_r720_work\candidate_scripts\metro_gameplay.nut`（与正式包同字节，`E02`）复制为 loose `scripts\vscripts\metro_gameplay.nut`（旧文件按 R720 规则移入归档目录，不永久删除，`S23`）。
6. 按 R720 runner 启动参数起游戏：`left4dead2.exe -insecure +sv_lan 1 -console -game left4dead2 -windowed -w 1280 -h 720 -noborder -novid -condebug -nopause -nocef -nogameoverlay -dev +sv_cheats 1 +map metro_c1 coop`（`S24`）；启动前必须 `tasklist` 单实例闸门 + 读 console.log 确认无 SCRIPT ERROR/Sys_Error（`S22`）。

#### A-2 探针 nut 最小骨架（可复用 R720 模板风格）

- 沿用 R720 模板接口：`Msg` 前缀日志、`AddThinkToEnt(self,"Think")`、`Think` 阶段机、`SendToConsole("sv_cheats 1")` / `"nb_stop 1"`（可选，A 局不需要摆人）、`NavMesh.GetNavAreaCount()` 就绪判定（`S18`–`S20`）。
- A 局只需三件事：
  1. `OnPostSpawn`/首次 `Think` 打印 `[R721P] SCRIPT_START map=metro_c1`；
  2. 就绪后（`nav_count>50`）打印一次 `[R721P] ZONE_LOOKUP null=<0|1>`（`Entities.FindByName(null,"metro_mech_zone")==null` 应为 1）；
  3. 之后每 1.0s 打印一次 `[R721P] ALIVE t=<秒>`，持续到观测窗结束（建议总窗 ≥16s，覆盖 10s 超时 + 4–5s 静默观察），结束时打印 `[R721P] DONE window=16`。

#### A-3 判据（全部从 console.log / 探针日志解析）

| 编号 | 断言 | 依据 |
|---|---|---|
| A1 | 恰有 1 行 `[R661][METRO] script_loaded ... r720_survivor=1`（用 R721 脚本则尾部还有 `r721_fix=1`） | `S06`、`S12` |
| A2 | 恰有 1 行 `[R661][METRO] state=DISABLED reason=missing_zone`；其出现时刻相对 `script_loaded` 在 `[9.5, 12.0]s`（理论 10.0–10.15s + 装载/节拍抖动） | `S07`（L299–318）、`S12`（L295–310） |
| A3 | 0 行匹配以下任一：`state=IDLE`、`state=ACTIVE`、`state=DONE`、`wave=1 fired`、`wave=2 fired`、`state=RESET`、`reward_spawn_requested`、`state=IDLE ready=1` | `S07`、`S08`、`S10`、`S11` |
| A4 | `[R661][METRO]` 总行数在整个日志中 **恒为 2**（`script_loaded` + `DISABLED`）；在 DISABLED 之后到窗口结束期间不再增加；同时 `[R721P] ALIVE` 持续出现（证明游戏/脚本存活、不是进程卡死） | `S07` L317 返回 0.15、`S08` L349 返回 0.5（空转不打印） |
| A5 | `[R721P] ZONE_LOOKUP null=1`；全日志无 `SCRIPT ERROR`、无 `survivor_filter_fallback` 警告（正常路径 IsSurvivor 可用） | `S02`、`E02` |

**A 局风险与处置**：
- 若 console 出现 `SCRIPT ERROR` 或 `script_loaded` 缺失：先查 loose 脚本是否覆盖错版本/编码（R720 版无 `r721_fix=1`，R721 版有，断言需按覆盖版本放宽尾部字段）。
- 改名后的实体仍然存在（只是名字不同），不影响其他系统；如果未来改用删除，需要另证 srctools API。
- `R661_WAIT_START` 只在 `!R661_READY` 分支内计时，首帧 `OnPostSpawn` 后第一次 `Think` 才写起点；所以 A2 的时间下限按 `script_loaded` 起算并留 0.5s 容差。

### 1.3 方案 B：有既有补给的 zone 注入局（验证 DONE 奖励增量）

**目标**：在 `metro_c3`（推荐；`trigger_finale=1`，会真实执行 R719 0x40 闸代码路径，能同时证明「钉在守点区不压波」）的探针 BSP 副本里：
1. 注入 ≥1 个落在 `R661_CountReward` 半径 160 内、但不进守点区的静态补给实体，使 READY 帧打印 `base_reward=B≥1`；
2. 把 host+3 个 BOT 钉在守点区内 16s，触发两波 `ForcePanicEvent` 与 DONE；
3. 断言 `reward_entities=4 nearby_total=B+4 result=PASS`、两波在 `hold≈1/8` 正常放行、无 RESET/无空刷怪集报错。

#### B-1 让 READY 基线 > 0：预置补给注入

- 选定实体：`classname="weapon_first_aid_kit_spawn"`、`targetname="r721_base_kit_sp"`、`origin="1258.78 85.34 -536"`、`angles="0 0 0"`、`spawnflags="2"`、`count="1"`（键值与 metro 生成器 L2977–2983 的 spawner 完全同构，`S17`）。
- 依据（全部来自 `E04`）：
  - 距守点中心 xy 距离 = **130.0u** ≤ 160（计入半径）；
  - z = -536 = floor+8 ∈ [floor-40, floor+120]=[-584, -424]（计入高度带）；
  - 在守点区外（`dy=130 > 110`，不会与钉在区内的幸存者/奖励模板重叠；BOT 也不会站上去）；
  - 该点落在 NAV 区域 id=3（z=-543.97），有可走面，避免生成器刷怪报错；但**未做碰撞体静态检查**（见风险 R5）。
- 备用/兜底候选（同样从 `E04` 的 `presupply_nav_ok` 里选，都在半径 130/140/150/155 且区外）：
  - 首先可在同一候选点上换 `classname="weapon_ammo_spawn"`（同样不可拾取，计入 6 类名单）；
  - 若仍想双保险，可再注入一个 `weapon_first_aid_kit`（裸拾取物，计入名单，但有被 BOT 捡起/被导演清掉风险，见 R3）；
  - 或改用表 1 的其它半径候选（如 c3 的 `1388.78, -44.66, -536`，r=130、角度 0°、NAV 命中）。
- 在 BSP 里注入两个实体（补给 + 探针 logic_script），保存后同样用 `r512_nav_patch_bspsize.mjs` 对齐 NAV 头。srctools 注入 pattern：`Entity(bsp.ents, keys={...})` → `bsp.ents.add_ent(ent)` → `bsp.save()`（R720 runner L84–91，`S21`）。
- 预期 READY 行：`[R661][METRO] state=IDLE ready=1 center=1258.78,-44.66,-544 hold=16 base_reward=B guard_boxes=69`（B 应为 1；若导演在 READY 前已把该 spawner 触发成真实急救包，可能为 1 或 2，**判据一律读日志里的 B 值**，要求 B≥1）。
- **不要**试图用正式包原图满足 B>0：静态已证三图区外既有补给数=0（`E04`）。

#### B-2 幸存者站位（钉在守点区累计 hold ≥16s，并处理两波 0x40 闸）

metro_c3 站位（全部落在守点区 x`[1138.78,1378.78]`/y`[-154.66,65.34]`/z 窗 `[-578,-438]` 内，全部命中 NAV 区 172，且不在任何 0x40 盒）：

| 角色 | 坐标 (x, y, z) | 守点区校验 | NAV 区域 |
|---|---|---|---|
| host | `1258.78, -44.66, -508` | 区中心 | id 172 |
| bot0 | `1298.78, -44.66, -508` | dx=+40 | id 172 |
| bot1 | `1218.78, -44.66, -508` | dx=-40 | id 172 |
| bot2 | `1258.78, -4.66, -508` | dy=+40 | id 172 |

（c1/c2 同构站位见 `E04`：host 取各自 zone origin，bot 取 ±40；NAV 区分别 21/20。）

- 探针 `Think` 阶段 0（复用 R720 模板 L177–204，`S19`）：等 `NavMesh.GetNavAreaCount()>50 && host!=null && bots.length>=3` 后，`SendToConsole("sv_cheats 1")`、`director_no_bosses 1`、`director_no_specials 1`、`nb_stop 1`，记录 `[R721P] READY ...`，把 host/3 bot 直接 `SetOrigin` 到上表坐标并 `SetVelocity(0,0,0)`，打印 `[R721P] PIN_OK`。
- 之后每个 tick：`R720KeepAlive`（`SetHealth(100)`、`SetHealthBuffer(99)`，`S19` L161–168）防被尸潮打倒；`R720Hold(host, hostPos, 18.0)` 与 `R720Hold(bots[i], botPos[i], 45.0)`（容差拉回，`S18` L91–105）。
- 观测窗：自 `PIN_OK` 起 **28s**（R720 模板 L265–273 同款，`S20`），结束时打印 `[R721P] DONE window=28`。
- **0x40 闸处理与预期时序**（`S10`、`S14`）：
  - metro_c3 有 `trigger_finale=1`，所以 `R719_AllSurvivorsOutsideDanger()` 不会直接放行，而是逐人查 69 盒；4 人钉在守点区，距最近盒 3259.8u，`r719SafeNow=true`。
  - `R719_SAFE_SETTLE=0.5`：ACTIVE 入口在 R721 版会清零 `R719_SAFE_SINCE`（R720 版 `OnPostSpawn` 初始就是 -1），从进入 ACTIVE 起 0.5s 后 `r719Settled=true`；此时 hold 已 ≥1.0，所以 **wave 1 在 hold≈1.0–1.15 放行**（`WAVES<1 && hold≥1.0`）。
  - wave 2 条件 `hold≥8.0` 且 `(now-R719_LAST_WAVE_AT)≥3.05`；wave1 到 hold 8.0 间隔约 7s >3.05，所以 **wave 2 在 hold≈8.0–8.15 放行**（`else-if` 同 tick 只发一波）。
  - hold≥16 时 `R661_WAVES==2`，`r719WaitWave2=false`，立即 **DONE**（`hold≈16.0–16.15`），`EntFire("metro_mech_maker","ForceSpawn")`，`R661_VERIFY_AT=now+0.8`，随后打印奖励自证行（`S11`、`S15`）。
  - 因为 4 人始终在区内，不存在 6s 离区 RESET；如果出现 RESET 行，说明钉位/`SetOrigin` 失败（见风险 R4）。

#### B-3 判据（按顺序解析 console.log；数值来自 `S07`–`S15` 与实际坐标）

| 编号 | 断言 | 容差/说明 |
|---|---|---|
| B1 | 恰有 1 行 `[R661][METRO] state=IDLE ready=1 center=1258.78,-44.66,-544 hold=16 base_reward=B guard_boxes=69`，且 **B≥1** | 若 B=0 → 预置补给未计入（先查注入键/坐标/是否被清理），不得判 PASS |
| B2 | 恰有 1 行 `[R661][METRO] state=ACTIVE hold=0 waves=0`，出现在 `PIN_OK` 后 ≤1.0s | `S09` L364–378 |
| B3 | 恰有 1 行 `wave=1 fired hold=h1`，`h1∈[0.95, 2.0]` | 0.5s settle 之后触发；tick 0.15s，留抖动 |
| B4 | 恰有 1 行 `wave=2 fired hold=h2`，`h2∈[7.95, 9.5]`，且 `h2-h1 ≥ 3.0`（理论 ≈7.0） | `R719_WAVE_GAP=3.05` |
| B5 | 恰有 1 行 `state=DONE hold=hD waves=2`，`hD∈[16.0, 17.0]` | 若 waves≠2 或在 16+3.05 顺延后 DONE → 记录为失败/异常 |
| B6 | 在 DONE 后 ≤1.5s 内恰有 1 行 `state=DONE reward_spawn_requested=1 reward_entities=4 nearby_total=T result=PASS`，且 **T == B + 4** | 文本见 `S08` L359 / `S13` L351；若 delta>4 说明预置补给在 READY 后又被导演生成/计入，需记录并换夹具 |
| B7 | 0 行 `state=RESET`、0 行 `result=FAIL`、0 行 `Empty spawn area set`、0 行 `SCRIPT ERROR`、0 行 `survivor_filter_fallback` | `S02`、`S06`、`S10` |
| B8（记录项，不作硬门槛） | `wave=1 infected=N1` / `wave=2 infected=N2` 在对应 fired 后约 6s 打印；N1/N2 允许为 0（仅记录导演是否真的刷出感染者；R720 特感探针已证明同款 city 机关可 PASS，metro 属首次实机） | `S07` L338–347（R721）/L329–339（R720） |

**总观察窗**：`PIN_OK + 28s` 足够覆盖：ACTIVE(≈+0.2s) → wave1(≈1s) → infected1(≈7s) → wave2(≈8s) → infected2(≈14s) → DONE(≈16.2s) → reward verify(≈17.0s)；剩余 10s 用于确认无 RESET/无额外状态行。

**B 局风险与处置**：
- **R1（srctools 解释器）**：`py -3` 才有 srctools；用默认 `python`（3.13）会 `ModuleNotFoundError: srctools`。
- **R2（脚本版本混用）**：正式包脚本=R720 候选（`844fe3ba…`），现工作区=R721（`7675d3bf…`）。建议第一轮覆盖 R720 版逐项跑 A/B（验证正式包语义），第二轮换 R721 版复测（断言尾缀 `r721_fix=1` 且安全窗逻辑相同）；**不要**A 局用 R720、B 局用 R721 混着比。
- **R3（预置补给被自动消耗/生成）**：`weapon_*_spawn` 不被人拾取，但导演可能把它触发成真实物品（若发生在 READY 前，B 仍≥1；若发生在 READY 后，`nearby_total` 会多 1 使 B6 的 `delta=4` 不成立）。处置：以日志 `base_reward=B` 与 `delta=4` 双判；若 delta≠4，改用备用裸 `weapon_first_aid_kit`（注意被 BOT 拾取风险，需 BOT 钉位且 `nb_stop 1`，并检查 B6 仍成立）或换候选点重跑。
- **R4（钉位失败/被拽走）**：尸潮可能把 BOT 挤动；`R720Hold` 容差 18/45 每 tick 拉回，`KeepAlive` 每 tick 回血；出现 `state=RESET` 时检查 `PIN_OK` 坐标与 bot 数量（`bots.len()>=3`）。
- **R5（注入点碰撞未静态核对）**：NAV 区 3 只证明 x/y 有 NAV 面、z=-543.97，不能证明该点无实体碰撞/道具。若 console 出现与该点相关的刷怪失败或 B1 仍为 0，按 `E04.presupply_nav_ok` 列表换下一个候选（每关 34–37 个候选可用）。
- **R6（A 局改名实体的副作用）**：仅 metro 脚本按名查一次；A 局选 `metro_c1` 无 `trigger_finale`，不会走 0x40 分支；若在 c3 做 A 局也不影响（DISABLED 分支在查 trigger_finale 之前 return）。
- **R7（float 打印格式）**：console 里 `center=...` 是 Squirrel `tostring()` 拼接，`1258.78,-44.66,-544` 可能与浮点尾数略有差异（本轮 BSP 原值 `1258.78 -44.66 -508`、`floor=-544`）；解析时按 `float` 容差 ±0.05 比较，不要做纯字符串全等。

### 1.4 可复用脚本接口清单（给后续实机实现直接抄）

| 来源 | 接口/命令 | 用途 | 引文 |
|---|---|---|---|
| `_r720_work\r720_special_probe.tmpl.nut` | `R720Log/Msg`、`R720Collect()`、`R720Hold(p,tgt,tol)`、`R720KeepAlive(all)`、`Think()` 阶段机、`AddThinkToEnt(self,"Think")` | 探针日志、幸存者筛选、容差钉位、回血、28s 窗口 | `S18`–`S20` |
| `_r720_work\run_special_probe_r720.py` | `archive_if_exists()`、`inject_bsp()`、`main()`（tasklist 闸门、console 预检、部署 loose、启动、抓图、finally 归档） | 探针 runner 全流程 | `S21`–`S24` |
| `repo\tool\r512_nav_patch_bspsize.mjs` | `--nav <a.nav> --bsp <b.bsp> [--out <c.nav>]` → `NAV_PATCH_OK=1 old=… new=… bytes=…` | 改 BSP 实体后同步 NAV 头 `bsp_size` | `S25` |
| `_r719_work\patch_bridge_director_r719.py` | `BSP(out_bsp)`→遍历 `bsp.ents.entities`→`ent["targetname"]=...`→`bsp.save()` | 改实体键的 srctools 范式（本报告 A 局改名 / skyisle 补 targetname 都复用） | `S33` |
| `repo\tool\vscripts\metro_gameplay.nut` | `R661_MetroThink`、`R661_PlayerInZone`、`R661_CountReward`、`R719_AllSurvivorsOutsideDanger` | 被探针验证的行为实现 | `S01`–`S11` |

---

## 2. 主题二：静态事实（只读）

### 2.1 skyisle `info_director` 缺 `targetname`

#### 2.1.1 最终包事实（`evidence\entities_scan_r721.json` → `E01`；汇总来自 `r721_pkg_entities.py`）

| 图 | info_director | targetname | trigger_finale 数 | logic_script（sky_mech_script） | 备注 |
|---|---|---|---|---|---|
| skyisle_c1 | origin `0 0 608`、angles `0 0 0` | **缺失** | 0 | vscripts=`gameplay_mech`、origin `0 0 352`；另有 `urban_random`（origin 0 0 384） | 全包 28 图中唯一缺 targetname 的三张图之一 |
| skyisle_c2 | origin `0 0 608` | **缺失** | 0 | 同上 | 同上 |
| skyisle_c3 | origin `0 0 608` | **缺失** | 0 | 同上 | 同上 |

- 全包 28 图普查：`info_director_missing_targetname = [skyisle_c1, skyisle_c2, skyisle_c3]`；其余 25 图（city/highrise/metro/bridge/island/wheat/cruise/maze）的 `info_director` 都有 `targetname="director"`（`E01`）。
- skyisle 三图 `trigger_finale_count=0` → 没有 SPAWN_FINALE(0x40) 区域；`EntFire("director","ForcePanicEvent")` 即使送达也不会走 0x40 空刷怪集分支（与 metro/city 有 0x40 的图不同）。因此缺 targetname 的**影响面**是：两个机关波次空放（不生效），不是崩溃/空刷怪集（R720 报告 §8-4 已列 P2，`S43` L152）。
- 包信息（`evidence\skyisle_vpk_summary.json`）：`skyisle_campaign.vpk` 27,803,029 B、SHA256 `86ae76ad05ff2cd38ec9a21f23f9bc8488c8f96e99b3678ade1eeac55763cf81`、共 28 条目；包内脚本仅 `scripts/vscripts/gameplay_mech.nut`（11,048 B，SHA256 `06a8b3101dfd2b15cc5f60e592787bf01e0e01fc9b359e18129041f9fcc24970`）与 `scripts/vscripts/urban_random.nut`，另有 `missions/skyisle.txt`、`addoninfo.txt`；`maps/` 为 skyisle_c1/c2/c3 的 bsp+nav 与 `credits.bsp`。`gameplay_mech.nut` 与 `_r720_work\candidate_scripts` 的 R720 快照同哈希（`06a8b310…`），说明当前包脚本仍是 R720 版，R721 工作区 mechanisms.mjs 的 `R656_BASE_REWARD` 改动尚未进包。

#### 2.1.2 来源追踪（生成器 → VMF → BSP）

- **HEAD（`6bb78d4`，R720 提交）**：`repo\tool\gen_skyisle.mjs` L476 就是无 `targetname` 的 `doc.entity("info_director", { origin: ... })`（`E03.git_state` 给出 HEAD 行文本，`S26` 对照）。
- **R721 工作区（未提交）**：`git status --short` 显示 `M tool/gen_skyisle.mjs`；工作区 L476–478 已加注释并改为 `doc.entity("info_director", { targetname: "director", origin: ..., angles: "0 0 0" })`（`S26`、`E03`）。说明 **R721 主实现已经修了生成器源，但还没重新生成/编译/打包 skyisle 三图**（最终包实体仍无 targetname，`E01`）。
- **VMF**：最新可查的 `_r712_work\out_r712\skyisle\skyisle_c1.vmf` L17663–17669 中 `info_director` 无 `targetname`、`origin "0 0 608"`，与最终包 BSP 完全一致（`S34`、`E01`）；该 VMF 是修复前的 r712 产物。
- **机关脚本**：`repo\tool\gen_skyisle.mjs` L32 引入 `skyisleMechanismNut`，L721 生成 `logic_script vscripts:"gameplay_mech"`，L795–796 写入 `.assets/scripts/vscripts/gameplay_mech.nut`（`S27`、`S28`）；`repo\tool\lib\mechanisms.mjs` 的 `skyisleMechanismNut()` L797（S1→S2）与 L816（S2→S3）各调用一次 `EntFire("director", "ForcePanicEvent", "", 0, null)`（`S30`）。**R719 报告 L153 说 skyisle 无 ForcePanicEvent 调用是错的**（当时学习线漏看 mechanisms 的 skyisle 模板；本报告已更正，`S42` L153）。
- 旁证：`coord2map.mjs` L9199 对普通城市类显式写 `targetname:"director"`（`S31`）；`gen_cruise.mjs`/`make_bridge_alone.py`/`make_maze_alone.py` 同类实体都有 targetname（本轮 grep 对照，桥的修复先例见 `S33`/`S40` L19）。

#### 2.1.3 能否通过改生成脚本/补丁重编或 VMF 修改落地

**可行路径（按优先级，均仍需后续主实现执行，本轮只读未做）：**

1. **改生成器 + 重编（根治，推荐）**：工作区 `gen_skyisle.mjs` L476–478 已经修好；提交后以现有构建链路重建三关并重打包：
   - `repo\tool\build_type_campaign.ps1` L1101–1146：`-Type skyisle` 分支调用 `gen_skyisle.mjs --level <1|2|3> --name <map> --out <dir> --game <game> [--next <map>]`；**已有 VMF 时必须加 `-Force`**（L1133 拒绝覆盖，L1134–1136 会先备份 `.bak-时间戳`）；R653 起 `-Compile` 统一由本脚本后置步骤「部署资产 → vbsp → vvis -fast → vrad -fast -LDR/HDR」执行，不再给生成器传 `--compile`（L1142–1145）；加 `-Package` 才打包 VPK（L12 约定）。重建后重新打包 `skyisle_campaign.vpk` 并更新 SHA/README（更新哈希属主实现流程，本学习线不执行）。
   - 重编后 VMF 会由修好的生成器产出带 `targetname="director"`；`skyisle_c1/c2/c3` 三图都要重编（三关各自调用一次生成器）。
2. **不改几何的 BSP 最小补丁（只补实体键 + NAV 头）**：直接复用/改写 `_r719_work\patch_bridge_director_r719.py`（`S33`）：
   - 用 `py -3` 跑 srctools：`BSP(in_bsp)` → 遍历 `bsp.ents.entities` → `classname=="info_director"` 且 `targetname!=="director"` 时 `ent["targetname"]="director"` → `bsp.save()`；断言 `info_director_count==1 && len(changed)==1`；
   - 调 `node r512_nav_patch_bspsize.mjs --nav <in.nav> --bsp <out.bsp> --out <out.nav>`，要求 `nav_patch_rc==0`（`S33` L35–46、`S25`）；
   - 把 out.bsp/out.nav 替换回 `skyisle_campaign.vpk` 的 `maps/skyisle_c1..c3.{bsp,nav}` 条目（需要重写 VPK 并更新 SHA/README；注意 VPK 内仅 28 条，skyisle 脚本只有 `gameplay_mech.nut`/`urban_random.nut`）。
   - 该补丁与 R719 桥修复同源（R719 报告 L19：认定 bridge 缺 targetname 为 P0 并修生成器+BSP/NAV，`S40`），不改几何、不改脚本，风险最小。
3. **只改 VMF**：理论上可以（该 `info_director` 是点实体，在 VMF 加一行 `"targetname" "director"`，再用同一后置编译链编 BSP/NAV），但 **不推荐作为唯一修复**：VMF 是生成器产物且 `repo\8`/`_r712_work` 下的 VMF 已出现与最终包不一致的旧件（见 2.2）；下次 `-Force` 重生成会覆盖手工改动。若只是临时验证，改 VMF 后必须走 `-Force` 之外的独立编译链路并重算 NAV；根治仍应改 `gen_skyisle.mjs`（已改）。

#### 2.1.4 影响面与最小验证方案

- **影响面**：仅 `skyisle` 三关机关：东印→北印（S1→S2）与北印→西印（S2→S3）两波 `ForcePanicEvent` 找不到名为 `director` 的实体，尸潮不放；信标颜色/守 5 秒/奖励箱等状态机逻辑不依赖 director，仍可完成，但玩法压力缺失与设计不符。因为三图 `trigger_finale=0`，**不涉及 0x40 安全闸**（无需盒表，不会 Empty spawn area set）。
- **最小验证方案（后续实现轮次，分两级）**：
  1. **静态门禁（零成本，先做）**：重打包后重跑 `python r721_pkg_entities.py`（只读 VPK），断言 `summary.info_director_missing_targetname == []`、skyisle 三图 `info_director[0].targetname == "director"`、`trigger_finale_count == 0` 仍成立、`sky_mech_script` vscripts=`gameplay_mech` 仍在；并重算 `metro/island/skyisle` 三包 SHA 记档。
  2. **实机最小探针（推荐 BSP 补丁后先跑再重编）**：把修复后的 `skyisle_c1.bsp/.nav` 部署到 loose 副本并注入探针 logic_script（复用本报告 1.2 的注入流程 + `r512_nav_patch_bspsize.mjs`）；探针就绪后打印 `Entities.FindByName(null,"director")!=null`（`DIRECTOR_FOUND=1`），随后 `EntFire("director","ForcePanicEvent","")`，约 6 秒后打印 `Entities.FindByClassname(null,"infected")` 计数；判据：`DIRECTOR_FOUND=1`、无 `SCRIPT ERROR`、无空刷怪集、infected>0。增强版：把 host 瞬移到东印 (420,0,288) → 北印 (0,420,288) → 西印 (-420,0,288)（坐标见 `S29`），验证 console 出现 `state=S2 ... waves=1`、`state=S3 ... waves=2` 以及两波 infected 计数>0（R720 报告验收口径 `S43` L152）。

### 2.2 island_c1 `city_manual_panic` 静态事实

#### 2.2.1 实体来源与生成规则

- `repo\tool\coord2map.mjs` L9198–9222（`S31`）：
  - `info_director` 固定 `targetname:"director"`、origin=`cx, cy, topZ`（L9199）；
  - 市中心 4 个 `info_zombie_spawn`：`targetname: city_manual_mob_1..4`，偏移 `[-260,-120] / [260,-120] / [-260,180] / [260,180]`，origin z=`H(mx,my)+8`，`population:"default"`，且受 `inRect`/`inBuilding(mx,my,40)` 过滤（L9202–9213）；
  - 当 `_cityMobs.length && !_metroFoot` 时创建 `trigger_once` brush 实体 `targetname:"city_manual_panic"`、`spawnflags:"1"`：范围 `[cx-420, cy-420, H(cx,cy), cx+420, cy+420, H(cx,cy)+260]`，材质 `TOOLS/TOOLSTRIGGER`，输出 = 每个 mob 一条 `OnStartTouch city_manual_mob_N SpawnZombie` + 一条 `OnStartTouch director PanicEvent`（L9214–9222）。
  - 即它是「城市中心手动尸潮」兜底机制（代码注释：即使 nav flow 不完整也能刷怪），不是出生点专用触发器。
- 最终包普查（`E01`）：`city/highrise/island/wheat` 12 图各有 1 个 `city_manual_panic`；`metro/bridge/cruise/maze/skyisle` 共 16 图没有（`metro` 因 `_metroFoot` 跳过）。

#### 2.2.2 最终包 BSP 事实（权威：`evidence\island_panic_bbox.json` → `E05`；由 BSP lump14 `dmodel` + lump0 原始实体文本解析）

| 关卡 | `city_manual_panic` model | 模型包围盒（世界坐标 mins–maxs） | 输出（原始 ENTITIES 重复键全量） | info_player_start | 出生点在盒内？ | 守点锚点 `outdoor_mech_zone` | 锚点在盒内？ |
|---|---|---|---|---|---|---|---|
| island_c1 | `*107` | x`[-420,420]`、y`[-420,420]`、z`[627.01, 887.01]` | 4×`city_manual_mob_1..4,SpawnZombie,,0,-1` + `director,PanicEvent,,0,-1` | `-2407.81, -1558.72, 419.62` | **否**（xy 与 z 都在盒外） | `2.77, -45.58, 772.14` | **是**（xy 在内且 z 在 [627.01,887.01] 内） |
| island_c2 | `*107` | x`[-420,420]`、y`[-420,420]`、z`[746.94, 1006.94]` | 3×`city_manual_mob_1..3,SpawnZombie` + `director,PanicEvent` | `2885.61, -12.19, 412.3` | 否 | `-406.42, 1489.29, 737.82` | 否（xy 不在 ±420 内） |
| island_c3 | `*105` | x`[-420,420]`、y`[-420,420]`、z`[724.93, 984.93]` | 2×`city_manual_mob_1..2,SpawnZombie` + `director,PanicEvent` | `2899.01, -110.61, 507.71` | 否 | `-334.1, 1611.86, 700.52` | 否（xy 不在 ±420 内） |

island_c1 mobs 最终包原点（`E05`）：`mob1 (-260, -120, 613.82)`、`mob2 (260, -120, 640.04)`、`mob3 (-260, 180, 629.74)`、`mob4 (260, 180, 644.39)`，population 均为 `default`；按最终盒 z 检查：mob1 false（z 比盒底 627.01 低 13.19u）、mob2/3/4 true（`E05.mobs_inside_panic`）。island_c2：3 个 mob 中 mob2 在盒内；island_c3：2 个 mob 中 mob2 在盒内（`E05`）。

**对 R719「起点原生」措辞的更正**：
- R719 报告 L22 写「探针把 host 钉在守点锚点（同时落在起点原生 trigger_once city_manual_panic 盒内）」、L48 写「出发点附近 ±420u 盒」（`S40`、`S41`）。按最终 BSP，`city_manual_panic` 盒以 `(cx,cy)` 为中心（island_c1 为 (0,0)），`info_player_start` 在 2600u 外的 (-2407.81,-1558.72)，**不在盒内**；真正落在盒内的是 `outdoor_mech_zone (2.77,-45.58,772.14)`，也就是守点锚点/市中心。正确表述应为「**市中心（守点锚点）原生手动尸潮盒**」。
- 因此正常游玩时：幸存者从出生点走向市中心/守点区会路过/进入 ±420 盒，触发一次 4 个 mob 的 `SpawnZombie` + `director PanicEvent`（设计内的市中心手动尸潮兜底）；R719 探针把 host 钉在锚点 (2.77,-45.58) 才必然踩中它，造成探针期间额外刷怪干扰；R719 只在探针 BSP 副本里隔离该触发器（`S40` L22），正式包未删该实体（`E01` 仍每图 1 个）。
- 与 0x40 的关系：R719 已扫描 12 图原生 `city_manual_panic` 与 0x40 盒不重叠（`S41` L48）；本报告未重算重叠（超出本次主题范围），但已确认 xy 与旧 VMF 一致、仅 z 数值在最终 BSP 需要以 `[627.01,887.01]` 为准，未来若调整出发点/0x40 区，应使用最终 BSP 的 `dmodel` 盒体重核。

#### 2.2.3 VMF 与最终 BSP 不一致（必须注意）

- `repo\8\island_c1\island_c1.vmf`（13,593,978 B，较早的生成产物，`E05`/证据快照）：
  - `city_manual_panic` 实体（VMF L419028–419040，`S35`）：`trigger_once`/`targetname city_manual_panic`/`spawnflags 1`，`connections` 中 4 条 `city_manual_mob_1..4,SpawnZombie` + `director,PanicEvent`（`S35`）；
  - 触发盒底面平面 z=**696.96**、顶面 956.96（VMF L419048、L419103，`S36`）→ 与最终 BSP 的 `[627.01, 887.01]` 不一致（整体低 69.95u，但盒高同为 260）；
  - `info_director`：`targetname "director"`、`origin "0 0 2066.63"`（VMF L418986–418991，`S37`）vs 最终 BSP `0 0 1684.68`（`E01` 的 island_c1 info_director）；
  - `info_player_start`：VMF `-2614.01 -2428.85 370.64`（L416746–416751，`S38`）vs 最终 BSP `-2407.81 -1558.72 419.62`（`E05`）；
  - `city_manual_mob_1`：VMF `-260 -120 702.29`（L418993–419000，`S39`）vs 最终 BSP `-260 -120 613.82`（`E05`）。
- 结论：VMF 只可用于定位生成器来源/键值写法；任何涉及最终包触发盒位置、z 高度、出生点关系的结论，**必须用最终 BSP（`island_panic_bbox.json`）**，不能用 `repo\8` 旧 VMF 数字。同理，skyisle 的 `_r712_work` VMF 与最终 BSP 的 `origin 0 0 608` 一致（`S34`、`E01`），但不代表 `repo\8` 的 island VMF 也可信。

#### 2.2.4 修复/处置路径与最小验证

- **路径 1（推荐，暂不改正式包）**：把 `city_manual_panic` 视为城市类地图共有的设计内「市中心手动尸潮」机制保留；在文档/探针规范中更正为「守点锚点/市中心盒」，探针（含 R721 的 metro 探针若复用海岛地形）需要隔离或避开 `city_manual_panic`：
  - 探针侧隔离方式（R719 已用）：在探针 BSP 副本里把 `city_manual_panic` 的 `targetname` 改名或移除 `OnStartTouch` 输出（srctools 改写实体键，不动正式包）；或在探针中把 host 钉在守点区内但远离 (0,0) 的角落——注意 island_c1 `outdoor_mech_zone` 在盒中心，守点区可能整个被 ±420 覆盖，**最稳妥仍是探针副本隔离触发器**。
- **路径 2（地图侧禁用/调整，需重编，成本高）**：若决定正式图不要这个原生触发器，改 `coord2map.mjs` L9214–9222（例如 island 或某类地图跳过 `city_manual_panic`，或把 `_cityMobs` 条件收紧），再用 `build_type_campaign.ps1 -Type island -Compile -Force` 重编三图并重打包 `island_campaign.vpk`；不要直接改最终 VPK 的实体删输出（BSP 实体改动同样要同步 NAV 头，且下次重编会被生成器覆盖，除非同时改生成器）。修改后必须重跑 `island_panic_bbox.json` 等价检查与 NAV `bsp_size` 对齐。
- **最小验证方案（静态优先）**：
  1. 静态：`python r721_island_panic_bbox.py` 已可复现——断言 island_c1 `city_manual_panic` model `*107` 存在、bounds x/y ±420、z `[627.01,887.01]`；`player_start_inside_panic=false`；`outdoor_mech_zone` 的 `mech_zone_inside_panic=true`；输出含 4 条 `SpawnZombie` + 1 条 `director,PanicEvent`。若未来改地图/生成器，重跑此脚本对比。
  2. 实机（后续可选，验证正常推进不报错）：从出生点正常走到市中心，console 不应出现 `Empty spawn area set` 连刷（若出现说明 mobs 落点/NAV 有问题）；用 R721 守点探针时确认探针 BSP 副本已隔离 `city_manual_panic` 或 host 钉点不在 ±420 盒内，再跑 A/B/守点断言。

---

## 3. 给后续 R721/R722 实现的落地清单（本学习线不实施）

1. **[P1-实机] metro 方案 A（metro_c1，无 zone 注入）**：按 §1.2 断言 A1–A5 产出 `metro_probe_a_r721.json`；先覆盖 R720 候选脚本（与正式包同 SHA），再可选覆盖 R721 工作区脚本对比 `script_loaded` 尾缀。
2. **[P1-实机] metro 方案 B（metro_c3，预置 `weapon_first_aid_kit_spawn` @ `1258.78,85.34,-536` + 4 人钉守点区）**：按 §1.3 断言 B1–B8；解析 float 容差 ±0.05；记录 B 与 delta；若 delta≠4 记录为夹具发现并换备用候选。
3. **[P1-静态已完成，待主实现落地] skyisle `targetname`**：工作区 `gen_skyisle.mjs` L478 已修但未提交、未重编/打包；主实现下一步需提交并决定「重编三关 + 重打包」还是「用 R719 范式补丁直接替换 skyisle_campaign.vpk 三个 BSP/NAV 条目」，然后跑 §2.1.4 静态门禁（`r721_pkg_entities.py` 缺 targetname 列表应为空）+ 可选实机 `DIRECTOR_FOUND/ForcePanicEvent` 探针。
4. **[P2-记录项] island_c1 `city_manual_panic`**：文档措辞更正为市中心/守点锚点盒；正式包暂不动；探针必须隔离；R719/R720 报告中「起点原生/出发点附近」表述建议后续报告勘误引用本报告 §2.2.2。
5. **[已由学习线静态补齐] 证据与来源**：`metro_fixture_audit.json`、`island_panic_bbox.json`、`entities_scan_r721.json`、`metro_vpk_scripts.json`、`git_state_r721.json`、`skyisle_vpk_summary.json`、`sources.json`（43 引文/29 文件哈希/10 摘录）均可在本目录复核。

---

## 4. 未证实/待实机项（如实标注）

- metro A/B 全部判据为**静态设计**，本轮未启动游戏，实际 console 时间戳/浮点打印/预置 spawner 是否被导演在 READY 后消耗，均需后续实机按 §3 验证（尤其是 B6 的 `nearby_total=B+4` 与 R3 风险）。
- 预置补给候选点 `(BX, BY+130, -536)` 仅核对了 NAV 面（area 3，z=-543.97），**未做碰撞/道具重叠静态检查**（BSP 面片/实体碰撞未解析），若实机失败就换 `E04.presupply_nav_ok` 中其它候选。
- 注入实体 `weapon_first_aid_kit_spawn` 在 srctools 中写入 `spawnflags/count` 键的具体序列化格式沿用 metro.mjs 生成器键名，但未实际写 BSP 验证（本轮只读）；实机前先用 `py -3` 生成副本并回读 `bsp_ents` 确认键值存在。
- skyisle 重编/补丁后的 VPK 条目 SHA 与最终包发布检查未执行（本轮只读）；`island_c2/c3` 的 mobs 落点正确性/可刷性未实机验证（只有静态包围盒归属）。
- R719 报告 L48 的「原生盒与 0x40 盒不重叠」本轮未重新计算重叠，仅沿用其结论并在 §2.2.2 更正了位置描述（xy 仍为 ±420，z 以最终 BSP 为准）。

---

## 5. 引用索引（详见 `sources.json`）

- 代码引文：`S01`–`S11`（R721 工作区 `metro_gameplay.nut`）、`S12`–`S15`（`_r720_work\candidate_scripts\metro_gameplay.nut` 正式包同字节版）、`S16`–`S17`（`lib\metro.mjs` 机关生成）、`S18`–`S20`（R720 探针模板）、`S21`–`S24`（R720 runner）、`S25`（`r512_nav_patch_bspsize.mjs`）、`S26`–`S28`（`gen_skyisle.mjs`）、`S29`–`S30`（`mechanisms.mjs` skyisle 模板）、`S31`（`coord2map.mjs`）、`S32`（`build_type_campaign.ps1` skyisle 分支）、`S33`（R719 桥补丁脚本）、`S34`–`S39`（skyisle/island VMF）、`S40`–`S42`（R719 报告）、`S43`（R720 报告 §8）。
- 证据：`E01`（entities_scan 汇总）、`E02`（metro VPK/候选脚本哈希）、`E03`（git_state：HEAD vs 工作区 gen_skyisle）、`E04`（metro_c1/c2/c3 夹具审计）、`E05`（island_c1/c2/c3 BSP panic 盒）、`E06`（skyisle VPK 28 条目/脚本哈希汇总）。
- 文件哈希：`sources.json` → `files_snapshot`（29 个文件，含三张正式包 VPK、metro 两版与 skyisle 脚本相关文件、mechanisms、gen_skyisle、coord2map、build_type_campaign、探针模板/runner、R719 补丁、R719/R720 报告、两份 VMF、本目录工具/证据/study.md）。
