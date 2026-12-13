# R517 S4 语料饱和重跑（三来源覆盖：795 池 / 23 官方 BSP / 15 本机 VMF）

> 轨次：旧账清零第 1 条。只读：不下载 VPK、不编译、不改 18 图、不启游戏；本轨新增视频下载 0 MB（②③另计，见各报告）。
> 审计日期：2026-12-11（UTC+8）。对照旧结论：`reports\r517_learn_corpus_audit.md`（S4 FAIL，六类无一达 ≥4 图 ×3 段）。
> 口径：本报告只重算覆盖与饱和，不重测道具间距；视频侧距离仍全部目测，不入库定值。

## 0. 三来源底数（可复核）

| 来源 | 实测底数 | 路径 |
| --- | --- | --- |
| A 视频池 | **795 条**（camp：官方 335 / 三方·未判定 459 / 三方 1；map 字段未判定 266 条） | `reports\r494_assets\bili_map_pool.json` |
| B 官方 BSP | **23 张正文** + 1 张 `c5m1_waterfront_sndscape` 变体（排除）；自制 chengdu_cam / chengdu_min / curling_stadium 等 212 个非官方 BSP 不计 | `D:\L4D2_Work\loose_archive\20261210-2214\` |
| C 本机 VMF | **15 张**（build_final 下 highrise/island/maze/metro/wheat 各 3 张；无 bridge） | `D:\L4D2_Work\_r511\build_final\<类>\all15_*.vmf` |

已登记观看段（权威 class 来源）：`reports\r517_roadside_corpus.csv`（6 行）+ `reports\r517_roadside_corpus_batchB.csv`（与前者去重后**共 18 段**）。

## 1. 自定饱和判据与阈值（本轨新立，先于结论写明）

旧审计只有一句"≥4 图 ×3 段"，未分来源。本轨按三来源分别立阈值：

- **来源 A 视频池（795）** 分两层：
  - A-已核验：台账已抽段观看的段（18 段）；
  - A-标题候选：仅凭标题/map 字段命中、**未观看**，单列不计达标。
  - 池侧达标 = 已核验不同地图 **≥4 张** 且已登记段 **≥3 段**。
- **来源 B 官方 BSP（23）**：一类有 **≥1 张可明确归入本类的专属官方图** 为达标；通用战役图不按外形摊派（沿用旧审计"仅 c5m5_bridge 可归 bridge"的保守口径）。
- **来源 C 本机 VMF（15）**：一类有 c1/c2/c3 **共 3 张成品** 为达标。
- **综合饱和**：A 达标 且（B 达标 或 C 达标）判「饱和」；任一不达标判「未饱和」，分来源列缺口。

> 说明：标题候选不进达标数，是因为未观看、无帧证据，把它们计入会高估覆盖。

## 2. 分来源覆盖

### 2.A 视频池（795）

| 类 | 已核验图 | 已核验段 | 标题候选图（未观看，不计） |
| --- | --- | --- | --- |
| maze | 2（死亡中心[官方，class 存疑]、城市17[三方]） | 6 | 1：BV1Mx411M7Rj《死亡厕所迷宫》（坑图，非绿篱庄园） |
| island | 1（摩西岛阴影[三方]） | 3 | 6：天穹海岸 BV1Siga6PEUS / 失落的海岸线 BV1jT4y1v7eN / 赤潮 BV13ZJ7zKECr / 爽雾岛 BV1AmFqeiE38 / Restore Island BV1Qf4B6hE7h / Utopia BV1mmuE6xE1d |
| wheat | 1（暴风骤雨[官方]） | 2 | 1：BV1N8L36jETH《Amid The Ruins 废墟之中》（标题"乡村田野"，未观看） |
| highrise | 1（2019[三方]） | 3 | 1：BV1xRagzME6r《高塔突袭：易兴大厦 Tower Raid》（未观看） |
| metro | 0（莫斯科 BV1wKNh6ME1a 不在池） | 1 | 3：太原地铁站 BV19TJV6CEUg、BV1UEJV6KEvu（同图两条）、脱轨 BV1Nt411D7i5 |
| bridge | 1（教区[官方 c5m5]） | 3 | 1：BV1BV411k7SC《刺骨寒溪(纪念大桥)》（官方，非三方） |

已核验段 BV 与秒数（来源：`r517_roadside_corpus.csv` / `r517_roadside_corpus_batchB.csv`）：
- maze：BV1b4411872g 死亡中心 300–420s、148–264s；BV1vb4y1K7iQ 城市17 592–660s、1000–1116s、1356–1388s。
- island：BV1p94y197Yj 摩西岛阴影 1060–1180s、90–114s、1630–1746s。
- wheat：BV16G411t7XG 暴风骤雨 0–120s、560–632s。
- highrise：BV1vw4m197a1《2019》225–345s、140–164s；BV1wKnN6TErS《2019》400–456s（该 BV 不在 795 池）。
- metro：BV1wKNh6ME1a 莫斯科 490–558s（不在 795 池）。
- bridge：BV1saaazYEUX 教区 1260–1400s、1184–1256s、1400–1418s。

### 2.B 官方 BSP（23）

- 专属归类仅 1 张：`c5m5_bridge.bsp` → bridge（`r517_bsp_prop_corpus_official.csv` 行1155–1243）。
- 其余 22 张（c1m1–c5m4）为通用战役层，不摊入六类；`c5m1_waterfront_sndscape.bsp` 为变体排除。

### 2.C 本机 VMF（15）

- 达标（3 张）：highrise、island、maze、metro、wheat（各 c1/c2/c3）。
- bridge：0 张（build_final 下无 bridge 目录），缺 3 张成品。

## 3. 逐类饱和结论与缺口

矩阵明细见 `reports\r517_corpus_matrix.csv`。

| 类 | A 池 | B 官方 | C 本机 | 综合 | 缺口 |
| --- | --- | --- | --- | --- | --- |
| maze | 未达标（图 2/4，段 6 达标） | 缺 1 专属 | 达标 3 | **未饱和** | A 图差 2；B 缺 1 |
| island | 未达标（图 1/4，段 3 达标） | 缺 1 专属 | 达标 3 | **未饱和** | A 图差 3；B 缺 1 |
| wheat | 未达标（图 1/4，段 2/3 差 1） | 缺 1 专属 | 达标 3 | **未饱和** | A 图差 3、段差 1；B 缺 1 |
| highrise | 未达标（图 1/4，段 3 达标） | 缺 1 专属 | 达标 3 | **未饱和** | A 图差 3；B 缺 1 |
| metro | 未达标（图 0/4，段 1/3 差 2） | 缺 1 专属 | 达标 3 | **未饱和** | A 图差 4、段差 2；B 缺 1 |
| bridge | 未达标（图 1/4，段 3 达标） | 达标 c5m5_bridge | 缺 3 成品 | **未饱和** | A 图差 3；C 缺 3 |

**总判：六类全部未饱和。** 与旧审计 FAIL 方向一致；本轨新增的分来源口径把缺口拆清：池侧已核验图普遍只有 1–2 张（标题候选未观看不计），官方除 bridge 外无专属，本机仅覆盖 5 类、无 bridge。

## 4. 与旧审计对照

- 旧：maze 参考图 0、wheat 仅 1 来源、bridge 只有桥面段；本轨池侧口径下结论不变，且补出标题候选层（island 6 条、metro 3 条等待观看）。
- 旧审计把 BV1b4411872g 死亡中心城市街道标 maze，本轨保留但标注"class 存疑"，不计入绿篱身份。
- 本轨未引用 `r517_bsp_prop_corpus_v2.csv / _ext.csv / r517_bsp_family_models.csv` 的数值。

## 5. 缺口与信心指数

- 缺口：池侧已核验图最高仅 2 张（maze），六类均未达 4 图；官方专属仅 bridge；本机无 bridge 成品。标题候选（island 6、metro 3、其余各 1）未观看，不能补缺口。
- 未测量项：池内 266 条 map=未判定且标题无类词的条目，未逐条观看，覆盖为 unmeasured；官方 22 张通用图未做外形摊派。
- 信心指数：7/10。底数（795/23/15、18 段）由文件实测；扣分点在标题候选未观看、未判定条目未普查，A 层达标数可能偏保守。
