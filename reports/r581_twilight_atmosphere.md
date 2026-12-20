# R581：city_c3 黄昏紫雾霓虹夜景 + 招牌贴图方向纠偏（垂直翻转）

> 承接 R580（`c5c11f5`）。本轮只改贴图生成器与 city_c3 氛围参数，并把 R580 招牌方向误判彻底纠正；本地提交、不 push。
> 用户反馈「没有霓虹灯，氛围，懂？」——R580 解决了白天阴天下的灯箱/灯管/灯带存在性，R581 解决「白天灰雾把霓虹吃没」与「招牌上下颠倒」两个观感硬伤，使霓虹真正成为夜景主视觉。

## 1. 改动

### 1.1 贴图方向纠偏（`tool/make_r580_neon.py`）
- **根因**：`tool/lib/vmf.mjs` 的 `axesFor()` 对竖直墙面由 `u = cross(+Z, N)`、`v = cross(N, u)` 得出 `v = +Z`（向上递增）；而 Source 纹理 `v=0` 对应图片**顶部**，因此灯箱招牌在游戏里上下颠倒（左右方向正确）。R580 当时误判为「u 轴左右镜像」做了 `ImageOps.mirror`，结果变成上下颠倒 + 左右镜像 = 180° 旋转，游戏内仍不可读。
- **修正**：5 张招牌 VTF 写入前改为 `ImageOps.flip(img)`（仅垂直翻转），u 方向保持正向；VMT 注释同步更新为「VTF 垂直翻转以抵消 v 轴向上映射」。预览联络表仍保留正向可读版。
- **证据**：
  - R580 历史（错误方向）：`_r580_c3/preview/crop_entry_new.jpg`、`_r580_c3/preview/cmp_sign_orientation.jpg`
  - R581 两次复核：`_r581_twilight/preview/crop_sign_smoke6.jpg`（只恢复正向 VTF，仍上下颠倒）→ `_r581_twilight/preview/crop_sign_smoke6b.jpg`（仅垂直翻转后「城市中心 / CITY CENTER」正读）
  - 全量：`_r581_twilight/preview/key54/s2_entry_close.jpg`（「城市中心 / CITY CENTER」）、`s3_west_sign.jpg`（「霓虹酒店」）、`s4_east_sign.jpg`（「电玩城」）、`s1_front.jpg`（「夜市」「24H 便利店」）全部正读。
- R580 报告 `reports/r580_neon_atmosphere.md` 中关于「招牌正读」的旧结论已在本次同步纠偏，避免后续误引。

### 1.2 黄昏紫雾氛围参数（本机实测采用）
- 在 R580b 同源几何与霓虹刷（41 刷 + 20 彩光，`city_tower.mjs` 自 `c5c11f5` 起未再改）基础上，city_c3 生成命令追加：
  ```
  --time-of-day dusk --weather clear --fog-color "92 70 146"
  ```
- 抽签结果（`_r581_twilight/logs/gen_run.log`）：天空盒 `sky_l4d_c4m1_hdr`（dusk 候选 3）、天气「晴天（clear） · 黄昏（dusk）」、雾 `92 70 146 · 2130~7100 · 密度 0.85`；vrad 白天阴天环境光被替换为黄昏暖主光 + 冷紫环境光（`light_environment` 实测参数对比记录在 `_r580_c3/cmp_sky.py`）。
- 几何未变：`BRUSH-AUDIT solids=8172 faces=48760 dupPlanes=0 boundsOut=0 maxCoord=6350 portalUpper=48760`，与 R580b 完全一致，因此 NAV 按「几何未变零成本复用」策略直接复用 R580b harness 生成的 `city_c3.gen.nav`（16,007,036 B），仅按 R581 BSP 新大小重新补丁。

## 2. 全链验收（R581 final，全部通过）

### 2.1 生成与编译
- VMF：`D:\L4D2_Work\_r581_twilight\gen\city_c3.vmf`（14,389,808 B，8172 刷 / 48760 面）。
- 编译：`build_stage_compile.ps1 -VbspRetries 6 -LogDir ...\gen\stage_logs`；`stage_compile_report.json`：vbsp 7.49s（`vbsp_tries=6`，仅历史已知 `Warning: Fell out of small block heap!`）、vvis 17.31s（`numportals=12566`）、vrad `-both` 297.09s，合计 321.89s；`vrad Warning=0 / Error=0 / parallel=0`。
- BSP：`gen/city_c3.bsp` = **46,479,864 B**（R580b 46,441,672 B，+38,192 B，来自黄昏光照/HDR 差异）。

### 2.2 NAV（复用同几何 + 重补丁）
- `r512_nav_patch_bspsize.mjs --nav gen\navgen\city_c3.gen.nav --bsp gen\city_c3.bsp --out gen\patched\city_c3.nav` → `NAV_PATCH_OK=1 old=46571477 new=46479864 bytes=16007036`。
- `r494_nav_gate.py`（`nav_gate.json`）：**areas=8668 / comps=98 / main_share=0.9701（97.01%）/ outside_main=259**；严口径 FAIL（98 > 8）为历史已知非阻塞，主连通 PASS。
- `nav_stats.json` / `nav_polys.json` 与 R580b 同值（同 NAV 字节）。

### 2.3 离线门禁（`gate_r581.json`）
- **QUALITY_SCORE = 100 / 100**（nav25 / mat20 / expo15 / door15 / vrad10 / roof15）；**PASS 23 / NOT_MET 0 / UNKNOWN 0 / MISMATCH 0 / INFO 1**；`NOT_MET/UNKNOWN = 0 / 24`。
- 材质：dominant **13.17%**（`ground_plaza_city_b`）、top3 38.30%、distinct **52**、crosscheck 0.00pp。
- 走廊：repeat_adjacent 17.46% / 980 组、repeat_max 0.17%；屋顶 flat 0.00%（0 张可走面 / 91,799,578 u²）。
- 门净宽 56.0u / 3 门；雾 7100/7490=0.948、7100/12700=0.559、密度 0.85；family 6 类；roof_form ridge2/slope2/mat3；facade_coverage 100%（27/27，INFO）。
- NAV：main 97.01%（areas 8668 comps 98 outside 259）；vrad parallel 0。
- 亮度：brush_luma 零 **12.2%** / 面均亮 **128.4** / 17,678 面（纯黑 913）；solids 8172 dupPlanes 0；maxCoord 6350 faces 48760；portal 12566。
- 实拍 54 张（`shots/key54`）：门禁口径 worst overexp **8.62%**（`r581_shot_R581_l_-4740.0_-3370.0_640.0_左.png`），整组 **mean 105.13**；暗片 **0/54**，最暗 `r581_shot_R581_b_-3404.4_-4940.0_640.0_后.png` mean **70.15**（阈值 ≥40）。
  - 实拍脚本自身口径（`logs/key54_shoot.log`）：54/54 ok、判废 0；最高过曝 17%（west_sign 后向）、最低亮度 71.1（front 后向），两口径均远高于/低于红线。
- determinism.golden：match=3 / mismatch=0。

### 2.4 city 探针（`city_probe_r581.json/.md`）
- **PASS 16/16（UNKNOWN 0 / FAIL 0）**：P1 8 层、P2 38 空间、P3 环路 3、P4 竖向通道 3 / 电梯停靠 6、P5 单向落差 2、P6 锁钥/闸门 2、P7 绕行断点 2、P8 主线步行 ≈15020u、P9 门净宽 56u、P10 `nav=0.9701 gate=100 not_met=0`、P10b 主分量 F1–F8 = 45/20/21/38/11/41/18/20、X3 9/9、P11 电梯实拍 12 张（同几何沿用 R578 `shots/elev12`）、P12 8/8、X1 8/8、X2 1F 挑高 288u。

## 3. 实拍与目视结论（9 站 54 张，`shots/key54`）

| 站点 | 6 向亮度范围 | 最大过曝（脚本口径） | 目视要点（联络表 `preview/key54/s*.jpg`） |
| --- | --- | --- | --- |
| front | 71.1–126.2 | 2% | 暗色黄昏天幕下紫/青霓虹框出整栋塔楼；「城市中心 / CITY CENTER」+ 两侧「夜市」「24H 便利店」正读；两根霓虹门柱与雨棚品红/青包边高对比 |
| entry_close | 79.9–136.3 | 3% | 「城市中心 / CITY CENTER」清晰正读；雨棚下暖光门厅与品红边带形成冷紫天空—暖门厅—霓虹描边三层 |
| west_sign | 71.3–138.5 | 17% | 西立面「霓虹酒店」紫色灯箱正读；背景紫蓝暮色塔群；F1 踢脚青线贯通西立面 |
| east_sign | 100.9–144.2 | 5% | 东立面「电玩城 / ARCADE」正读；远处街道塔群在暮色下呈蓝紫剪影，城市中心感明显 |
| east_aerial | 82.3–120.6 | 4% | 塔冠/邻楼蓝紫玻璃幕墙在暮色天幕下发亮，天际线立面层次清晰（R580 白天阴天时为灰白天幕） |
| lobby | 116.1–164.9 | 16% | 暖色大堂保留，左前玻璃映出室外紫粉霓虹反光，踢脚青线环绕 |
| f5_rest | 88.0–166.3 | 16%（向上看天花） | 窗外暮色蓝紫楼群透玻璃可见，窗内暖光吧台 + 青色灯带仍清晰 |
| f7_at | 80.4–150.6 | 8% | 天花四边青/品红霓虹灯槽亮起，窗外紫蓝夜色与室内木饰面形成对比 |
| f8_obs | 84.2–102.7 | 6% | 观景层天花青/品红灯槽 + 四周落地窗暮色街景，氛围统一 |

## 4. 过程中发现并修正的问题（记录）

1. **R580 招牌方向误判**：R580 报告与总结误把「上下颠倒」当作「左右镜像」并只做水平翻转；R581 全量首轮（20:42 前）发现招牌仍呈 180° 旋转，立即停掉拍摄并恢复 BSP/NAV，随后用 `crop_sign.py` 放大对比 + `vmf.mjs` `axesFor` 推导确认是 v 轴向上映射，改为 `ImageOps.flip` 后二次 smoke6 复核正读，再跑最终 54 张。
2. **中断恢复**：停拍后确认 `left4dead2` 进程 0、游戏目录 `sgmb_city_c3.bsp` 哈希与 R581 final 一致；`RESTORED=True`。
3. **R581 首版 VMF 旧代码**：本轮开始先用 R580b 最新代码重新生成 `_r581_twilight/gen/city_c3.vmf`（含室内 9 刷与 F1 降亮），再编译，避免沿用旧版 8163 刷 VMF。

## 5. 残留与下一步

1. **city_c1 / city_c2 尚未同步 R580/R581 霓虹与黄昏紫雾**：`buildNeonAtmosphere` 在 `buildCityTower` 内是无条件调用（`city_tower.mjs:476`），因此用新代码重生成即会带霓虹；但 R580 起两图尚未重生成 VMF、编译、NAV、实拍与 gate/probe（当前游戏内 `city_c1.bsp`/`city_c2.bsp` 仍是 12-20 14:05/14:23 的旧构建）。下一步须分别重跑全链，确认两图刷数不超 8192、霓虹与招牌曝光通过后，再把 city 三图一并视为 R581 收口。
2. **R581 仍是专项 54 张**：全量 216 张实拍尚未跑；R564 提级交付前按惯例需回补。
3. **刷数余量 20（8172/8192）**：若后续再加灯槽/招牌背面背板，需先合并或替换旧装饰刷，避免超 VMF 上限。
4. **灯箱背面**：从室内透过落地窗看室外灯箱背面仍是镜像贴图，必要时给 5 块招牌各加一块深色背板（+5 刷，余量 20 可容纳）。
5. 清理：`_r581_twilight/shots/smoke12`、`smoke6`、`smoke6b`、`verify_smoke*`、`_r580_c3/shots/key60` 等历史批次仍占盘未回收；不影响仓库与游戏目录（游戏 `maps\sgmb_city_c3.bsp/.nav` 已恢复为 R581 final）。

## 6. 复现命令

```powershell
# 1) 生成霓虹材质（含招牌垂直翻转）
python D:\L4D2_Work\repo\tool\make_r580_neon.py
# 2) 生成 R581 黄昏紫雾 VMF
Set-Location D:\L4D2_Work\repo
node tool\coord2map.mjs --center 22.817,108.3665 --radius 120 --seed 3004 --name city_c3 --no-osm `
  --out D:\L4D2_Work\_r581_twilight\gen --no-compile --terrain proc --flat-ground --curbs --crosswalks `
  --fog-end 7100 --fog-start 2130 --time-of-day dusk --weather clear --fog-color "92 70 146"
# 3) 编译
powershell -NoProfile -ExecutionPolicy Bypass -File tool\build_stage_compile.ps1 `
  -Vmf D:\L4D2_Work\_r581_twilight\gen\city_c3.vmf -VbspRetries 6 -LogDir D:\L4D2_Work\_r581_twilight\gen\stage_logs
# 4) 复用同几何 NAV 并按新 BSP 补丁
node tool\r512_nav_patch_bspsize.mjs --nav D:\L4D2_Work\_r581_twilight\gen\navgen\city_c3.gen.nav `
  --bsp D:\L4D2_Work\_r581_twilight\gen\city_c3.bsp --out D:\L4D2_Work\_r581_twilight\gen\patched\city_c3.nav
# 5) 54 张实拍（含 9 站联络表）
powershell -NoProfile -ExecutionPolicy Bypass -File D:\L4D2_Work\_r581_twilight\run_r581_shoot.ps1
# 6) gate + city probe
powershell -NoProfile -ExecutionPolicy Bypass -File D:\L4D2_Work\_r581_twilight\run_r581_gate_probe.ps1
```

## 7. 关键证据路径清单
- 生成/编译：`_r581_twilight\gen\city_c3.vmf`、`_r581_twilight\gen\stage_logs\stage_compile_report.json`、`vbsp_city_c3.retry5.log`、`vvis_city_c3.log`、`vrad_city_c3.log.both`
- NAV：`_r581_twilight\gen\patched\city_c3.nav`、`_r581_twilight\nav_gate.json`、`_r581_twilight\nav_stats.json`、`_r581_twilight\nav_polys.json`
- 门禁/探针：`_r581_twilight\gate_r581.json`、`_r581_twilight\logs\gate_r581.log`、`_r581_twilight\city_probe_r581.json`、`_r581_twilight\city_probe_r581.md`
- 实拍：`_r581_twilight\shots\key54\`（54 张 + `run_wide.json`）、`_r581_twilight\logs\key54_shoot.log`、`_r581_twilight\preview\key54\s1_front.jpg … s9_f8_obs.jpg`
- 招牌方向对照：`_r581_twilight\preview\crop_sign_smoke6b.jpg`（正读）、`_r581_twilight\preview\crop_sign_smoke12.jpg`（180°错误）、`_r581_twilight\preview\crop_sign_smoke6.jpg`（仅上下颠倒）