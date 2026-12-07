# -*- coding: utf-8 -*-
"""R465 门面判定自测（回归资产，可随时重跑，约 10 秒）。

锁死三条行为，防止以后有人把「猜门面」偷偷放回来：
  1. 不传 --door-side（auto）→ 必须拒绝（exit≠0，且不产出文件）；
  2. --door-side +x（coord2map 构造不变量对应侧）→ 必须成功，且已固化图应为幂等 Δ+0；
  3. --door-side 指向「没有可站立地面」的一侧 → 必须拒绝（那是把门开到空气里）。

用法：
  python tool\\r465_door_selftest.py
退出码 0 = 三条全过；1 = 有失败（打印失败原因）。
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

PY = sys.executable
WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FIXER = WS / "tool" / "r458_elevator_fixer.py"

C2 = Path(r"D:\L4D2_Work\ALL15_gen\wheat\all15_wheat_r425w_c2.vmf")            # 四向全 12u（平票）
C3 = Path(r"D:\L4D2_Work\R463_gen\backup\all15_wheat_r463c_c3.orig.vmf")       # -y 侧 floor=0

results = []


def run(src: Path, args, tag: str):
    """跑一次固化器，返回 (退出码, 输出文件是否存在, 输出字节数, 报告 dict|None)。"""
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        work = td / "in.vmf"
        work.write_bytes(src.read_bytes())
        out = td / "out.vmf"
        rep = td / "rep.json"
        cmd = [PY, str(FIXER), str(work), "--apply", "--out", str(out), "--report", str(rep)] + args
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        rpt = json.loads(rep.read_text(encoding="utf-8")) if rep.exists() else None
        return p.returncode, out.exists(), (out.stat().st_size if out.exists() else 0), rpt, p.stdout + p.stderr


def check(name: str, cond: bool, detail: str):
    results.append((name, cond, detail))
    print(("  [PASS] " if cond else "  [FAIL] ") + name + " :: " + detail)


print("=" * 74)
print("用例1：不传 --door-side（auto）必须被拒绝")
code, exists, size, rpt, log = run(C2, [], "auto")
check("auto 拒绝", code != 0 and not exists, f"exit={code} 产物存在={exists}")

print("用例2：--door-side +x 必须成功；已固化图应幂等 Δ+0")
code, exists, size, rpt, log = run(C2, ["--door-side", "+x"], "plusx")
same = exists and size == C2.stat().st_size
src_kind = None
if rpt:
    src_kind = rpt.get("elevators", [{}])[0].get("door_side_source")
check("+x 成功", code == 0 and exists, f"exit={code} 产物存在={exists} 字节={size}")
check("+x 幂等 Δ+0", same, f"输出 {size:,} B / 输入 {C2.stat().st_size:,} B")
check("+x 报告标记 explicit", src_kind == "explicit", f"door_side_source={src_kind}")

print("用例3：--door-side 指向 floor=0 的一侧必须被拒绝")
code, exists, size, rpt, log = run(C3, ["--door-side", "-y"], "minusy")
check("-y（无地面）拒绝", code != 0 and not exists, f"exit={code} 产物存在={exists}")

print("=" * 74)
bad = [r for r in results if not r[1]]
print(f"合计 {len(results)} 项，通过 {len(results) - len(bad)}，失败 {len(bad)}")
sys.exit(1 if bad else 0)
