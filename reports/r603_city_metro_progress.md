# R603 阶段进展：city 夜景亮窗/白线框修复 + 建筑图纸学习 + metro 精修预研

- 日期：2026-12-22 凌晨（本地 Windows）
- 性质：阶段进展记录（**历史过程稿**，city 最终结果已被 `reports\r601_r603_city_final.md` 取代，验收以最终报告为准；文中“尚未完成”的描述保留作过程记录）

## 1. city（R601 + R602a + R602b）改动与当前状态

### 1.1 已在代码中落地
- `tool/coord2map.mjs`：OSM 店招四档全部改深金属；合成楼店招 `shopfront`→`CITY_METAL`；合成楼 `_cityMats` 真透明 `pavilion_glass`→不透明 `window_glass`（**R603b 主代理裁定回退为 `pavilion_glass`**：R603a 实拍中不透明 `window_glass` 在夜景 ambient 26 下整栋读成近黑方块，c1/c2 俯瞰最暗 mean 掉到 26.1/23.8 触发 `shot.too_dark` NOT_MET，详见最终报告）；`_CITY_DENY`/`bushPool` 过滤 `mall_bush01`/`urban_bush02`；夜景关闭 `awning_short`。
- `tool/lib/city_tower.mjs`：T1 上部腔灯 4 暖 + 2 冷交错；塔冠红色航空障碍灯 + 红色 `env_sprite` + 暖白泛光；1F 接待台改 `mall_counter_entrance.mdl`（原三段钢盒删除，solids −3）；4 组沙发加椭圆茶几 + 单椅；8 个 `light_inset` 筒灯；F8 加 2 组咖啡桌椅 + 3 盏暖白功能光；**R601-v2 修复：实拍确认 `mall_display_06` 系列与 `furnituretable001a` 均为白线框/错误材质，F8 展陈台、展板顶、观察位全部改为已实拍验证的 `mall_bench` / `mall_big_plant01` / `sofa_chair01` / `coffee_table_oval`，保留 rng 调用次数**。
- `tool/lib/city_center.mjs`：广场 4 盏暖光提亮；5 棵选景树上照灯；**R602b 亮窗“逐间开灯”**：每栋 1–2 个热层（P=0.78 立面成片开灯）+ 普通层 0.20；三档 `hi/dim/sil`；暖色比按楼栋角色 0.42–0.68。全部独立 LCG，不耗主 rng。
- `tool/make_r603_litwindows.py`：新增 6 张 1024×512 UnlitGeneric 亮窗变体（warm/cool × hi/dim/sil），已写入仓库 `materials/coord2map` 并镜像到游戏目录（loose VTF/VMT）。

### 1.2 静态检查与编译（已完成）
- 三图 VMF 重生成通过：solids = **c1 8045 / c2 7865 / c3 8094**（均 ≤8192），faces=47998/46918/48292，dup=0，out=0；合成楼已恢复 `pavilion_glass`（三图 VMF 出现次数 934/828/974；`coord2map/window_glass` 56 用于主塔/配楼真透明窗），`mall_display*`=0；亮窗变体材质每图 252 处引用。
- 三图主 BSP 重新编译完成（初版 00:14 / 00:18 / 00:23；**R603b 最终版** 01:58 / 02:18 / 02:40，文件大小 40,662,768 / 38,068,468 / 41,811,996 B），日志无 Error/FATAL/leaked。
- 三图 NAV 补丁重打完成（最终版同值）：areas/comps/main_ratio 为 9271/104/96.96%、9257/97/97.62%、9251/102/97.04%（几何未变，符合预期）。

### 1.3 c1 实拍复核（部分完成）
- **第一版（R602a 后、R602b 前）完整 key54 重拍 54 张**：主街白亮带/红砖带消失，但目检发现：①旧 `hero_plaza (450,260)` 机位被柱/墙遮挡（黑屏）；②F8 仍出现白色线框（实为 `mall_display_06` 全系列材质缺失，不是仅 07）。
- **修正后（R602b + F8 替换）c1 局部复核**：
  - `hero_plaza` 机位改为 `(120,80,566)`、yaw 140/230/320/50/140/140，与 c2/c3 对齐；新拍 `r603h_*` 6 张，机位通畅、广场/塔楼完整可见。
  - F8 新拍 `r603f_*` 6 张：白色线框全部消失，替换为大绿植/单椅/长椅/咖啡桌椅；但 F8 后向墙角仍偏暗。
  - 证据：`_r601_work\herofix_r603_sheet.jpg`、`_r601_work\f8fix_r603_sheet.jpg`；原图在 `_r601_c1\shots\key54\r603h_*.png`、`r603f_*.png`；旧机位图归档 `_r601_c1\shots\key54_old_hero450\`。

### 1.4 收口结果（2026-12-22 03:00 补记；以下过程待办均已完成，证据见最终报告）
- 三图（c1/c2/c3）均按最终 R603b 代码重生成、重编 BSP、重打 NAV、重拍 key54 完整 54 张并逐图 Read 目检 9 张 preview 拼板。
- 三图最终 `gate_r601*.json` 全部 `QUALITY_SCORE=100`（22 PASS + 1 历史 `fog.end>=0.55*短边` NOT_MET + 1 INFO），`city_probe_r601*.json` 均 15/16（唯一 P10 FAIL 由该历史 fog NOT_MET 导致）。
- 最终报告：`reports\r601_r603_city_final.md`；本地提交见 git log（未 push）。
- 216 全量实拍仍未做（key54 是阶段快检），已如实列入 `QUEUE.md` Q6。
- 目检仍见 OSM 白色斑点大墙面 + 棕色盒子（主街/左视）偏“塑料”、俯瞰边缘巨大米色平面、大堂 `s8` 木格栅近景占比大、F8 后向偏暗，属 Q3/Q5 后续处理范畴。

## 2. 建筑设计图纸学习（回应用户“不会看设计图纸吗”）

- 主报告：`D:\L4D2_Work\_r602_study\drawings\r603_drawings_study.md`
- 子报告：`A_codes\codes_rules.md`（47 条规范）、`B_drawings\drawings_patterns.md`（10 核心项目 + 18 条规则）、`C_guidelines\guidelines_digest.md`（26 条导则）、`D_engine_map\engine_gap.md`（现状测绘 + 9 条差距）。
- 关键结论：T1 主塔 1600/720/144/288 落在图纸/规范区间内（核心筒占比 20.25%、进深 7.9m、层高 3.66m、大堂 7.32m、门净宽 56u=1.42m），主代理裁定保持不动；真实硬缺口为 **实体裙房（真实 2–6 层、中位 5 层、18.75–31.5m，现仅 10.7–12.7m 且 R600 后无实体裙房）** 与 **街道断面三分（车道/人行道/退界）**。次塔/主塔比 0.74 合格，配楼平面不放大。

## 3. metro 精修预研（用户新指令“地铁图也可以精修了，尤其地铁要好好做”）

- 只读研究已完成，报告：`D:\L4D2_Work\_r603_metro_study\r603_metro_study.md`，子报告 A/B/C/D + `r603_metro_checklist.json`（M01–M32）。
- 基线判断：metro 三图门禁全绿但“干净但不像地铁”：无列车/站台门/盲道使用/可读导视/扶梯电梯；月台高差 96u（真实 41–44u）、月台缘距轨道中心 4.06m（真实 1.5m）、隧道净高 14.6m；三图 routePts 完全同构。
- 主代理裁定（详见 `D:\L4D2_Work\_r603_metro_study\r603_metro_rulings.md`）：采纳 R-1 月台高差 44u、R-2 先 A 段精修再 B 段三层换乘枢纽、R-3 隧道收低到 340u 且隧道灯下移、R-4 月台缘内移 PF=60u；实施顺序 W0 卫生 → W1–W3 站厅/站台识别度与隧道 → W4 三层结构 → W5 差异化/参数化/全链回归。

## 4. 信心指数
- 本节原为 00:33 过程稿的评分；city 三图最终验收结论与证据已转入 `reports\r601_r603_city_final.md`（总信心 8/10，其中门禁/编译/NAV 数据 9/10，目视观感 8/10 因只做 key54 快检）。
- metro 为只读研究，方案与改造清单可信度：8/10（未做引擎内目视与 nav 验证）。
## 5. R603-Q4 metro B 段收口补记（2026-12-22 16:55）

- 状态：W4 M23–M26 + W5 M27–M32 三图（metro_c1/c2/c3）全部完成生成→正式编译→NAV harness→36 机位实拍→24 项门禁，三图 `QUALITY_SCORE=100/100`（22 PASS + 1 历史 `visual.family_ok` NOT_MET + 1 INFO，0 UNKNOWN/MISMATCH）。
- 核心数据：BSP 26,149,044 / 26,241,336 / 26,213,980 B；NAV 主连通 98.52% / 98.72% / 98.25%；过曝 worst 17.20% / 9.57% / 18.75%，暗片 0/36；Q4 探针三图 8 项全 PASS；route_digest 三图互异。
- 关键修复：隧道疏散平台由 zF+40/黄边+44 降至 zF+12/黄边+16（c2 NAV 91.72%→98.72%）；c2 暖白主题 `240 212 178` + B3 最近梯灯 60/700 + 候梯厅灯 65/280 + Q5 机位退至 hx+240S（Q5_f 过曝 27.3%→9.57%）；文字牌源位图垂直翻转修镜像；售货机改 prop_static；废车厢三套自制材质+窗带/顶灯带/蓝椅。
- 正式报告：`reports\r603_metro_q4_final.md`（含 M23–M32 逐项对照、主代理裁定偏差、残留技术债与全部证据路径）。
- 偏差/技术债转 Q5：M23 拆的是 `tool/lib/metro.mjs` 非 `metro_station.mjs`；M24 cycle rank≥3 未计算；M25 无实机 noclip 三层乘梯；M26 缩减为 1 节废车厢+2 装饰锁门；M28 未用 func_brush；M29 未全参数化。
