# B 腿资产批 1 前置确认 —— 停手回执（STOP）

> 结论：停手。Blender 本体与 headless 可用，studiomdl 在位，但 Source 导出插件（io_scene_valvesource / SourceOps）未安装，按任务闸门要求不自行安装任何东西，停止于第一步。

## 1. 环境（只读确认）

- 机器：<HOST>（Windows，本地执行，未用云主机）
- 游戏实例：未启动；未触碰 coord2map / navgen / VMF / BSP

## 2. 已找到（证据）

| 项 | 结果 | 证据 |
|---|---|---|
| Blender 路径 | `D:\SteamLibrary\steamapps\common\Blender\blender.exe` | 全盘常见位置仅此一份（C:\Program Files、C:\Program Files (x86)、D:\Program Files、Downloads/Desktop/Documents、SteamLibrary 均已只读搜索） |
| Blender 版本 | Blender 5.3.1，build 2026-12-08，hash 6dba84d904e6 | `version.log`（`blender --version` 退出码 0） |
| headless | `blender -b --python probe_headless.py` 退出码 0，日志含 `PROBE_DONE_OK` | `probe_headless.log` |
| studiomdl | `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\studiomdl.exe` 存在，无参可启动并打印 usage | bin 目录清单 + 无参自检输出 |

## 3. 缺失项（停手原因）

Source 导出链路未装，两条路都不在：

1. 用户配置目录（APPDATA）：
   - `C:\Users\<user>\AppData\Roaming\Blender Foundation\Blender\4.4\scripts\addons\`
   - `...\5.1\scripts\addons\`
   - `...\5.2\scripts\addons\`
   - 均只有 `dsh_blender_bridge.py`（DSH MCP 桥接插件，非 Source 导出器）；5.3 尚无用户配置目录。
2. 安装目录：`D:\SteamLibrary\steamapps\common\Blender\5.3\scripts\addons\` 为空；`5.3\extensions\system\` 仅 readme.txt。
3. headless 运行时枚举：仅 13 个内置模块；`import io_scene_valvesource` → ModuleNotFoundError；`import sourceops` → ModuleNotFoundError（见 `probe_headless.log`）。
4. harness 工作区、Documents、Downloads、Desktop 均无 valvesource/sourceops 目录或压缩包。

## 4. 需要装什么 / 换什么（供主代理裁定，本腿不执行）

- 方案 A：为 Blender 5.3 安装 Blender Source Tools（io_scene_valvesource）或 SourceOps。
  注意：5.3.1 为 2026-12 新构建，上游插件对 5.x 的兼容性未核实，可能装不上或需换兼容版本 Blender（如 4.x LTS）。
- 方案 B：绕过 Blender 导出插件，由 Python 直接手写 SMD/QC 文本再交 studiomdl 编译（不依赖 Blender 插件；Blender 仅用于对照板渲染或弃用）。此路线偏离既定链路，需主代理批准后另立目标。

## 5. 未做事项（严格遵守闸门）

- 未安装任何软件/插件；未创建 9 个变体；未运行 studiomdl 编译；未生成对照板。
