# -*- coding: utf-8 -*-
"""r633_finale_relay_audit.py —— 六类 18 图终局/换关链路只读静态审计。

背景（R633）：
  R618 在生成器 `coord2map.mjs` 中移除了 `FinaleRelay` 的 `StartDisabled=1`，但当时只重编了
  island_c3；六套最终交付 VPK 里其余 17 张旧 BSP 的内部实体连线尚未逐一核验。本脚本直接解析
  `r631_pack_final_campaigns.map_paths()` 指向的 18 份最终 VMF（只读，不改文件），对每张图：
    1) 提取全部终局/换关相关实体（Finale*、TruckCheck、finale_end_*、maze_exit_*、bridge_exit_*）；
    2) 解析 Source 实体输出连线（同时兼容逗号与 srctools 写出的 0x1B 分隔符）；
    3) 按实际终局形态分别判定：
       - `finale_relay`：FinaleTrigger → FinaleRelay → TruckCheck/载具 → FinaleRelay2 → FinaleEnd.EndGame；
       - `changelevel_trigger`：finale_end_trigger → finale_endcmd.Command changelevel 下一张图；
       - `maze_exit`：logic_auto 先 Disable、maze_gate_unlock 再 Enable、maze_exit_trigger → changelevel；
       - `bridge_exit`：bridge_exit_trig → bridge_exit_cmd.Command changelevel；
    4) 核对目标实体存在、StartDisabled 初态、下一张地图/credits 归属，并输出 18 行台账 JSON。

用法：
  python tool\\r633_finale_relay_audit.py [--json reports\\r633_finale_relay_audit.json]

退出码：0 = 18 图全部 PASS；1 = 至少一张图存在 FAIL（台账仍完整写出）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path

# 允许从仓库 tool 目录直接运行并复用 R631 的 18 图路径解析，保证审计对象=最终交付 VMF
TOOL_DIR = Path(__file__).resolve().parent
if str(TOOL_DIR) not in sys.path:
    sys.path.insert(0, str(TOOL_DIR))
import r631_pack_final_campaigns as r631  # noqa: E402

KV_RE = re.compile(r'^\s*"([^"]+)"\s+"([^"]*)"\s*$')
CHANGELEVEL_RE = re.compile(r'^changelevel\s+(\S+)', re.I)


def sha256_file(path: Path) -> str:
    """流式计算大 VMF 的 SHA256，避免整块读入额外内存。"""
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def parse_entities(txt: str) -> list[dict]:
    """按花括号层级解析 VMF 的 `entity { ... }` 块（包含嵌套 solid/connections）。"""
    lines = txt.splitlines()
    n = len(lines)
    out: list[dict] = []
    i = 0
    while i < n:
        if lines[i].strip() != "entity":
            i += 1
            continue
        j = i + 1
        while j < n and lines[j].strip() == "":
            j += 1
        if j >= n or lines[j].strip() != "{":
            i += 1
            continue
        block: list[str] = []
        depth = 0
        while j < n:
            s = lines[j].strip()
            depth += s.count("{") - s.count("}")
            block.append(lines[j])
            if depth <= 0:
                break
            j += 1
        i = j + 1
        # 解析实体顶层键值与 connections 子块；其他嵌套块（solid/editor 等）整体忽略
        top: dict[str, str] = {}
        outputs: list[tuple[str, str]] = []
        bdepth = 0
        in_conn = False
        conn_depth = 0
        for raw in block[1:-1]:
            s = raw.strip()
            if in_conn:
                if s == "{":
                    conn_depth += 1
                elif s == "}":
                    conn_depth -= 1
                    if conn_depth <= 0:
                        in_conn = False
                else:
                    m = KV_RE.match(raw)
                    if m:
                        outputs.append((m.group(1), m.group(2)))
                continue
            if s == "connections" and bdepth == 0:
                in_conn = True
                conn_depth = 0
                continue
            if s == "{":
                bdepth += 1
                continue
            if s == "}":
                bdepth = max(0, bdepth - 1)
                continue
            if bdepth == 0:
                m = KV_RE.match(raw)
                if m:
                    top[m.group(1).lower()] = m.group(2)
        out.append({"keys": top, "outputs": outputs})
    return out


def split_output_value(raw: str) -> dict:
    """把 VMF 输出值拆成 target/input/params/delay/times；兼容逗号与 0x1B 两种分隔符。"""
    sep = "\x1b" if "\x1b" in raw else ","
    parts = raw.split(sep)
    while len(parts) < 5:
        parts.append("")
    return {
        "target": parts[0].strip(),
        "input": parts[1].strip(),
        "params": parts[2],
        "delay": parts[3].strip(),
        "times": parts[4].strip(),
    }


def is_disabled(ent: dict | None) -> bool:
    """判断实体初始是否被 StartDisabled 禁用；VMF 键大小写不敏感，缺省视为启用。"""
    if not ent:
        return False
    v = ent["keys"].get("startdisabled", "0").strip().lower()
    return v in ("1", "true", "yes")


def build_edges(entities: list[dict]) -> list[dict]:
    """构建全图输出边：每条记录来源实体/类名/输出名和目标解析后的五段字段。"""
    edges: list[dict] = []
    for e in entities:
        k = e["keys"]
        for out_name, raw in e["outputs"]:
            p = split_output_value(raw)
            edges.append({
                "from": k.get("targetname", ""),
                "from_class": k.get("classname", ""),
                "output": out_name,
                "target": p["target"],
                "input": p["input"],
                "params": p["params"],
                "delay": p["delay"],
                "times": p["times"],
                "raw": raw,
            })
    return edges


def find_named(entities: list[dict], name: str) -> list[dict]:
    """按 targetname（大小写不敏感）找出同名实体定义列表。"""
    low = name.lower()
    return [e for e in entities if e["keys"].get("targetname", "").lower() == low]


def edge_match(edges: list[dict], src: str, out_name: str | None, dst: str, inp: str | None = None) -> list[dict]:
    """筛选来源/输出/目标/输入匹配的边；out_name/input 为 None 表示不限定。"""
    sl, dl = src.lower(), dst.lower()
    res = []
    for e in edges:
        if e["from"].lower() != sl or e["target"].lower() != dl:
            continue
        if out_name is not None and e["output"].lower() != out_name.lower():
            continue
        if inp is not None and e["input"].lower() != inp.lower():
            continue
        res.append(e)
    return res


def expected_next(t: str, m: str) -> str:
    """按六类战役顺序给出该图结束时应换入的下一张图；每类第三章收尾进入 credits。"""
    maps = r631.TYPES[t]["maps"]
    idx = maps.index(m)
    return maps[idx + 1] if idx + 1 < len(maps) else "credits"


def audit_relay(m: str, entities: list[dict], edges: list[dict]) -> dict:
    """审计 FinaleTrigger→FinaleRelay→TruckCheck→FinaleRelay2→FinaleEnd 完整链。"""
    checks: dict[str, bool] = {}
    notes: list[str] = []
    trigs = find_named(entities, "FinaleTrigger")
    relays = find_named(entities, "FinaleRelay")
    trucks = find_named(entities, "TruckCheck")
    relays2 = find_named(entities, "FinaleRelay2")
    ends = find_named(entities, "FinaleEnd")
    checks["finale_trigger_exists_once"] = len(trigs) == 1
    checks["finale_relay_exists_once"] = len(relays) == 1
    checks["finale_relay2_exists_once"] = len(relays2) == 1
    checks["truckcheck_exists_once"] = len(trucks) == 1
    checks["finale_end_exists_once"] = len(ends) == 1 and bool(ends) and ends[0]["keys"].get("classname", "").lower() == "game_end"
    checks["finale_trigger_initially_enabled"] = bool(trigs) and not is_disabled(trigs[0])
    # 核心缺陷判定：FinaleRelay 若初始禁用，而全图没有任何边给它发 Enable，则 FinaleTrigger 的
    # Trigger 输入会被 Source 忽略，整条终局链断在第一步。
    relay_enable_in = [e for e in edges if e["target"].lower() == "finalerelay" and e["input"].lower() == "enable"]
    checks["finale_relay_initially_enabled"] = bool(relays) and not is_disabled(relays[0])
    checks["finale_relay_no_unexpected_enable_dependency"] = not is_disabled(relays[0]) or bool(relay_enable_in)
    checks["trigger_to_relay_trigger"] = bool(edge_match(edges, "FinaleTrigger", "OnTrigger", "FinaleRelay", "Trigger"))
    checks["relay_to_truckcheck_enable"] = bool(edge_match(edges, "FinaleRelay", "OnTrigger", "TruckCheck", "Enable"))
    checks["truckcheck_initially_disabled"] = bool(trucks) and is_disabled(trucks[0])
    checks["truckcheck_to_relay2_trigger"] = bool(edge_match(edges, "TruckCheck", "OnStartTouch", "FinaleRelay2", "Trigger"))
    checks["relay2_initially_enabled"] = bool(relays2) and not is_disabled(relays2[0])
    checks["relay2_to_finale_end"] = bool(edge_match(edges, "FinaleRelay2", "OnTrigger", "FinaleEnd", "EndGame"))
    # FinaleRelay 的所有输出目标都必须真实存在（TruckProp/TruckEngine/ReturnBlock/ReturnNav/TruckCheck）
    relay_out = [e for e in edges if e["from"].lower() == "finalerelay"]
    missing_targets = sorted({e["target"] for e in relay_out if not find_named(entities, e["target"])})
    checks["relay_all_output_targets_exist"] = bool(relay_out) and not missing_targets
    if missing_targets:
        notes.append("FinaleRelay 输出目标缺失：" + ",".join(missing_targets))
    # 载具路线还应有 TruckPath06.OnPass → FinaleRelay2.Trigger 兜底（车驶完触发结局）
    path6 = find_named(entities, "TruckPath06")
    if path6:
        checks["truckpath06_onpass_to_relay2"] = bool(edge_match(edges, "TruckPath06", "OnPass", "FinaleRelay2", "Trigger"))
        path_names = [f"TruckPath{i:02d}" for i in range(1, 7)]
        checks["truckpath01_06_all_exist"] = all(len(find_named(entities, nm)) == 1 for nm in path_names)
    # 逐项生成可读状态；FAIL 只由关键链检查失败决定
    fails = [k for k, v in checks.items() if not v]
    status = "PASS" if not fails else "FAIL"
    if is_disabled(relays[0]) if relays else False:
        notes.append("FinaleRelay StartDisabled=1 且无 Enable 入边（%d 条），FinaleTrigger 的 Trigger 被忽略" % len(relay_enable_in))
    return {
        "status": status,
        "mechanism": "finale_relay",
        "checks": checks,
        "fail_reasons": fails,
        "notes": notes,
    }


def audit_changelevel_trigger(m: str, t: str, entities: list[dict], edges: list[dict]) -> dict:
    """审计 finale_end_trigger → finale_endcmd.Command changelevel 的传统终局链。"""
    checks: dict[str, bool] = {}
    notes: list[str] = []
    trigs = find_named(entities, "finale_end_trigger")
    cmds = find_named(entities, "finale_endcmd")
    dead_ends = find_named(entities, "finale_game_end")
    checks["end_trigger_exists_once"] = len(trigs) == 1 and trigs[0]["keys"].get("classname", "").lower() == "trigger_multiple"
    checks["end_trigger_initially_enabled"] = bool(trigs) and not is_disabled(trigs[0])
    checks["end_cmd_exists_once"] = len(cmds) == 1 and cmds[0]["keys"].get("classname", "").lower() == "point_servercommand"
    outs = edge_match(edges, "finale_end_trigger", "OnStartTouch", "finale_endcmd", "Command")
    checks["trigger_to_cmd_command"] = bool(outs)
    exp = expected_next(t, m)
    actual = None
    if outs:
        mm = CHANGELEVEL_RE.match(outs[0]["params"].strip())
        actual = mm.group(1) if mm else None
    checks["changelevel_target_matches_campaign_order"] = actual == exp
    # finale_game_end 在旧口径只是占位实体，无入边不影响 changelevel 收尾，记录为 INFO 而非失败
    dead_in = [e for e in edges if e["target"].lower() == "finale_game_end"]
    if dead_ends and not dead_in:
        notes.append("INFO: 存在未被引用的占位 game_end(finale_game_end)，实际收尾由 finale_end_trigger→point_servercommand changelevel 完成")
    fails = [k for k, v in checks.items() if not v]
    return {
        "status": "PASS" if not fails else "FAIL",
        "mechanism": "changelevel_trigger",
        "expected_next": exp,
        "actual_next": actual,
        "checks": checks,
        "fail_reasons": fails,
        "notes": notes,
    }


def audit_maze_exit(m: str, t: str, entities: list[dict], edges: list[dict]) -> dict:
    """审计 maze 出口链：logic_auto 先禁用 → maze_gate_unlock 启用 → 触碰后 changelevel。"""
    checks: dict[str, bool] = {}
    notes: list[str] = []
    trigs = find_named(entities, "maze_exit_trigger")
    cmds = find_named(entities, "maze_exit_cmd")
    autos = find_named(entities, "maze_exit_auto")
    checks["exit_trigger_exists_once"] = len(trigs) == 1 and trigs[0]["keys"].get("classname", "").lower() == "trigger_multiple"
    checks["exit_trigger_initially_enabled_before_auto"] = bool(trigs) and not is_disabled(trigs[0])
    checks["exit_auto_disables_on_spawn"] = bool(edge_match(edges, "maze_exit_auto", "OnMapSpawn", "maze_exit_trigger", "Disable"))
    checks["gate_unlock_enables_exit_trigger"] = bool(edge_match(edges, "maze_gate_unlock", "OnTrigger", "maze_exit_trigger", "Enable"))
    checks["exit_cmd_exists_once"] = len(cmds) == 1 and cmds[0]["keys"].get("classname", "").lower() == "point_servercommand"
    outs = edge_match(edges, "maze_exit_trigger", "OnStartTouch", "maze_exit_cmd", "Command")
    actual = None
    for e in outs:
        mm = CHANGELEVEL_RE.match(e["params"].strip())
        if mm:
            actual = mm.group(1)
            break
    checks["exit_cmd_changelevel_found"] = bool(actual)
    exp = expected_next(t, m)
    checks["changelevel_target_matches_campaign_order"] = actual == exp
    fails = [k for k, v in checks.items() if not v]
    return {
        "status": "PASS" if not fails else "FAIL",
        "mechanism": "maze_exit",
        "expected_next": exp,
        "actual_next": actual,
        "checks": checks,
        "fail_reasons": fails,
        "notes": notes,
    }


def audit_bridge_exit(m: str, t: str, entities: list[dict], edges: list[dict]) -> dict:
    """审计 bridge 出口链：bridge_exit_trig 常开 → bridge_exit_cmd.Command changelevel。"""
    checks: dict[str, bool] = {}
    notes: list[str] = []
    trigs = find_named(entities, "bridge_exit_trig")
    cmds = find_named(entities, "bridge_exit_cmd")
    checks["exit_trigger_exists_once"] = len(trigs) == 1 and trigs[0]["keys"].get("classname", "").lower() == "trigger_multiple"
    checks["exit_trigger_initially_enabled"] = bool(trigs) and not is_disabled(trigs[0])
    checks["exit_cmd_exists_once"] = len(cmds) == 1 and cmds[0]["keys"].get("classname", "").lower() == "point_servercommand"
    outs = edge_match(edges, "bridge_exit_trig", "OnStartTouch", "bridge_exit_cmd", "Command")
    actual = None
    for e in outs:
        mm = CHANGELEVEL_RE.match(e["params"].strip())
        if mm:
            actual = mm.group(1)
            break
    checks["trigger_to_cmd_changelevel"] = bool(actual)
    exp = expected_next(t, m)
    checks["changelevel_target_matches_campaign_order"] = actual == exp
    fails = [k for k, v in checks.items() if not v]
    return {
        "status": "PASS" if not fails else "FAIL",
        "mechanism": "bridge_exit",
        "expected_next": exp,
        "actual_next": actual,
        "checks": checks,
        "fail_reasons": fails,
        "notes": notes,
    }


def audit_one(t: str, m: str) -> dict:
    """审计单张最终图：解析 VMF、识别终局形态、返回结构化台账条目。"""
    vmf, bsp, nav, _assets = r631.map_paths(t, m)
    if not vmf.is_file():
        return {"type": t, "map": m, "status": "FAIL", "mechanism": "missing_vmf", "fail_reasons": ["vmf_missing"],
                "vmf": str(vmf), "notes": []}
    txt = vmf.read_text(encoding="utf-8-sig", errors="replace")
    entities = parse_entities(txt)
    edges = build_edges(entities)
    names = {e["keys"].get("targetname", "").lower() for e in entities if e["keys"].get("targetname")}
    if "finalerelay" in names or "finaletrigger" in names:
        res = audit_relay(m, entities, edges)
    elif "finale_end_trigger" in names:
        res = audit_changelevel_trigger(m, t, entities, edges)
    elif "maze_exit_trigger" in names:
        res = audit_maze_exit(m, t, entities, edges)
    elif "bridge_exit_trig" in names:
        res = audit_bridge_exit(m, t, entities, edges)
    else:
        res = {"status": "FAIL", "mechanism": "unrecognized", "checks": {}, "fail_reasons": ["unrecognized_end_mechanism"], "notes": []}
    # 汇总该图终局相关实体快照（含 StartDisabled 原始值），作为台账证据
    related = []
    for e in entities:
        k = e["keys"]
        cn = k.get("classname", "")
        tn = k.get("targetname", "")
        if re.search(r'finale|truckcheck|truckpath|maze_exit|maze_gate_unlock|bridge_exit', cn, re.I) or re.search(r'finale|truckcheck|truckpath|maze_exit|maze_gate_unlock|bridge_exit', tn, re.I):
            related.append({
                "classname": cn,
                "targetname": tn,
                "startdisabled": k.get("startdisabled"),
                "outputs": [split_output_value(raw) | {"output": on} for on, raw in e["outputs"]],
            })
    return {
        "type": t,
        "map": m,
        "status": res["status"],
        "mechanism": res["mechanism"],
        "expected_next": res.get("expected_next"),
        "actual_next": res.get("actual_next"),
        "checks": res["checks"],
        "fail_reasons": res["fail_reasons"],
        "notes": res["notes"],
        "vmf_path": str(vmf),
        "vmf_bytes": vmf.stat().st_size,
        "vmf_sha256": sha256_file(vmf),
        "entity_count": len(entities),
        "edge_count": len(edges),
        "related_entities": related,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=r"D:\L4D2_Work\repo\reports\r633_finale_relay_audit.json")
    args = ap.parse_args()
    rows = []
    for t, cfg in r631.TYPES.items():
        for m in cfg["maps"]:
            rows.append(audit_one(t, m))
    fail = [r for r in rows if r["status"] != "PASS"]
    by_mech: dict[str, dict[str, int]] = {}
    for r in rows:
        d = by_mech.setdefault(r["mechanism"], {"total": 0, "pass": 0, "fail": 0})
        d["total"] += 1
        d["pass" if r["status"] == "PASS" else "fail"] += 1
    payload = {
        "audit": "R633 finale relay / end-chain static audit",
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "source": "r631_pack_final_campaigns.map_paths() 指向的最终交付 VMF（只读）",
        "summary": {
            "total": len(rows),
            "pass": len(rows) - len(fail),
            "fail": len(fail),
            "affected": [r["map"] for r in fail],
            "by_mechanism": by_mech,
            "all_pass": not fail,
        },
        "rows": rows,
    }
    outp = Path(args.json)
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print("R633_AUDIT total=%d pass=%d fail=%d" % (len(rows), len(rows) - len(fail), len(fail)))
    for r in rows:
        extra = ""
        if r["status"] != "PASS":
            extra = " reasons=" + ",".join(r["fail_reasons"])
        print("  %-9s %-9s %-22s %s%s" % (r["type"], r["map"], r["mechanism"], r["status"], extra))
    print("affected=" + (",".join(payload["summary"]["affected"]) or "none"))
    return 0 if not fail else 1


if __name__ == "__main__":
    raise SystemExit(main())