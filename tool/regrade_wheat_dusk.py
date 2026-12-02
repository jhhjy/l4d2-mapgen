# 麦田三图从“白雾正午”压回“金色黄昏”。
# 只改 light_environment / fog / sun / shadow / 曝光，不动几何。
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BACKUP = ROOT / "maps" / "r80_final_wheat_before_dusk"

TARGET = {
    "_light": "235 205 160 380",
    "_ambient": "82 66 48 170",
    "fogcolor": "168 144 112",
    "fogstart": "600",
    "fogend": "5000",
    "suncolor": "236 188 132",
    "color": "78 72 64",
}


def set_key(text: str, key: str, value: str) -> str:
    pat = re.compile(r'("' + re.escape(key) + r'"\s*")[^"]*(")')
    return pat.sub(lambda m: m.group(1) + value + m.group(2), text)


def set_output(text: str, command: str, value: str) -> str:
    pat = re.compile(r"(" + re.escape(command) + r",)[^,]*(,0,-1)")
    return pat.sub(lambda m: m.group(1) + value + m.group(2), text)


def patch(name: str) -> None:
    path = ROOT / "maps" / "campaign" / f"{name}.vmf"
    BACKUP.mkdir(parents=True, exist_ok=True)
    (BACKUP / f"{name}_before_dusk.vmf").write_text(path.read_text(errors="ignore"))
    text = path.read_text(errors="ignore")

    for key in ("_light", "_lightHDR"):
        text = set_key(text, key, TARGET["_light"])
    for key in ("_ambient", "_ambientHDR"):
        text = set_key(text, key, TARGET["_ambient"])
    for key in ("fogcolor", "fogcolor2"):
        text = set_key(text, key, TARGET["fogcolor"])
    text = set_key(text, "fogstart", TARGET["fogstart"])
    text = set_key(text, "fogend", TARGET["fogend"])
    text = set_key(text, "suncolor", TARGET["suncolor"])
    text = set_key(text, "color", TARGET["color"])
    text = set_output(text, "SetAutoExposureMin", "0.85")
    text = set_output(text, "SetAutoExposureMax", "2.35")

    path.write_text(text)
    print(f"{name}: wheat dusk grade")


if __name__ == "__main__":
    for n in ("wheat_c1", "wheat_c2", "wheat_c3"):
        patch(n)
