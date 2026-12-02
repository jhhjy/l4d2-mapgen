# -*- coding: utf-8 -*-
"""R240：汇总 wheat_c2 长雨终版审计，所有数字直接读取源文件与 console。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image
from srctools.bsp import BSP as BSPFile

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BK = Path(r"D:\L4D2_Work\r240_wheat_c2_longrain_20261201-041411")
VMF = MAPS / "campaign" / "wheat_c2.vmf"
BSP = MAPS / "campaign" / "wheat_c2.bsp"
SCRIPT = ROOT / "scripts" / "vscripts" / "r88_weather_wheat_c2.nut"
PACK = MAPS / "wheat_campaign.vpk"
CONSOLE = ROOT / "reports" / "r240_wheat_c2_clean_default_console.log"
PREKEY = ROOT / "reports" / "r240_wheat_c2_prekey_console.log"
COMPILE = ROOT / "reports" / "r240_wheat_c2_compile.log"
SHOT = ROOT / "reports" / "r240_wheat_c2_clean_default.png"
VPK_AUDIT = ROOT / "reports" / "r240_wheat_c2_vpk_audit.json"
OUT = ROOT / "reports" / "r240_wheat_c2_final_audit.json"


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def count(path: Path, needle: str) -> int:
    """按原始文本统计出现次数。"""
    return path.read_text(encoding="utf-8", errors="ignore").count(needle)


def main() -> None:
    """生成可复核审计 JSON。"""
    vmf_text = VMF.read_text(encoding="utf-8", errors="ignore")
    console_text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
    prekey_text = PREKEY.read_text(encoding="utf-8", errors="ignore")
    compile_text = COMPILE.read_text(encoding="utf-8", errors="ignore")
    bsp = BSPFile(BSP)
    ents = bsp.ents.export()
    vpk = json.loads(VPK_AUDIT.read_text(encoding="utf-8"))
    size = Image.open(SHOT).size

    checks = [
        {"name": "VMF 已切到 c2 专用脚本", "pass": vmf_text.count('"vscripts" "r88_weather_wheat_c2"') == 1},
        {"name": "VMF 不再引用共享天气", "pass": vmf_text.count('"vscripts" "r88_weather"') == 0},
        {"name": "VMF 只有 1 个 func_precipitation", "pass": vmf_text.count('"classname" "func_precipitation"') == 1},
        {"name": "BSP 实体含新脚本", "pass": ents.count("r88_weather_wheat_c2") == 1},
        {"name": "BSP 不含旧共享脚本引用", "pass": ents.count('"vscripts" "r88_weather"') == 0},
        {"name": "BSP 降雨实体为 1", "pass": ents.count("func_precipitation") == 1},
        {"name": "BSP 静态道具仍为 1,680", "pass": len(bsp.props) == 1680},
        {"name": "VBSP 退出 0", "pass": "VBSP_EXIT=0" in compile_text},
        {"name": "VVIS 退出 0", "pass": "VVIS_EXIT=0" in compile_text},
        {"name": "VRAD 退出 0", "pass": "VRAD_EXIT=0" in compile_text},
        {"name": "编译日志无 Leak", "pass": "Leak" not in compile_text and "leak" not in compile_text.lower()},
        {"name": "BSP 无 not final 提示", "pass": "This map is not final" not in console_text},
        {"name": "VPK 条目 205", "pass": vpk["pack"]["entries_after"] == 205},
        {"name": "VPK 只变 c2 BSP", "pass": vpk["pack"]["changed_vs_pre"] == ["maps/wheat_c2.bsp"]},
        {"name": "VPK 只新增 c2 脚本", "pass": vpk["pack"]["added"] == ["scripts/vscripts/r88_weather_wheat_c2.nut"]},
        {"name": "源包与游戏 addons 同哈希", "pass": sha(PACK) == vpk["game_pack_sha256"] == sha(GAME / "addons" / "wheat_campaign.vpk")},
        {"name": "游戏 loose BSP 与源同哈希", "pass": sha(BSP) == sha(GAME / "maps" / "wheat_c2.bsp")},
        {"name": "游戏脚本与源同哈希", "pass": sha(SCRIPT) == sha(GAME / "scripts" / "vscripts" / SCRIPT.name)},
        {"name": "console 已载入 wheat_c2", "pass": console_text.count("Map: wheat_c2") >= 1},
        {"name": "console 出现 c2 长雨标记", "pass": console_text.count("[r88 wheat_c2]") >= 1},
        {"name": "console 出现 c2 闪电标记", "pass": console_text.count("[r88 wheat_c2 storm]") >= 1},
        {"name": "console 不再出现旧共享标记", "pass": console_text.count("[r88 weather]") == 0},
        {"name": "无 Map coordinate extents", "pass": console_text.count("Map coordinate extents") == 0},
        {"name": "无 FATAL ERROR", "pass": console_text.count("FATAL ERROR") == 0},
        {"name": "VPK-only 预键控已载入 c2", "pass": prekey_text.count("Map: wheat_c2") >= 1 and prekey_text.count("[r88 wheat_c2]") >= 1},
        {"name": "截图 1280x720", "pass": size == (1280, 720)},
        {"name": "备份前置文件存在", "pass": all((BK / n).exists() for n in ("wheat_c2_pre.vmf", "wheat_c2_pre.bsp", "wheat_campaign_pre.vpk"))},
    ]
    known_warnings = [
        "Map wheat_c2 missing stringtable dictionary, don't ship this way!!!",
        "Can't recreate dictionary for maps/wheat_c2.bsp, file must be writable!!!",
        "默认出生机位取证，右下有队友手臂遮挡；不是新 camera rig",
        "未做 BOT/NAV/战斗/换关回归",
    ]
    result = {
        "round": "R240",
        "map": "wheat_c2",
        "target": "专用长降雨 + heavy 阶段 cpoint1 闪电",
        "before": {
            "vmf": {"bytes": (BK / "wheat_c2_pre.vmf").stat().st_size, "sha256": sha(BK / "wheat_c2_pre.vmf")},
            "bsp": {"bytes": (BK / "wheat_c2_pre.bsp").stat().st_size, "sha256": sha(BK / "wheat_c2_pre.bsp")},
            "pack": {"bytes": (BK / "wheat_campaign_pre.vpk").stat().st_size, "sha256": sha(BK / "wheat_campaign_pre.vpk")},
        },
        "after": {
            "vmf": {"bytes": VMF.stat().st_size, "sha256": sha(VMF)},
            "bsp": {"bytes": BSP.stat().st_size, "sha256": sha(BSP)},
            "script": {"bytes": SCRIPT.stat().st_size, "sha256": sha(SCRIPT)},
            "pack": {"bytes": PACK.stat().st_size, "sha256": sha(PACK), "entries": vpk["pack"]["entries_after"]},
        },
        "bsp": {"entities": ents.count('"classname"'), "static_props": len(bsp.props),
                "func_precipitation": ents.count("func_precipitation")},
        "console": {"bytes": CONSOLE.stat().st_size, "map_lines": console_text.count("Map: wheat_c2"),
                    "new_rain": console_text.count("[r88 wheat_c2]"), "storm": console_text.count("[r88 wheat_c2 storm]"),
                    "legacy_weather": console_text.count("[r88 weather]"), "extents": console_text.count("Map coordinate extents"),
                    "fatal": console_text.count("FATAL ERROR")},
        "prekey": {"bytes": PREKEY.stat().st_size, "map_lines": prekey_text.count("Map: wheat_c2"),
                   "new_rain": prekey_text.count("[r88 wheat_c2]"), "storm": prekey_text.count("[r88 wheat_c2 storm]")},
        "screenshot": {"path": str(SHOT.relative_to(ROOT)), "size": list(size)},
        "checks": checks,
        "passed": sum(1 for c in checks if c["pass"]),
        "total": len(checks),
        "all_pass": all(c["pass"] for c in checks),
        "known_warnings": known_warnings,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"passed": result["passed"], "total": result["total"], "all_pass": result["all_pass"],
                      "entities": result["bsp"]["entities"], "props": result["bsp"]["static_props"],
                      "failed": [c["name"] for c in checks if not c["pass"]]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
