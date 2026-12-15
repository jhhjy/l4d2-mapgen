# -*- coding: utf-8 -*-
"""校验：同一套覆盖度量用在 pin8（未补灯）上能不能把那 15 张黑帧的区域标出来。
如果 pin8 的 uncovered 很大、pin9 为 0，说明这个度量对已知坏态是敏感的（不是自证式指标）。
"""
import importlib.util
import sys

spec = importlib.util.spec_from_file_location("m9", r"D:\L4D2_Work\repo\tool\lightprobe\make_pin9_lightcoverage.py")
m9 = importlib.util.module_from_spec(spec)
sys.argv = ["x"]
spec.loader.exec_module(m9)

buf = open(m9.SRC, "rb").read()
solids = m9.parse_solids(buf)
lights = m9.parse_lights(buf)
road = m9.slabs(solids, m9.ROAD_MATS)
walk = m9.slabs(solids, m9.WALK_MATS)
samples = m9.grid_samples(walk, 400.0)
cov = m9.coverage(samples, lights)
print("pin8 基座（200 盏灯，未补）")
print("  采样点 %d  p50=%.1f p95=%.1f max=%.1f uncovered_600u=%d"
      % (cov["samples"], cov["dist_p50"], cov["dist_p95"], cov["dist_max"], cov["uncovered_600u"]))
print("  未覆盖点分布（前 15）：")
for s in cov["uncovered"][:15]:
    print("    (%7.0f, %7.0f, %5.0f)" % s)
if cov["uncovered"]:
    xs = [s[0] for s in cov["uncovered"]]
    ys = [s[1] for s in cov["uncovered"]]
    print("  未覆盖点 x 范围 %.0f..%.0f，y 范围 %.0f..%.0f" % (min(xs), max(xs), min(ys), max(ys)))