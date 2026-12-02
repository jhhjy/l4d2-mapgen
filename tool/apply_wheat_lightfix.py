# -*- coding: utf-8 -*-
"""第51轮：修正麦田夜景静态 prop 过亮。

根因不是小麦材质，而是 BSP 的 HDR/LDR 光照本身有问题：
旧图的 world brush 全黑，静态 prop 却按未受遮蔽的光照渲染，结果像自发光。
本脚本对 wheat_c1/c2/c3 做两件事：
1. 把 light_environment 的太阳压到 60、环境光压到 10（LDR/HDR 同步）；
2. 交给 vrad -both -fast 重新烘焙 LDR+HDR lightmap 和静态 prop 光照。

只改光照数值，不动几何、实体和杂草；每张 BSP/VMF 都先备份。
"""
from __future__ import annotations

import re
import shutil
import struct
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAPS = ROOT / "maps" / "campaign"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
VRAD = GAME / "bin" / "vrad.exe"
MAP_NAMES = ["wheat_c1", "wheat_c2", "wheat_c3"]

# A 组实测参数：太阳 60，环境 10；比原图暗，但 world 不再全黑。
LIGHT = "255 200 135 60"
AMBIENT = "50 62 88 10"


def edit_ent(text: str) -> str:
    """只替换 light_environment 实体里的四个亮度键。"""
    pat = re.compile(r"\{[^{}]*\"classname\" \"light_environment\"[^{}]*\}", re.S)
    m = pat.search(text)
    if not m:
        raise RuntimeError("找不到 light_environment")
    block = m.group(0)
    for key, value in [
        ("_light", LIGHT), ("_lightHDR", LIGHT),
        ("_ambient", AMBIENT), ("_ambientHDR", AMBIENT),
    ]:
        block, n = re.subn(rf'"{key}"\s+"[^"]*"', f'"{key}" "{value}"', block)
        if n != 1:
            raise RuntimeError(f"{key} 替换次数异常: {n}")
    return text[:m.start()] + block + text[m.end():]


def write_bsp_ent(path: Path, new_text: str) -> None:
    raw = path.read_bytes()
    off, length, version, fourcc = struct.unpack_from("<iiii", raw, 12)
    clean = (new_text + "\n").encode("utf-8") + b"\x00"
    out = bytearray(raw)
    out.extend(clean)
    struct.pack_into("<iiii", out, 12, len(raw), len(clean), version, fourcc)
    path.write_bytes(bytes(out))


def edit_vmf(path: Path) -> None:
    text = path.read_text(encoding="utf-8", errors="ignore")
    pat = re.compile(r"entity\s*\{[^{}]*\"classname\"\s+\"light_environment\"[^{}]*\}", re.S)
    m = pat.search(text)
    if not m:
        raise RuntimeError(f"{path.name}: 找不到 light_environment")
    block = m.group(0)
    for key, value in [
        ("_light", LIGHT), ("_lightHDR", LIGHT),
        ("_ambient", AMBIENT), ("_ambientHDR", AMBIENT),
    ]:
        block, n = re.subn(rf'"{key}"\s+"[^"]*"', f'"{key}" "{value}"', block)
        if n != 1:
            raise RuntimeError(f"{path.name}: {key} 替换次数异常: {n}")
    path.write_text(text[:m.start()] + block + text[m.end():], encoding="utf-8")


def run_vrad(bsp: Path) -> None:
    """-both 是关键：只 -ldr 不会重写 HDR，游戏仍走旧光。"""
    cmd = [str(VRAD), "-game", str(GAME / "left4dead2"), "-fast", "-both", str(bsp)]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    if p.returncode != 0:
        raise RuntimeError(f"vrad 失败 {bsp.name}: {p.stdout[-1200:]} {p.stderr[-600:]}")


def main() -> None:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    for name in MAP_NAMES:
        bsp = MAPS / f"{name}.bsp"
        vmf = MAPS / f"{name}.vmf"
        if not bsp.exists() or not vmf.exists():
            raise SystemExit(f"缺文件: {bsp} / {vmf}")
        bsp_bak = bsp.with_suffix(f".bsp.bak-r51-light-{stamp}")
        vmf_bak = vmf.with_suffix(f".vmf.bak-r51-light-{stamp}")
        shutil.copy2(bsp, bsp_bak)
        shutil.copy2(vmf, vmf_bak)

        raw = bsp.read_bytes()
        off, length, _, _ = struct.unpack_from("<iiii", raw, 12)
        ent = raw[off:off + length].rstrip(b"\x00").decode("utf-8", "ignore")
        write_bsp_ent(bsp, edit_ent(ent))
        edit_vmf(vmf)
        print(f"{name}: ENT/VMF 已改，备份 {bsp_bak.name} / {vmf_bak.name}")

        run_vrad(bsp)
        print(f"{name}: vrad -both -fast 完成，BSP {bsp.stat().st_size} B")


if __name__ == "__main__":
    main()
