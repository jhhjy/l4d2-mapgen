# R577–R578：city_c3 内装 / 徽章贴花 / 广场天花 / 天台与远景城市天际线收口

> 用户指令：「继续工作/工作一个星期/不要停/不要偷懒」「更多更有效的学习」「最后要给我看成品图片」。
> 本轮由主代理直接裁定并落地（质量优先、判据不变、数字附验证来源）；仅本地 commit，不 push GitHub。
> R577 的代码与 R578 改动同处 `tool/lib/city_tower.mjs`，故合并为一个本地提交 `R578:`。

## 1. 本轮改动清单（全部带中文注释）

| 模块 | 文件 | 改动 | 验证 |
| --- | --- | --- | --- |
| F1 大堂 | `tool/lib/city_tower.mjs`、`tool/make_r577_emblem.py` | 地面青铜徽章 infodecal；R578 修 VTF 头 `flags=EMPTY` → `VTFFlags.EIGHTBITALPHA(0x2000)` | 复拍 `shots/lobby_fix` 6/6 ok，0 判废；下视不再黑底，徽章半透明压在水磨石上 |
| F4 服务器层 | `tool/lib/city_tower.mjs` | 24 列深炭灰机柜岛（西/东各 9 + 南/北各 3，`addDetail 120×60×128`）+ 端头机柜 + NOC 工位 | `shots/key90` f4_off 6 向 ok；VMF 签名 `aisle:24-rack-rows+noc-workstations` |
| F5 餐厅 | `tool/lib/city_tower.mjs` | 沿用 R577：吧台 + 11 餐桌椅 + 沙发组 + 玻璃幕墙 | `shots/key90` f5_rest/f5_dine 各 6 向 ok |
| F6 设备层 | `tool/lib/city_tower.mjs` | 撤 5 只 160³ 空白盒；换 `diesel_pump`×4、`hotel_rooftop_equip001`×4、`vent_large1`×3、`acunit01`×2、小设备箱 ×8、`electricalbox01`×2、顶部风管 ×4 | `shots/key90` f6_eq/f6_room 各 6 向 ok；vbsp 未删任何新模型 |
| F7 空中大堂/休息廊 | `tool/lib/city_tower.mjs` | 沿用 R577：沙发组、长椅、绿植；F6 撤 `tank_medium` 后穿板锈罐消失 | `shots/key90` f7_at/f7_lng 各 6 向 ok |
| F8 观景层 | `tool/lib/city_tower.mjs` | 长椅 ×7、大绿植 ×5、展台 `mall_display_06×4`/`07×1`，保留 5 道蛇形排队栏 | `shots/key90` f8_obs/f8_hall 各 6 向 ok |
| 天台 | `tool/lib/city_tower.mjs` | 撤水塔；天台板改浅灰混凝土(`facade_concrete`，uv 0.25)；5 个设备群岛 + 水箱×3/烟囱群×3/机组×4/风机×2/空调×2/卫星锅×2/柴油泵×1；观景长椅×4、绿植×4、暖光 ×1 | `shots/key90` roof_view/roof_mach 各 6 向 ok；roof_view 前方已无水塔遮挡 |
| 远景天际线 | `tool/lib/city_center.mjs`、`tool/coord2map.mjs` | 新增 `BACKDROP_TOWERS` 15 栋（西 5 / 南 6 / 东南—东 4）与 `buildBackdropSkyline()`，全部落在世界边界外，不耗 rng、不进 obstacles | `logs/gen_run.log`「远景城市幕墙：15 栋」；far_w_u / far_se2_u / far_e_u 实拍地平线被玻璃/石材高楼填满 |
| 广场石材 | `tool/r572_plaza_vtf.py` | `ground_plaza_city` 压暗偏冷（104/572/-7/4/(46,48,52)/128）、`ground_plaza_city_b`（112/573/-6/2/(56,58,62)/132） | 预览 `_r572/preview/plaza_pair.jpg`；far_e 过曝从 R576 的 48% 降到 4.65%（gate worst） |
| 天花 | `tool/make_r567_interior.py` | `ceiling_tile` 基色压冷压暗，回标定均值 0.766→0.575（≈147，原 195） | `f5_rest_u` 过曝 43%→16%（mean 165.3）；`f7_at_u` 33%→2%（mean 147.1） |
| 雾参数（判据不变） | 生成命令 `--fog-end 7100 --fog-start 2130` | 15 栋剪影把 bbox `maxCoord` 从 5332.5 扩到 6350 → 门禁短边 10665→12700u，旧 fogend 6130 比值 0.483 触 NOT_MET；按短边比例把雾终抬到 7100u（farz 自动 7490u），雾起保持 30% 比例 2130u | 门禁 `fog.end<=0.95*farz` 0.948 PASS、`fog.end>=0.55*短边` 0.559 PASS |
| 工具链踩坑 | `tool/make_r577_emblem.py` | srctools 写 VTF 默认 flags=EMPTY，引擎按无 Alpha 采样导致黑底；显式 `vtf.flags |= VTFFlags.EIGHTBITALPHA` | 读回 VTF `flags=VTFFlags.EIGHTBITALPHA(9 mips)`；`preview/emblem_vtf_readback.jpg` 透明底双环罗盘退台塔 |

## 2. 全链验收（city_c3，R578 final）

- **VMF**：`D:\L4D2_Work\_r578_c3\gen\city_c3.vmf`；`BRUSH-AUDIT solids=8097 faces=48310 dupPlanes=0 boundsOut=0 maxCoord=6350`（余量 8192-8097=95）。
- **编译**：`tool/build_stage_compile.ps1 -VbspRetries 6`；vbsp 第 6 次重试成功（7.1s，`stage_logs/vbsp_city_c3.retry5.log`，仅历史已知 `Fell out of small block heap!` / `Cannot build Physics2 data`，无模型被删）；vvis 17.3s；vrad 277.5s，无 parallel 警告；最终 `gen/city_c3.bsp` = **46,071,284 B**。日志 `gen/stage_logs/stage_compile_report.json`、`vrad_city_c3.log.both`。
- **NAV**：`navharness/city_c3.bsp` 46,043,486 B → 游戏生成 80.5s → `gen/navgen/city_c3.gen.nav` 15,898,134 B → `gen/patched/city_c3.nav` 15,898,134 B（`NAV_PATCH_OK old=46043486 new=46071284`）。`nav_gate.json`：**areas=8630 / comps=98 / main_share=97.00% / outside_main=259**；r494 严口径仍按历史已知标 FAIL（连通块 98>8，不阻塞主连通率≥95% PASS）。
- **门禁**：`tool/gate.ps1 ... -Shots shots/fog15 -Json gate_r578.json` → **QUALITY_SCORE 100/100**（nav25/mat20/expo15/door15/vrad10/roof15）；**PASS 23 / NOT_MET 0 / UNKNOWN 0 / MISMATCH 0 / INFO 1**。
  - 材质：dominant 13.19% `ground_plaza_city_b`、top3 38.37%、distinct 40、crosscheck 0.00pp；
  - 重复：adjacent 17.49%、max_group 0.17%；roof.flat 0.00%（0 张可走面 / 91,799,578 u²）；
  - 光照：vrad parallel 0；brush luma 零 12.1% / 均亮 129.3（17432 面）；
  - 实拍：15 张最坏过曝 **4.65%**（far_e_u），暗片 0/15，最暗 mean 46.58；portal 12566；
  - 雾：7100/7490 = 0.948；7100/12700 = 0.559；确定性 golden match=3 mismatch=0。
- **city 探针**：`city_probe_r578.json/.md` → **PASS 16/16（UNKNOWN 0 / FAIL 0）**。首跑时本轮 shots 尚无电梯标签，P11 为 0 张 FAIL；补拍 `shots/elev12` 后同参数复跑，**P11 PASS 12 张（阈值 ≥6）**，其余 15 项保持 PASS。P4 竖向通道 3 条/电梯停靠 6；P8 主线下界 15020u（1F→天台 5913u / 1F→8F 4264u）；P10b 分层并入主分量 F1–F8 = 45/20/21/38/11/41/18/20；X3 9/9 层；X1 8/8。

## 3. 实拍批次（全部 `-UseMarker`）

| 批次 | 计划 | 张数 | 结果 | 证据 |
| --- | --- | --- | --- | --- |
| preview12 | `_r577_c3/plan_r577_preview12.json` | 12 | 12/12 ok，判废 0 | `shots/preview12`、`preview/preview12_sheet.jpg` |
| key90 | `plan_r578_key90.json`（15 站×6 向） | 90 | 90/90 ok，判废 0 | `shots/key90`、`preview/key90/s1..s15_*.jpg`、`logs/key90_shoot.log` |
| lobby_fix | `plan_r578_lobby6.json` | 6 | 6/6 ok，判废 0；lobby_d mean 170.7，过曝 4% | `shots/lobby_fix`、`preview/lobby_fix/s1_lobby.jpg` |
| fog15 | `plan_r578b_fog15.json`（preview12 + 远景上向 3） | 15 | 15/15 ok，判废 0 | `shots/fog15`、`preview/fog15_sheet.jpg`、`logs/fog15_shoot.log` |
| elev12 | `plan_r578_elev12.json`（hall_btn + cab 各 6 向） | 12 | 12/12 ok，判废 0；亮度 99.6–147.2，过曝最高 3% | `shots/elev12`、`logs/elev12_shoot.log`、`preview/elev12/s1_hall_btn.jpg`、`s2_cab.jpg` |

- 实拍之前误改 VTF 的旧 `key90/s1_lobby.jpg` 保留为缺陷证据（黑底），最终验收以 `lobby_fix/s1_lobby.jpg` 为准。
- 目视结论：大堂徽章透明叠地成立；电梯厅呼梯面板与轿厢（门开向大堂，可见外部水磨石与玻璃幕墙外楼群）在 12 张图中确认仍可用，轿厢为米色石材内壁；F4 深色机柜、F5 餐桌/吧台/玻璃城市景、F6 真实设备/配电柜/风管、F7 沙发绿植、F8 展台长椅绿植、天台设备群岛与观景座席均已出现在画面；far_w_u/far_se2_u/far_e_u 原先裸露的荒漠地平线已被远近两层高楼天际线封住；广场冷灰地面没有过曝。

## 4. 照片暴露的 R579 候选（不阻塞 R578 门禁）

1. **室内大面积空白墙**：F5 `f5_dine` 前向整面灰混凝土墙；F7 `f7_at` 右向、`f7_lng` 前/后向大块亮米色石墙；F8 `f8_obs` 前向米色大理石核心墙占半屏。→ 下一轮加背光标识/木格栅/挂画/展板/自动售货机等表面设计，而不是继续堆空盒。
2. **F7 `f7_at` 前/左被大绿植叶片挡镜头**：需微调该绿植位置或机位，避免验收图被叶子遮住一半。
3. **F4 中央环廊仍偏空**：24 列机柜贴外墙，镜头所在内圈以水磨石通道为主；可评估在内圈加 2 组岛式机柜/玻璃隔断。
4. **天台环梁/核心墙**：`roof_view` 仍有二道灰色水平环梁横过天空（原建筑冠部），`roof_mach` 前向为大块空白核心墙 + 深色金属板；可设计格栅/女儿墙遮挡或做屋面楼梯间门头。
5. **far_e 左前（西北方向）仍有窄条荒地地平线**；皮卡后轮下白盒仍在（R576 遗留，非本轮改动）。
6. 石阶/金属栏杆等细节与「城市中心感」还差夜景霓虹、街道家具密度；待下一批。

## 5. 复现命令

```powershell
# VMF
node tool\coord2map.mjs --center 22.817,108.3665 --radius 120 --seed 3004 --name city_c3 --no-osm `
  --out D:\L4D2_Work\_r578_c3\gen --no-compile --terrain proc --flat-ground --curbs --crosswalks `
  --fog-end 7100 --fog-start 2130
# 编译
powershell -NoProfile -ExecutionPolicy Bypass -File tool\build_stage_compile.ps1 `
  -Vmf D:\L4D2_Work\_r578_c3\gen\city_c3.vmf -VbspRetries 6 -LogDir D:\L4D2_Work\_r578_c3\gen\stage_logs
# 徽章 VTF（含 EIGHTBITALPHA）
python tool\make_r577_emblem.py
```