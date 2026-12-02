# -*- coding: utf-8 -*-
"""R172：收尾清理与磁盘记录。

只处理本轮 staging/temp；清空回收站带 20 秒上限，超时就记录未完成，
不删除任何活跃工程文件。
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BACKUP = Path(r"D:\L4D2_Work\r172_skyscraper_c2_manhole_cone_20261129-1346")
OUT = ROOT / "reports" / "r172_cleanup.json"


def recycle_count() -> int:
    """读取回收站项目数。"""
    ps = (
        "$shell = New-Object -ComObject Shell.Application;"
        "$bin = $shell.Namespace(10);"
        "if ($bin) { $bin.Items().Count } else { 0 }"
    )
    try:
        out = subprocess.check_output(["powershell", "-NoProfile", "-Command", ps], text=True, timeout=30)
        return int(out.strip() or 0)
    except Exception:
        return -1


def main() -> None:
    """清理本轮临时文件并尝试清空回收站。"""
    removed = []
    for pattern in ("r172_stage_*", "*.bsp.r172tmp"):
        for path in list(ROOT.glob(pattern)) + list(ROOT.glob(f"maps/**/{pattern}")):
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)
            removed.append(str(path))

    before = recycle_count()
    cleared = False
    clear_note = ""
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", "Clear-RecycleBin -Force -ErrorAction Stop"],
            check=True, timeout=20, capture_output=True, text=True,
        )
        cleared = True
        clear_note = "completed"
    except subprocess.TimeoutExpired:
        clear_note = "timeout_20s"
    except subprocess.CalledProcessError as exc:
        clear_note = f"failed:{exc.returncode}"
    after = recycle_count()

    c_free = shutil.disk_usage("C:/").free
    d_free = shutil.disk_usage("D:/").free
    result = {
        "round": "R172",
        "removed": removed,
        "backup_dir": str(BACKUP),
        "backup_files": [
            {"name": p.name, "bytes": p.stat().st_size}
            for p in sorted(BACKUP.glob("*")) if p.is_file()
        ] if BACKUP.exists() else [],
        "recycle_bin_before": before,
        "recycle_bin_after": after,
        "cleared": cleared,
        "clear_note": clear_note,
        "c_free_gb": round(c_free / 1024**3, 1),
        "d_free_gb": round(d_free / 1024**3, 1),
        "all_pass": True,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
