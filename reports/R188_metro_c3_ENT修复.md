# R188 metro_c3 ENT 尾部修复与巡检恢复

## 结论

R188 只做一件事：把 `metro_c3` 的 ENTITIES lump 尾部从 `}\n\x00\n\x00\n\x00` 清成单终止 NUL，实体文本一条没改。结果是 `srctools` 能解析 636 entities，15 图巡检恢复到 **75/75、all_pass=true**。

**但游戏载入本轮仍未验证**：默认冒烟、以及同一轮拿回 F658 旧版做的对照冒烟，都返回 `2147483651`，且不再生成 `console.log`。所以这几次早退不能归因给 BSP，当前是启动环境问题；R188 不冒充“游戏已通过”。

## 改动

| 项 | 修复前 | 修复后 |
|---|---:|---:|
| BSP 字节 | 36,281,046 | 36,281,042 |
| ENT 尾部 | `}\n\x00\n\x00\n\x00` | `}\n\x00` |
| `srctools` | 第 5731 行 TokenSyntaxError | 636 entities |
| 游戏哈希 | `F6587C...` | `AC973B...` |

- BSP SHA256：`AC973B9C00316F69D0B69C79A9B47207DC52244AFAE96ABD64C21F22645A66E2`
- VMF 未改：7,493,182 B，SHA256 `7C9A03B4AC77F2B2BE7AE8C65B57BC6297D88C585DA4EAB359663F57B5D0CA50`
- 游戏副本与源 BSP 同哈希。
- 只改了 ENTITIES lump 的尾部空白/NUL；实体文本 637 个 `"classname"` 未变，`srctools` 计 636 个实体（与 R186 `skyscraper_c2` 的 1151/1150 同一计数差，worldspawn 不计入 `ents.entities`）。

## 巡检

- `reports/R188_allmaps_audit.json` / `.md`：**75/75、all_pass=true**。
- 15/15 源/游戏同哈希。
- `metro_c3`：36,281,042 B、636 entities、219 static props、PVS 5,300,143、HDR 9,864,004，解析 OK。
- `skyscraper_c2`：22,421,270 B、1150 parsed entities，解析 OK；R186 长椅实拍仍有效。
- `island/wheat/maze` 三套战役包条目哈希与规范源一致。
- 历史 `R187_allmaps_audit` 保留 74/75、`all_pass=false`，对应修复前状态。

## 游戏启动阻塞

- `R180_MAP=metro_c3` 默认冒烟：`GAME_EXITED_EARLY=2147483651`，无 `console.log`。
- 回滚 F658 旧版对照冒烟：同样 `2147483651`，同样无 `console.log`。
- 说明不是“单 NUL ENT 改动导致”；当前 Steam/L4D2 启动链路在 `Map:` 行之前就退出。
- 本轮没有把“巡检通过”当作“游戏通过”。

## 当前状态

- `metro_c3`：ENT 修复版 `AC973B...`，解析恢复；长椅 `r185_metro_c3_wall_bench` 仍在，但 R188 没做可见性验证，R185 视觉欠账仍在。
- `skyscraper_c2`：R186 版 `B329D9BC...`，长椅默认实拍可见。
- 其余 13 张未动；R188 只动了 `metro_c3` 的 ENT 尾部。
- 备份：`D:\L4D2_Work\r188_metro_c3_before_entfix`（修复前 F658 BSP/VMF/游戏 BSP）、`D:\L4D2_Work\r188_ent_single_nul_test.bsp`（单 NUL 验证副本）。

## 下一步

1. 先解决游戏启动环境：重启 Steam / 结束残留 Steam++ 进程后再跑一次 `metro_c3` 冒烟；在 `console.log` 重新出现前，不要再判地图视觉。
2. 启动恢复后，优先验证 `AC973B...` 能否载入；若载入通过，再补 R185 长椅实拍或改点位。
3. 15 图巡检已恢复 `all_pass`，下次只在真实地图改动后重跑。
