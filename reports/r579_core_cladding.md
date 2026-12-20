# R579：city_c3 核心筒饰面专项（F4–F8 空白核心墙精装 + F7 北侧绿植让出机位视线）

> 触发：R578 实拍复盘列出的首条候选——`f5_dine` 前向整面灰墙、`f7_at` 右向/f7_lng 长条亮米白大理石墙、`f8_obs` 前向半屏米白墙、`f6_room` 空白墙。
> 本轮仅本地 commit，不 push。判据阈值未改；雾参数沿用 R578 的 2130~7100。

## 1. 改动（`tool/lib/city_tower.mjs`，全中文注释）

1. **核心筒外皮包板 `cladCoreFaces`**：在 `layoutForFloor` 内新增，沿核心筒外皮（±368）加 8u 厚 `func_detail` 饰面板，z0+6..z0+138，上下各留 6u 阴影缝；门洞/楼梯出口两侧各让 2u，不缩窄 56u 净宽。
   - 门洞分段与既有骨架一致：F4/F6/F8 四面中心门洞（每面两段）；F5 南墙 `x=-302` 楼梯出口；F7 南墙 `x=+302` 楼梯出口。
   - 主题材质：F4 服务器层/F8 观景层 `towerClad` 深炭灰石墨铝板（uv 0.05）；F5 餐厅/F7 空中大堂 `doorWood` 胡桃木饰面（uv 0.05）；F6 设备层 `wallAlt` 拉丝钢板（uv 0.075）。
   - 刷数：F4 8 + F5 5 + F6 8 + F7 5 + F8 8 = **34 刷**；总 solids 8097 → **8131**（上限 8192，余 61）。
2. **F7 北侧绿植二次外移**：R579 首拍时 `(±320,620)` 仍挡 `f7_at(179,570)`/`f7_lng(-471,570)` 前向（yaw0 朝 +x），改贴北幕墙内侧 `(±320,750)`，横向偏离视轴约 50°；复拍两站 12 张镜头全开。

## 2. 全链验收（R579b final）

- **VMF**：`D:\L4D2_Work\_r579_c3\gen\city_c3.vmf`；`BRUSH-AUDIT solids=8131 faces=48514 dupPlanes=0 boundsOut=0 maxCoord=6350 portalUpper=48514`。
- **编译**：`build_stage_compile.ps1 -VbspRetries 6`；vbsp 第 6 次重试成功 7.19s（仅历史已知 `Fell out of small block heap!`），vvis 17.53s，vrad 278.47s（`-both`，parallel/Warning 0）；总 303.19s；最终 `gen/city_c3.bsp` = **46,243,956 B**（`gen/stage_logs/stage_compile_report.json` when 2026-12-20T19:08:02+08:00）。
- **NAV**：`navharness/city_c3.bsp` 46,370,974 B（759 entities）→ 生成 80s 产 `gen/navgen/city_c3.gen.nav` **16,013,825 B** → `r512_nav_patch_bspsize` 补丁 `gen/patched/city_c3.nav`（`old=46370974 new=46243956 bytes=16013825`）。R579b 重编只改 2 个 prop 原点，`BRUSH-AUDIT` solids/faces 与首编完全一致，世界几何未变，沿用同几何 NAV。
  - `r494_nav_gate.py`：**areas=8651 / comps=98 / main_share=0.9701（97.01%）/ outside_main=259**；严口径仍按已知 FAIL（98>8），主连通 PASS。`make_nav_polys.py`：`areas=8651 comps=98 main=8392`。
  - 较 R578：areas 8630→8651（+21），main 97.00%→97.01%，outside 259 持平。
- **门禁**：`gate.ps1 -Shots shots/key60 -Json gate_r579.json` → **QUALITY_SCORE 100/100**（nav25 mat20 expo15 door15 vrad10 roof15）；**PASS 23 / NOT_MET 0 / UNKNOWN 0 / MISMATCH 0 / INFO 1**。
  - mat.dominant 13.18%（ground_plaza_city_b）、top3 38.32%、distinct 40、crosscheck 0.00pp；
  - corridor.repeat_adjacent 17.47%/980 组、repeat_max 0.17%；roof.flat 0.00%（0 张可走面 / 91,799,578 u²）；
  - door_clear 56.0u/3 门；fog 7100/7490=0.948、7100/12700=0.559、密度 0.85；family 6 类、roof_form ridge2/slope2/mat3；
  - nav.main 97.01% areas8651 comps98 outside259 PASS；vrad parallel 0；
  - brush_luma 零 12.3% / 均亮 128.9 / 17537 面（纯黑 926）；solids 8131 dupPlanes 0；maxCoord 6350 faces 48514；portal 12566；
  - 实拍 60 张 worst overexp **4.50%**（far_e 上向），整组 mean 97.66；暗片 0/60，最暗 mean 55.92；determinism match=3 mismatch=0。
- **city 探针**：`city_probe_r579.json/.md` → **PASS 16/16（UNKNOWN 0 / FAIL 0）**；P11 电梯 12 张沿用 R578 `shots/elev12`（R579 未改电梯/门洞，仅提供同电梯实拍证据），其余 15 项按 R579 新 VMF/NAV/gate 计算；P8 主线下界 15020u；P10b F1–F8 主分量 45/20/21/38/11/41/18/20；X3 9/9；X1 8/8。

## 3. 实拍（全部 `-UseMarker`，`r526_shoot36.ps1`）

| 批次 | 站 | 张数 | 结果 | 证据 |
| --- | --- | --- | --- | --- |
| key60（首拍） | f4_off,f5_rest,f5_dine,f6_eq,f6_room,f7_at,f7_lng,f8_obs,f8_hall,far_e ×6 向 | 60 | 60/60 ok，判废 0 | `shots/key60`、`logs/key60_shoot.log` |
| f7fix（R579b 补拍） | f7_at,f7_lng ×6 向 | 12 | 12/12 ok，判废 0；覆盖回 `shots/key60` 同名 12 张 | `shots/f7fix`、`logs/f7fix_shoot.log`、`plan_r579_f7fix12.json` |
| 联络表 | key60 全 10 站 | 10 张 | 重生成（含新 f7_at/f7_lng） | `preview/key60/s1_f4_off..s10_far_e.jpg` |

目视结论（证据均为逐张读图，非仅日志）：
- `f5_dine` 前向：整面灰墙 → 整幅胡桃木饰面（上/下 6u 阴影缝），与餐厅暖色家具协调，侧向/后向餐桌与吧台保持；见 `preview/key60/s3_f5_dine.jpg`。
- `f4_off`：核心筒改深炭灰石墨铝板，与 24 列深色机柜岛同色系；见 `s1_f4_off.jpg`。
- `f6_eq`/`f6_room`：核心面为拉丝钢板，配电箱/开关凸出其上像设备墙面；`preview/key60/s4_f6_eq.jpg`、`s5_f6_room.jpg`。
- `f7_at`/`f7_lng`：亮米白大墙 → 胡桃木；北侧绿植移到墙边后，`f7_at` 前向不再被叶片挡 1/3 画面，`f7_lng` 前向走廊视线全开，长椅/沙发/玻璃幕墙外楼群可见；`s6_f7_at.jpg`、`s7_f7_lng.jpg`。
- `f8_obs`：前向整面粉米白核心墙 → 深色铝板 + 门洞贯通的明暗层次，右侧楼梯与幕墙外楼群更突出；`s8_f8_obs.jpg`。
- `far_e`：广场冷灰不过曝，上向玻璃塔入画，worst 4.5%。

## 4. 残留问题（R580 候选，不阻塞 R579 门禁）

1. **饰面仍是整幅平板**：F5/F7 胡桃木大面积平铺，可加竖向拉丝铝嵌条/灯槽/楼层导视，但刷数预算只剩 61；建议下一轮先减掉无用旧细节刷再上。
2. **非核心墙的空白面**：`f6_room` 左上向一面浅灰大墙（外围结构墙内表面）、`f8_obs` 后向长条灰墙（外围墙）不在本次核心筒包板范围；可考虑用 prop_static 墙饰/展板覆盖，避免继续吃刷数。
3. **F6 拉丝钢过亮面**：`f6_eq` 左上向被灯光直打的钢板略泛白，后续可换成更暗的 `towerClad` 或增加灯罩角度。
4. 屋顶环梁/横梁、far_e 左前荒地带、皮卡后轮白盒（R576 遗留）仍在；属下一批几何/道具整理。
5. R579 实拍为 10 站 60 张专项，不含 216 全量；全量留到 city_c3 本轮系列改完后再拍。

## 5. 复现命令

```powershell
# VMF（与 R578 同参数）
node tool\coord2map.mjs --center 22.817,108.3665 --radius 120 --seed 3004 --name city_c3 --no-osm `
  --out D:\L4D2_Work\_r579_c3\gen --no-compile --terrain proc --flat-ground --curbs --crosswalks `
  --fog-end 7100 --fog-start 2130
# 编译
powershell -NoProfile -ExecutionPolicy Bypass -File tool\build_stage_compile.ps1 `
  -Vmf D:\L4D2_Work\_r579_c3\gen\city_c3.vmf -VbspRetries 6 -LogDir D:\L4D2_Work\_r579_c3\gen\stage_logs
# 实拍 / 补拍
powershell -NoProfile -ExecutionPolicy Bypass -File D:\L4D2_Work\_r579_c3\run_r579_shoot.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File D:\L4D2_Work\_r579_c3\run_r579_f7fix.ps1
```