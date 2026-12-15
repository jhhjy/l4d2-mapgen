# -*- coding: utf-8 -*-
"""自证：pin2 = pin 减去那 13 块 tile/yellow02 薄板，其余字节零改动。
用法: python tool/lightprobe/_r541_pin2_verify.py
"""
import hashlib
import re

PIN = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin\golden_medium_wall_pin.vmf"
PIN2 = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin2\golden_medium_wall_pin2.vmf"

BLOCK_RE = re.compile(rb'(?m)^(world|entity)\s*\r?\n[ \t]*\{')
SOLID_RE = re.compile(rb'(?m)^[ \t]*solid[ \t]*\r?\n[ \t]*\{')
MAT_RE = re.compile(rb'"material"\s+"([^"]*)"')


def match_brace(buf, start):
    lvl = 0
    i = start
    while i < len(buf):
        c = buf[i:i + 1]
        if c == b"{":
            lvl += 1
        elif c == b"}":
            lvl -= 1
            if lvl == 0:
                return i
        i += 1
    raise RuntimeError("花括号不配对")


pin = open(PIN, "rb").read()
pin2 = open(PIN2, "rb").read()

spans = []
for m in BLOCK_RE.finditer(pin):
    lb = pin.index(b"{", m.start())
    rb = match_brace(pin, lb)
    pos = lb
    while True:
        sm = SOLID_RE.search(pin, pos, rb)
        if not sm:
            break
        slb = pin.index(b"{", sm.start())
        srb = match_brace(pin, slb)
        mats = MAT_RE.findall(pin[slb:srb + 1])
        if mats and all(x == b"tile/yellow02" for x in mats):
            spans.append((sm.start(), srb + 1))
        pos = srb + 1

rebuilt = pin
for a, b in sorted(spans, reverse=True):
    rebuilt = rebuilt[:a] + rebuilt[b:]

print("pin  %d B  sha256=%s" % (len(pin), hashlib.sha256(pin).hexdigest()[:24]))
print("pin2 %d B  sha256=%s" % (len(pin2), hashlib.sha256(pin2).hexdigest()[:24]))
print("删除段数=%d  重建==pin2: %s" % (len(spans), hashlib.sha256(rebuilt).hexdigest() == hashlib.sha256(pin2).hexdigest()))

keys = [b'"_light"', b'"_lightHDR"', b'"_ambient"', b'"_ambientHDR"',
        b'SetAutoExposureMin,1,0,-1', b'SetAutoExposureMax,1,0,-1',
        b'SetTonemapRate,0.25,0,-1', b'fogstart', b'fogend', b'255 222 170 450',
        b'130 140 155 76', b'tile/yellow02']
print("\n关键参数计数（pin / pin2）")
ok = True
for k in keys:
    a, b = pin.count(k), pin2.count(k)
    flag = "" if (a == b or k == b"tile/yellow02") else "  <== 不一致！"
    if a != b and k != b"tile/yellow02":
        ok = False
    print("  %-28s %6d / %-6d%s" % (k.decode(), a, b, flag))
print("\n除招牌材质外其余关键参数完全一致:", ok)