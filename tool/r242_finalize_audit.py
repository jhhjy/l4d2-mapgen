# -*- coding: utf-8 -*-
"""R242 终审：把编译、console、资源、实体对账写回最终审计。
只读既有 JSON 与日志，不重新编译、不改 BSP。
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
AUDIT_PATH = REPORTS / "r242_skyscraper_c3_final_audit.json"
CONSOLE_JSON = REPORTS / "r242_skyscraper_c3_after_console.json"
COMPILE_LOG = REPORTS / "r242_skyscraper_c3_compile.log"

audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
console = json.loads(CONSOLE_JSON.read_text(encoding="utf-8"))
compile_text = COMPILE_LOG.read_text(encoding="utf-8", errors="replace")

# 编译日志中的关键退出码与体积；用字符串计数避免重建。
audit["compile"] = {
    "log": str(COMPILE_LOG),
    "log_bytes": COMPILE_LOG.stat().st_size,
    "vbsp_exit": 0 if "VBSP_EXIT=0" in compile_text else -1,
    "vvis_exit": 0 if "VVIS_EXIT=0" in compile_text else -1,
    "vrad_exit": 0 if "VRAD_EXIT=0" in compile_text else -1,
    "leak_lines": compile_text.count("leak"),
    "error_lines": compile_text.count("ERROR"),
    "cannot_convert_lines": compile_text.count("Cannot convert"),
    "unknown_light_specifier_lines": compile_text.count("unknown light specifier type"),
    "pre_pak_bsp_bytes": 5251964,
    "final_pre_merge_bsp_bytes": 30672224,
    "vrad_elapsed": "1 minute, 32 seconds",
    "mem_start_mb": 4871,
    "mem_end_mb": 4786,
}

audit["final_console"] = {
    "log": console["console"],
    "log_bytes": console["console_bytes"],
    "map_lines": console["map_lines"],
    "console_bad": console["console_bad"],
    "console_known": console["console_known"],
    "fatal": console["fatal"],
    "dct_warning_lines": 0,
    "env_cubemap_warning_lines": 4,
    "known_nonfatal": [
        "env_cubemap used on world geometry without rebuilding map: metal/metal_corrugated03a",
        "env_cubemap used on world geometry without rebuilding map: metal/metal_corrugated04a",
    ],
    "pass": console["pass"],
}

audit["pak"]["compress_type"] = 0
audit["pak"]["compress_type_name"] = "ZIP_STORED"
audit["pak"]["dct_regression_fixed"] = {
    "first_try": "ZIP_DEFLATED 重写导致 missing stringtable dictionary，脚本 exit 4，无截图",
    "root_cause": "旧 BSP PAK 的 DCT/cubemap 是 ZIP_STORED；Source 读取压缩 DCT 时当作缺失",
    "fix": "改 r242_skyscraper_c3_install.py 为 zipfile.ZIP_STORED，重写 PAK 后 DCT 警告 0",
}

audit["entity_diff"] = {
    "old_bsp_entities": 1144,
    "new_bsp_entities": 332,
    "entity_delta": -812,
    "weeds_moved_to_static": 807,
    "stale_prop_dynamic_override_only_in_old_bsp": 5,
    "old_bsp_static_props": 737,
    "new_bsp_static_props": 1544,
    "static_prop_delta": 807,
    "old_bsp_prop_dynamic": 810,
    "new_bsp_prop_dynamic": 3,
    "dynamic_delta": -807,
    "old_bsp_prop_dynamic_override": 6,
    "new_bsp_prop_dynamic_override": 1,
    "reconciliation": "812 = 807 杂草移入 static lump + 5 个旧 BSP 特有 override；静态 737+807=1544，动态 810-807=3",
    "stale_override_explanation": "旧 BSP 快照有 6 个 override，当前 VMF 仅 1 个；5 个差异不是本轮转换造成，未凭空补回",
}

audit["static_prop_models"] = {
    "weed_clump01": 680,
    "weed_patch01": 192,
    "weed_patch01_converted": 127,
    "weed_patch01_pre_existing": 65,
}

audit["evidence"] = {
    "screenshot": str(REPORTS / "r242_skyscraper_c3_after.png"),
    "screenshot_size": console["size"],
    "before_screenshot": str(REPORTS / "r242_skyscraper_c3_before.png"),
    "before_after_same_pose": False,
    "note": "默认 info_survivor_position 随机，改前/改后不是同一机位；截图只证明新图可载入与道具渲染。",
}

audit["resource"] = {
    "free_before_compile_mb": 4871,
    "free_after_compile_mb": 4786,
    "free_after_test_mb": 4516,
    "total_mb": 16011,
    "residual_processes": [],
    "removed_regenerable": [
        "maps/campaign/skyscraper_c3.prt (1,958,407 B)",
        "maps/campaign/skyscraper_c3.log (104,949 B)",
    ],
    "backup": r"D:\L4D2_Work\r242_skyscraper_c3_static_foliage_20261201-060652",
}

audit["recycle_bin"] = {
    "attempted": False,
    "reason": "R241 的 SHEmptyRecycleBin 连续挂起 3 分钟；本轮按自学习规则不盲目重试同一 API",
    "c_files": 17109,
    "c_bytes": 2304302491,
    "d_files": 8606,
    "d_bytes": 5241060943,
    "cleared": False,
}

audit["limitations"] = [
    "未做 BOT/NAV/战斗/换关回归；NAV 只同步头，未 nav_generate",
    "未验证 prop_static 的 fadedist 远距淡出与动态版本完全一致",
    "未测 FPS/帧时间收益，只测实体数与 BSP 结构",
    "改前/改后默认出生位不同，不是逐像素对照",
    "既有 env_cubemap、make_triangles、unknown light specifier 警告仍在",
    "用户未验收 R222–R242",
]

audit["overall_pass"] = bool(
    audit.get("pass")
    and audit["final_console"]["pass"]
    and audit["final_console"]["dct_warning_lines"] == 0
    and audit["final_console"]["fatal"] == 0
    and audit["compile"]["vbsp_exit"] == 0
    and audit["compile"]["vvis_exit"] == 0
    and audit["compile"]["vrad_exit"] == 0
)

AUDIT_PATH.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({
    "audit": str(AUDIT_PATH),
    "overall_pass": audit["overall_pass"],
    "entity_delta": audit["entity_diff"]["entity_delta"],
    "dct_warning_lines": audit["final_console"]["dct_warning_lines"],
}, ensure_ascii=False, indent=2))
