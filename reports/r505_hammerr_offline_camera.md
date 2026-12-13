# R505 · 第三方编辑器评估：HammeRR 能不能当我们的「离线相机」

时间：2026-12-10 深夜～2026-12-11 凌晨
对象：用户截图里那套「Rust+wgpu+MCP、451 个工具」的地图编辑器
结论一句话：**截图里的「Hammer Pro」不存在；真实存在且特征吻合的是 HammeRR。它能当"带贴图的离线取景器"，但解决不了雾/光照的最终观感验收。**

---

## 1. 先纠一个事实

截图里那张功能表（451 个 MCP 工具、路径追踪烘焙、节点材质编辑器、Propper 集成、Team Mapping、F6 玩家视角、0.3 秒解析 10 万 Brush）**在任何公开仓库里都对不上**。公开渠道能查到的 "Hammer Pro" 是 Alaric Securities 的交易软件、澳洲分级记录和一个 Roblox 物品，没有任何 Source 地图编辑器叫这个名字。

真正存在、并且和截图描述高度重合的只有一个：

| 项目 | 地址 | 事实 |
|---|---|---|
| **HammeRR** | github.com/nikooo777/HammeRR | Rust + wgpu 视口 + 内置 MCP（`http://127.0.0.1:7377/mcp`），自称 "AI-first CS:S map editor and compiler"，Windows/Linux 双端，2026-11 发版 |
| Hammer++ | ficool2.github.io | 社区主力编辑器，L4D2 可用；只有 GUI，没有 MCP |
| XBLAH's Modding Tool 3.0 | xblah.dev | 明写支持 L4D2，内置地图编辑器、Vulkan 实时预览、天空盒编辑器能给 `light_environment`/`env_sun`/`env_fog_controller` 推荐值；同样只有 GUI |

实测 HammeRR v2026.11.4：`tools/list` 返回 **566** 个工具（不是 451），`render_view`、`pick_at_pixel`、`open_document`、`get_map_info`、`fog_preview` 都在。

---

## 2. 走通的部分（这是本次真正的收获）

### 2.1 三个坑，一个都不能少

1. **命令行传 VMF 不生效**：`editor [map.vmf] --game …` 官方用法里地图必须排第一，但实测无论怎么排，编辑器都新开一个 `untitled.vmf`（`recent_activity: "you: New document"`），渲染出来是空网格。改成「空文档启动 + MCP `open_document`」才可靠。
2. **我们的 VMF 有重复对象 id**：`worldspawn`、solid、entity 各自从 1 开始编号，c1 一共 7974 个 `"id"` 只有 6373 个唯一值。vbsp 不在意（照常编译），HammeRR 直接拒收：
   `map: duplicate object ID 1; world, groups, entities and brushes must have distinct IDs`
   新增 `tool/vmf_renumber_ids.mjs` 做全局重编号（VMF 里实体互相引用靠 targetname，不靠数字 id，重编号不影响编译和游戏内逻辑）。
3. **L4D2 材质在 VPK 里，视口找不到**：原始 gameinfo 直连时全部面是品红/黑棋盘格（missing material）。官方 pak01 里的材质必须变成散装文件才认。新增 `tool/hammerr_extract_mats.mjs`：从 VMF 收集引用材质 → 从 `pak01_dir.vpk` 抽出 VMT 和它引用的 VTF → 连同 `gameinfo.txt` 组成一个独立内容目录。c1 实测：12 个材质、19 张贴图、0 缺失。

### 2.2 结果

修完这三条后，maze c1 在 HammeRR 视口里能按世界坐标摆任意相机并出图，**贴图正确**：水泥砖墙、金属板、混凝土地面、白盒道具、黑色天花板都在。对象计数 `world_brushes:875 / brush_entities:70 / point_entities:469`，与 VMF 实际内容对得上。

对比一下以前的实拍链路：起游戏 → 换图 → 光图 90 秒起 → 键控进图 → setpos 瞬移拿空 leaf 全黑。现在这条链路**完全不进游戏**，一次启动到出图约 20 秒，机位随便摆，坐标不用猜。

---

## 3. 没走通 / 走不通的部分

- **雾预览（fog_preview）能"准备成功"，但画面不体现**。链路是：`get_fog_preview` 拿到 `entity:7974` → `set_fog_preview(enabled)` → `control_fog_preview(prepare_environment)` → `input TurnOn`。
  - 环境准备一开始被材质语义卡住：`toolsplayerclip.vmt` 同时带 `%compilepassbullets` 和 `%playerclip`，HammeRR 认为冲突；把 `%compilepassbullets` 去掉后 `environment_ready:true`。
  - 但四张对照图（含 2500 高度俯视）开关雾的像素均值**逐位相同**（差值 0.0）。说明 `render_view` 这条路径没有把雾合成进去，可能要在"播放"状态或 Scened 显示下才生效。**结论：雾的观感验收还得靠游戏内实拍，离线相机暂时替代不了。**
- **它自带的编译器不能替代 vbsp/vvis/vrad**：只产 BSP v20、fullbright、单一可见性簇，没有位移面、静态道具、areaportal、cubemap。这条是官方 status.md 自己写的，不是我们猜的。
- **不支持物理/反射捕获/headless stdio（Windows 端）**。
- **天空盒六面报 missing material**：c1 的 `skyname` 是 `sky_day01_01`，要另外抽天空盒材质才能预览；对 V-01（3D 天空盒）暂时没用。

---

## 4. 对现有工程线的价值判断

| 用途 | 能不能用 | 说明 |
|---|---|---|
| 摆机位看几何/贴图/细节落点 | ✅ 能 | 最快的一条"看图"路径，不用起游戏 |
| 检查 leak / 看整体布局 | ✅ 能 | top 正交投影一张就够 |
| 检查雾、光、天空的最终观感 | ❌ 暂不能 | 雾不合成；光照预览是"无阴影的常量点光/太阳"，不是 VRAD 结果 |
| 替代编译链 | ❌ 不能 | BSP v20 + fullbright，进不了 L4D2 |
| 直接在它里面改图再存 | ⚠️ 谨慎 | 能存 VMF，但我们的 VMF 是脚本生成的，人工改动会被下次生成覆盖 |

**净收益**：把「改完要等编译+换图才能看一眼」变成「改完 20 秒出图」。对 V-04 地形、V-05 prop 静态化这类"要看形状对不对"的活是实打实的加速；对"雾好不好看""光够不够"没有帮助。

---

## 5. 复现命令

```powershell
# 1) 抽材质（每个图跑一次，输出到独立内容目录）
node tool/hammerr_extract_mats.mjs <map.vmf> D:\L4D2_Work\_hammerr\content\left4dead2

# 2) 出图：自动重编号 + 打开文档 + 按机位表渲染
pwsh tool/r505_hammerr_shots.ps1 -Vmf <map.vmf> -ShotsJson <shots.json> -OutDir <dir> `
     -GameInfo D:\L4D2_Work\_hammerr\content\left4dead2\gameinfo.txt

# 3) 雾预览（能准备环境，但当前不出雾）
pwsh tool/r505_hammerr_fog.ps1 -Vmf <map.vmf> -ShotsJson <shots.json> -OutDir <dir>
```

机位表格式：`[{"tag":"x","camera":{"position":[x,y,z],"yaw":0,"pitch":0,"fov":90}}]`

工具材质要预处理一次（去掉冲突标记），否则雾环境准备会失败：

```text
materials/tools/toolsplayerclip.vmt 去掉 "%compilepassbullets" 1
```

---

## 6. 顺带发现的一个工程缺陷（建议修）

**VMF 对象 id 重复**不是 HammeRR 挑剔，是真实的不规范：基础生成器有一套 id，后面每批实体注入脚本各自又从 1 开始发。现在靠 `vmf_renumber_ids.mjs` 兜底；更彻底的做法是在**编译前的流水线里统一重编号**（或者在注入器里接一个共享 id 分配器），这样交出去的 VMF 在 Hammer++ / XBLAH / HammeRR 里都不会被挑毛病。

---

## 7. 下一步（按性价比排）

1. 把 `r505_hammerr_shots.ps1` 接进视觉线日常流程：V-04 地形、V-05 prop 静态化改完先出 3 张离线图看形状，再决定要不要编译。
2. 天空盒材质抽取（六面 + 对应 VTF），把 `sky_preview` 打开，V-01 就能离线预演。
3. 雾的问题要么去读 HammeRR 的 `fog_preview` 文档把"播放态"打通，要么直接放弃、老老实实走 `point_viewcontrol` 实拍。
4. VMF id 统一分配，落到生成器里。
