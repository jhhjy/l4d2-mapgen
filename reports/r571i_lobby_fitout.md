# R571i：1F 大堂精装（橱窗后裸墙/白板整治）+ 三图重建部署

日期：2026-12-20（夜间无人值守续跑）

## 1. 背景与目标

R571g/R571h 后，广场地面实拍（`_r571g_c3\preview\contact_groundg.jpg`）暴露 F1 大堂通高橱窗后：
核心筒大面积裸露灰色墙面、接待区背后两块过曝白色板体、大堂空旷缺布置。用户此前多次要求 city 有真正城市中心感，
F1 作为从广场/街道唯一能直接透视的室内楼层，必须按甲级写字楼首层大堂完成精装。

## 2. 改动（`tool/lib/city_tower.mjs` 的 `layoutForFloor` lobby 分支，纯 func_detail + prop + light）

不改 world 墙/门洞/楼板/NAV 主骨架，所有新增几何均在既有核心筒外侧环带内、避开 56u 核心门洞：

1. **核心筒四面深灰铝板包板**（z 0–264，避开中心 56u 门洞），`tower_clad`（uv 0.05）+ 拉丝钢标识板。
2. **核心筒南面木格栅**：门洞两侧胡桃木竖向格栅条（宽 10u、间距 28u，z 8–240）。
3. **门楣标识带**：门洞上方 z 248–288 深灰钢梁 + 拉丝钢板（不占通行净高）。
4. **接待背景墙**：南门厅 y −752..−740、x −220..220、z 0–136，胡桃木主体 + 中央拉丝钢 logo 板 + 4 根铝框竖条；
   原台后空荡/白板被背景墙替换。
5. **接待台收口**：原台体保留，正面两侧加拉丝钢翼板，台面加铝边框（保持原碰撞/通行）。
6. **候客与绿化**：南/东/西玻璃内侧 8 盆大绿植 + 4 组沙发/长椅 + 北侧 2 张长椅。
7. **暖光洗墙灯**：接待背景墙 3 盏 + 四角 4 盏（3000K，190 亮度，460u 衰减），提亮木饰面与候客区。
8. 布局签名更新：`open:reception+bench+plant+lobby-fitout`。

## 3. 三图重建与部署（全链重跑，含 NAV 重新生成）

三图均：生成 → 编译 → 夹具编译 → `r511_navharness_run.ps1 -Dedicated -KeepLoose` 重新生成 NAV →
`r512_nav_patch_bspsize.mjs` 对齐 bsp_size → 部署游戏目录。

| 图 | solids | BSP 字节 | NAV 字节 | areas | comps | main% | outside | 天台主分量 area |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| city_c1 | 7793 | 36,795,592 | 15,438,658 | 8352 | 71 | 97.02% | 249 | 121（另有孤立 1） |
| city_c2 | 7653 | 35,678,056 | 15,054,119 | 8312 | 75 | 97.17% | 235 | 129（另有孤立 1） |
| city_c3 | 7633 | 35,714,820 | 14,671,557 | 8452 | 75 | 97.27% | 231 | 129（另有孤立 1） |

- 三图 brushAudit：`dupPlanes=0 / boundsOut=0 / badIds=[]`。
- 三图 `gate.ps1`（各带新拍 5 站 facade5i）：**QUALITY_SCORE=85**，PASS 21 / NOT_MET 0 / UNKNOWN 1（qprobe 缺失，roof.flat_ratio）/ INFO 1。
- 主连通率 97.0–97.3% ≥95% 达标；严口径 `r494_nav_gate.py` 因 71–75 个装饰/室内孤立块仍判 FAIL（同前口径如实记录）。
- c3 探针 `r564_city_probe.py`：**PASS 14/16（UNKNOWN 1 / FAIL 1）**，`X3 PASS`（主分量 9/9 层含天台），`P10` FAIL 仅因 gate=85<100（qprobe 缺失），`P11` UNKNOWN（--elev-probe off）。

## 4. 实拍与目检

- city_c3：
  - `shots\facade5i`（5 站）：hero 亮度 114.6/过曝3%，south 91.5/3%，F8 西 75.5/0%，廊桥内 94.8/0%，东高空 121.9/9%，全部 ok。
  - `shots\ground5`（3 地面站 + 2 过渡内景）：facade_close 57.1、entrance_ext 97.9、plaza_ground 104.2。
    目检：F1 橱窗后不再是裸灰墙+大块白板，可见胡桃木格栅接待背景墙、深灰核心筒包板、绿植与暖光；广场视角完整、真实。
  - `shots\lobby2b`（2 大堂环带内景，修正机位）：lobby_w 126.3/4%，lobby_e 147.3/10%。
    目检：水磨石地面 + 暖白天花 + 深灰铝板/木格栅核心筒 + 胡桃木接待背景墙 + 沙发/绿植，透过通高玻璃可见室外车/广场，首层达到可交付大堂质感。
  - 说明：`shots\lobby2`（早期机位误落在核心筒夹缝，只拍到墙体夹缝）判废弃用；`Roof1` 天台单站见 R571h。
- city_c1：`shots\facade5i` 5 站 ok（bridge_in 暗 44% 为旧机位，非回归）。
- city_c2：`shots\facade5i` 5 站 ok（bridge_in 朝地面为旧机位）。

## 5. 证据路径

- 代码：`tool/lib/city_tower.mjs`（lobby 分支 R571i 精装）。
- c1：`D:\L4D2_Work\_r571i_c1\{gate_r571i.json, nav_gate.json, nav_polys.json, shots\facade5i\run_wide.json}`。
- c2：`D:\L4D2_Work\_r571i_c2\{gate_r571i.json, nav_gate.json, nav_polys.json, shots\facade5i\run_wide.json}`。
- c3：`D:\L4D2_Work\_r571i_c3\{gate_r571i.json, nav_gate.json, nav_stats.json, nav_polys.json, city_probe_r571i.json, city_probe_r571i.md, shots\facade5i\run_wide.json, shots\ground5\run_wide.json, shots\lobby2b\run_wide.json, preview\contact_ground5.jpg, preview\contact_lobby2b.jpg}`。
- 游戏目录 `sgmb_city_c1/c2/c3.bsp/.nav` 已更新为 R571i 正式版（尺寸见上表）。

## 6. 未收尾项

- qprobe.py/navtool.py 缺失：gate 固定卡 85、roof.flat_ratio UNKNOWN、探针 P10 FAIL（需离线探针，不改阈值）。
- P11 电梯实拍序列（≥6 张）。
- 216 机位 plan 尚未按 R571i 塔心/NAV 重算；旧 `bridge_in` 两图机位需重排。
- c1/c2 天台与 1F 大堂内景实拍未单独拍（同模块同生成参数，c3 已验）。
- 广场配楼、街道界面密度、天空/HDR 等继续精修。