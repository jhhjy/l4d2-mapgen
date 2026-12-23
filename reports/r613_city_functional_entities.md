# R613：city 三图电梯与闸门刷子实体功能修复及全链验收

- 日期：2026-12-23
- 结论：**city_c1 / city_c2 / city_c3 三图完成生成→编译→16 点 env_cubemap 烘焙→NAV 补丁→54+12 机位实拍→门禁/探针/图纸→三图完整功能实测闭环；三图门禁均 100/100（PASS 23 / 既有 NOT_MET 1 / INFO 1），54 机位与电梯 12 机位判废均为 0，三图完整功能链逐图实跑通过，Steam 截图目录 0，游戏目录 R613 临时文件已归档清理。**
- 证据根：`D:\L4D2_Work\_r613_functional_fix\`（`c1\` / `c2\` / `c3\` / `scripts\` / `game_cleanup_archive\`）
- 代码改动：`tool/lib/city_tower.mjs`（未提交→本轮随报告本地提交；只本地提交，不 push）
- 本轮分工：用户下达任务书与授权；主代理独立完成源码查证、修复、三图全链与报告，**无子代理参与**。

## 1. 用户指令 / 主代理裁定 / 子代理建议

### 1.1 用户指令（任务书）
1. 修复 `city_c1/c2/c3` 电梯厅外呼梯按钮、轿厢选层按钮、闸1/闸2 按钮、6F→7F 防火门，使其成为可见、可按、可阻挡、可联动的真实实体。
2. 三图完成生成→编译→烘焙→NAV→实拍→门禁→报告→本地提交闭环。
3. 仅本机 Windows；只本地提交不 push；全部代码带中文注释；质量优先；不设时间/额度上限；技术问题主代理直接裁定；删除走回收站/归档；不中途请示。

### 1.2 主代理裁定
1. **电梯到层 origin 高度**：由 `wz(s.z + 16)` 改为 `wz(s.z)`，消除到层 +16u 台阶，并让 f1/roof 两端 origin 与 bottom/top 重合以正确触发到层输出。
2. **电梯底部碰撞垫**：保留唯一外扩 32u 的大垫并去除与地板同足迹的重复垫；前沿朝候梯厅方向由 `+32u` 收至 `+5u`（world y=1301），离厅门平面 y0=1306 留 5u（两侧各外扩 1u 后余 3u）。依据：引擎对 brush 碰撞包围盒各向外扩 1u，旧垫横穿厅门平面导致电梯停 3F 时厅门 Open 被顶死。
3. **1F 厅外呼梯按钮锁定方案**：反编译 `buttons.cpp/buttons.h` 证实 `func_button(CBaseButton)` 无 `StartDisabled` 键、无 `Enable/Disable` 输入，仅支持 `Lock/Unlock` 输入与 `SF_BUTTON_LOCKED=2048`。据此改为 `spawnflags = "3073"`（1025+2048，初始 Locked）并移除 `StartDisabled`，`gate1_relay` OnTrigger 目标输入由 `Enable` 改为 `Unlock`，补 `locked_sound:"10"`。
4. **按钮实体化**：厅外按钮与轿厢 6 个选层按钮由无 solid 的点实体改为带实心刷的 `brushEntityMulti`，分别贴在厅门右侧墙面与轿厢南壁按钮面板上（不再悬空/叠在一点）。
5. **刷子预算**：合并核心筒南面 16 根独立木格栅为 2 块整幅 `coord2map/walnut_fluted` 饰面、3 张会议桌各 2 条桌腿合并为 1 条中置底脚、去掉重复碰撞垫，共腾出刷子预算给功能实体，避免逼近 `MAX_MAP_BRUSHES`。
6. **功能证据口径**：`f18b` 的 W 键持续 1.2s 未使 `pos` 变化，判定为模拟按键未生效，**不以其作为“步行穿行阻挡”结论**；防火门阻挡以「实心 brush + 初始 Locked + 真实 +use 无效 + 画面保持关闭」为证。闸1 锁定后 `f08` 门缝内看到轿厢门/门框，证明电梯仍在 3F，不误读为井道墙。
7. **既有 fog NOT_MET 不改判**：三图唯一 NOT_MET 仍为 `fog.end>=0.55*短边`（0.487），属既有基线项，不调整判据。
8. **c2/c3 功能实测加码**：三图同源生成器且坐标一致，仍对 c2、c3 各自完整重跑功能链，取得逐图一手的桌面抓屏证据。

### 1.3 子代理建议
- 本轮无子代理参与，无子代理建议。

## 2. 根因与修复（全部在 `tool/lib/city_tower.mjs`）

| # | 现象/根因 | 修复 | 实测证据 |
|---|---|---|---|
| 1 | 电梯到层 `origin` 为 `wz(s.z+16)`：轿厢地板高出候梯厅 16u，底部碰撞垫随轿厢升起后横穿厅门底部 3u，厅门 Open 被顶住 | `origin` 改 `wz(s.z)`；碰撞垫 Z 为 `z0-7..z0-4` | 3F 停靠 `pos z=977.03`（旧 993.03）；`f04/f05/f06` 3F 厅门 1s 初缝→4s 全开见轿厢→8s 自动回中 |
| 2 | 碰撞垫前沿 `ecy+cabHalf+32` 横穿厅门 y0=1306..1318；brush 碰撞外扩 1u | 碰撞垫前沿收至 `ecy+cabHalf+5`（world y=1301），其余三边保持 +32u 防跌落 | 修复后 3F 厅门自动开/直发 Open 均可开；`logs\func_diag\u03/u04` |
| 3 | 厅外呼梯按钮为无 solid 点实体，悬空不可按；1F 用不存在的 `StartDisabled/Enable` 锁定无效 | 改为 1 刷 `func_button` 贴墙，1F `spawnflags=3073`（163？见下注）+`locked_sound=10`，`gate1_relay` 发 `Unlock` | `f07/f08` 闸1 前呼梯无效、电梯留 3F；`f09/f10` F6 闸1 按钮 +use；`f11-f15` F1 呼梯 15s 后下行到站并自动开门 1s→3s→5s→9s 关回 |
| 4 | 轿厢 6 个选层按钮为无 solid 点实体且 6 个 origin 全部叠在 `(-1200,1140)` | 改为 6 个带实心刷 `func_button`（parentname=电梯），2 列×3 排贴南壁面板，分别 `MoveToFloor` 到 f1/f3/f4/f6/f8/roof | `f02` 轿厢面板瞄准 f3；`f03` 真实 +use 后 15.6s 到 3F；电梯 12 机位 `preview\elev12\s1_hall_btn_cab.jpg` 见厅外 3 条金按钮与轿厢 6 金按钮 |
| 5 | 6F→7F 防火门为锁定 `func_door`（实心刷） | 由 `gate2_relay` 解锁并自动打开，超时自动关闭；本轮保留实心 brush 碰撞与 locked 初态 | `f16-f18` 锁定时 +use 1s/3s 仍关闭；`f19` F4 闸2 按钮瞄准；`f20-f24` 闸2 后 1s 滑开→8s 全开见 7F 空间→18s 自动关闭 |

> 注：生成器代码中 2F 以上厅外呼梯按钮为 `spawnflags="1025"`（Don't move=1 + Use Activates=1024）；1F 按钮为 `"3073"` = 1025 + `SF_BUTTON_LOCKED=2048`，初始 Locked，闸1 `gate1_relay` 用 `Unlock` 输入解锁。

## 3. 三图生成/编译/烘焙/NAV 数字

| 项目 | city_c1 | city_c2 | city_c3 |
|---|---|---|---|
| 生成 | seed 2001；`BRUSH-AUDIT solids=8138 faces=48556 dupPlanes=0 boundsOut=0 maxCoord=7463` | seed 2002；`solids=7935 faces=47338 dupPlanes=0 boundsOut=0 maxCoord=7463` | seed 3004 + WashLight；`solids=8184 faces=48832 dupPlanes=0 boundsOut=0 maxCoord=7463` |
| pre_cubemap VMF | 14,276,283 B | 13,905,935 B | 14,359,190 B |
| 注入 16 点后 VMF | 14,923,311 B | 14,536,338 B | 15,009,765 B |
| 编译后 pre-bake BSP | 42,420,124 B | 39,552,144 B | 43,553,656 B |
| 编译耗时（vbsp/vvis/vrad -both） | 11.9s / 14.1s / 371.6s | 11.0s / 9.6s / 314.2s | 12.6s / 15.0s / 380.5s |
| 烘焙 | 22s，sample 16/16 | 22s，sample 16/16 | 23s，sample 16/16 |
| 最终 baked BSP（=gen BSP） | 62,264,768 B，MD5 `66A7E750667596C3D9C8B7421034D77A` | 59,396,744 B，MD5 `8A87FE0FF5774B7147A596A6E4383881` | 63,397,980 B，MD5 `F69441DED1D40429395F13E2D6E8680C` |
| NAV 补丁 old→new | 62,260,836→62,264,768，`gen\patched\city_c1.nav` 15,286,622 B | 59,391,456→59,396,744，16,601,674 B | 63,392,188→63,397,980，16,182,346 B |
| NAV 连通 | areas 8944 / comps 96 / main 97.54% / outside 220 | 8886 / 91 / 97.68% / 206 | 8993 / 95 / 97.14% / 257 |
| key54 实拍 | 54/54 ok，判废 0，`shots\key54\run_wide.json` | 54/54 ok，判废 0 | 54/54 ok，判废 0 |
| elev12 实拍 | 12/12 ok，判废 0，`shots\elev12\run_wide.json` | 12/12 ok，判废 0 | 12/12 ok，判废 0 |
| drawings 探针 | 25/25 | 25/25 | 25/25 |
| 24 项质量门禁 | **100/100**；PASS 23 / NOT_MET 1 / INFO 1 | **100/100**；PASS 23 / NOT_MET 1 / INFO 1 | **100/100**；PASS 23 / NOT_MET 1 / INFO 1 |
| city 探针 | 15/16（唯一 FAIL P10=fog 既有） | 15/16（同） | 15/16（同） |

- 三图唯一 NOT_MET 均为既有 `fog.end>=0.55*短边`（0.487），与 R612 基线同项同值；P11 电梯实拍序列三图均 12/12 PASS。
- 三图 `nav_gate` 的 r494 严口径仍因连通块 91–96 > 阈值 8 判 FAIL，属既有几何事实，主连通率均 ≥97.14%。
- 证据：各图 `logs\gen_r613.log`、`logs\compile_r613.log`、`logs\run_bake_progress.log`、`gate_r613.json`、`city_probe_r613.json`、`nav_stats.json`、`logs\finalize_r613.log`。

## 4. 实拍目检结论

- key54：三图各 54 张全部 ok、判废 0；已目检 c1 `s1_main_street/s2_hero_plaza/s3_entry_close/s8_lobby/s9_f8_obs`、c2 `s2_hero_plaza/s8_lobby`、c3 `s8_lobby` 等拼板：夜景反射、广场、大堂、大堂入口与 F8 观景均正常，无穿帮/黑屏/过曝。
- elev12：三图各 12 张全部 ok；目检三图 `preview\elev12\s1_hall_btn_cab.jpg`：厅外 3 条琥珀金按钮清晰可见，轿厢南壁 6 个琥珀金选层按钮 2×3 排布清晰可见，位置与面板吻合。
- 证据：`cN\preview\key54\s*.jpg`、`cN\preview\elev12\s1_hall_btn_cab.jpg`、`cN\shots\key54\run_wide.json`、`cN\shots\elev12\run_wide.json`。

## 5. 三图完整功能实测（桌面 CopyFromScreen，Steam 截图 0）

脚本：`scripts\run_func_full_r613.ps1` + `scripts\r613_func_test.cfg`（临时测试图 `sgmb_r613func_city_cN`，拷自各图最终 baked BSP + patched NAV，结束移回归档）。

| 图 | READY | T_F3_ARRIVED | 闸1前呼梯锁定 | 闸1解锁后 F1 呼梯 | 闸2前防火门 | 闸2后防火门 | 产物 |
|---|---|---|---|---|---|---|---|
| city_c1 | 24.1s | 15.6s | `f07/f08` 无效且电梯留 3F | `f11-f15` 下行到站并自动开门/关回 | `f16-f18` +use 1s/3s 仍关 | `f20-f24` 1s 滑开→8s 全开→18s 自关 | `c1\logs\func_full\` 26 jpg |
| city_c2 | 17.7s | 15.6s | `f07/f08` 同上（f08 门缝见轿厢门） | `f12-f15` 到站见 6 金按钮并全开/关回 | `f16-f18` 同上 | `f20-f24` 全开见 7F 空间并自关 | `c2\logs\func_full\` 26 jpg |
| city_c3 | 17.5s | 15.6s | `f07/f08` 同上（f08 门缝见轿厢门/角色轮廓） | `f12-f15` 同上 | `f16-f18` 同上（f17/f18 保持关闭） | `f20-f24` 同上 | `c3\logs\func_full\` 26 jpg |

- 三图 `f00_f1_hallbtn_initial`、`f01/f02` 轿厢面板与 f3 瞄准、`f03` 到 3F、`f04-f06` 3F 厅门自动开合均已拍得；三图 `f14` 均见厅门全开、轿厢 6 个金色选层按钮；`f22` 均见防火门全开后的 7F 空间。
- 日志：各图 `logs\func_full\func_full_progress.log`（全部 `SHOT_OK`，无 `SHOT_FAIL`，末尾 `FUNC_FULL_DONE`）。
- 已知口径：`f18b` W 键模拟输入未生效，不作穿行阻挡结论；防火门实体为实心 brush 且 locked 时 +use 无效、画面保持关闭。

## 6. 清理与交付

- 游戏目录 `left4dead2\maps` 下 `city_cN.*`、`sgmb_city_cN.*`、`cfg\r613_*.cfg`、`console.log` 已全部 Move-Item 至 `D:\L4D2_Work\_r613_functional_fix\game_cleanup_archive\`（共 15 个文件），游戏目录残留 0。
- Steam `left4dead2\screenshots` 文件数 **0**（全程桌面 `CopyFromScreen`，未使用游戏内 `screenshot`）。
- 图片上限整理：R613 活动证据 378 张（c1 174 / c2 102 / c3 102）+ `_r608_metro_c1` 72 张 = **450 ≤ 500**；旧诊断/旧轮图片（c1 `func_test`、`archive_func_full_pre_lockfix`、R611 Test B、R609 c3、R608 c2 共 197 张）以 `Move-Item` 移入 `D:\L4D2_Work\_archive_pre_r613\`，未永久删除。
- 本地提交：`R613: city三图电梯/闸门刷子实体修复与全链验收(门禁100,功能实测三图通过)`；仅 `git add tool/lib/city_tower.mjs reports/r613_city_functional_entities.md`，未 push。

## 7. 信心指数

**9 / 10**。三图生成/编译/烘焙/NAV/实拍/门禁/功能实测均有逐图一手文件与图像证据；扣分项为既有 fog NOT_MET 未消除、闸1 锁定判定依赖 f08 画面门后轿厢门/框而非数值探针、f18b 步行阻挡因模拟按键未生效未采信。