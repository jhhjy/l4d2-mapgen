# R571 / R572 城市中心感 + 真透明玻璃 + 安全门落地（city_c3）

日期：2026-12-19　状态：city_c3 生/编/NAV/专项实拍已完成，离线门禁 21 PASS / 0 NOT_MET / 1 UNKNOWN；216 全量机位与 qprobe 屋顶平证尚未复跑。

## 1. 用户要求与主代理裁定

| 来源 | 内容 |
| --- | --- |
| 用户 | city 要有真正的城市中心感：楼更大、外立面有真窗、真透明玻璃（落地窗/玻璃廊桥/玻璃幕墙）、外部更美观真实；安全门“埋在地里”要在所有地图修复；最后直接看成品实拍图；R564 精修一周期，不收尾、不 push。 |
| 主代理裁定 | ① 立面改为真几何窗洞 + 透明玻璃幕墙 + 铝肋/腰线/转角巨柱/三段退塔冠，不再用烘焙贴图/发光盒冒充；② 塔楼周边先落位 5 栋配景高层 + 塔基广场家具形成天际线；③ 玻璃必须 VTF 带 EIGHTBITALPHA 且调成深蓝灰半透明+反射；④ 安全门以门板模型真实包围盒（origin 居中、高 105.832u）重算 z 与朝向，并对已安装 15 图做实体级热修；⑤ 本轮只本地 commit，不 push。 |
| 子代理建议 | 无（本轮由主代理直接完成）。 |

## 2. R571 塔楼真立面（`tool/lib/city_tower.mjs`）

- `buildRealFacade` 替代旧 `buildFacadeWindows/buildGlassUpgrades`（旧函数保留未调用）；`supportsRngParity` 保持旧 RNG 消耗，layout 不漂移。
- F1 通高橱窗（24–240）+ 南入口雨棚；F2–F6 标准层整层高真玻璃窗带（F3 北墙留廊桥门洞）；F7/F8 四面落地玻璃；9F–2220 真玻璃幕墙 + 4 道内部楼板（1296/1584/1872/2160）+ 内退 56u 深灰铝内衬 + 6 盏暖灯。
- 每面 4 根铝竖肋 `finPositions=[-504,-168,168,504]`、4 道竹节腰线（288/1008/1296/2016）、4 根 112² 转角巨柱（0–2640）、三段退台塔冠 + 十字承托梁 + 中心尖塔到 3300u。
- F3 玻璃廊桥沿用 R570 几何；city_c3 最终 `brushAudit={solids:7526, faces:44884, dupPlanes:0, boundsOut:0, maxCoord:5332.41}`（预算 8192，余量 666）。

## 3. R571 城市中心配景（`tool/lib/city_center.mjs`）

- `buildCityCenterCluster` 从“塔楼之后”前移到生成器 infill/massing 之前（`tool/coord2map.mjs` 城市加密填充段前），先落位配楼并写入 `obstacles`，不消耗 rng；infill 由 53 栋降为 23 栋。
- 实际落位 5 栋（dx/dy 相对塔心，主塔高 h，裙房 ph；总高含塔冠 352u）：
  - (2900,-700) w680 d620 h2000 ph480 `buildings/composite007`
  - (1300,2800) w700 d640 h1850 ph460 `coord2map/window_glass`
  - (4300,1000) w720 d640 h2300 ph500 `buildings/composite005`
  - (2300,3700) w640 d600 h1700 ph440 `coord2map/facade_concrete`
  - (4300,2900) w680 d620 h1800 ph460 `coord2map/window_glass`
- 塔基广场家具 30 件（16 树/4 路灯/6 长椅/4 花箱，prop_static solid=0）+ 4 盏暖光；不消耗 rng。

## 4. R571c 玻璃真透明根因与修复（`tool/make_r571_glass.py`）

- 根因：`curtain_glass.vtf` 是 RGBA8888 但 srctools 写出 `flags=VTFFlags.EMPTY`，引擎忽略 alpha，`$translucent 1` 退化为不透明；对照官方 `glass/hotel_glass001.vtf` 等均带 `EIGHTBITALPHA`。
- 修复：生成脚本导入 `VTFFlags`，保存前 `vtf.flags |= VTFFlags.EIGHTBITALPHA`；重新生成并部署到 repo 与游戏 `left4dead2/materials/coord2map/`。
- 首版（alpha 均值 41.5）修复后确认可透视，但门窗外立面几乎看不到玻璃；主代理再调色为**深蓝灰半透明**：rgb 均值 28.5/43.3/61.1，alpha 均值 87.2（min72/max112，约 34%），回读 `flags=VTFFlags.EIGHTBITALPHA`；VMT `$translucent 1 / $nocull 1 / $envmap env_cubemap / $envmaptint [0.55 0.65 0.78] / $envmapcontrast 0.55 / $phongboost 0.85`。
- 实拍判读（`_r571_c3/preview/contact_glass3.jpg`）：从西北室内看西立面，玻璃呈蓝灰半透明，可透见室外天际线；南/西仰视可见玻璃带蓝灰反射与内部楼板；廊桥两侧可透视。首轮 `contact_glass2.jpg` 已证实真透明。

## 5. R572 安全门沉地修复（`tool/coord2map.mjs` + `tool/r572_patch_safe_doors.py`）

- 根因：`checkpoint_door_-02.mdl` origin 在门板竖向中心（hull z=-52.666..+53.166），旧生成器把 origin.z 设成地板盒底面 z0，室内行走面是 z0+24，门板下沿被埋到 z0-52.7；门叶沿局部 +Y，旧 yaw 四向偏 90°，axis 两点重合。
- 生成器修复：`doorZ = z0 + 24 + 52.666`；`y-→270 / y+→90 / x-→0 / x+→180`；axis `(x,y,doorZ-52.666)→(x,y,doorZ+53.166)`。city_c3 最终 VMF 两扇门均为新格式（origin z=515.67；锚点门 hinge=(-784.79,-2332.85)，angles `0 270 0`）。
- 已安装 15 图热修：`r572_patch_safe_doors.py` 用 srctools 读改 BSP entities（不动几何/光照），`origin.z += 76.666`，yaw=(old-90 mod 360)，写真实 axis，并把同名 .nav offset12 的 bsp_size 对齐新 BSP 长度；备份在 `D:\L4D2_Work\_r572_safedoor\backup`。
- 结果：city/metro/island/wheat/maze × c1..c3 共 15 张战役图 + sgmb_city_c1/c2/c3 全部 30/30 扇门 axis z 跨距>100，且 NAV bsp_size 与 BSP 文件尺寸完全一致（`_r572_safedoor/audit_all.py`）。city_c3 实拍 `shots/safe` 4 站目检门板完整立起、贴地、门套齐平（`preview/contact_safe.jpg`，仅 `safe_out_a` 过曝 28% 属场景光照）。
- 未改：`gen_cruise.mjs / gen_skyisle.mjs` 的 OnMapSpawn 即 Kill 隐形换关门（不可见）；`make_maze_alone.py / make_bridge_alone.py` 的 func_door 刷子门 + 门框模型不涉及该沉地模型。

## 6. R571 city_c3 生成 / 编译 / NAV / 门禁证据

- 生成：`D:\L4D2_Work\_r571_c3\gen\city_c3.vmf`（13,194,500 B，19:19），命令：
  `node tool\coord2map.mjs --center 22.817,108.3665 --radius 120 --seed 3004 --name city_c3 --no-osm --out D:\L4D2_Work\_r571_c3\gen --no-compile --terrain proc --flat-ground --curbs --crosswalks`
- 编译：`tool\build_stage_compile.ps1`，vbsp 重试后成功、vvis ≈15s、vrad 回退 `-both` 120.8s；最终 `gen\city_c3.bsp`=35,603,596 B；日志 `gen\stage_logs\`，vbsp/vvis/vrad 无 error/leak/parallelLines 告警（保留两条历史 vbsp 警告）。
- NAV：`r511_make_navharness.ps1` 夹具 35,603,824 B → `r511_navharness_run.ps1 -Dedicated -KeepLoose` 生成 raw NAV 14,447,402 B → `r512_nav_patch_bspsize.mjs` 对齐，当前 `gen\navgen\city_c3.gen.nav`=14,423,862 B。
- NAV 连通：`tool\r494_nav_gate.py` → areas 7964 / comps 66 / 主连通率 **98.28%** / outside 137；主连通 PASS（≥95%），r494 严口径“连通块≤8”FAIL（66）如实保留。
- 离线门禁 `tool\gate.ps1` → `_r571_c3\gate_r571.json`：**QUALITY_SCORE 85/100，PASS 21 / NOT_MET 0 / UNKNOWN 1 / INFO 1**；UNKNOWN 为 `roof.flat_ratio`（原 `D:\L4D2_Work\_r526\qprobe\qprobe.py` 临时目录不在，不自称达标）；shot 用 `shots/glass3` 4 张：worst overexp 1.58%，0 暗片。
- 专项探针 `tool\r564_city_probe.py` → `_r571_c3\city_probe_r571.txt`：12/16 PASS；P10 FAIL 因 gate=85（唯一 UNKNOWN 是 qprobe）、P11 FAIL 因只拍了 4 站、P10b/X3 UNKNOWN 因缺 `--nav-polys`——均属全量验收未跑，不作为几何缺陷。
- 实拍：`shots/verify` 18 张、`shots/safe` 4 张、`shots/glass2` 5 张、`shots/sky2` 9 张、`shots/glass3` 4 张；接触表 `contact_r571_part.jpg / contact_safe.jpg / contact_glass2.jpg / contact_sky2.jpg / contact_glass3.jpg`。`sgmb_city_c3` 拍完已恢复干净最终 BSP+NAV。

## 7. 未完成 / 下一步

- qprobe / navtool 临时目录 `_r526` 已不在：恢复或重装后重跑 `gate.ps1` 屋顶平证与 r564 探针的 `--nav-polys`（P10b/X3）及电梯实拍序列（P11）。
- 216 全量机位 plan 需按 R571 塔心重算排期；`sky_cluster_view` 机位落在 F8 东侧楼梯围护内需换点。
- 其余 14 张战役图尚未用 R571 立面重建（安全门已热修）；bridge 尚未接入；Github 仍未推送（按约定精修全部完成后再统一上传）。
- 审美项继续：配楼 composite 贴图偏亮、城市中心密度/街道界面可继续提升；深色玻璃已落地但环境反射角度仍偏平，可在后续材质轮调 `$envmaptint/$envmapcontrast` 或使用反射贴图。