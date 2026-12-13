# R187 metro_c3 长椅可见性尝试与 15 图巡检

## 结论

R187 没有留下新的地图改动。`metro_c3` 的长椅可见性两次尝试都没拿到实拍：`bench_indoor001a` 版能载入但看不到，`bench001` 版连续两次在 `Map:` 行前 `2147483651`；ENT 尾部清理版也早退。已回滚到 R185 可载入的 `F6587C...`。

同时补跑了 15 图只读全量巡检：**15/15 源/游戏同哈希**，但 **74/75 检查通过、`all_pass=false`**——唯一失败是 `metro_c3` 的 ENTITIES 解析，而游戏本身能载入。

## metro_c3 尝试记录

### 1. `bench_indoor001a` 前移到 `x=-920`

- 在干净基线 `36,177,850 B / 636 entities` 上追加 `r187_metro_c3_visible_bench`，原点 `(-920,-2020,-747)`，`modelscale 1.0`。
- 结果 BSP `36,281,045 B / 637 entities`，VMF `875 entities`；默认冒烟 `Map: metro_c3`、`BAD=[]`。
- 截图仍看不到长椅。基线里三张 `platform_bench` 也用同一模型，但散装 `pak01_dir/.../bench_indoor001a.mdl` 只有 1.7 KB 文本，不能证明模型实际可渲染。

### 2. `bench001` 换到 `(-930,-2080)`

- 只替换同一 target 的实体块，模型改 `models/props_urban/bench001.mdl`，`angles "0 -90 0"`，`modelscale 1.0`。
- 第一次冒烟 `GAME_EXITED_EARLY=2147483651`；第二次同样。
- 该点位避开 `weapon_smg_spawn (-874,-2019)`、`survivor_start_1 (-884,-2079)`，但启动仍早退，不能归因于单点碰撞。
- 已回滚，不保留该 BSP。

### 3. ENT 尾部清理版

- 发现 R185 BSP 的 ENTITIES lump 尾部是 `}\n\x00\n\x00\n\x00`；`srctools` 在第 5731 行把空串当多余 token。
- 清掉重复 NUL 后 BSP `36,281,041 B`，`srctools` 解析 636 entities；但默认冒烟又 `2147483651`。
- 已回滚到 R185 的 `36,281,046 B / F6587C...`；该版本游戏能载入，但 `srctools` 仍会报 ENT 尾部错误。

## 15 图巡检（R187）

产物：`reports/R187_allmaps_audit.json` / `.md`。

- 15/15 源 BSP 与游戏 loose BSP 同哈希。
- 74/75 检查通过，`all_pass=false`。
- 唯一失败：`metro_c3_parse`，`TokenSyntaxError: Expected Token.EOF, but got Token.STRING! Error occurred on line 5731.`；游戏 load 日志仍为 `Map: metro_c3`、`BAD=[]`。
- `skyscraper_c2`：`22,421,270 B`，`srctools` 解析 1150 entities，源/游戏同哈希；R186 长椅实拍仍有效。
- `island/wheat/maze` 三套战役包条目哈希与规范源一致；`metro`/`skyscraper` 无战役 VPK，按 loose 读取。
- `island_c1/c2/c3`、`wheat_c1/c2/c3` 的 `maps/` 根目录影子副本仍是 STALE，不是规范源。

## 当前状态

- `metro_c3`：R185 版，`36,281,046 B`、SHA256 `F6587C966E11C4DF03B4C794FF43E66A8DCE0B24EF528F050A63A8CD046CD532`；长椅 `r185_metro_c3_wall_bench` 仍不可见，R187 未解决。
- `skyscraper_c2`：R186 版，`22,421,270 B`、SHA256 `B329D9BC9F1F15EEE88B0526DDCED23386FF12329DC82822E31AA6EE98993379`；长椅默认实拍可见。
- 其余 13 张未动。
- R187 没有净新增地图改动。

## 备份

- `D:\L4D2_Work\r187_metro_c3_before_move`：R185 当前版 BSP/VMF/游戏 BSP。
- `D:\L4D2_Work\r187_metro_c3_before_entclean`：ENT 清理前 R185 版。
- `D:\L4D2_Work\r185_metro_c3_wall_arrow_20261130-0015`：R185 前干净基线。
- `D:\L4D2_Work\r186_skyscraper_c2_roof_bench_20261130-1030`：R186 前基线。

## 下一步

1. `metro_c3` 不要再走“只换模型/只移点位”的盲试；先用 VMF 重建一份尾部干净的 ENT lump，确认 `srctools` 解析和游戏载入同时通过，再谈长椅可见性。
2. R185 的长椅可见性欠账保留；在 ENT 解析修好前，不要把它算作已完成。
3. 15 图巡检已补到 R187；下次全量巡检重点看 `metro_c3` 的 parse 是否恢复 `all_pass`。
