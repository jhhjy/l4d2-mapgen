# R517 · 腿G · 美术方向一页汇总（裁定44/45 口径）

> 本页只做交付清点与分界；规范正文见 `r517_material_style_spec.md`，光照参数见 `r517_lighting_tiers.json`。
> 状态口径：新资产一律「已编译、未实机目视」；光照参数全部「待验证」；不写"已验证"。

## 一、三件交付

1. **材质规范** `reports\r517_material_style_spec.md`（5,889 B，2 张表）：冷灰蓝色调区间与比例、脏污三件套贴图规格/UV2 叠加/共用组织、接缝规避写死数值、粗糙度三族区间、两条禁令；附离线实测对比图与数值。
2. **标识牌资产包** `assets\models\signage\`：9 变体 ×（PNG 源 + VTF + VMT），另含清单 `r517_signage_manifest.json`（3,386 B）。
   - checkpoint（导引）3 个：`01>>02 / 02>>03 / 03>>04 CHECKPOINT`
   - chapter（章节编号）3 个：`01 / 02 / 03`
   - hazard（黄黑警示条）3 个：斜纹 / 横带 / 转角包角
   - VTF magic（`56 54 46 00`）9/9 全过；VMT 含 `$basetexture`、`$surfaceprop`，checkpoint/chapter 带 `$alphatest 1`，hazard 不带。
3. **光照档位** `reports\r517_lighting_tiers.json`（9,391 B）：两档（A 户外大空间逆光 9 条 / B 室内巷道 8 条），五元组，仅 env_fog_controller / func_smokevolume / env_tonemap_controller / shadow_control 四实体；不改判据源。

实测证据（离线，非游戏内实拍）：
`reports\r517_mat_probe\wall_series.png`（干净/加污渍/加裂缝锈迹同机位三栏）、
`reports\r517_mat_probe\seam_compare.png`（接缝前后）、
`reports\r517_mat_probe\r517_mat_probe_measure.json`。

## 二、抄什么 / 不抄什么

**抄（美术手段，学做法）：**
- 脏污三件套（低频污渍/裂缝/锈迹）UV2 叠加，全图共用母图、实例只做 UV 偏移随机。
- 标识系统：绿 `01 >> 02 CHECKPOINT` 导引、塔身编号牌、黄黑警示条。
- 强逆光剪影 + 距离雾的氛围层次（L4D2 无体积光柱，只用四件替代实体）。
- 模块复用思路（同类构件重复摆放，本层不新增模型）。

**不抄（对方偷懒/错误，明确排除）：**
- 图5 纯色大白墙 + 偏小门洞靠雾遮 → 禁令：比例失衡必须回几何，不许贴图/雾掩盖。
- 地面网格明显平铺接缝 → 接缝规避写死 UV scale 与错位量，禁止"看着还行"。
- 对方自述的 GPT 6.3 工具链不引入，本项目不换工具。

## 三、进图前三行前置说明（交光档腿一次进图取格）

1. 拷贝：VTF/VMT 拷到 addon 包 `materials\signage\`（VMT 的 `$basetexture` 已写 `signage/<文件名>`，不带扩展名）；PNG 源不进游戏。
2. VMT 键：`$basetexture` + `$surfaceprop "metal"`；checkpoint/chapter 带 `$alphatest "1"`，hazard 条不带。
3. 不需要 `-allow_point_servercommand`：纯材质贴图，无 vscript、无控制台命令。

## 四、实机待验项

- 9 个标识 VTF/VMT 引擎内目视（当前「已编译、未实机目视」）。
- 光照两档全部参数「待验证」：本机引擎是否真生效由另一条腿进图验，本表不代结论。
- 材质强度/比例为离线规格，进图后若偏差先记缺陷再回改数值。

## 五、几何成本一句话

本层（脏污/锈/标识/雾）不新增可见建模面，几何成本零增量；观感增量全部来自贴图叠加与光照，省的是重复建模与单独造细节的量，不在本层度量。
