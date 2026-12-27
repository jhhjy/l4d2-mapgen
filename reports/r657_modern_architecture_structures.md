# R657 现代建筑结构体系学习与 city 两段式裙房图纸落地

日期：2026-12-28（Asia/Shanghai）
范围：`city_c1`（oval）、`city_c2`（h）、`city_c3`（wide）三关；源码改 `tool/lib/city_center.mjs`（+164/−19，全中文注释），新增 `tool/r657_structure_probe.py`（12 项结构探针，全中文注释）与 `reports/r657_architecture_rules_sources.md`（学习/来源/规则/尺度折减说明）。
结论性质：**R657 队列目标已完成并可复核**——先学后做，把现代高层/混合使用建筑的街墙基座、退台上段、正交柱网、转换带、屋顶平台玻璃栏板、上段竖肋与幕墙收边规则落到 city 三图 18/18 栋配楼；三图结构探针 **36/36 PASS**、图纸探针 **75/75 PASS**、城市探针 **48/48 PASS**、统一门禁均 **100 分（24 PASS / 0 NOT_MET / 0 UNKNOWN / 0 MISMATCH / 1 INFO）**；key54+elev12+pod4 共 **210 张**正式实拍全部 `run_wide.json pass=True`，三图生成/编译/NAV/cubemap 烘焙全部 exit 0。**尺度折减局限已在来源规则文档与本报告如实写明**：外部导则的裙房—塔楼退台为 3–6 m，本轮受既有 0.86 塔下段平面约束，实际退台仅 **33–47u（0.84–1.19 m）**，不宣称满足 3–6 m 绝对导则。

数据总表：`reports/r657_modern_architecture_structures_stats.json`（只读事实文件汇总，缺失记 None 不补零）。原始证据根：`D:\L4D2_Work\_r657_work`。

---

## 1. 用户要求、主代理裁定与子代理建议

- **用户要求（队列 R657 验收判据）**：① 学习真实现代建筑结构体系并形成带来源图纸规则；② 把规则落到 city/metro 生成器至少一处**结构性改造**（不得以堆细节/贴材质代替）；③ 生成/编译/NAV/gate 与关键实拍或实机验证；④ 报告+统计+隐私复扫+本地提交（不 push）。长期约束：只在本机 Windows 执行、质量优先、先学后做、全中文注释、删除走回收站、不设时长/额度、技术分歧由主代理直接裁定、不中途请示。
- **主代理裁定**：
  1. **学习与规则**：先完成 5 节系统学习（街墙/裙房、结构网格、核心筒/退台、幕墙支撑、既有 city 差距），形成 R657-01..08 规则与 9 个外部来源 URL，再动生成器；本轮只在 city 落地，metro 留后续队列，不宣称超额完成。
  2. **结构改造方案**：把 R603 的单盒裙房拆为「3 层街墙基座（含首层大堂）+ 1–3 层退台上段」，基座设正交柱网、基座顶设转换带与整圈屋顶平台玻璃栏板、上段设角柱竖肋并与塔楼下段 0.28×边长对齐；所有新增几何均在 `zSlabTop` 以上且为 `func_detail`，首层大堂地坪/吊顶/168×144 门洞/大堂落脚平面/Tower 总高全部保持 R626 基线。
  3. **退台尺度折减如实披露**：外部导则退台 3–6 m，但既有配楼平面仅 15–19 m 宽、塔下段按 0.86 平面退台后单侧余量只有 33–47u；本轮不改塔楼 0.86 平面、总高、核心筒、门禁与既有实拍机位，以免破坏 R603/R625/R631 已收口的 city 全链，因此明确写为游戏尺度折减实现，而非满足 3–6 m 导则。
  4. **拍摄与掉线绕行**：Steam 登录约 107 s 后固定 `STEAMAUTH / No Steam logon / Disconnect`，改为每包最多 8 站串行、加看门狗与事后质量闸门（`run_bad` 退出 98 供驱动重试；8/8 成片全过后收尾才出现的 auth 忽略）；六组 key54/elev12 全部分包合并，**未修改任何门禁阈值**。
  5. **pod4 结构近景重设计**：旧塔心 680u 机位贴脸只能看到上段窗墙，废弃并归档；新机位以两段式裙房全高/转换带为取景中心。`city_c2` 正西 2050u 落入主塔楼体判 BLACK、`city_c3` 正西紧贴主塔雨棚出现半透明遮挡，均改为开阔广场西南斜向宽景（原点 `(-300,-900)`，距离约 2500–2820u），目标塔楼完整可读后收口。
  6. **D 盘满紧急处置**：拍摄中途 D 盘仅剩约 9.5 MB 导致 BSP/NAV 复制失败；先核对为本地资源不足，再对旧轮 `_r631_work`、`_r628_pack` 的 BSP/NAV/VMF 做 NTFS 原位压缩（可逆，不删除），合计释放约 2.17 GB；`game_maps_archive` 与 `verify` 中间副本已移到 C 盘溢流目录保留。未清空回收站，未使用 `Remove-Item` 永久删除。
- **子代理建议**：本轮未派子代理，无子代理建议。

---

## 2. 学习与图纸规则（摘要，全文见 `reports/r657_architecture_rules_sources.md`）

- 学习覆盖：街墙/裙房高度与首层净高、退台；立面柱距与正交结构网格；核心筒与退台/收分结构体系；幕墙竖梃与主体楼层锚固；既有 city 裙房单盒差距。
- 规则 R657-01..08：街墙基座含大堂 3 层；上段 1–3 层退台；上段外皮=塔下段外皮每侧外凸 6u 收边；基座每立面正交柱网（柱距 ≤7.5 m、至少 2 跨）；基座顶 36u 高/外挑 14u 转换带；屋顶平台 44u 玻璃栏板+8u 铝扶手；上段四角柱+每面 2 根 16u 竖肋（与塔下段 0.28×边长对齐）；首层大堂地坪/吊顶/168×144 门洞/平面不变且新增件全为 `func_detail`。
- 参数表：基座 3 层、上段 1–3 层、退台 33–47u（0.84–1.19 m，受 0.86 塔平面约束）、收边 6u、柱距 200–280u（5.08–7.11 m）、柱 24×24u、转换带 36u/14u、栏板 44u、竖肋 16u、大堂净高 224u（5.69 m）。
- 外部来源 9 项（Mississauga/Milton 导则、SteelConstruction.info 两篇、MDPI 2024 北美摩天楼、Emerald 2023 亚洲超高层、Hapres 2025 三洲对比、STRUCTURE Magazine 幕墙基础），URL 与检索日期见来源文档第 4 节；**所有外部数值只作设计依据，未做真实结构承载力计算**。

---

## 3. 代码与探针改动

### 3.1 `tool/lib/city_center.mjs`（+164/−19）

- 新增 `R657_STRUCTURE_SPEC`：`baseFloors=3`、`upperTierRevealU=6`、`minBayCount=2`、`bayMaxSpacingU=295`、`baseColumnU=24`、`finU=16`、`transferBeltH=36`、`transferBeltOut=14`、`parapetH=44`、`parapetGlassU=6`、`parapetRailU=8`。
- 两段式裙房：基座世界实心盒 `zSlabTop → zStep` 保持满平面；上段世界实心盒 `zStep → zPodTop` 收到 `utx/uty`（塔下段外皮外凸 6u）；保留原 `podium` 总高/层数/总高公式与大堂规格。
- 结构构件：基座每立面角柱+中柱（正交 2–3 跨，跨距 ≤295.3u）、基座顶转换带边梁（外挑 14u，包住 `zStep`）、屋顶平台 44u 玻璃栏板 + 8u 铝扶手（4 玻璃+4 压顶）、上段角柱与每面 2 根竖肋、腰线/灯管/洗墙灯调整、`func_detail` 全部位于 `zSlabTop` 以上。
- 元数据写入：`cityCenterCluster.podium` 与每栋 `towers[].podium` 增加 `twoTier/baseFloors/upperFloors/stepZ/stepBackU/upperFootprint/structuralBayCount/baySpacingU/structuralElements`，供探针与统计复核。

### 3.2 `tool/r657_structure_probe.py`（新增，全中文注释）

逐图 12 项检查 C01–C12：汇总两段式标记、基座/上段层数拆分、四向退台 ≥30u 且与平面一致、上段=塔下段+6u 收边、基座柱网 2–3 跨且跨距 ≤7.5 m、结构构件计数与柱网/退台一致、转换带/平台/栏板标高公式、R626 基线总高/裙房/大堂字段不变、大堂 224u/门洞 168×144 保持、刷子预算/几何健康、VMF 玻璃栏板/铝构件材质引用、相对 R626 刷子净增合理。

---

## 4. 三图冷生成、编译、NAV 与烘焙

| 图 | 种子 | VMF B | 预烘焙 BSP B | 最终烘焙 BSP B | NAV B | 编译秒 | 编译退出 |
|---|---:|---:|---:|---:|---:|---:|---:|
| city_c1 | 2001 | 11,451,638 | 46,828,796 | 66,673,504 | 10,101,379 | 483.2 | 0 |
| city_c2 | 2002 | 10,794,189 | 43,216,116 | 63,061,096 | 18,443,981 | 328.9 | 0 |
| city_c3 | 3004 | 12,660,182 | 35,260,068 | 55,105,052 | 11,885,195 | 315.3 | 0 |
| **合计** | — | **34,906,009** | **125,304,980** | **184,839,652** | **40,430,555** | **1,127.4** | **3/3** |

- 三图冷生成 exit 0；编译汇总 `_r657_work\logs\compile_city_r657_summary.txt`：`city_c1:exit=0:sec=483.2:bsp=46828796`、`city_c2:exit=0:sec=328.9:bsp=43216116`、`city_c3:exit=0:sec=315.3:bsp=35260068`；三图均 `solids < 8192`（6263/5927/6936）、`dupPlanes=0`、`boundsOut=0`、`badIds=[]`。
- NAV 生成/回写：`nav\city_cN.raw.nav` 与 `nav\city_cN.nav` 及 `patched\city_cN.nav` 字节相同（10,101,379 / 18,443,981 / 11,885,195 B）；raw/patched/正式 NAV 三处 SHA256 逐图一致（统计 JSON 记 `raw_nav_bytes`/`patched_nav_bytes`/`nav_bytes`）。
- cubemap 烘焙：`bake_city_all_r657.ps1` 三图 ok、`CITY_BAKE_ALL_DONE`，正式 BSP 回写为最终烘焙大小 66,673,504 / 63,061,096 / 55,105,052 B；证据见 `logs\bake_all_driver_r657.log`、`logs\nav_gen_driver_r657.log`。

---

## 5. 结构探针、图纸、门禁与 NAV 实测

| 图 | 结构探针 | 图纸探针 | 城市探针 | 门禁分 | PASS/NOT_MET/INFO | NAV 主连通（r494 严口径） | 刷子（基线→本轮） |
|---|---|---|---:|---|---:|---|---:|
| city_c1 | **12/12** | **25/25** | **16/16** | **100** | 24/0/1 | 96.73%，areas 6604/comps 85/outside 216（pass=False） | 6067→6263（+196） |
| city_c2 | **12/12** | **25/25** | **16/16** | **100** | 24/0/1 | 97.60%，areas 8741/comps 77/outside 210（pass=False） | 5731→5927（+196） |
| city_c3 | **12/12** | **25/25** | **16/16** | **100** | 24/0/1 | 97.36%，areas 6944/comps 82/outside 183（pass=False） | 6740→6936（+196） |

- **结构探针**：三图 36/36 PASS；18/18 栋为两段式裙房，基座 3 层、上段 3/2/2/1/1/1（对应原 6/5/5/4/4/4 层），退台最小 33u（0.84 m）、最大 47u（1.19 m）；柱距 200.0–280.0u（5.08–7.11 m），柱网跨数 `[3,3]`×5 + `[3,2]`（SE-1 短边 2 跨）；每栋结构构件 31–33 件、6 栋合计 196 件；`stepZ=ceilZ+20+2*story`、`deck=stepZ+18`、栏板 44u 公式 6/6 栋满足；R626 基线总高/裙房/大堂字段 6/6 栋逐项一致；大堂 224u、门洞 168×144 6/6 栋保持；VMF 材质引用 `curtain_glass=656`、`frame_alu=2294/2298/2288`；几何健康 `dupPlanes=0/boundsOut=0/badIds=0`。证据：`city\cN\final\r657_structure_probe.json/.md`。
- **图纸探针**：`r603_city_drawings_probe.py` 三图仍为 **25/25（75/75）**、fail=0，未改阈值；证明街道断面/裙房层数/门脸/大堂 R603 规则在新结构下保持。证据：`city\cN\final\drawings_r657.json`。
- **统一门禁**：三图 `quality_score=100`、`counts={total:25, pass:24, not_met:0, unknown:0, mismatch:0, info:1}`；唯一 INFO 为既有 `visual.facade_coverage>=60%`（c1 97% 28/29 栋、c2 100% 23/23、c3 100% 14/14）。官方 `shot.too_dark(mean>=40)` 三图均 **0/54**（最暗 40.49/40.18/42.68），`shot.overexposed<=0.25` 最坏 0.50%/0.56%/0.79%，整组 mean 82.67/75.68/84.35；未修改 `gate.ps1` 或任何阈值。证据：`logs\final_gate_city_cN.json/.log`、`logs\final_gate_city_summary.txt`。
- **城市探针**：`r564_city_probe.py` 三图均 **16/16**（P10 NAV 因 gate not_met=0 转 PASS，P10b F1–F8 与 X3 天台 9/9 层全 PASS）；证据：`city\cN\final\city_probe_r657.json/.md`。
- **NAV 边界如实保留**：`r494_nav_gate.py` 严口径仍 `pass=false`（连通块 85/77/82 > 阈值 8），主连通率 96.73%/97.60%/97.36% 与 R626 相同；本轮未治理 NAV 孤岛，属历史遗留（R627 后续），不阻塞结构改造验收。

---

## 6. 正式实拍、掉线绕行与目检

- **规模**：三图正式成品共 **210 张 PNG**——`city_c1/c2/c3` 每图 `key54` 54 张 + `elev12` 12 张 + `pod4` 4 张（54+12+4=70 ×3）；全部位于 `_r657_work\shots\city\city_cN\{key54,elev12,pod4}`，九份 `run_wide.json` 均 `pass=true` 且 `ok=total`。
- **六组 key54/elev12（198 张）**：key54 mean 39.8–125.9 / 41.0–117.8 / 42.1–135.2；elev12 mean 47.2–85.7 / 50.6–84.8 / 46.8–66.8；全部由分包 `chunk_manifest`（每包 ≤8 站）拍摄、质量闸门通过后由 `merge_chunks_r657.py` 合并，`FORMAL_BSP_UNCHANGED=True`；证据见 `chunk_runs_*\city_cN__*\*.log`、`logs\run_city_shots_r657_chunks_*.log`、九份 `run_wide.json`。
- **pod4 结构近景（12 张）**：每图 4 机位（宽景/北/南/西南柱网转换带近景，FOV72、pitch0、不 setpos）；c1 mean 44.2–94.1，c2 mean 42.7–88.2，c3 mean 64.1–107.4；主代理已 Read 三张新 pod4 拼板：`preview\r657pod4new_city_c1_shot__sheet01.jpg`、`preview\r657pod4new_city_c2_shot__sheet02.jpg`、`preview\r657pod4new_city_c3_shot__sheet02.jpg`。目检可见基座正交柱网、转换带边梁、屋顶平台玻璃栏板/扶手、退台上段竖肋与幕墙收边；c2/c3 西南宽景边缘仅邻楼少量前景，目标塔楼完整可读；无全黑/全白/明显穿模。
- **key54/elev12 抽检**：另生成并 Read 三图 key54 均匀抽样 16 张总览拼板与 elev12 全 12 张总览拼板（6 张：`preview\r657_city_cN_key54_overview.jpg`、`preview\r657_city_cN_elev12_overview.jpg`），未见新增黑屏/炸白/缺材质；elev12 为既有电梯厢/按钮近景；全量逐张判定以 `run_wide.json` 与统一门禁机器统计为准。
- **Steam 掉线绕行事实**：单次游戏约 107 s 后掉线，原 54 站单进图必在第 12/13 站失败；分包后每包首拍约登录后 63.5 s、8 站末拍约 91.5 s，留约 15 s 余量。失败/重试均留档未丢弃：c2 key54 chunk02 曾 7/8 后重试成功；c3 elev12 chunk01 首试因成片全过后收尾 auth 被旧闸门误判，修正为 `POST_SHOT_AUTH_IGNORED` 后一次 8/8 成功。所有失败/旧机位/旧拼板在 `archive_*`、`_r657_work\shots\chunks_*`、`archive_pod4_old_20261228_0233` 保留可查。

---

## 7. 证据、清理与工作区

- **报告/统计**：`reports\r657_modern_architecture_structures.md`、`reports\r657_modern_architecture_structures_stats.json`；由 `_r657_work\collect_r657_stats.py` 只读最终产物生成（修复结构探针字段 `passed` 兼容），缺失记 None 不补零。
- **证据根**：`_r657_work\{city\cN\gen,city\cN\final,logs,nav,shots,preview,plans,chunk_runs_*}`；关键原件 `city\cN\gen\city_cN.gen.stats.json`、`city\cN\gen\city_cN.vmf/.bsp`、`nav\city_cN.nav`、`city\cN\final\{drawings_r657.json,r657_structure_probe.json,city_probe_r657.json,nav_gate.json,nav_stats.json}`、`logs\{compile_city_r657_summary.txt,bake_all_driver_r657.log,nav_gen_driver_r657.log,final_gate_city_cN.json,finalize_city_r657.log}`。
- **D 盘应急记录（未删除数据）**：拍摄 c2/c3 pod4 时 D 盘仅剩约 9.5 MB 导致 BSP/NAV 写失败；对旧轮 `_r631_work`（108 文件）与 `_r628_pack`（198 文件）的 `.bsp/.nav/.vmf` 做 NTFS `compact /c` 原位压缩，分别释放 **1,145.3 MB** 与 **1,077.6 MB**（压缩比 1.4:1 与 1.6:1），D 盘可用恢复至约 1.25 GB 后完成两图吊装重拍。另将 `_r657_work\game_maps_archive`、`verify` 中间副本移存用户临时目录 `Temp\l4d2_r657_overflow` 留档；未清空回收站、未永久删除任何文件。
- **进程与残留**：收尾复查无 `left4dead2/vbsp/vvis/vrad` 进程；游戏 `maps` 无 `city_c*` 松散文件。
- **提交边界**：仅暂存本轮 `tool/lib/city_center.mjs`、`tool/r657_structure_probe.py`、`reports/r657_architecture_rules_sources.md`、`reports/r657_modern_architecture_structures.md`、`reports/r657_modern_architecture_structures_stats.json`；不加入既有未跟踪 `reports/r148_campaign_*.json`，不 push；本轮只本地 commit。

---

## 8. 遗留与下一批

| 项 | 状态/证据 | 去向 |
|---|---|---|
| R657 现代结构学习 + city 两段式裙房/柱网/转换带/栏板/竖肋 | 三图生成/编译/NAV/烘焙 exit0；结构 36/36、图纸 75/75、城市 48/48、gate 100×3、210 张实拍 pass | **本轮 DONE** |
| 退台绝对尺度 vs 3–6 m 导则 | 因既有 0.86 塔平面约束，实际 33–47u≈0.84–1.19 m，如实披露 | 长期设计约束；若未来重做塔楼平面/总高再评估 |
| NAV 严口径孤岛（comps 85/77/82 >8） | `nav_gate.json pass=false`，主连通 96.73–97.60% | 历史 R627 遗留，不在 R657 范围 |
| metro 现代结构落地 | 本轮未改 metro | 后续队列目标 |
| R658 `nav_prune_orphans.py` Missing Hiding Spot | QUEUE READY | 下一轮队首 |
| r148_campaign_*.json 未跟踪文件 | 非本轮产物 | 禁止提交，保持原样 |

---

## 9. 信心指数与数据来源

- 对构建字节、SHA256、NAV 主连通、图纸 25/25、结构 12/12、城市探针 16/16、门禁 100 分与 counts、210 张实拍 `run_wide` 统计等机器可读数字的信心：**0.98**（均从最终产物 JSON/日志二次读取并汇总进 `r657_modern_architecture_structures_stats.json`）。
- 对 pod4 三张全量拼板与 key54/elev12 六张总览抽检的目检结论信心：**0.84**（拼板均由主代理 Read；视觉观感具有主观性，key54/elev12 为抽样总览而非 198 张逐张目检，机器门禁已覆盖全量亮度/过曝）。
- 对「R657 队列目标完成、尺度折减与 NAV 遗留如实披露」这一定性的信心：**0.96**；本轮交付综合信心：**0.93**。
- 数字来源逐项：VMF/BSP/NAV 字节见 `_r657_work\city\cN\gen\city_cN.vmf/.bsp`、`nav\city_cN.nav` 与统计 JSON；编译秒见 `logs\compile_city_r657_summary.txt`；烘焙见 `logs\bake_all_driver_r657.log`；结构/图纸/城市探针见 `city\cN\final\*.json`；门禁见 `logs\final_gate_city_cN.json`；实拍见 `shots\city\city_cN\{key54,elev12,pod4}\run_wide.json` 与 `chunk_runs_*\*.log`；学习来源 URL 见 `reports\r657_architecture_rules_sources.md`。