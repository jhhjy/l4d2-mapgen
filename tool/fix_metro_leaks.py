# -*- coding: utf-8 -*-
"""迭代清除地铁 VMF 中位于 sealed world 外的 prop_static，直到 vbsp 不再报 leak。

说明：这些 prop 大多是后来加在边界外的装饰石头，旧 BSP 是在它们加入前编译的；
现在重编译 VMF，vbsp 会先报 leak，vvis 随即失败、PVS 为空。把它们删掉即可。
"""
from __future__ import annotations
import re
import subprocess
from pathlib import Path

WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
VBSP = Path(GAME) / "bin" / "vbsp.exe"
GAMEDIR = Path(GAME) / "left4dead2"

ENT_RE = re.compile(r"entity\s*\{[\s\S]*?\n\}")


def parse_origin(s: str):
    nums = re.findall(r"-?\d+(?:\.\d+)?", s)
    return tuple(float(x) for x in nums[:3]) if len(nums) >= 3 else None


def remove_entity_at(text: str, origin: str):
    target = parse_origin(origin)
    removed = []
    def repl(m):
        e = m.group(0)
        mo = re.search(r'"origin"\s+"([^"]+)"', e)
        if mo:
            cur = parse_origin(mo.group(1))
            if cur and target and all(abs(a - b) < 0.05 for a, b in zip(cur, target)):
                removed.append(e)
                return ""
        return e
    new = ENT_RE.sub(repl, text)
    new = re.sub(r"\n{3,}", "\n\n", new)
    return new, len(removed)


def main():
    for name in ["metro_c1", "metro_c2", "metro_c3"]:
        vmf = WS / "maps" / "campaign" / f"{name}.vmf"
        log = vmf.with_suffix(".log")
        print(f"\n== {name} ==")
        for i in range(200):
            if log.exists():
                log.unlink()
            p = subprocess.run([str(VBSP), "-game", str(GAMEDIR), str(vmf)], capture_output=True, text=True)
            txt = ""
            if log.exists():
                txt = log.read_text(encoding="utf-8", errors="ignore")
            m = re.search(r"Entity\s+([A-Za-z0-9_]+)\s+\(([^)]+)\)\s+leaked!", txt)
            if not m:
                print(f"  no leak after {i} removals")
                break
            origin = m.group(2)
            text = vmf.read_text(encoding="utf-8", errors="ignore")
            text, n = remove_entity_at(text, origin)
            vmf.write_text(text, encoding="utf-8")
            print(f"  [{i+1}] removed {n} entity at {origin}")
            if n == 0:
                print("  could not find entity; stop")
                break


if __name__ == "__main__":
    main()
