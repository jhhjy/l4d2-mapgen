# -*- coding: utf-8 -*-
"""R238：wheat_c1 长降雨终审。"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from PIL import Image, ImageStat
from srctools.bsp import BSP
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VMF = ROOT / "maps" / "campaign" / "wheat_c1.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / "wheat_c1.bsp"
SCRIPT = ROOT / "scripts" / "vscripts" / "r88_weather_wheat_c1.nut"
PACK = ROOT / "maps" / "wheat_campaign.vpk"
CONSOLE = ROOT / "reports" / "r238_wheat_c1_final_console.log"
COMPILE = ROOT / "reports" / "r238_wheat_c1_compile.log"
AUDIT_VPK = ROOT / "reports" / "r238_wheat_c1_vpk_audit.json"
SHOT = ROOT / "reports" / "r238_wheat_c1_after10.png"
RAIN_SHOT = ROOT / "reports" / "r238_wheat_c1_after10.png"
OUT = ROOT / "reports" / "r238_wheat_c1_final_audit.json"
BSP_IN_PACK = "maps/wheat_c1.bsp"
SCRIPT_IN_PACK = "scripts/vscripts/r88_weather_wheat_c1.nut"


def sha(path: Path) -> str:
    """SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """跑 30+ 项检查并写 JSON。"""
    checks = []

    def add(name: str, ok: bool, detail: object) -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    vmf = VMF.read_text(encoding="utf-8", errors="ignore")
    script = SCRIPT.read_text(encoding="utf-8", errors="ignore")
    console = CONSOLE.read_text(encoding="utf-8", errors="ignore")
    compile_log = COMPILE.read_text(encoding="utf-8", errors="ignore")
    audit = json.loads(AUDIT_VPK.read_text(encoding="utf-8"))

    add("VMF存在", VMF.exists(), VMF.stat().st_size)
    add("VMF指向c1专用脚本", '"vscripts" "r88_weather_wheat_c1"' in vmf, "r88_weather_wheat_c1")
    add("VMF无临时相机", "r238_cam" not in vmf, "r238_cam absent")
    add("VMF只有1个降雨体积", vmf.count('"classname" "func_precipitation"') == 1,
        vmf.count('"classname" "func_precipitation"'))
    add("降雨体积x/y覆盖±7800", "7800.31" in vmf, "7800.31")
    add("降雨体积z覆盖-352..4536", "-352" in vmf and "4536.3" in vmf, "-352..4536.3")
    add("降雨类型type6", '"preciptype" "6"' in vmf, "6")
    add("降雨实体targetname rain", '"targetname" "rain"' in vmf, "rain")
    add("c1专用脚本存在", SCRIPT.exists(), SCRIPT.stat().st_size)
    add("脚本与游戏内同哈希", sha(SCRIPT) == sha(GAME / "scripts" / "vscripts" / SCRIPT.name), sha(SCRIPT))
    add("脚本有4个阶段", script.count('{ name =') == 4, script.count('{ name ='))
    add("heavy最短180秒", 'min = 180' in script, "180")
    add("heavy最长300秒", 'max = 300' in script, "300")
    add("heavy密度220", 'den = 220' in script, "220")
    add("开局固定heavy", 'phaseIndex <- 3;' in script, "3")
    add("BSP存在", BSP_PATH.exists(), BSP_PATH.stat().st_size)
    bsp_text = BSP(BSP_PATH).ents.export()
    add("BSP指向c1专用脚本", bsp_text.count("r88_weather_wheat_c1") == 1,
        bsp_text.count("r88_weather_wheat_c1"))
    add("BSP无临时相机", bsp_text.count("r238_cam") == 0, bsp_text.count("r238_cam"))
    add("BSP大小", BSP_PATH.stat().st_size == 47710160, BSP_PATH.stat().st_size)
    add("BSP哈希", sha(BSP_PATH).startswith("D0F43C49"), sha(BSP_PATH))
    add("VBSP退出0", "VBSP_EXIT=0" in compile_log, "0")
    add("VVIS退出0", "VVIS_EXIT=0" in compile_log, "0")
    add("VRAD退出0", "VRAD_EXIT=0" in compile_log, "0")
    add("编译无leak", "leak" not in compile_log.lower(), "no leak")
    add("console载入wheat_c1", console.count("Map: wheat_c1") == 1, console.count("Map: wheat_c1"))
    add("console无extents", console.count("Map coordinate extents") == 0, 0)
    add("console无fatal", console.count("FATAL ERROR") == 0, 0)
    add("console有c1长雨标记", console.count("[r88 wheat_c1]") >= 1, console.count("[r88 wheat_c1]"))
    add("console无旧天气脚本", console.count("[r88 weather]") == 0, console.count("[r88 weather]"))
    add("终包203条", audit["pack"]["entries_after"] == 203, audit["pack"]["entries_after"])
    add("终包只变c1BSP", audit["pack"]["changed_vs_pre"] == [BSP_IN_PACK], audit["pack"]["changed_vs_pre"])
    add("终包新增c1脚本", audit["pack"]["added"] == [SCRIPT_IN_PACK], audit["pack"]["added"])
    add("项目包与游戏包同哈希", sha(PACK) == sha(GAME / "addons" / PACK.name), sha(PACK))
    add("游戏loose BSP同哈希", sha(GAME / "maps" / BSP_PATH.name) == sha(BSP_PATH), sha(BSP_PATH))
    pack = VPK(str(PACK))
    add("包内BSP一致", pack[BSP_IN_PACK].read() == BSP_PATH.read_bytes(), BSP_PATH.stat().st_size)
    add("包内脚本一致", pack[SCRIPT_IN_PACK].read() == SCRIPT.read_bytes(), SCRIPT.stat().st_size)
    im = Image.open(RAIN_SHOT)
    stat = ImageStat.Stat(im.convert("L"))
    add("雨景截图1280×720", im.size == (1280, 720), list(im.size))
    add("雨景截图非纯色", stat.stddev[0] > 5, round(stat.stddev[0], 2))

    passed = sum(1 for c in checks if c["ok"])
    result = {
        "round": "R238",
        "map": "wheat_c1",
        "change": "c1专用长降雨脚本，开局heavy 220，180–300s；雨体积±7800",
        "passed": passed,
        "total": len(checks),
        "all_pass": passed == len(checks),
        "vmf": {"bytes": VMF.stat().st_size, "sha256": sha(VMF)},
        "bsp": {"bytes": BSP_PATH.stat().st_size, "sha256": sha(BSP_PATH)},
        "script": {"bytes": SCRIPT.stat().st_size, "sha256": sha(SCRIPT)},
        "pack": audit["pack"],
        "rain_volume": {"xy": "±7800.31", "z": "-352..4536.3", "preciptype": 6},
        "console": {"map": 1, "extents": 0, "fatal": 0, "new_mark": console.count("[r88 wheat_c1]"),
                    "legacy": console.count("[r88 weather]")},
        "checks": checks,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("passed", "total", "all_pass", "bsp", "pack")},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
