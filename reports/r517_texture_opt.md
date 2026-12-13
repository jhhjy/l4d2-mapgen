# r517 材质验收报告（冻结版：仅工程项，无视觉改动）

时间：2026-12-11。范围：只做编码/格式/mip/VMT 引用/绑定这类不改变外观的工程项；
**未做调色、换图、磨损、光影重编**，未启游戏、未编译。产物全部在
`D:\L4D2_Work\_r517\tex_opt\`，**未覆盖**现役 `tool\generated` 与游戏 `left4dead2\materials`。

证据落点：
- 转换器 `tool\r517_texture_convert.py`；结果 `_r517\tex_opt\convert_result.json`
- VMT 卫生 `tool\r517_vmt_hygiene.py`；结果 `_r517\tex_opt\hygiene_result.json`
- 闸门 `tool\r517_texture_audit_gate.py`；快照 `_r517\tex_opt\snapshot_A/B.json`
- 基线 `reports\r517_texture_audit.md`（D 盘原件 `D:\L4D2_Work\reports\r517_texture_audit.md` 未动）

## 0. 逐图总表（字节/格式/mip/PSNR 均实测）

| 文件 | 用途 | 原格式 | 新格式 | 原字节 | 新字节 | 压缩比 | mip 级数 | PSNR dB | 最大逐通道误差 |
|---|---|---|---|---|---|---|---|---|---|
| deck_wet.vtf 256² | 湿甲板 | BGR888 | DXT1 | 262,247 | 43,808 | 0.167 | 9 | 39.559 | 10 |
| fabric_cloth.vtf 256² | 布料 | BGR888 | DXT1 | 262,247 | 43,808 | 0.167 | 9 | 40.553 | 9 |
| hazard_stripe.vtf 256² | 警示条纹 | BGR888 | DXT1 | 262,247 | 43,808 | 0.167 | 9 | 35.809 | 35 |
| hull_plate.vtf 1024×512 | 船体钢板 | BGR888 | DXT1 | 2,097,257 | 349,648 | 0.1667 | 11 | 38.005 | 19 |
| rust_metal.vtf 256² | 锈蚀金属 | BGR888 | DXT1 | 262,247 | 43,808 | 0.167 | 9 | 35.514 | 69 |
| sea_gradient.vtf 4×256 | 海天渐变 | BGR888 | DXT1 | 4,325 | 1,136 | 0.2627 | 9 | 38.878 | 23 |
| ocean_swell_normal.vtf 512² | 海面法线 | BGR888 | DXT5 | 1,048,679 | 349,656 | 0.3334 | 10 | 36.842 | 42 |
| ocean_swell2_normal.vtf 512² | 海面法线(孤儿) | BGR888 | DXT5 | 1,048,679 | 349,656 | 0.3334 | 10 | 34.775 | 8 |

DXT1=6 张，DXT5=2 张；源 0 张含 alpha（基线 audit_vtf_loose.json）。

---

## 7 条验收

### ① 无 alpha → DXT1
- **判据**：不含 alpha 的不透明贴图一律 DXT1。
- **实测值**：6 张不透明图全部 DXT1（deck_wet / fabric_cloth / hazard_stripe / hull_plate / rust_metal / sea_gradient）。
- **证据**：`convert_result.json` records[].dst_format；源 alpha=false 见 `audit_vtf_loose.json`。
- **PASS**。

### ② 有 alpha → DXT5
- **判据**：含 alpha 的贴图用 DXT5。
- **实测值**：源 8 张全部 alpha=false（基线实测 0 张含 alpha），**无 alpha 实例可转**；2 张 DXT5（ocean_swell_normal / ocean_swell2_normal）是按混合方案给**法线**用，并非因 alpha。
- **证据**：`audit_vtf_loose.json` alpha 字段全 false；`convert_result.json`。
- **PASS（不适用）**：没有需要因 alpha 走 DXT5 的图，未出现违规分流。

### ③ 完整 mip 链到 1×1（含单维为 1 的降级路径）
- **判据**：每张 VTF mip 链消耗到 EOF 残差=0、末层 1×1、声明层数=落盘层数；单维先到 1 时另一维继续减半。
- **实测值**：8 张全部 residual=0、last=(1,1)、declMip=stored。含单维降级：sea_gradient 4×256（宽到 1 后高继续降到 1）、hull_plate 1024×512（11 层）。
- **证据**：`_r517\tex_opt\` 产物逐张消耗复核（脚本 `r517_texture_convert.py` build_mips 单维分支）；mip 级数见总表。
- **PASS**。

### ④ 总体积 ≤1.25 MB
- **判据**：`tool\generated` 对应 VTF 合计 ≤1.25 MiB（1,310,720 B），且 ≤1/4 原体积（1,311,982 B）。
- **实测值**：新 VTF 合计 **1,225,328 B = 1.1686 MiB**，占上限 93.49%；为原 5,247,928 B 的 23.35%（≤25%）；较理论混合值 1,224,496 B 多 832 B（8 个文件头各 104 B 等）。
- **证据**：`convert_result.json` dst_total_bytes=1,225,328；原体积 `audit_vtf_loose.json` 合计 5,247,928。
- **PASS**。

### ⑤ 每张 PSNR ≥34 dB
- **判据**：编码解码回 RGB 与原图比 PSNR ≥34 dB。
- **实测值**：最小 = ocean_swell2_normal **34.775 dB**；其余 35.514–40.553 dB，全部 ≥34。
- **证据**：`convert_result.json` records[].psnr_db / max_channel_error。
- **PASS**。

### ⑥ 幂等（重跑 0 差异）
- **判据**：重跑转换/卫生/密度管线后，产物内容（字节+sha256）0 差异。
- **实测值**：snapshot_A→snapshot_B，tex_opt 产物内容差异 **0 个**（仅 mtime 刷新，字节/哈希不变）。
- **证据**：`_r517\tex_opt\snapshot_A.json` / `snapshot_B.json`；脚本 `tool\r517_acceptance_snapshot.py`。
- **PASS**。

### ⑦ 不覆盖现役：tool\generated 与游戏 materials 不变
- **判据**：优化前后现役目录字节/哈希不变。
- **实测值**：`tool\generated` 15 个文件、游戏 `left4dead2\materials\coord2map` 319 个文件，A/B 快照内容差异均 **0**；8 张现役 VTF 字节与基线 `audit_vtf_loose.json` 逐张一致。
- **证据**：`snapshot_A/B.json` active_gen / active_game_coord2map。
- **PASS**。

---

## 登记未修（冻结中，属视觉资产改动，仅记录）

- BSP pak 内 7 张 LDR envmap 缺绑定 VMT（island c1×3/c2×3/c3×1）：闸门 `r517_texture_audit_gate.py` 复测 island_c1 缺mip=0、缺绑定VMT=3，FAIL(exit 1)，**本次不修**。
- 闸门对照：highrise_c1 缺mip=0/缺绑定VMT=0 → PASS(exit 0)。

## 信心指数：8 / 10

扣分（-2）：DXT 产物仅离线 PSNR/逐通道误差，未在游戏内实机核验（-1）；
② alpha 分流无实例、理论未被实际触发（-1）。所有字节/PSNR/误差/哈希均脚本实测，无估算。
