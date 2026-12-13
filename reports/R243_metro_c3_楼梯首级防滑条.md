# R243 `metro_c3` 四部电梯楼梯首级黄色防滑条

## 结论

本轮目标图是 `metro_c3`。只做 1 个改动：在四部电梯两侧共 8 组楼梯的**首级踏步**顶面加黄色防滑条，宽 4 单位、高 1 单位，材质 `concrete/street_overlay_parkingstripe`。最终用 `func_detail` 合并进世界几何，不新增 BSP 点实体；编译、安装、正式默认 smoke 均通过。

需要先说清一个前提：`metro_c3` **没有 `func_tracktrain`、没有真实轨道和站台**，实际是带 4 部电梯的多层停车/站厅结构。原有的 40 个 `parkingstripe` brush 属于停车楼/坡道边缘，不是站台黄线。因此本轮做的是**电梯楼梯首级踏步防滑条**，不是“站台黄线”；也没有重复 R126/R110 的候车室长椅、报纸、行李箱。

## 事实与选题

- 4 个 `func_elevator`：`elevator_0..3`。每部 car 外围有 4 个 8 厚、48 高的实心 `func_brush` 围挡，共 16 个；另有 24 个按钮。
- 每部电梯两侧各 2 组上下行梯段，合计 8 组；每组只处理**首级踏步**，避免把整段楼梯刷成黄色。
- 8 组坐标（`x_min,x_max,y_min,y_max,z_min,z_max`）：
  - e0 西 `[-978.1,-858.1,-1424.4,-1398.4,-748.1,-747.1]`
  - e0 东 `[-922.1,-802.1,-1098.4,-1072.4,-748.1,-747.1]`
  - e1 西 `[-2058.3,-1938.3,-3224.4,-3198.4,-748.1,-747.1]`
  - e1 东 `[-2002.3,-1882.3,-2898.4,-2872.4,-748.1,-747.1]`
  - e2 西 `[-2510.8,-2390.8,-1778.6,-1752.6,-748.1,-747.1]`
  - e2 东 `[-2454.8,-2334.8,-1452.6,-1426.6,-748.1,-747.1]`
  - e3 西 `[-93.7,26.3,53.9,79.9,-748.1,-747.1]`
  - e3 东 `[-37.7,82.3,379.9,405.9,-748.1,-747.1]`

## 失败与修正（自学习）

### 方案 A：电梯 car 顶面黄色警示框（放弃）

- 原假设：car 顶面 `-748` 与周边地面 `-764` 有 16 单位高差，可在 car 顶面加 10 宽警示框。
- 结果：1 个 `func_brush` 含 16 个 solid；`solidity=1`、`solidbsp=0/1`、`solidity=2` 连续三次 VBSP 都报 `Brush ...: no visible sides on brush`，最后 `bmodel 876 has no head node`。
- 复查原因：e0 car 周边被多段 `metro_facade/sidewalk_tile` 阶梯 brush 包围，`z=-763..-764` 薄带被阶梯**完全包住**，不是 flag 问题。
- 处理：VMF/BSP 回滚到改前哈希；失败日志保留 `r243_metro_c3_compile.log`、`r243_metro_c3_vbsp_retry.log`、`r243_metro_c3_vbsp_retry2.log`。

### 方案 B：8 组首级踏步防滑条（采用）

- 第一次写 `func_brush`：顶面点序写成朝下，VBSP `no visible sides`；改为 `func_detail` 后又把 `y_max`、`x_min` 两个侧面点序写反，brush 不闭合，报 `bounds out of range`、`HashVec -65535.99 ...`。
- 修正：按地图已有 `parkingstripe` brush 的六面点序**逐面校正**，最终 `func_detail` 编译成功，无 `bounds out of range`、无 `no visible sides`。
- 结论：薄带被更大实体包住时，改 `solidity/solidbsp` 不会救回；必须换位置/换几何。`func_brush` 与 `func_detail` 的六面点序都必须与地图既有 brush 一致，不能凭“看起来是六个面”就手写。
- 先编译过一版 `func_brush` 8 solid，但取证图看不到完整条；最终改用 `func_detail`，减少 BSP 点实体并让防滑条进入世界面。

## 数据与对账

| 项目 | 改前 | 改后 |
|---|---|---|
| VMF | 7,493,145 B / `B0060276...` | 7,506,901 B / `C28E9952DCDDF70BC0B8C573CF1EB17C4CC0D2589FF57EE04E6EE98E60919836` |
| BSP | 36,281,021 B / `AF981C...` | 编译产物 24,619,267 B / `874F69E6...`；PAK 合并安装后正式 24,619,267 B / `CC22F76541EF7A641192E338AB6C253889C2C1BCA9A5D38E1510CA21914529B1` |
| 实体 | 636 | 634 |
| 静态道具 | 219 | 219 |
| 动态道具 | 102 | 102 |
| `prop_dynamic_override` | 2 | 2 |
| `func_brush` | 16 | 16 |
| `func_detail` 点实体 | — | 0（8 个 solid 已合并进世界几何） |
| PAK 条目 | 23 | 23，全 `ZIP_STORED`，含 `stringtable_dictionary.dct`，`vhv_count=0` |
| NAV | 3,576,681 B，头 `bsp_size=15,688,760` | 3,576,681 B / `0E2DD56D04685DF9215722494CBAF2600B599A7EFED55C04DC749AD53D397593`，头 `bsp_size=24,619,267`，未 `nav_generate` |

实体减少 2 个不是本轮删除：旧 BSP 特有 `r130_night_trash`、`r130_night_paper` 两个 `prop_dynamic` 在当前 VMF 已不存在，本次全量重编译按当前 VMF 自然移除。BSP 体积从 36,281,021 B 降到 24,619,267 B 是旧 BSP 与新编译产物的差异，**不能当作防滑条的优化收益**。

PAK 先合并旧 23 条、新 22 条，最终 23 条全 stored。正式 BSP 的 `CC22F765...` 与编译产物的 `874F69E6...` 不同，差异只在 PAK 写入；几何/VMF 哈希未变。游戏目录 BSP 与 workspace 正式 BSP 现在同为 `CC22F765...`，NAV 同为 `0E2DD56D...`。

## 编译

- `VBSP / VVIS / VRAD` 均为 0；无 leak；最终日志 `reports/r243_metro_c3_compile.log` 无 `bounds out of range`、无 `no visible sides`。
- 编译脚本 `tool/r243_compile_metro_c3.ps1`；单图、单实例，未并行编译。
- 未运行 `nav_generate`；只同步 NAV 头，避免在改动 NAV 几何前破坏现有导航。

## 证据

- 全屏图：`reports/r243_metro_c3_stair_nosing.png`，1,372,018 B，1280×720。
- 机位：`-970,-1480,-764`，`ang 18 70 0`；`cl_showpos` 眼位约 `-701.97`。
- 取证配置：启动时 `+sv_cheats 1 +r_drawviewmodel 0`，隐藏手枪；未切菜单、未拍桌面隐私。HUD 仍存在，`cl_drawhud 0` 未生效，已如实记录。
- 画面中心是首级踏步与上行楼梯，右侧踏步边缘可见**一段黄色防滑条**。由于中央墙和踏步分段，当前机位只捕捉到一段，**不是 8 组全景**；不把局部截图说成完整验收。
- 正式默认 smoke 图：`reports/r243_metro_c3_default.png`，1,523,104 B，1280×720。
- 本轮未拍 8–15 秒视频；静帧足够证明几何存在，视频留到有连续行走路径的轮次。

## Console

- 正式默认 smoke：`reports/r243_metro_c3_final_console.log` 6,969 B；`Map: metro_c3` 1、`extents_error=0`、`stringtable_warning=0`、`fatal=0`、`console_bad=[]`、`camera_script_remains=false`、`pass=true`。
- 相机取证：`reports/r243_metro_c3_camera_console.log` 5,529 B；`Map` 1、camera load/think 1、`console_bad=[]`、`fatal=0`、`dct_warning=0`、`pass=true`。
- 正式 BSP 已恢复；游戏目录无 `r243_camera.nut`，无相机 BSP/NAV 残留。

## 资源与清理

- 当前空闲内存 4,786 / 16,011 MB。
- 无 `left4dead2 / vbsp / vvis / vrad` 残留进程；测试结束已关闭游戏。
- 已删除可再生成的 `metro_c3.prt`、`metro_c3.log`、临时 `_r243_camera_final.bsp/.nav` 和游戏内 `r243_camera.nut`；备份 `D:\L4D2_Work\r243_metro_c3_threshold_20261201-063517` 保留。
- 回收站本轮未再强试 `SHEmptyRecycleBin`；R241/R242 已连续遇到 ACL `Access denied`、`cmd del` 退出 0 但文件仍在、API 挂起，未清空，不宣称已清理。

## 覆盖

- 15/15 已建；本轮实质改动 1/15（`metro_c3`），其余 14 图未动。
- 本轮未跑 15 图全量巡检，避免与单图编译争内存；下一次全量巡检仍安排在 **R247 前**。
- 覆盖明细见 `reports/r243_15map_coverage.md`。

## 局限与下一步

- 视觉取证只看到一段黄色条，不是 8 组完整全景；中央墙/踏步分段遮挡了其余部分。
- 未做 BOT/NAV/战斗/换关回归；NAV 只同步头未 `nav_generate`。
- 4 部电梯 car 外围 16 个 48 高实心 `func_brush` 围挡是否影响玩家进入 car，尚未实测；不能假设“可以直接走进去”。
- 用户尚未明确验收 R222–R243；本报告只代表本轮执行与自检结果。
- 下一步（R244）优先 `metro_c2`：先只读审计真实站台/候车区，确认其是否有可证明的站台边缘或防滑需求；若前提不成立，改做 `skyscraper_c1` 街面层次。仍只做一张图一个高价值改动。

## 数据来源

- `reports/r243_metro_c3_stair_nosing.json`：8 个 VMF solid、8 个黄色面；`solid_count=8`。
- `reports/r243_metro_c3_final_audit.json`：VMF/BSP/实体/PAK/NAV 终审，`pass=true`。
- `reports/r243_metro_c3_final_console.log`、`reports/r243_metro_c3_camera_console.log`。
- `reports/r243_metro_c3_stair_nosing.png`、`reports/r243_metro_c3_default.png`。
- `reports/r243_metro_c3_compile.log`；`reports/r243_metro_c3_vbsp_retry.log`、`r243_metro_c3_vbsp_retry2.log`（失败方案记录）。
- `reports/r243_camera_build.json`（相机 BSP 构建；临时件已删除）。
- 备份目录 `D:\L4D2_Work\r243_metro_c3_threshold_20261201-063517`。
