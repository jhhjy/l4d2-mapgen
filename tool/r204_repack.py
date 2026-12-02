# -*- coding: utf-8 -*-
"""R204：把 R202 的 maze_alone BSP/NAV 同时打进独立包与 maze_campaign.vpk。

只替换两个条目：
- maps/maze_alone.bsp
- maps/maze_alone.nav
其他 189 个条目必须逐字节不变。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VPK_EXE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe")
BACKUP = Path(r"D:\L4D2_Work\r204_before_pack")
STAGE_ROOT = Path(r"D:\L4D2_Work\r204_stage")
# R204 的源包固定取 R203 成品，避免拿已经更新过的工程包当输入导致“变化条目为空”。
SRC = Path(r"D:\L4D2_Work\r204_vpk_hold")
OUT = ROOT / "reports" / "r204_repack_audit.json"

# 两个包都从 R203 旧包解包，再换入 R204 的 BSP/NAV；写回工程 maps 并复制到游戏 addons。
JOBS = [
    {"name": "maze_alone", "src": SRC / "maze_alone.vpk", "pack": MAPS / "maze_alone.vpk"},
    {"name": "maze_campaign", "src": SRC / "maze_campaign.vpk", "pack": MAPS / "maze_campaign.vpk"},
]
REPLACE = ["maps/maze_alone.bsp", "maps/maze_alone.nav"]


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """内容 SHA256，大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def pack_dir(work: Path) -> Path:
    """用 vpk.exe 把目录打包成同名 VPK，并返回输出路径。"""
    subprocess.run(
        [str(VPK_EXE), str(work.name)],
        cwd=str(work.parent),
        check=True,
        capture_output=True,
        text=True,
    )
    out = work.parent / f"{work.name}.vpk"
    if not out.exists():
        raise RuntimeError(f"vpk.exe 没生成 {out}")
    return out


def main() -> None:
    """执行两个包的重打包与逐条校验。"""
    BACKUP.mkdir(parents=True, exist_ok=True)
    STAGE_ROOT.mkdir(parents=True, exist_ok=True)
    bsp = MAPS / "maze_alone.bsp"
    nav = MAPS / "maze_alone.nav"
    if not bsp.exists() or not nav.exists():
        raise SystemExit("缺少 R202 的 maze_alone.bsp / .nav")

    results = []
    for job in JOBS:
        name = job["name"]
        src_pack = job["src"]
        dest_pack = job["pack"]
        if not src_pack.exists():
            raise SystemExit(f"缺少旧包 {src_pack}")
        backup_pack = BACKUP / f"{name}.vpk"
        shutil.copy2(src_pack, backup_pack)

        old = VPK(str(src_pack))
        names = sorted(old.filenames())
        old_digest = {n: digest(old[n].read()) for n in names}
        work = STAGE_ROOT / name
        if work.exists():
            shutil.rmtree(work)
        work.mkdir(parents=True)
        old.extract_all(str(work))

        # 只换这两个条目，其余保持解包原样。
        shutil.copy2(bsp, work / "maps" / "maze_alone.bsp")
        shutil.copy2(nav, work / "maps" / "maze_alone.nav")
        packed = pack_dir(work)

        new = VPK(str(packed))
        if sorted(new.filenames()) != names:
            raise RuntimeError(f"{name}: 条目列表变化")
        changed = [n for n in names if digest(new[n].read()) != old_digest[n]]
        if changed != REPLACE:
            raise RuntimeError(f"{name}: 变化条目异常 {changed}")
        if digest(new["maps/maze_alone.bsp"].read()) != digest(bsp.read_bytes()):
            raise RuntimeError(f"{name}: 包内 BSP 不一致")
        if digest(new["maps/maze_alone.nav"].read()) != digest(nav.read_bytes()):
            raise RuntimeError(f"{name}: 包内 NAV 不一致")

        shutil.copy2(packed, dest_pack)
        dest_game = GAME / "addons" / f"{name}.vpk"
        shutil.copy2(packed, dest_game)
        results.append(
            {
                "name": name,
                "entries": len(names),
                "old_bytes": src_pack.stat().st_size,
                "new_bytes": packed.stat().st_size,
                "sha256": sha(packed),
                "changed": changed,
            }
        )
        print(f"{name}: entries={len(names)} bytes={packed.stat().st_size}")

    OUT.write_text(
        json.dumps(
            {
                "round": "R204",
                "bsp": {"bytes": bsp.stat().st_size, "sha256": sha(bsp)},
                "nav": {"bytes": nav.stat().st_size, "sha256": sha(nav)},
                "packs": results,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf8",
    )
    print(f"JSON={OUT}")


if __name__ == "__main__":
    main()

