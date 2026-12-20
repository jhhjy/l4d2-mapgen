# R574 city 精修学习批（CBD 天际线 / 幕墙 / 主入口 / 街道界面）

> 目的：回应用户“需要更多更有效的学习，而不是只学一点点地蠕动”。本轮把公开导则、幕墙构造资料与上一轮实拍对照，落成可执行的量化改造清单，并直接进入 R574 代码与实拍验证。
> 规则：只引用可核对的公开来源；具体到引擎实现由主代理裁定，质量优先；不 push GitHub。

## 1. CBD 天际线：用“梯级高度”替代“同高并排”

| 来源 | 要点 | 对 city 线的改造 |
| --- | --- | --- |
| 新加坡 URA Downtown Core 导则（https://www.ura.gov.sg/Corporate/Guidelines/Urban-Design/Downtown-Core/） | 不同地块给不同高度，形成有层次的立体天际线；临水/临公园一侧压低到行人尺度；街道界面要求至少 19.0m（约 4 层）连续贴线，最多 40% 临街面可后退做体量变化；临 Raffles Place Park 建筑边缘上限 30.0m（约 6 层），超过 30m 部分须后退 6.0m | ① 地标主塔保持不变（R572 已 7~12 层），远景 massing 由固定 5~14 层改为 6~18 层，拉开高低差；② 裙房/街道界面已由 synthHouse 7~12 层连续构成；③ 塔顶维持既有坡顶/退台（`visual_probe` 要求 ridge≥2 / slope≥2 / mat≥3，不得改平顶） |
| 郑州市主城区城市设计导则（http://www.shturl.cc/620988aae3c93fbd03dfdc1b6539eab9） | 商务中心建筑群避免大面积同一高度；宜形成梯级高度变化，各梯级高度差不宜小于最高建筑的 25%、不宜大于 60%；裙房 10.5~24m；立面宜分段与竖向线条，中部/顶部宜有细微变化；外墙主色简洁沉稳，禁止大面积反光材料 | ① massing 18 层（约 73m）、synthHouse 7~12 层（22~38m）、主塔（含裙房与坡顶）形成 3 个梯级；② 外墙已改素混凝土 + 玻璃幕墙，不用大面积高反射材质（`curtain_glass` alpha 0.34~0.52 半透，envmaptint 压到 [0.34 0.43 0.55]） |
| 济南 CBD“城”方案（https://www.jnzx.gov.cn/folder325/folder326/2018-08-20/89054.html） | 顶部避免单一平顶，宜收分、退台、坡顶；通过标准层局部缩减避免“火柴盒” | 保持现有坡顶 + 檐口；R574 不新增平面收分（会触动 brush 预算与 NAV 布局，列入 R575 评估） |

## 2. 幕墙：先去掉“画在贴图上的斜纹”

| 来源 | 要点 | 对 `curtain_glass` 的改造 |
| --- | --- | --- |
| SynC Glazed Curtain Walls（https://synergyinconstruction.com/standards/general/glazed-curtain-walls/revisions/2） | 竖梃可见面宽 51~76mm（2~3in），进深 152mm（6in）；竖梃/横梁为独立铝型材，玻璃只是填充板 | 竖梃/横梁早已由几何铝框承担（`aluMats`）；VTF 不再画死网格 |
| PRANCE 幕墙框架逻辑（https://prancebuilding.com/rethinking-curtain-wall-framing-logic-in-architecturally-complex-commercial-developments.html） | 连续竖向线条跨楼层对齐；控制竖梃/横梃比例；公共大堂追求连续视线时用深竖梃 + 大分格 | `curtain_glass` 由 R571 的“两条斜向反光带”改为低频竖向天空渐变 + 大尺度云影噪声，去掉 576u 平铺时反复出现的“//”白斜纹；alpha 0.34~0.52，更通透 |
| 实拍对照（R573 `p1_south.jpg` / `p1_east.jpg`） | 塔楼玻璃上可见等间距斜白条，是“外体像贴图”的直接来源 | 已在 `tool/make_r571_glass.py` 修改并重新生成/部署；R574 c3 实拍复核 |

## 3. 主入口：从“小门洞”到“宽幅门厅”

| 来源 | 要点 | 对主塔入口的改造 |
| --- | --- | --- |
| Innovation Glass Canopies（https://www.innovationglass.com/applications/canopies） | 入口雨棚可做到 14~26ft 高大厅雨棚（约 4.3~7.9m）；全玻璃雨棚 + 玻璃门厅（vestibule）是写字楼入口标准做法 | 现有雨棚 5.1m（z200–216）位于区间内，保留 |
| 大学公共建筑入口/店面/幕墙导则（https://constructionpublicinfo.ua.edu/wp-content/uploads/Design-Guidelines/Section-III/Division-08-Openings/08-40-00-Entrances-Storefronts-and-Curtain-Walls.pdf） | 幕墙/店面门推荐宽边铝门（wide stile），门玻璃须钢化/夹层 | 主塔南入口门洞由 56u（1.4m）放宽到 224u（约 5.7m）、净高 144u（3.66m）；两侧 + 门楣加深灰铝门套（突出墙面 6u），形成宽幅门厅；内部门洞仍 56u 满足通行/门禁口径 |
| 实拍对照（R572 `p6_entry2.jpg`） | 抬高雨棚后 56u 单门仍偏窄，比例像侧门 | R574 c3 `p1_entry.jpg` 复核宽幅门厅比例 |

## 4. 街道界面与 L4D2 可读性（下一轮储备）

- URA：沿主街建筑界面至少 19m（约 4 层）连续；最多 40% 临街面可后退；沿主要林荫道须退让并加种一排树。
- 郑州导则：裙房 2 层以上、10.5~24m；沿街立面开窗/分层线构图统一；同一条路沿线建筑宜有相同后退距离。
- L4D2 关卡设计原则（World of Level Design 等）：地标 + 灯光引导玩家、清晰轮廓、环境叙事（路障、废弃车辆、隔离标识）。
- 现状对照：city 线已具备连续 synthHouse 街墙（7~12 层）+ 玻璃裙房 + 冷灰花岗岩广场 + 暖色入口灯；下一轮评估项：统一沿街雨棚节奏、街树列植（需评估 NAV/collision 与图片预算）、屋顶设备遮挡。

## 5. R574 本轮落地清单

1. `tool/make_r571_glass.py`：去掉斜向反光带，改低频竖向渐变 + 云影噪声；重新生成并部署 `curtain_glass.vtf/.vmt` 到游戏目录。
2. `tool/lib/city_tower.mjs`：主入口门洞 56u → 224u（5.7m 宽幅门厅），新增深灰铝门套柱 ×2 + 门楣梁 ×1（func_detail，不侵入通行净空）。
3. `tool/coord2map.mjs`：远景 massing 高度 5~14 层 → 6~18 层（仍只消费 1 次 rng，随机流不变），拉开天际线梯级。
4. 验收：city_c3 全链重编译 → NAV harness → 实拍 facade5/ground3/preview → gate / probe；通过后同步 c1/c2 并本地 commit（不 push）。

## 6. 风险与约束

- brush 预算：R573 已触发过 `MAX_MAP_BRUSHES`，城市线腰线已禁用；本轮每栋主塔只 +3 个 detail 盒，massing 不加盒。
- `visual_probe` 要求 `ridge>=2 / slope>=2 / mat>=3`：massing/synthHouse 坡顶不得改平。
- NAV 主连通率 ≥95%、严口径连通块口径不改；主入口放宽可能合并 nav area，需重跑 NAV harness 复核。
- gate 85 分中的 `roof.flat_ratio` 因 qprobe 缺失仍为 UNKNOWN（工具缺口，另列）。