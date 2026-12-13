# R245 metro_c1 下层站台边缘盲道钉

## 结论

R245 完成 `metro_c1` 单图单改动：把 8 条下层站台边缘黄线（40 个可见面）从 `concrete/street_overlay_parkingstripe` 换成 R244 已验证的 `coord2map/metro_tactile_yellow` 做旧盲道钉材质。几何、实体、天气、NAV 未改；默认 smoke 与黄线机位取证均通过。

- 目标图：`metro_c1`
- 改动面：8 条 brush / 40 个材质面
- 全图剩余旧黄线：192 面（32 条上层/墙面）
- 结论：成功；`final_pass=true`
- 备份：`D:\L4D2_Work\r245_metro_c1_tactile_20261201-090651`

## 只读审计

- `func_tracktrain=0`、`path_track=0`、`func_train=0`；没有可驱动轨道，不能加列车。
- 8 条下层水平黄线：顶面 `z=-666`、厚 6，分四组、每组 2 条；brush ID `3122/3129/4014/4021/4906/4913/5795/5802`，每条 5 个旧材质面，共 40 面。
- 其余 32 条上层/墙面黄线：顶面 `z=-558`，每条 6 个旧材质面，共 192 面，保持旧材质，不重复改。
- VMF 尾部实体区有历史 ENT 注入残留：r175 垃圾桶实体未闭合，r230 灯实体被嵌套，文件末尾多一个 `}`。只修复括号，不改键值/brush/材质；修复后 `srctools` 可解析。
- 旧 BSP 有 4 个当前 VMF 不存在的 `r125_detail_*` 细节道具；重编译前已按原字段补回，避免出生点细节静默消失。

## 改动与数据

| 项目 | 改前 | 改后 |
|---|---|---|
| VMF | 2,597,437 B / `B74F612F...` | 2,598,100 B / `72F2802C...` |
| BSP | 14,568,445 B / `4E057C91...` | 14,020,877 B / `7400E52C...` |
| 实体 / 静态 | 480 / 159 | 480 / 159 |
| PAK | 14 条（13 cubemap + DCT） | 14 条（13 cubemap + DCT） |
| NAV | 3,603,919 B / `3DEDD622...` | 3,603,919 B / `3DEDD622...` |

- VMF 阶段：括号修复后 2,597,435 B / `F0107189...`；材质替换后 2,597,155 B / `EE69A847...`；补 4 个细节后 2,598,100 B / `72F2802C...`。
- 实体对账：旧/新 BSP 480/480，静态 159/159，`old_only=[]`、`new_only=[]`；4 个 `r125_detail_paper/bucket/cup/crate` 已补回。
- PAK：新编译 13 条、无 DCT；从旧 BSP 只补 `stringtable_dictionary.dct`，最终 14 条全 `ZIP_STORED`；`vhv_count=0`。
- cubemap：编译路径从旧 BSP 的 `materials/maps/metro_c1_fixed3_min/...` 变为 `materials/maps/metro_c1/...`；保留新 PAK，不混入旧路径资源。
- NAV：改前游戏 NAV 头 `bsp_size=11,362,392`，而改前 BSP 为 14,568,445，本身已不一致；R245 只把 `bsp_size` 同步到 14,020,877，未 `nav_generate`，不能宣称 NAV 路径重建。
- 材质：复用 `coord2map/metro_tactile_yellow`；VMT 211 B / `19ED8749...`，VTF 512×512 / 1,398,320 B / `715F9E0B...`，9 mip，源文件与游戏 loose 副本同哈希。

## 编译与验证

- VBSP / VVIS `-fast` / VRAD `-hdr -final` 全部 exit 0。
- raw BSP 12,529,044 B / `D85C9A95...`；最终合并 BSP 14,020,877 B / `7400E52C...`。
- 编译日志 11,352 B：`Leak=0`、`no visible sides=0`、`bounds out of range=0`、`FATAL=0`；既有 `unknown light specifier` 76 条，不阻断载入。
- 正式 console：`reports/r245_metro_c1_final_console.log` 7,096 B；Map 1、extents 0、DCT 0、fatal 0、`console_bad=[]`、`camera_script_remains=false`、pass=true。
- 相机 console：`reports/r245_metro_c1_camera_console.log` 5,656 B；Map 1、DCT 0、fatal 0、`console_bad=[]`、pass=true。
- 相机清理：正式 BSP/NAV 已恢复，`r245_camera.nut`、`_r245_camera_final.bsp/.nav` 均不存在；源 BSP 与游戏 BSP 同哈希。

## 证据

- 主证据：`reports/r245_metro_c1_tactile.png`，1280×720 / 1,410,327 B；机位 `-2100,-1487,-666` / `ang 15 0 0`；画面中心是长条盲道钉，左侧另一条黄线、左侧轨槽/站厅柱、右侧站台面同框。
- 正式默认 smoke：`reports/r245_metro_c1_default.png`，1280×720 / 1,426,256 B；出生房可见补回的报纸堆、纸杯、塑料箱/铁筐、油漆桶。
- 本轮只覆盖 8 条下层黄线中的 1 条长条，不是 8 条全景；未录 8–15 秒视频。

## 资源与清理

- 内存：本轮开始 4,652.9 MB；编译结束 4,708 MB；测试结束 4,280.1/16,011 MB。
- 残留进程：无 `left4dead2/vbsp/vvis/vrad`。
- 删除可再生成中间文件：`metro_c1.prt` 1,352,523 B、`metro_c1.log` 106,643 B，合计 1,459,166 B。
- 临时相机 BSP/NAV、游戏内 `r245_camera.nut` 已删除；备份目录保留。
- 回收站：C 17,762 文件 / 3,147,741,549 B，D 8,670 文件 / 5,241,920,296 B；`Clear-RecycleBin` 60 秒再次挂起被停止，未清空，不宣称已清理。

## 自学习

1. `srctools` 报 `Unrecognised block keyvalue entity` 时，不一定是全图损坏；`metro_c1` 只是尾部 r175 实体缺一个 `}`、r230 被嵌套、末尾多一个 `}`。用括号深度定位后只改 2 个结构字符即可恢复解析。
2. Windows 上 `Path.read_text()` 会做通用换行归一化，CRLF 变 LF，导致按 CRLF 查找 brush 的回读误报；VMF 回读必须用 `read_bytes().decode()`。
3. 旧 BSP 的 `r125_detail_*` 不在 VMF 时，直接重编译会静默丢失；应先从旧 BSP 读字段、补回 VMF，再编译。
4. 新编译的 cubemap 路径会随 VMF 名变化；只补旧 DCT，不要把旧路径 cubemap 全量混进新 PAK。
5. `Clear-RecycleBin` 已多次挂起；同类失败不再盲试同一 API，记录计数并保持现状。

## 局限与下一步

- 未做 BOT/NAV/战斗/换关回归；NAV 只同步头未 `nav_generate`。
- 未拍 8 条黄线全景；未录视频；未测 FPS。
- 手电近照下盲道偏亮，但圆点/脏污/裂纹可见；共享材质未再改，避免影响 R244 的 `metro_c2`。
- 用户尚未验收 R222–R245。
- 下一步 R246：优先只读审计 `island_c2` 岸线湿沙/泡沫落点；不重复已有海面铺到地平线；R247 前做 15 图全量只读巡检。
