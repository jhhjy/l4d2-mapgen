"""给全部成品图套主题天空与雾深，不改几何/碰撞/NAV。

策略：
- 城市、海岛、农场：换程序化天空盒，雾色/雾距贴近现有烘焙光照。
- 地铁、迷宫：不换天空，只压雾距、压暗雾色，补足纵深。
- VMF 与 BSP 的 ENTITIES 同步修改；BSP 只追加新的实体文本并改 lump 头，
  不跑 vbsp/vvis/vrad，所以导航、PVS、光照贴图都不动。
"""
from __future__ import annotations

import argparse
import re
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
MAPS_ROOT = ROOT / "maps"
BACKUP = ROOT / "maps" / "_visual_pass_backup_20261126"
BACKUP.mkdir(parents=True, exist_ok=True)

# 主题参数：sky=None 表示保留原天空，只改雾。
PROFILES = {
    "skyscraper_c1": dict(sky="mz_city_dusk", fog=(150, 156, 168), start=500, end=4600, farz=4800),
    "skyscraper_c2": dict(sky="mz_city_dusk", fog=(150, 156, 168), start=500, end=4600, farz=4800),
    "skyscraper_c3": dict(sky="mz_city_dusk", fog=(150, 156, 168), start=500, end=4600, farz=4800),
    "metro_c1": dict(sky=None, fog=(120, 132, 145), start=600, end=8000, farz=9000),
    "metro_c2": dict(sky=None, fog=(96, 108, 122), start=500, end=7000, farz=8000),
    "metro_c3": dict(sky=None, fog=(96, 108, 122), start=500, end=7000, farz=8000),
    "maze_alone": dict(sky=None, fog=(86, 98, 120), start=200, end=3800, farz=4200),
    "maze_c2": dict(sky=None, fog=(86, 98, 120), start=200, end=3800, farz=4200),
    "maze_c3": dict(sky=None, fog=(86, 98, 120), start=200, end=3800, farz=4200),
    "island_c1": dict(sky="mz_island_day", fog=(176, 200, 216), start=700, end=6500, farz=8000),
    "island_c2": dict(sky="mz_island_day", fog=(176, 200, 216), start=700, end=6500, farz=8000),
    "island_c3": dict(sky="mz_island_day", fog=(176, 200, 216), start=700, end=6500, farz=6800),
    "wheat_c1": dict(sky="sky_l4d_predawn02_hdr", fog=(214, 186, 160), start=3000, end=12000, farz=13000),
    "wheat_c2": dict(sky="sky_l4d_predawn02_hdr", fog=(214, 186, 160), start=3000, end=12000, farz=13000),
    "wheat_c3": dict(sky="sky_l4d_predawn02_hdr", fog=(214, 186, 160), start=3000, end=12000, farz=13000),
}

KEY_RE = re.compile(r'^(\s*"([^"]+)"\s+")([^"]*)("\s*)$')


def entities_of(text: str):
    """按花括号深度切顶层 entity 块，返回 (start,end,block)。"""
    out = []
    depth = 0
    start = None
    for i, ch in enumerate(text):
        if ch == "{":
            depth += 1
            if depth == 1:
                start = i
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                out.append((start, i + 1, text[start:i + 1]))
                start = None
    return out


def entity_kv(block: str):
    """实体块顶层键值；connections 内层不算。"""
    props = {}
    depth = 0
    for line in block.splitlines():
        s = line.strip()
        if s == "{":
            depth += 1
            continue
        if s == "}":
            depth -= 1
            continue
        if depth == 0:
            m = KEY_RE.match(line)
            if m:
                props[m.group(2).lower()] = m.group(3)
    return props


def set_kv(block: str, key: str, value: str) -> str:
    """在实体块顶层替换一个 key；不存在则插到闭合花括号前。"""
    pattern = re.compile(r'^(\s*"' + re.escape(key) + r'"\s+")([^"]*)("\s*)$', re.M | re.I)
    if pattern.search(block):
        return pattern.sub(lambda m: m.group(1) + value + m.group(3), block, count=1)
    close = block.rfind("}")
    if close < 0:
        raise ValueError("entity block has no closing brace")
    return block[:close] + f'\n"{key}" "{value}"\n' + block[close:]


def fog_block(profile):
    return (
        "entity\n{\n"
        '"id" "990001"\n'
        '"classname" "env_fog_controller"\n'
        '"fogenable" "1"\n'
        f'"fogcolor" "{profile["fog"][0]} {profile["fog"][1]} {profile["fog"][2]}"\n'
        f'"fogcolor2" "{profile["fog"][0]} {profile["fog"][1]} {profile["fog"][2]}"\n'
        f'"fogstart" "{profile["start"]}"\n'
        f'"fogend" "{profile["end"]}"\n'
        f'"farz" "{profile["farz"]}"\n'
        '"fogmaxdensity" "1"\n'
        '"fogblend" "0"\n'
        '"angles" "0 0 0"\n'
        '"origin" "0 0 0"\n'
        '"spawnflags" "1"\n'
        "}"
    )


def patch_entity_text(text: str, profile, vmf: bool = True) -> str:
    """改 worldspawn 的 skyname、env_fog_controller 的雾键；没有雾实体就补一个。

    BSP 的 ENTITIES lump 里实体块不带 ``entity`` 关键字，只有 ``{...}``；
    VMF 才需要 ``entity { ... }``。两者不能混用，否则游戏解析会报
    ``found entity when expecting {``。
    """
    ents = entities_of(text)
    fog_done = False
    world_done = False
    pieces = []
    last = 0
    for start, end, block in ents:
        props = entity_kv(block[1:-1])
        cls = props.get("classname", "")
        new_block = block
        if cls == "worldspawn":
            if profile["sky"]:
                new_block = set_kv(new_block, "skyname", profile["sky"])
            world_done = True
        elif cls == "env_fog_controller" and not fog_done:
            new_block = set_kv(new_block, "fogenable", "1")
            new_block = set_kv(new_block, "fogcolor", "%d %d %d" % profile["fog"])
            new_block = set_kv(new_block, "fogcolor2", "%d %d %d" % profile["fog"])
            new_block = set_kv(new_block, "fogstart", str(profile["start"]))
            new_block = set_kv(new_block, "fogend", str(profile["end"]))
            new_block = set_kv(new_block, "farz", str(profile["farz"]))
            new_block = set_kv(new_block, "fogmaxdensity", "1")
            new_block = set_kv(new_block, "fogblend", "0")
            fog_done = True
        pieces.append(text[last:start] + new_block)
        last = end
    pieces.append(text[last:])
    out = "".join(pieces)
    if not world_done:
        raise ValueError("worldspawn not found")
    if not fog_done:
        # ENTITIES lump 是“顶层实体块序列”，没有最外层大括号；
        # 直接追加到末尾，不能插在最后一个实体的 } 前，否则雾实体
        # 会嵌进上一个实体，运行时 MapEntity_ParseAllEntities 会报
        # “found } when expecting {”。
        # BSP 的 ENTITIES lump 不需要 entity 关键字
        block = fog_block(profile)
        if not vmf:
            block = block[len("entity\n"):]
        out = out.rstrip("\x00").rstrip() + "\n" + block + "\n"
    return out


def vmf_path(name):
    p = CAMPAIGN / f"{name}.vmf"
    if not p.exists():
        p = MAPS_ROOT / f"{name}.vmf"
    return p


def bsp_path(name):
    p = CAMPAIGN / f"{name}.bsp"
    if not p.exists():
        p = MAPS_ROOT / f"{name}.bsp"
    return p


def patch_vmf(name, profile):
    path = vmf_path(name)
    backup = BACKUP / f"{name}.vmf"
    if not backup.exists():
        shutil.copy2(path, backup)
    text = path.read_text(encoding="utf8", errors="ignore")
    text = patch_entity_text(text, profile)
    path.write_text(text, encoding="utf8")
    return path


def patch_bsp(name, profile):
    path = bsp_path(name)
    backup = BACKUP / f"{name}.bsp"
    if not backup.exists():
        shutil.copy2(path, backup)
    raw = bytearray(path.read_bytes())
    ent_off, ent_len, ent_ver, ent_four = struct.unpack_from("<iiii", raw, 12)
    old = bytes(raw[ent_off:ent_off + ent_len]).decode("utf8", "ignore")
    new = patch_entity_text(old.rstrip("\x00"), profile, vmf=False).rstrip("\x00") + "\x00"
    # ENTITIES 通常就在文件末尾：直接截掉旧块再追加，避免每次改图都留下
    # 一份几十 KB 的废弃实体文本。
    if ent_off + ent_len == len(raw):
        raw = raw[:ent_off]
    new_off = len(raw)
    raw.extend(new.encode("utf8"))
    struct.pack_into("<iiii", raw, 12, new_off, len(new.encode("utf8")), ent_ver, ent_four)
    path.write_bytes(raw)
    return path, len(old.encode("utf8")), len(new.encode("utf8"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--map", action="append", default=[])
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    names = list(PROFILES) if args.all else (args.map or ["skyscraper_c1"])
    for name in names:
        if name not in PROFILES:
            raise SystemExit(f"unknown map: {name}")
        p = PROFILES[name]
        v = patch_vmf(name, p)
        b, old_len, new_len = patch_bsp(name, p)
        print(f"{name:14} sky={p['sky'] or 'keep':16} fog={p['fog']} {p['start']}->{p['end']} farz={p['farz']} "
              f"ent {old_len}->{new_len}")


if __name__ == "__main__":
    main()
