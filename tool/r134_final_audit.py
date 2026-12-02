# -*- coding: utf-8 -*-
"""R134：wheat_c1 出生土屋暖色顶灯最终审计。"""
import hashlib
import json
import re
import struct
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BSP = MAPS / "campaign" / "wheat_c1.bsp"
PACK = MAPS / "wheat_campaign.vpk"
BACKUP = MAPS / "r134_wheat_c1_spawnlight_20261128-2102"
CONSOLE = GAME / "console.log"
CONSOLE_SNAP = ROOT / "reports" / "r134_wheat_c1_final_console.log"
OUT = ROOT / "reports" / "r134_wheat_c1_final_audit.json"
LH, ENT, PAK = 12, 0, 40
CHECKS = []


def sha(path):
    """SHA256 大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def check(name, ok, detail=""):
    """记录一项审计。"""
    CHECKS.append({"name": name, "pass": bool(ok), "detail": str(detail)})


def header(raw):
    """取 64 lump 目录。"""
    return [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]


def payload(raw, lump):
    """取 lump 数据。"""
    return raw[lump[0]:lump[0] + lump[1]]


def main():
    """校验 BSP、VPK、游戏同步与本地图加载日志。"""
    before = (BACKUP / "wheat_c1.bsp").read_bytes()
    after = BSP.read_bytes()
    hb, ha = header(before), header(after)
    ent_old, pak_old = hb[ENT], hb[PAK]
    ent_new, pak_new = ha[ENT], ha[PAK]
    # 旧 ENT 留在 1036 作为孤立数据；新 ENT 插在旧 PAK 前，整段 PAK 后移新 ENT 长度。
    new_ent_len = ent_new[1]

    check("基线 BSP 15,016,700 B", len(before) == 15_016_700, len(before))
    check("基线 SHA 为 D6BE7F3B...", sha(BACKUP / "wheat_c1.bsp") == "D6BE7F3B57C24C7DFFA154D4A1414903EDE06D2315BBA5A6687D2B80769E4C4F")
    check("新 BSP 大小 +233,804 B", len(after) == 15_250_504, len(after))
    check("文件增长量等于新 ENT 长度", len(after) - len(before) == new_ent_len, len(after) - len(before))
    check("ENT 插入到旧 PAK 位置", ent_new[0] == pak_old[0], (ent_new[0], pak_old[0]))
    check("PAK 后移新 ENT 长度", pak_new[0] == pak_old[0] + new_ent_len, (pak_new[0], new_ent_len))
    check("新 ENT 长度 233,804 B", new_ent_len == 233_804, new_ent_len)

    # 非 ENT lump 的载荷必须逐字节保持一致；offset >= 旧 PAK 的全部后移新 ENT 长度。
    lump_ok, offset_ok = True, True
    for i in range(64):
        if i == ENT:
            continue
        if hb[i][0] >= pak_old[0] and hb[i][1]:
            expect = hb[i][0] + new_ent_len
        else:
            expect = hb[i][0]
        if ha[i][0] != expect:
            offset_ok = False
        if payload(before, hb[i]) != payload(after, ha[i]):
            lump_ok = False
    check("其余 63 个 lump 载荷不变", lump_ok)
    check("其余 63 个 lump offset 后移规则正确", offset_ok)
    check("PAK 载荷不变", payload(before, pak_old) == payload(after, pak_new))

    ent_text = payload(after, ent_new).decode("utf-8", errors="replace")
    check("实体块有 prop_dynamic", '"classname" "prop_dynamic"' in ent_text)
    check("实体块有 light_dynamic", '"classname" "light_dynamic"' in ent_text)
    check("灯具目标名存在", '"targetname" "r134_spawn_ceiling_lamp"' in ent_text)
    check("暖灯目标名存在", '"targetname" "r134_spawn_warm_light"' in ent_text)
    check("天花板灯模型存在", '"model" "models/props_urban/ceiling_light001.mdl"' in ent_text)
    check("灯位置 z=690", '"origin" "-7146.49 -7061.85 690.00"' in ent_text)
    check("暖色 255 205 150", '"_light" "255 205 150 255"' in ent_text)
    check("亮度 3 / 距离 430", '"brightness" "3"' in ent_text and '"distance" "430"' in ent_text)
    check("实体块花括号平衡", ent_text.count("{") == ent_text.count("}"), (ent_text.count("{"), ent_text.count("}")))

    # VPK 只允许 maps/wheat_c1.bsp 相对原包变化。
    final = VPK(PACK)
    orig = VPK(BACKUP / "wheat_campaign.vpk")
    names = sorted(final.filenames())
    orig_names = sorted(orig.filenames())
    changed = []
    for n in names:
        if n not in orig_names or hashlib.sha256(final[n].read()).digest() != hashlib.sha256(orig[n].read()).digest():
            changed.append(n)
    check("VPK 条目 201", len(names) == 201, len(names))
    check("相对原包只改 c1", changed == ["maps/wheat_c1.bsp"], changed)
    check("包内 BSP 与磁盘一致", hashlib.sha256(final["maps/wheat_c1.bsp"].read()).digest() == hashlib.sha256(after).digest())
    check("游戏包与项目包一致", sha(PACK) == sha(GAME / "addons" / "wheat_campaign.vpk"))
    check("游戏 loose BSP 与项目一致", sha(BSP) == sha(GAME / "maps" / "wheat_c1.bsp"))
    check("VPK 大小 111,394,337 B", PACK.stat().st_size == 111_394_337, PACK.stat().st_size)
    check("VPK SHA 72218FD6...", sha(PACK) == "72218FD630E7DF909DFE3EAC97D23A7C832CDAA244CE85FAC3EEA38D780CE4A3")

    # 控制台：只扫描最后一次 Spawn Server 之后；Steam 掉线单独记录。
    text = CONSOLE.read_text(encoding="utf-8", errors="replace")
    starts = [m.start() for m in re.finditer(r"(?m)^Spawn Server", text)]
    tail = text[starts[-1]:] if starts else text[-120_000:]
    CONSOLE_SNAP.write_text(tail, encoding="utf-8")
    bad_patterns = ["Engine Error", "CModelLoader", "NULL model", "not precached", "MapEntity", "material not found", "Model load failed", "prop_dynamic:  no model"]
    bad = [p for p in bad_patterns if p.lower() in tail.lower()]
    check("本地图加载无模型/材质/MapEntity 错误", not bad, bad)
    check("本地图加载有天气日志", "[r88 weather]" in tail or "[r88 storm]" in tail)
    check("Steam 掉线记录存在（非地图错误）", "No Steam logon" in tail, "Steam 运行时掉线")

    result = {
        "round": "R134",
        "map": "wheat_c1",
        "change": "spawn room warm ceiling work light",
        "bsp": {"bytes": len(after), "sha256": sha(BSP), "baseline_sha256": sha(BACKUP / "wheat_c1.bsp")},
        "vpk": {"entries": len(names), "bytes": PACK.stat().st_size, "sha256": sha(PACK), "changed": changed},
        "checks": CHECKS,
        "passed": sum(1 for c in CHECKS if c["pass"]),
        "total": len(CHECKS),
        "all_pass": all(c["pass"] for c in CHECKS),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{result['passed']}/{result['total']} all_pass={result['all_pass']}")
    print(json.dumps(result["bsp"], ensure_ascii=False))
    print(json.dumps(result["vpk"], ensure_ascii=False))
    if not result["all_pass"]:
        for c in CHECKS:
            if not c["pass"]:
                print("FAIL", c)
    return 0 if result["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
