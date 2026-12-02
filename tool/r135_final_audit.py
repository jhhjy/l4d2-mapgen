# -*- coding: utf-8 -*-
"""R135：wheat_c2 湿土路材质最终审计。"""
import hashlib
import json
import re
import struct
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BSP = MAPS / "campaign" / "wheat_c2.bsp"
PACK = MAPS / "wheat_campaign.vpk"
VMT = MAPS / "r135_vmt" / "wheat_r0ad.vmt"
BACKUP = MAPS / "r135_wheat_c2_wet_road_baseline_20261128-2115"
CONSOLE = GAME / "console.log"
CONSOLE_SNAP = ROOT / "reports" / "r135_wheat_c2_final_console.log"
OUT = ROOT / "reports" / "r135_wheat_c2_final_audit.json"
LH, ENT, PAK = 12, 0, 40
CHECKS = []


def sha(path):
    """SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data):
    """摘要前 16 位。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def check(name, ok, detail=""):
    """记录检查项。"""
    CHECKS.append({"name": name, "pass": bool(ok), "detail": str(detail)})


def header(raw):
    """64 lump 目录。"""
    return [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]


def main():
    """校验 BSP 等长替换、VPK 新增 VMT 与控制台。"""
    before = (BACKUP / "wheat_c2.bsp").read_bytes()
    after = BSP.read_bytes()
    hb, ha = header(before), header(after)
    old_name = b"coord2map/wheat_road"
    new_name = b"coord2map/wheat_r0ad"

    check("基线 BSP 15,201,052 B", len(before) == 15_201_052, len(before))
    check("基线 SHA D7905751...", sha(BACKUP / "wheat_c2.bsp") == "D7905751B2EE93DB96C9F7FEDBE1B4751DFA42403D012F34B69727F04ADFFE63")
    check("新 BSP 大小不变", len(after) == len(before), len(after))
    check("BSP SHA 9FEB6A60...", sha(BSP) == "9FEB6A60DDB24DC87C84669E68FE0D1CFDAFE6FF0BA1DA102FBB66A3E06357FB")
    check("64 lump 目录 offset/length 全不变", hb == ha)

    changed_lumps = []
    for i in range(64):
        if before[hb[i][0]:hb[i][0] + hb[i][1]] != after[ha[i][0]:ha[i][0] + ha[i][1]]:
            changed_lumps.append(i)
    check("只有 stringtable(lump 43) 变化", changed_lumps == [43], changed_lumps)
    check("旧材质名已完全消失", after.count(old_name) == 0, after.count(old_name))
    check("新材质名出现一次", after.count(new_name) == 1, after.count(new_name))
    st = after[ha[43][0]:ha[43][0] + ha[43][1]]
    check("stringtable 中确有 wheat_r0ad", b"coord2map/wheat_r0ad" in st)
    check("PAK 未变化", before[hb[PAK][0]:hb[PAK][0] + hb[PAK][1]] == after[ha[PAK][0]:ha[PAK][0] + ha[PAK][1]])
    check("ENT 未变化", before[hb[ENT][0]:hb[ENT][0] + hb[ENT][1]] == after[ha[ENT][0]:ha[ENT][0] + ha[ENT][1]])

    vmt = VMT.read_text(encoding="utf-8")
    check("VMT 引用原土路底图", '"$basetexture" "coord2map/wheat_road"' in vmt)
    check("VMT 有 phong", '"$phong" "1"' in vmt)
    check("VMT 有压暗 color2", '"$color2" "[0.72 0.70 0.66]"' in vmt)

    final = VPK(PACK)
    baseline = VPK(BACKUP / "wheat_campaign.vpk")
    names = sorted(final.filenames())
    base_names = sorted(baseline.filenames())
    changed = [n for n in names if n not in base_names or digest(final[n].read()) != digest(baseline[n].read())]
    check("VPK 条目 202", len(names) == 202, len(names))
    check("相对基线只改 BSP + VMT", changed == ["maps/wheat_c2.bsp", "materials/coord2map/wheat_r0ad.vmt"], changed)
    check("包内 BSP 与磁盘一致", digest(final["maps/wheat_c2.bsp"].read()) == digest(after))
    check("包内 VMT 与磁盘一致", digest(final["materials/coord2map/wheat_r0ad.vmt"].read()) == digest(VMT.read_bytes()))
    check("VPK 大小 111,394,672 B", PACK.stat().st_size == 111_394_672, PACK.stat().st_size)
    check("VPK SHA A7EFCBE6...", sha(PACK) == "A7EFCBE660B2506707EA4DDCC3B574E0FAE7E3BD63E77D865EFE4A2827CB4E47")
    check("游戏包与项目包一致", sha(PACK) == sha(GAME / "addons" / "wheat_campaign.vpk"))
    check("游戏 loose BSP 与项目一致", sha(BSP) == sha(GAME / "maps" / "wheat_c2.bsp"))

    text = CONSOLE.read_text(encoding="utf-8", errors="replace")
    starts = [m.start() for m in re.finditer(r"(?m)^Host_NewGame", text)]
    tail = text[starts[-1]:] if starts else text[-120_000:]
    CONSOLE_SNAP.write_text(tail, encoding="utf-8")
    bad = [p for p in ("Engine Error", "CModelLoader", "NULL model", "not precached", "MapEntity", "material not found", "Model load failed") if p.lower() in tail.lower()]
    check("地图加载无模型/材质错误", not bad, bad)
    check("有天气日志", "[r88 weather]" in tail)
    check("有 insecure/Steam 弹窗记录（非材质错误）", "insecure" in tail.lower() or "No Steam logon" in tail)

    result = {
        "round": "R135",
        "map": "wheat_c2",
        "change": "wet dirt road material",
        "bsp": {"bytes": len(after), "sha256": sha(BSP), "baseline_sha256": sha(BACKUP / "wheat_c2.bsp")},
        "vmt": {"path": str(VMT), "bytes": VMT.stat().st_size, "sha256": sha(VMT)},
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
