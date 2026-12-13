"""R517 光影审计（验收①）：15 图的 env_sun 是否存在、方向是否与 light_environment 一致。

判据（用户口径）：
  - 15/15 图 env_sun 必须存在
  - env_sun 朝向与 light_environment 的夹角 ≤ 5°
    （夹角按两者"指向太阳的射线方向"算，pitch 为仰角、angles/angle 的 yaw 为水平朝向）

同时把两种写法都认：
  - env_sun 用 "angle"（单个 yaw 值，Source 的 env_sun 实际读这个）
  - env_sun 用 "angles"（三值，Hammer 里也能塞进去）
只写 angle/不写 angles 时，若 angles 缺失，按 angle 取值。

用法：
  py -3 tool\r517_light_audit.py [--dir D:\L4D2_Work\_r511\build_final] [--json 输出路径]
退出码：全部达标 0，否则 1。
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

# 从 VMF 里抠出某个 classname 的实体块，返回其键值字典
def ent_blocks(text, classname):
    out = []
    for m in re.finditer(r'entity\s*\{', text):
        start = m.start()
        # 括号配平，取整块
        depth = 0
        i = m.end() - 1
        while i < len(text):
            if text[i] == '{':
                depth += 1
            elif text[i] == '}':
                depth -= 1
                if depth == 0:
                    break
            i += 1
        block = text[start:i + 1]
        if re.search(rf'"classname"\s+"{re.escape(classname)}"', block):
            kv = {}
            for k, v in re.findall(r'"([A-Za-z0-9_]+)"\s+"([^"]*)"', block):
                kv.setdefault(k, v)
            out.append(kv)
    return out


def vec_from_pitch_yaw(pitch_deg, yaw_deg):
    """把 pitch（仰角，正数朝上）/ yaw 换成单位方向向量（指向太阳）。"""
    p = math.radians(pitch_deg)
    y = math.radians(yaw_deg)
    return (math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p))


def angle_between(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 180.0
    cosv = max(-1.0, min(1.0, dot / (na * nb)))
    return math.degrees(math.acos(cosv))


def parse_yaw(kv):
    """env_sun 的 yaw：优先 angle（单值），其次 angles（取第二分量）。"""
    if "angle" in kv:
        try:
            return float(kv["angle"])
        except ValueError:
            pass
    if "angles" in kv:
        parts = kv["angles"].split()
        if len(parts) >= 2:
            return float(parts[1])
    return 0.0


def audit_one(path: Path):
    text = path.read_text(encoding="utf-8", errors="replace")
    lights = ent_blocks(text, "light_environment")
    suns = ent_blocks(text, "env_sun")
    rec = {"vmf": path.name, "campaign": path.parent.name,
           "has_le": bool(lights), "env_sun": len(suns)}
    if not lights:
        rec.update(status="FAIL", note="没有 light_environment")
        return rec
    le = lights[0]
    le_pitch = float(le.get("pitch", "-30"))
    le_yaw = parse_yaw({"angles": le.get("angles", "0 0 0")}) if "angles" in le else 0.0
    rec["le"] = {"pitch": le_pitch, "yaw": le_yaw}
    if not suns:
        rec.update(status="FAIL", note="缺 env_sun")
        return rec
    sun = suns[0]
    s_pitch = float(sun.get("pitch", le_pitch))
    s_yaw = parse_yaw(sun)
    rec["sun"] = {"pitch": s_pitch, "yaw": s_yaw}
    # light_environment 与 env_sun 的 pitch/angle 约定是同一套：数值相同即同向。
    # （L4D2 里 env_sun 的 pitch 习惯也写负值，别自己再翻一次符号——第一版就是翻了符号，
    #   把 island 这种本来就对齐的图误判成 60° 偏差。）
    d_le = vec_from_pitch_yaw(le_pitch, le_yaw)
    d_sun = vec_from_pitch_yaw(s_pitch, s_yaw)
    rec["delta_deg"] = round(angle_between(d_le, d_sun), 2)
    rec["status"] = "PASS" if rec["delta_deg"] <= 5.0 else "FAIL"
    if rec["status"] == "FAIL":
        rec["note"] = "方向夹角超过 5°"
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=r"D:\L4D2_Work\_r511\build_final")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    files = sorted(Path(a.dir).rglob("*.vmf"))
    if not files:
        print(f"FAIL 目录下没有 VMF：{a.dir}")
        return 1
    recs = [audit_one(p) for p in files]
    print(f"{'图':34s} {'env_sun':>7s} {'LE pitch/yaw':>16s} {'SUN pitch/yaw':>16s} {'夹角':>7s}  结论")
    bad = []
    for r in recs:
        le = r.get("le", {})
        sun = r.get("sun", {})
        le_s = f"{le.get('pitch','-'):>7}/{le.get('yaw','-'):>7}" if le else "        -"
        sun_s = f"{sun.get('pitch','-'):>7}/{sun.get('yaw','-'):>7}" if sun else "        -"
        d = r.get("delta_deg", "-")
        print(f"{(r['campaign'] + '/' + r['vmf']):34s} {r['env_sun']:>7d} {le_s:>16s} {sun_s:>16s} {str(d):>7s}  {r['status']}"
              + ("" if r["status"] == "PASS" else f"  ← {r.get('note','')}"))
        if r["status"] != "PASS":
            bad.append(r)
    print(f"\n合计 {len(recs)} 图，PASS {len(recs) - len(bad)}，FAIL {len(bad)}")
    if a.json:
        Path(a.json).write_text(json.dumps(recs, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"JSON={a.json}")
    print("LIGHT_AUDIT " + ("consistent=True" if not bad else "consistent=False"))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
