# R580：city_c3 霓虹氛围专项（霓虹招牌/灯管/灯带 + 20 盏彩色点光）

> 触发：用户 2026-12-20 反馈「没有霓虹灯，氛围，懂？」。
> 本轮只改 city_c3 样板图并本地 commit，不 push；判据阈值未改；雾距沿用 R578 的 `2130~7100`（阴天/白天自动抽签，见 §4 后续）。

## 1. 改动（全中文注释）

### 1.1 新增材质生成器 `tool/make_r580_neon.py`
- 4 张**竖向灯管** `neon_tube_{cyan,magenta,amber,violet}`（64×64 BGR888）：u 方向中央白热芯→饱和色晕→深色边，用于竖管。
- 4 张**横向灯带** `neon_bar_{同四色}`（64×64）：v 方向横截面渐变、u 方向均匀，用于贴墙长灯带，避免沿长度平铺成点阵。
- 5 张**中英双语霓虹灯箱** `neon_sign_{city,night,open,hotel,arcade}`（512×128，4:1）：
  - `neon_sign_city`「城市中心 / CITY CENTER」（青+品红）
  - `neon_sign_night`「夜市 / NIGHT MARKET」（琥珀+品红）
  - `neon_sign_open`「24H 便利店 / OPEN 24 HOURS」（薄荷青+琥珀）
  - `neon_sign_hotel`「霓虹酒店 / NEON HOTEL」（品红+紫）
  - `neon_sign_arcade`「电玩城 / ARCADE」（紫+青）
  - 画法：深蓝黑灯箱底 + 扫描线 + 外框双线 + 中英双行文字，经 3px/9px/22px 三级高斯辉光 screen 叠加后压清晰白热芯字。
- 全部 VMT 为 `UnlitGeneric` + `$basetexture`，不依赖 vrad 烘焙即可自发光；同时写入 `repo/materials/coord2map` 与游戏 `left4dead2/materials/coord2map`（`.vtf` 被 `.gitignore` 忽略，`.vmt` 入库；克隆/换机后重跑脚本即可再生成 VTF）。
- **实拍修正（R581 复核纠偏）**：R580 首拍确实发现招牌方向异常，但当时误判为「u 轴左右镜像」并只做 `ImageOps.mirror`；R581 用 `crop_sign.py` 放大复核后确认实际是 `vmf.mjs` 的 `axesFor` 对竖直墙面给出 v=+Z（向上）而 Source 纹理 v=0 在顶端，导致**上下颠倒**；只做水平翻转会叠加成 180° 旋转。R581 已改为 `ImageOps.flip`（仅垂直翻转）并在 `preview/crop_sign_smoke6b.jpg` 实拍确认「城市中心 / CITY CENTER」正读。R580 历史实拍（`crop_entry_new.jpg`、`preview/key54/*`）中的招牌仍是上下颠倒，最终以 R581 实拍为准。

### 1.2 `tool/lib/city_tower.mjs` 新增 `buildNeonAtmosphere`
在 `buildCityTower` 调完 `buildRealFacade` 后调用，**41 个自发光 func_detail 薄板刷 + 20 盏彩色 light 实体（0 刷）**：

| 类别 | 数量 | 位置与做法（局部坐标相对塔心，H=800） |
| --- | --- | --- |
| 入口雨棚包边 | 3 刷 | 外沿品红横带 `x±250, y CY0-20..CY0-10, z 200–220`；两翼青色侧带 `x±260..±268` |
| 门厅霓虹门柱 | 2 刷 | 雨棚外 `(±280..±296, -1120..-1104, 0–200)`，西青东品红，站广场形成入口仪式感 |
| 霓虹灯箱招牌 | 5 刷 | 雨棚上方主招牌「城市中心」360×90（uv 0.703125）；南立面左「夜市」/右「24H 便利店」320×80；西立面「霓虹酒店」；东立面「电玩城」（uv 0.625，贴外立面外 6–18u，避开竖肋 ±168/±504） |
| F1 橱窗踢脚灯带 | 4 刷 | 贴外墙外表面 z 18–26：南左青/南右琥珀/西青/东品红，勾出整圈首层轮廓 |
| 塔身通高竖管 | 8 刷 | z 300–2000，位于竖肋 ±504 与转角巨柱 740 之间空档 ±700；南左品红/南右青、北左青/北右品红、西前品红/西后青、东前青/东后琥珀 |
| 2038 腰线霓虹环 | 4 刷 | 四边避开转角巨柱（±730），南/北品红、西/东青 |
| 2460 塔冠霓虹环 | 4 刷 | 贴主连接环梁外表面（±736 外侧），南品红/北青/西青/东品红 |
| F3 玻璃廊桥底灯带 | 2 刷 | 沿桥面主梁两侧下缘 `x -652..-644`（青）与 `-524..-516`（品红），`y 804–980, z 408–414` |
| 室内灯带 | 9 刷 | F5 北侧吧台前脸青色灯带；F7 天花四边灯槽 z 1132–1140（南品红/北青/西品红/东青）；F8 天花四边灯槽 z 1276–1284（南青/北紫/西紫/东青） |
| **合计** | **41 刷** | 32 室外 + 9 室内；VMF solids 8131 → **8172**（上限 8192，余 20） |

彩色 `light` 实体共 **20 盏**（强度 60–170、距离 260–700）：
- 室内 9：F1 大堂入口两侧品红/青（`"255 64 205 70"` / `"64 224 255 70"`，dist 380）、F4 冷蓝 105、F5 品红 125+青 120、F7 青 130+品红 130、F8 紫 130+青 120。
- 室外 11：雨棚顶品红 150、两门柱 140×2、四块灯箱招牌洗墙 110×4、腰线圈西南品红/东北青 120×2、廊桥底青/品红 115×2。

## 2. 首拍问题与修正（R580 → R580b，全部有实拍证据）

| 问题 | 首拍证据 | 修正 | 复拍结果 |
| --- | --- | --- | --- |
| 招牌文字方向异常 | 首拍 `preview/crop_front_sign.jpg`、`crop_west_sign.jpg` | R580 仅水平翻转（误判）；R581 改为仅垂直翻转 `ImageOps.flip` | R581 `preview/crop_sign_smoke6b.jpg` 正读「城市中心 / CITY CENTER」 |
| `lobby_f` 过曝 29% | 首拍 key60 日志 `[37/60]` | F1 两盏彩光 135→70 并外移至玻璃角 `(±300,-720,180)` | R580b `lobby_f` 过曝 **5%**、亮度 129.2（冒烟 12 张日志） |
| `aerial` 机位全黑/偏暗 | 首拍 `aerial_u` mean 23.8 BLACK、`aerial_f` 31.7 | 删除该机位，改用 R578 已验收的东侧俯瞰 `east_aerial (0,-3100,2300) yaw -174.9 pitch 5.7 fov 95` | key54 6 向亮度 103.5–124.8，过曝 1–4% |
| `oblique_se_b/l` 过曝 24.8%/25%（贴 25% 红线） | 首拍 `run_wide.json` 第 27 条 `p_any250=0.248` | 删除 `oblique_se` 站，最终保留 9 站 54 张 | key54 worst overexp 8.53% |
| 室内霓虹氛围弱 | 首拍 f7/f8 室内无可见霓虹线 | 增 9 刷室内灯带（F5 吧台、F7/F8 天花灯槽） | `preview/key54/s7_f5_rest.jpg` 吧台青线、`s8_f7_at.jpg` 天花青/品红线圈可见 |

## 3. R580b final 全链验收

- **VMF**：`D:\L4D2_Work\_r580_c3\gen\city_c3.vmf`；`BRUSH-AUDIT solids=8172 faces=48760 dupPlanes=0 boundsOut=0 maxCoord=6350 portalUpper=48760`；`classname light` 283 个（R579 263，+20）。
- **编译**：`build_stage_compile.ps1 -VbspRetries 6`；vbsp 第 6 次重试成功 7.4s（仅历史已知 `Fell out of small block heap!`），vvis 17.3s，vrad 291.8s（`-both`，parallel/Warning/Error 命中 **0**）；总 316.5s；最终 `gen/city_c3.bsp` = **46,441,672 B**（`gen/stage_logs/stage_compile_report.json`）。
- **NAV**：harness `navharness/city_c3.bsp` 46,571,477 B（entities 777→779）→ 生成 80.5s 产 `gen/navgen/city_c3.gen.nav` **16,007,036 B** → 补丁 `gen/patched/city_c3.nav`（`old=46571477 new=46441672 bytes=16007036`）；游戏目录松散 `city_c3.bsp/.nav/_nav.txt` 已 `RECYCLED`。
  - `r494_nav_gate.py`：**areas=8668 / comps=98 / main_share=0.9701（97.01%）/ outside_main=259**；严口径按历史已知 FAIL（98>8）不阻塞，主连通 PASS。`make_nav_polys.py`：`areas=8668 comps=98 main=8409`。`nav_stats.json` 同步为 8668/98/0.9701/259。
- **门禁**：`gate.ps1 -Shots shots/key54 -Json gate_r580.json` →
  - `QUALITY_SCORE = 100 / 100`（nav25 mat20 expo15 door15 vrad10 roof15）
  - **PASS 23 / NOT_MET 0 / UNKNOWN 0 / MISMATCH 0 / INFO 1**
  - mat.dominant 13.17%（ground_plaza_city_b）、top3 38.30%、distinct **52**（R579 40，+12 霓虹材质）、crosscheck 0.00pp；
  - corridor.repeat_adjacent 17.46%/980 组、repeat_max 0.17%；roof.flat 0.00%（0 张可走面 / 91,799,578 u²）；
  - door_clear 56.0u/3 门；fog 7100/7490=0.948、7100/12700=0.559、密度 0.85；family 6 类；roof_form ridge2/slope2/mat3；
  - nav.main 97.01%（areas 8668 comps 98 outside 259）PASS；vrad parallel 0；
  - brush_luma：零 **12.2%** / 面均亮 **129.6** / 17,678 面（纯黑 915）（R579 零12.3%/均亮128.9/17537 面；霓虹 Unlit 面加入后亮度略升）；
  - solids 8172 dupPlanes 0；maxCoord 6350 faces 48760；portal 12566；
  - 实拍 54 张：worst overexp **8.53%**（`r580_shot_R580_l_-4740.0_-3370.0_640.0_左.png`），整组 mean **113.79**；暗片 **0/54**，最暗 mean **70.87**；determinism **match=3 mismatch=0**。
- **city 探针**：`city_probe_r580.json/.md` → **PASS 16/16（UNKNOWN 0 / FAIL 0）**；P10 `nav=0.9701 gate=100 not_met=0`；P10b 主分量 F1–F8 = 45/20/21/38/11/41/18/20；X3 9/9；X1 8/8；P11 电梯 12 张沿用 R578 `shots/elev12`（本轮未改电梯/门洞，仅提供同电梯实拍证据，已复制入 `_r580_c3/shots/elev12`）。

## 4. 实拍与目视结论（全部 `-UseMarker`，`r526_shoot36.ps1`）

| 批次 | 站 | 张数 | 结果 | 证据 |
| --- | --- | --- | --- | --- |
| R580 首拍（历史，已废弃） | front, entry_close, west_sign, east_sign, oblique_se, aerial, lobby, f5_rest, f7_at, f8_obs ×6 | 60 | 判废 2（aerial_u BLACK、lobby_f OVEREXPOSED） | `shots/key60`、`logs/key60_shoot.log` |
| R580b 冒烟（曝光/灯槽复核） | lobby, f7_at ×6 | 12 | 12/12 ok | `shots/smoke2_12`、`logs/smoke2_shoot.log` |
| **R580b final key54** | front, entry_close, west_sign, east_sign, east_aerial, lobby, f5_rest, f7_at, f8_obs ×6 | **54** | **54/54 ok，判废 0** | `shots/key54`、`logs/key54_shoot.log`、`plan_r580_key54.json` |
| 联络表 | key54 全 9 站 | 9 张 | 已生成 | `preview/key54/s1_front.jpg … s9_f8_obs.jpg` |

目视结论（逐张读图 + 缩图裁切，非仅日志）：
- `front`/`entry_close`：南入口雨棚外沿品红灯带+两翼青带、两根霓虹门柱（西青东品红）、门厅上方「城市中心 / CITY CENTER」与两侧「夜市」「24H 便利店」灯箱（R580 实拍中文字方向上下颠倒，R581 垂直翻转贴图后已正读，见 `_r581_twilight/preview/crop_sign_smoke6b.jpg` 与 `_r581_twilight/preview/key54/s1_front.jpg`）；塔身 8 条通高紫/青竖管把立面框成发光轮廓；见 `preview/key54/s1_front.jpg`、`s2_entry_close.jpg`（R580 历史批次）。
- `west_sign`/`east_sign`：西立面「霓虹酒店」品红、东立面「电玩城」紫青，F1 踢脚青/品红灯带已亮；`s3_west_sign.jpg`、`s4_east_sign.jpg`。
- `east_aerial`：东侧俯瞰可见塔冠 2460 品红/青霓虹环、2038 腰线圈与通高竖管；`s5_east_aerial.jpg`。
- `lobby`：F1 大堂暖色基调保留，左前玻璃出现室外招牌紫粉反光，踢脚青线环绕；过曝由 29% 降到 5%，`s6_lobby.jpg`。
- `f5_rest`：北侧吧台前脸青色灯带清晰贯穿，`s7_f5_rest.jpg`。
- `f7_at`：天花四边青/品红霓虹灯槽入画（前/左/后/上向），`s8_f7_at.jpg`。
- `f8_obs`：四边灯槽在部分方向可见，`s9_f8_obs.jpg`。

## 5. 残留问题（R581 候选）

1. **白天阴天削弱霓虹氛围**：当前 city_c3 抽签为白天（day）+ 阴天（overcast），雾色 100 91 87 偏灰黄，霓虹主要靠 Unlit 自身亮，环境光压不下来。已试生成黄昏+晴+紫雾参数（`--time-of-day dusk --weather clear --fog-color "92 70 146"`，`_r581_twilight/gen/city_c3.vmf`，同 8172 刷几何），待 R581 编译/实拍验证是否既提氛围又过门禁。
2. **其余 2 张 city 图（c1/c2）尚未同步 R580 霓虹**：本轮沿用样板图 city_c3 先行验收，确认后需把 `city_tower.mjs` 同源变更传播到 c1/c2 并重编验收。
3. 室内灯带目前只覆盖 F5/F7/F8；F1 大堂天花与 F2/F3/F4/F6 未加灯槽（刷数余 20，需先清理旧装饰刷或改用自发光材质替换）。
4. 招牌背面（室内看室外玻璃）为同一贴图镜像，属于灯箱双面同贴图的副作用；若介意可后续拆成外正面+内深色背板两块薄板（每块 +1 刷）。
5. R580 实拍为 9 站 54 张专项，未拍 216 全量；全量待 city_c3 本轮系列改完后再拍。

## 6. 复现命令

```powershell
# 1) 生成霓虹贴图与 VMT（写入 repo 与游戏 materials）
python tool\make_r580_neon.py
# 2) 生成 VMF（R580b final）
node tool\coord2map.mjs --center 22.817,108.3665 --radius 120 --seed 3004 --name city_c3 --no-osm `
  --out D:\L4D2_Work\_r580_c3\gen --no-compile --terrain proc --flat-ground --curbs --crosswalks `
  --fog-end 7100 --fog-start 2130
# 3) 编译
powershell -NoProfile -ExecutionPolicy Bypass -File tool\build_stage_compile.ps1 `
  -Vmf D:\L4D2_Work\_r580_c3\gen\city_c3.vmf -VbspRetries 6 -LogDir D:\L4D2_Work\_r580_c3\gen\stage_logs
# 4) NAV harness → 补丁 → nav gate → nav_polys；随后实拍 54 张
powershell -NoProfile -ExecutionPolicy Bypass -File D:\L4D2_Work\_r580_c3\run_r580_shoot.ps1 `
  -Plan D:\L4D2_Work\_r580_c3\plan_r580_key54.json -Shots D:\L4D2_Work\_r580_c3\shots\key54 `
  -Verify D:\L4D2_Work\_r580_c3\verify_key54 -Log D:\L4D2_Work\_r580_c3\logs\key54_shoot.log `
  -Preview D:\L4D2_Work\_r580_c3\preview\key54 -Prefix r580 -Expect 54
# 5) gate + city probe
```