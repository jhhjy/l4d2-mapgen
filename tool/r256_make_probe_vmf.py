# -*- coding: utf-8 -*-
"""R256：从 maze_c3 战役 VMF 复制临时探针 VMF。

只在临时副本末尾追加一个 logic_script 实体，指向 r256_bot_probe.nut，
用于观测 BOT 是否能走 R250 的错位低台台阶；正式 VMF/BSP/NAV 不动。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = ROOT / "maps" / "campaign" / "maze_c3.vmf"
OUT = ROOT / "maps" / "_r256_bot_probe.vmf"
PROBE_ID = "999999"
SCRIPT = "r256_bot_probe"


def sha(data: bytes) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    """复制源 VMF 并追加一个纯脚本实体。"""
    raw = SRC.read_bytes()
    if PROBE_ID.encode() in raw:
        raise RuntimeError("探针实体 id 已存在，拒绝重复追加")
    if b'"classname" "logic_script"' in raw:
        raise RuntimeError("源 VMF 已有 logic_script，拒绝重复注入")

    # VMF 顶层 entity 与 world 同级；在文件尾部追加一个纯脚本实体即可。
    # 使用 LF/UTF-8，不写 BOM，避免 VBSP 对首字节判断异常。
    ent = (
        "\nentity\n{\n"
        f'\t"id" "{PROBE_ID}"\n'
        '\t"classname" "logic_script"\n'
        '\t"origin" "1920 1690 40"\n'
        f'\t"vscripts" "{SCRIPT}"\n'
        '\t"spawnflags" "0"\n'
        "}\n"
    ).encode("utf-8")
    out = raw.rstrip(b"\r\n") + b"\n" + ent
    OUT.write_bytes(out)

    # 轻量自检：只数 classname，不解析整张地图。
    if out.count(b'"classname" "logic_script"') != 1:
        raise RuntimeError("探针脚本实体数量异常")
    if sha(raw) == sha(out):
        raise RuntimeError("探针 VMF 与源文件相同")
    print(f"PROBE_VMF={OUT} bytes={len(out)} sha256={sha(out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
