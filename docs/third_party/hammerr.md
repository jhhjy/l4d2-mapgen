# 第三方工具：HammeRR（开发期离线相机）

**定位：开发期辅助工具，不是交付物，不入库、不进生成器依赖。**

用途只有一件事：VMF 改完不必编译、不必进游戏，直接按世界坐标摆相机出图，看几何和贴图对不对。
它替代不了 vbsp/vvis/vrad，也替代不了雾和光照的最终验收。

---

## 1. 它是什么

| 项 | 事实 |
|---|---|
| 项目 | [nikooo777/HammeRR](https://github.com/nikooo777/HammeRR) |
| 版本 | v2026.11.4（本次验证） |
| 形态 | Rust + wgpu 视口，内置 MCP（`http://127.0.0.1:7377/mcp`），Windows/Linux |
| 工具数 | 566（`tools/list` 实测，不是宣传口径的 451） |
| 许可 | 见仓库 LICENSE，本仓库不再分发二进制 |

> 网上流传的「Rust+wgpu+MCP 的 Hammer Pro、451 个工具、路径追踪烘焙」在公开渠道**查无此项目**。
> 能对上的只有 HammeRR；Hammer++ 和 XBLAH's Modding Tool 是真实项目，但都只有 GUI、没有 MCP。

## 2. 安装（本机一次性）

```powershell
# 下载 asset（直连 GitHub release 会反复被重置，续传多次即可拿到完整的 45.5 MB）
curl.exe -L -C - -o D:\L4D2_Work\_hammerr\HammeRR-win.zip `
  https://github.com/nikooo777/HammeRR/releases/download/v2026.11.4/HammeRR-v2026.11.4-windows-x86_64.zip

Expand-Archive D:\L4D2_Work\_hammerr\HammeRR-win.zip `
  -DestinationPath D:\L4D2_Work\_hammerr\app -Force
```

不需要 VS Build Tools（release 是预编译的；源码自编译才要 link.exe，本机没有，也没必要）。

## 3. 用它出图（本仓库的封装）

```powershell
# 出图（首次会自动把该图用到的材质从 pak01 抽成内容包）
pwsh tool/r505_hammerr_shots.ps1 -Vmf <map.vmf> -ShotsJson <shots.json> -OutDir <dir>

# 编译前实体体检（45 ms 级）
pwsh tool/r505_hammerr_checks.ps1 -Vmf <map.vmf> -OutDir <dir>
```

机位表：`[{"tag":"名字","camera":{"position":[x,y,z],"yaw":0,"pitch":0,"fov":90}}]`，
也支持 `look_at`、`projection`（`perspective`/`top`/`front`/`side`）与 `center`+`ortho_height`。

## 4. 三个必须先解决的前置（否则它只会给你空网格）

1. **命令行传 VMF 不生效**：官方用法是 `editor [map.vmf] --game …`，但实测无论怎么排都会新开
   `untitled.vmf`。必须改成「空文档启动 + MCP `open_document`」。
2. **VMF 对象 id 必须全局唯一**：我们的生成器 + 各批注入脚本各自从 1 发号，c1 有 7974 个 `"id"`
   只有 6373 个唯一值。vbsp 不在意，HammeRR 直接拒收
   （`duplicate object ID 1; world, groups, entities and brushes must have distinct IDs`）。
   `tool/vmf_renumber_ids.mjs` 负责重编号；VMF 内实体互引用用 targetname，不影响编译与游戏逻辑。
3. **材质在 VPK 里**：不抽出来，视口全是品红/黑棋盘格。`tool/hammerr_extract_mats.mjs`
   从 `pak01_dir.vpk` 抽 VMT 及其 `$basetexture`/`$bumpmap`/`$detail` 等依赖贴图，
   每张图一个内容目录（`D:\L4D2_Work\_hammerr\content\<图名>\`），带一份 `gameinfo.txt`。

   工具材质要预处理一次，否则雾预览的环境准备会失败：

   ```text
   materials/tools/toolsplayerclip.vmt  去掉  "%compilepassbullets" 1
   materials/tools/toolstrigger.vmt     去掉  "%compiletriggerbullets" 1
   ```

## 5. 能力边界（实测，别越界使用）

| 能力 | 状态 | 说明 |
|---|---|---|
| `render_view` 出图 | ✅ 可用 | 20 秒级一张，贴图正确 |
| `open_document` / `get_map_info` | ✅ 可用 | 用来核对对象数，确认不是空文档 |
| `run_map_checks` | ✅ 可用（有边界） | 45 ms 出报告，查模型/属性/连接/出生点净空；**官方明确"不能证明无 leak、不能证明可玩"** |
| `lighting_preview` | ⚠️ 有限 | 无阴影常量点光/太阳，只能看"亮不亮" |
| `sky_preview` / `set_3d_sky_preview` | ⚠️ 需前置 | 要抽天空盒六面材质；且地图得有 `sky_camera` |
| `fog_preview` | ❌ 暂不可用 | 环境能 prepare 成功，但 `render_view` 不合成雾（开关雾对照图逐位相同） |
| `compile_map` / `launch_game` | ❌ 不用 | 只产 BSP v20 + fullbright + 单可见性簇，L4D2 加载不了 |
| native capture（物理/反射） | ❌ 不可用 | 官方声明 Windows 端不支持 |

## 6. 从它身上抄的三条设计（要落到我们自己的工具里）

1. **相机用纯 JSON 描述**：`position/yaw/pitch/fov/look_at/projection`。
   我们的桌面控制台「预览」按钮按同样的结构接收机位，AI 与人都能精确复现同一视角。
2. **`snapshot` + `expected_snapshot` 乐观并发**：每次写操作带上一版快照号，过期直接拒绝。
   后台任务与界面同时改 VMF 时，这是最省事的防写坏手段。
3. **检查报告写明"能证明什么、不能证明什么"**：它的 `run_map_checks` 返回里带 `notes`
   显式列出未覆盖项。我们的 `nav_trouble_report` 与后续体检工具照此格式输出。

不抄的：566 个碎片化工具（一个动作拆成 begin/preview/commit/cancel），以及"用编辑器当编译器"的定位。
