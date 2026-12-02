# -*- coding: utf-8 -*-
"""R138：把旧生成器副本、旧备份和大体积测试素材可逆归档到 D 盘。"""
from __future__ import annotations

import json
import shutil
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
DEST_ROOT = Path(r"D:\L4D2_Archive\20261128_r138_cleanup")
PREVIEW = ROOT / "reports" / "r138_cleanup_preview.json"
MANIFEST = ROOT / "reports" / "r138_cleanup_manifest.json"
LOG = ROOT / "reports" / "r138_cleanup.log"


def human(n: int) -> str:
    """把字节数换成人类可读单位。"""
    if n >= 1024**3:
        return f"{n/1024**3:.2f} GB"
    if n >= 1024**2:
        return f"{n/1024**2:.1f} MB"
    return f"{n/1024:.0f} KB"


def unique_dest(rel: Path) -> Path:
    """目标已存在时加 dup 后缀，绝不覆盖。"""
    base = DEST_ROOT / rel
    if not base.exists():
        return base
    for i in range(2, 1000):
        cand = base.with_name(base.name + f".dup{i}")
        if not cand.exists():
            return cand
    raise RuntimeError(f"too many duplicates: {base}")


def main() -> None:
    preview = json.loads(PREVIEW.read_text(encoding="utf-8"))
    DEST_ROOT.mkdir(parents=True, exist_ok=True)
    started = datetime.now().astimezone().isoformat(timespec="seconds")
    records = []
    manifest = {
        "generated_at": started,
        "mode": "move",
        "source_root": str(ROOT),
        "destination": str(DEST_ROOT),
        "candidate_count": preview["candidate_count"],
        "total_files": preview["total_files"],
        "total_bytes": preview["total_bytes"],
        "records": records,
    }
    written = 0
    with LOG.open("w", encoding="utf-8", newline="\n") as log:
        log.write(f"START {started}\n")
        for idx, row in enumerate(preview["candidates"], 1):
            src = Path(row["path"])
            rel = src.relative_to(ROOT)
            record = {
                "source": str(src),
                "destination": "",
                "category": row["category"],
                "files": row["files"],
                "bytes": row["bytes"],
                "status": "",
                "error": "",
            }
            try:
                if not src.exists():
                    record["status"] = "missing"
                else:
                    dest = unique_dest(rel)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(src), str(dest))
                    record["destination"] = str(dest)
                    record["status"] = "moved" if not src.exists() else "verify_source_still_exists"
                    written += row["bytes"]
                    log.write(
                        f"{idx:04d}/{len(preview['candidates'])} MOVED {human(row['bytes'])} "
                        f"{rel} -> {dest}\n"
                    )
            except Exception as exc:  # 记录失败，继续下一项；不重复移动未知结果
                record["status"] = "error"
                record["error"] = f"{type(exc).__name__}: {exc}"
                log.write(f"{idx:04d} ERROR {rel}: {record['error']}\n")
            finally:
                records.append(record)
                if idx % 20 == 0 or idx == len(preview["candidates"]):
                    log.flush()
                    print(
                        f"PROGRESS {idx}/{len(preview['candidates'])} "
                        f"MOVED_BYTES={human(written)}",
                        flush=True,
                    )
        ended = datetime.now().astimezone().isoformat(timespec="seconds")
        log.write(f"ENDED {ended} MOVED_BYTES={written}\n")
    manifest["ended_at"] = ended
    manifest["moved_bytes"] = written
    manifest["moved_count"] = sum(1 for r in records if r["status"] == "moved")
    manifest["error_count"] = sum(1 for r in records if r["status"] == "error")
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"DONE moved={manifest['moved_count']} errors={manifest['error_count']} "
        f"bytes={human(written)} manifest={MANIFEST}",
        flush=True,
    )


if __name__ == "__main__":
    main()
