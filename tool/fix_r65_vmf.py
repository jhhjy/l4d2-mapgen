# -*- coding: utf-8 -*-
"""第65轮 VMF 修复：标准 connections、修迷宫坏 output。

1. 把 island/maze VMF 末尾追加的 logic_auto 的根级 OnMapSpawn 改成 connections 块；
2. 修 maze_* 里被压坏的 maze_hint_cmd 输出（恢复 say 参数与 delay）；
3. 修 maze_* 里缺 delay/times 的 changelevel 输出。
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
NAMES = ["maze_alone", "maze_c2", "maze_c3", "island_c1", "island_c2", "island_c3"]


def entity_blocks(text: str):
    for m in re.finditer(r"(?m)^[ \t]*entity[ \t]*\n[ \t]*\{", text):
        start = m.start()
        brace = text.find("{", m.start(), m.end())
        depth = 0
        i = brace
        in_string = False
        while i < len(text):
            ch = text[i]
            if ch == '"' and (i == 0 or text[i - 1] != "\\"):
                in_string = not in_string
            elif not in_string:
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        yield start, i + 1, text[start:i + 1]
                        break
            i += 1


def get_val(block, key):
    m = re.search(r'"' + re.escape(key) + r'"\s+"([^"]*)"', block)
    return m.group(1) if m else None


def fix_logic_auto(text: str) -> tuple[str, int]:
    replacements = []
    for start, end, block in entity_blocks(text):
        if get_val(block, "classname") != "logic_auto":
            continue
        if "r64_tonemap" not in block or "connections" in block:
            continue
        vals = re.findall(r'"OnMapSpawn"\s+"([^"]*)"', block)
        if not vals:
            continue
        eid = get_val(block, "id") or "0"
        conn = "\n".join(f'\t\t"OnMapSpawn" "{v}"' for v in vals)
        new = (
            "entity\n{\n"
            f'\t"id" "{eid}"\n'
            '\t"classname" "logic_auto"\n'
            '\t"spawnflags" "0"\n'
            "\tconnections\n\t{\n"
            f"{conn}\n"
            "\t}\n}"
        )
        replacements.append((start, end, new))
    if not replacements:
        return text, 0
    parts = []
    pos = 0
    for start, end, new in replacements:
        parts.append(text[pos:start])
        parts.append(new)
        pos = end
    parts.append(text[pos:])
    return "".join(parts), len(replacements)


def fix_hint(m: re.Match) -> str:
    prop = m.group(1)
    raw = m.group(2)
    msg = raw.split("[MAZE]", 1)[1].strip() if "[MAZE]" in raw else raw.strip()
    delay = 0.0
    if msg.endswith(".3"):
        msg, delay = msg[:-2], 0.3
    elif msg.endswith(".5") and "north gate" in msg:
        msg, delay = msg[:-2], 4.5
    value = f"maze_hint_cmd\x1bCommand\x1bsay [MAZE] {msg}\x1b{delay:.1f}\x1b-1"
    return f'"{prop}" "{value}"'


def fix_changelevel(m: re.Match) -> str:
    value = m.group(1)
    if value.endswith(",0,-1"):
        return f'"{m.group(0)[1:-1]}"'  # unreachable branch guard
    return f'"OnStartTouch" "{value},0,-1"'


def main():
    for name in NAMES:
        path = CAMPAIGN / f"{name}.vmf"
        text = path.read_text(encoding="utf-8", errors="ignore")
        text, blocks = fix_logic_auto(text)

        # 恢复 maze_hint_cmd 的 say 输出：原值逗号被压掉，统一用 ESC 分隔保留消息里的逗号
        text, hints = re.subn(
            r'"(On[^"]*)"\s+"(maze_hint_cmdommanday[^"]*)"',
            fix_hint,
            text,
        )
        # changelevel 补 delay/times
        text, exits = re.subn(
            r'"(OnStartTouch)"\s+"(maze_exit_cmd,Command,changelevel [^",]*)"',
            lambda m: f'"{m.group(1)}" "{m.group(2)},0,-1"',
            text,
        )
        path.write_text(text, encoding="utf-8")
        print(f"{name}: logic_auto_blocks={blocks} hints={hints} exits={exits}")


if __name__ == "__main__":
    main()
