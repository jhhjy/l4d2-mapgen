# -*- coding: utf-8 -*-
"""R139：把生成器交付策略改为 GitHub 源码仓库，移除便携包入口。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
STATUS = ROOT / "reports" / "r138_generator_status.json"
README = ROOT / "README-生成器-当前可用-20261128.md"
STATE = ROOT / "reports" / "r88_autopilot_state.md"
PLAN = Path(r"C:\Users\<user>\Doubao\chats\2026-10-08\new-chat-2\R139_生成器GitHub源码交付计划.md")

README_TEXT = """# 地图生成器当前可用入口（2026-11-28）

- 工作版：`地图生成器-demo.exe`（2026-11-24 09:06，370,176 B，SHA256 前缀 `CA93AA15E0E90869`）。仅作本地开发/测试启动器，不作为最终发行物。
- 备用启动：`地图生成器.bat` / `生成地图.bat`，调用 `tool/mapgen-gui.ps1`。
- 交付策略：**不再制作便携包**。原 `dist/地图生成器-demo-20261122/` 与同名 zip 已归档到 `D:\\L4D2_Archive\\20261128_github_source_transition\\dist\\`。
- 最终形态：整理成 GitHub 源码仓库；完成后再上传，不在当前阶段发布。
- 当前主题说明：`迷宫生成器-主题系统说明.md`。
- 当前主题快照：`迷宫生成器-主题细节版-20261124.zip`（仅作历史参考，不进入 GitHub 仓库）。
- 旧版/旧备份统一归档在 `D:\\L4D2_Archive\\20261128_r138_cleanup`，清单见 `reports/r138_cleanup_manifest.json`。
- 当前 15 图战役包与 R136/R137 成品没变；下一轮建议做 `island_c2`。
"""

PLAN_TEXT = """# R139 生成器 GitHub 源码交付计划

**目标**：把当前可运行的 L4D2 地图生成器整理成可公开的 GitHub 源码仓库。现在只做准备，不上传、不发布；等生成器功能完成、验证通过后再建远端仓库。

## 一、最终交付形态

- 一个源码仓库，不发布便携包、不发布单文件 exe、不打包 Node runtime。
- 本地运行依赖：Windows + PowerShell 7 + Node.js 22（当前机器为 v22.23.2）。
- 仓库入口保留 `地图生成器.bat` / `生成地图.bat` 的等价脚本，或改为更清晰的 `scripts/launch.ps1`。
- 生成器的地图产物（BSP/VPK/VMF）、测试截图、日志、存档不进仓库。

## 二、建议仓库结构

```text
map-generator/
├─ README.md
├─ .gitignore
├─ docs/
│  ├─ architecture.md
│  ├─ themes.md
│  └─ build-and-run.md
├─ tool/
│  ├─ mapgen-gui.ps1
│  ├─ coord2map.mjs
│  ├─ build_campaign.ps1
│  └─ build_maze_alone.ps1
├─ examples/
│  └─ sample-config.json
└─ tests/
   ├─ test-node-syntax.ps1
   └─ test-powershell-parse.ps1
```

保留 `tool/` 现有路径，先不要为了“好看”重排目录，避免破坏 GUI 里的相对路径。

## 三、不要提交到 GitHub

- `dist/地图生成器-demo-20261122/`、同名 zip（已归档到 D 盘）。
- `地图生成器-demo.exe`、`runtime/node.exe` 以及任何打包后的二进制。
- `maps/**`：BSP、VPK、VMF、NAV、编译日志。
- `reports/**`：截图、console 日志、审计 JSON、含 Steam 用户名的画面。
- `materials/`、`textures/` 中来源不明的第三方素材；需要保留的只放自制/已授权素材。
- `node_modules/`、`.cache/`、`*.log`、`*.mdmp`、`*.bak-*`、所有备份目录。
- 用户本机路径、Steam 账号信息、`addons` 安装状态、自动测试截图。

## 四、建议提交的最小集合

- `tool/mapgen-gui.ps1`
- `tool/coord2map.mjs`
- `tool/build_campaign.ps1`
- `tool/build_maze_alone.ps1`
- 主题配置/模板（确认不含第三方受版权素材）
- `docs/` 与 `README.md`
- `tests/` 里的语法/解析检查脚本
- 一个不含本机路径的 `examples/sample-config.json`

## 五、上传前的门禁

1. 生成器功能完成，不再出现“根目录工作版与 dist 包版本不一致”。
2. `node --check tool/coord2map.mjs` 通过。
3. `mapgen-gui.ps1`、`build_campaign.ps1`、`build_maze_alone.ps1` 解析通过。
4. README 能在一台干净 Windows 机器上按步骤启动 GUI。
5. `.gitignore` 能挡住 BSP/VPK/VMF、截图、日志、二进制和本机路径。
6. 至少一次从源码生成一张城市图、一张麦田图、一张迷宫图的回归记录；不外传游戏资产。
7. 确认 LICENSE：当前还没有明确许可证，上传前由用户决定。

## 六、当前状态

- 便携包已从 C 盘工作区移除并归档：
  `D:\\L4D2_Archive\\20261128_github_source_transition\\dist\\地图生成器-demo-20261122`
- 归档清单：`reports/r139_no_portable_manifest.json`
- 当前工作版 `地图生成器-demo.exe` 仅留作本地开发启动器，不进入 GitHub。
- 现在不上传；等用户明确说“可以建 GitHub 仓库/可以上传”再执行 git init、远端创建和 push。
"""


def main() -> None:
    """更新状态、README，并写 GitHub 计划。"""
    status = json.loads(STATUS.read_text(encoding="utf-8"))
    gen = status.setdefault("generator", {})
    gen["portable_exe"] = {
        "path": "D:\\L4D2_Archive\\20261128_github_source_transition\\dist\\地图生成器-demo-20261122\\地图生成器-demo.exe",
        "exists": True,
        "archived": True,
    }
    gen["portable_zip"] = {
        "path": "D:\\L4D2_Archive\\20261128_github_source_transition\\dist\\地图生成器-demo-20261122.zip",
        "exists": True,
        "archived": True,
    }
    gen["portable_dir_meta"] = {
        "dir": "D:\\L4D2_Archive\\20261128_github_source_transition\\dist\\地图生成器-demo-20261122",
        "archived": True,
        "file_count": 210,
    }
    status["delivery_policy"] = {
        "mode": "github_source_only",
        "portable_package": "disabled",
        "upload_state": "not_uploaded",
        "note": "便携包已归档；最终交付 GitHub 源码仓库，完成并验证后再上传。",
    }
    STATUS.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
    README.write_text(README_TEXT, encoding="utf-8")
    PLAN.write_text(PLAN_TEXT, encoding="utf-8")
    line = (
        "- R139 交付方向调整（2026-11-28 23:30）：用户明确不要便携包，最终改为 GitHub 源码仓库，"
        "完成并验证后再上传。便携包 `dist/地图生成器-demo-20261122` 与 zip 已归档到 "
        "`D:\\L4D2_Archive\\20261128_github_source_transition\\dist\\`；"
        "工作版 exe 仅留本地开发。计划见 `R139_生成器GitHub源码交付计划.md`。"
    )
    old = STATE.read_text(encoding="utf-8")
    if "R139 交付方向调整" not in old:
        with STATE.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write("\n" + line + "\n")
    print(f"UPDATED {STATUS}")
    print(f"UPDATED {README}")
    print(f"WROTE {PLAN}")


if __name__ == "__main__":
    main()
