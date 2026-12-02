# -*- coding: utf-8 -*-
"""R276：收尾资源审计 + 回收站清理（超时如实记“未清空”）。

输出 reports\r276_end_resources.json：
  - 可用内存 / C、D 分区空闲
  - 残留进程（left4dead2/vbsp/vvis/vrad）
  - 锁文件是否存在
  - 回收站项目数/字节数（清理前、清理后）
  - Clear-RecycleBin 的结果（成功 / 超时未清空 / 报错）
"""
from __future__ import annotations

import json
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = ROOT / "reports" / "r276_end_resources.json"
LOCK = ROOT / "reports" / ".r88_autopilot.lock"


def mem_free_mb() -> float:
    """用 CIM 读可用物理内存（MB）。"""
    ps = ("(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                         capture_output=True, text=True).stdout.strip()
    return round(float(out) / 1024, 1) if out else -1.0


def drive_free_gb(letter: str) -> float:
    """返回分区空闲 GB；不存在返回 -1。"""
    try:
        return round(shutil.disk_usage(f"{letter}:\\").free / (1024 ** 3), 2)
    except Exception:  # noqa: BLE001
        return -1.0


def procs() -> list[str]:
    """列出仍存活的编译/游戏进程名。"""
    ps = "Get-Process left4dead2,vbsp,vvis,vrad -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name"
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                         capture_output=True, text=True).stdout
    return [x.strip() for x in out.splitlines() if x.strip()]


def recycle_stats() -> dict:
    """统计回收站顶层项目数与字节数。"""
    ps = r"""
$sh = New-Object -ComObject Shell.Application
$items = $sh.Namespace(10).Items()
$n = 0; $b = 0
foreach ($i in $items) { $n++; $b += $i.Size }
"{0}|{1}" -f $n, $b
"""
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                         capture_output=True, text=True).stdout.strip()
    if "|" not in out:
        return {"items": -1, "bytes": -1}
    n, b = out.split("|")
    return {"items": int(n), "bytes": int(b)}


def clear_recycle(timeout_sec: int = 60) -> dict:
    """尝试清空 C/D 回收站；超时或异常如实返回。"""
    ps = r"""
$ErrorActionPreference = 'Stop'
try { Clear-RecycleBin -DriveLetter C -Force } catch { "C_ERR: " + $_.Exception.Message }
try { Clear-RecycleBin -DriveLetter D -Force } catch { "D_ERR: " + $_.Exception.Message }
"DONE"
"""
    try:
        p = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                           capture_output=True, text=True, timeout=timeout_sec)
        out = (p.stdout or "").strip()
        err = (p.stderr or "").strip()
        ok = "DONE" in out and "ERR" not in out
        return {"ok": ok, "stdout": out[-500:], "stderr": err[-500:], "timeout": False}
    except subprocess.TimeoutExpired:
        return {"ok": False, "stdout": "", "stderr": "", "timeout": True}


def main() -> int:
    """汇总并写 JSON。"""
    before = recycle_stats()
    cleared = clear_recycle(60)
    after = recycle_stats()
    result = {
        "round": "R276",
        "finished_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "free_mb": mem_free_mb(),
        "c_free_gb": drive_free_gb("C"),
        "d_free_gb": drive_free_gb("D"),
        "leftover_processes": procs(),
        "lock_exists": LOCK.exists(),
        "recycle_before": before,
        "clear_result": cleared,
        "recycle_after": after,
        "recycle_cleared": (after.get("items", -1) == 0),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
