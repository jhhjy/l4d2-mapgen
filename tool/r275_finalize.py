# -*- coding: utf-8 -*-
"""R275：合并三局 BOT/NAV 证据，输出单一审计 JSON。

三局共用同一探针 BSP/NAV，只改 CommandABot 目标点：
- deck：台面 z193，验证低区能否上台；
- ramp：坡顶 z67，强制走 R269 长坡；
- top：主坡接口 z92，验证坡顶到主坡。
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace").resolve()
REPORTS = ROOT / "reports"


def load(name: str) -> dict:
    """读取单局审计 JSON。"""
    return json.loads((REPORTS / name).read_text(encoding="utf-8"))


def brief(d: dict) -> dict:
    """抽取单局关键字段，避免把 71 条采样全部塞进合并文件。"""
    return {
        "target_mode": d.get("target_mode", "deck"),
        "pass": d["pass"],
        "test_valid": d["test_valid"],
        "bot_pass": d["bot_pass"],
        "failure_class": d["failure_class"],
        "bots_reached_target": d.get("bots_reached_target", d.get("bots_reached_deck")),
        "target_bot_ids": d["target_bot_ids"],
        "bot_command_lines": d["bot_command_lines"],
        "host_decision_line": d["host_decision_line"],
        "host_in_survivors": d["host_in_survivors"],
        "local_player_spectator": d["local_player_spectator"],
        "console_bad_pre": d["console_bad_pre"],
        "console_bad_post": d["console_bad_post"],
        "nav_area_ids": d["nav_area_ids"],
        "path_counts": d["path_counts"],
        "foot_grid_area_count": d["foot_grid_area_count"],
        "adjacency": d["adjacency"],
        "target_bot_summary": {
            k: {
                "samples": v["samples"],
                "max_z": v["max_z"],
                "last": v["last"],
                "entered_ramp_area": v["entered_ramp_area"],
                "reached_deck_area": v["reached_deck_area"],
                "area_sequence": v["area_sequence"],
            }
            for k, v in d["target_bot_summary"].items()
        },
        "screenshots": {
            k: d[k] for k in ("screenshot_low_a", "screenshot_ramp_b", "screenshot_deck_c")
        },
    }


def main() -> int:
    """生成合并审计。"""
    deck = load("R275_maze_alone_bot_audit.json")
    ramp = load("R275_maze_alone_bot_audit_ramp.json")
    top = load("R275_maze_alone_bot_audit_top.json")

    combined = {
        "round": "R275",
        "map": "maze_alone",
        "probe_bsp": {
            "bytes": deck["probe_bsp_bytes"],
            "sha256": deck["probe_bsp_sha256"],
        },
        "probe_nav": {
            "bytes": deck["probe_nav_bytes"],
            "sha256": deck["probe_nav_sha256"],
        },
        "formal": {
            "vmf_bytes": deck["formal_vmf_bytes"],
            "vmf_sha256": deck["formal_vmf_sha256"],
            "bsp_bytes": deck["formal_bsp_bytes"],
            "bsp_sha256": deck["formal_bsp_sha256"],
            "nav_bytes": deck["formal_nav_bytes"],
            "nav_sha256": deck["formal_nav_sha256"],
            "formal_unchanged_all_runs": all(
                d["formal_unchanged"] for d in (deck, ramp, top)
            ),
        },
        "verdict": {
            "low_area_to_deck": "3/3 reach deck via existing northwest route",
            "r269_ramp": "walkable to area 2043 by 1/3 in final ramp run; 2/3 stall (z50.9 / z17); unreliable",
            "old_r269_zero": "test-method artifact: spectator host + no CommandABot; low area is not blocked",
            "new_debt": "2/3 BOTs fall off deck edge to z0 after reaching z192",
        },
        "runs": {
            "deck": brief(deck),
            "ramp": brief(ramp),
            "top": brief(top),
        },
    }
    out = REPORTS / "r275_maze_alone_bot_combined.json"
    out.write_text(json.dumps(combined, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "out": str(out),
        "bytes": out.stat().st_size,
        "deck": combined["runs"]["deck"]["bots_reached_target"],
        "ramp": combined["runs"]["ramp"]["bots_reached_target"],
        "top": combined["runs"]["top"]["bots_reached_target"],
        "formal_unchanged": combined["formal"]["formal_unchanged_all_runs"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
