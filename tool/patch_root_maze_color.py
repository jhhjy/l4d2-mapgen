# 给 maze_alone / maze_c3 的根目录 VMF 做夜景色彩微调。
# 这两个图的连接输出是旧式 3 段格式，srctools 解析会报错，所以用大括号配对做文本级替换。
from __future__ import annotations

import re
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BACKUP = ROOT / "maps" / "r80_theme_color_before"
BACKUP.mkdir(parents=True, exist_ok=True)

TARGET = {
    "light": "138 156 180 185",
    "ambient": "42 50 62 95",
    "fog": "86 100 120",
    "fogstart": "220",
    "fogend": "3800",
    "shadow": "76 84 96",
}


def find_entity_block(text: str, cls: str) -> tuple[int, int] | None:
    """返回包含指定 classname 的 entity 大括号区间 [start, end)。"""
    for m in re.finditer(r'"classname"\s*"' + re.escape(cls) + r'"', text):
        # 向前找最近的 entity {
        start = text.rfind("entity", 0, m.start())
        brace = text.find("{", start)
        if start < 0 or brace < 0:
            continue
        depth = 0
        for i in range(brace, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    return brace + 1, i
    return None


def set_key(block: str, key: str, value: str) -> str:
    pattern = re.compile(r'("' + re.escape(key) + r'"\s*")[^"]*(")')
    if pattern.search(block):
        return pattern.sub(lambda m: m.group(1) + value + m.group(2), block, count=1)
    # 没有该键时插到块尾
    return block[:-1] + f'\n\t"{key}" "{value}"\n' + block[-1:]


def patch(name: str) -> None:
    path = ROOT / "maps" / f"{name}.vmf"
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(path, BACKUP / f"{name}_before_color_{stamp}.vmf")
    text = path.read_text(errors="ignore")

    for cls, keys in (
        ("light_environment", ("light", "ambient")),
        ("env_fog_controller", ("fog", "fogstart", "fogend")),
        ("shadow_control", ("shadow",)),
    ):
        span = find_entity_block(text, cls)
        if not span:
            print(f"{name}: no {cls}")
            continue
        s, e = span
        block = text[s:e]
        for k in keys:
            value = TARGET[k]
            if cls == "light_environment" and k == "light":
                block = set_key(block, "_light", value)
                block = set_key(block, "_lightHDR", value)
            elif cls == "light_environment" and k == "ambient":
                block = set_key(block, "_ambient", value)
                block = set_key(block, "_ambientHDR", value)
            elif cls == "env_fog_controller" and k == "fog":
                block = set_key(block, "fogcolor", value)
                block = set_key(block, "fogcolor2", value)
            elif cls == "env_fog_controller":
                block = set_key(block, k, value)
            elif cls == "shadow_control" and k == "shadow":
                block = set_key(block, "color", value)
        text = text[:s] + block + text[e:]

    path.write_text(text)
    print(f"{name}: patched")


if __name__ == "__main__":
    patch("maze_alone")
    patch("maze_c3")
