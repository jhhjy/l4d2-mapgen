# -*- coding: utf-8 -*-
# R426：给探针加 --levels 参数（metro 等类型需要按实测改档位），默认沿用 R424 五档。
import io, os
p = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\r424_tone_probe.py'
with open(p, 'rb') as f:
    t = f.read().decode('utf-8')

old_arg = '    ap.add_argument("--wait", type=float, default=24.0, help="进图后稳定等待秒数（与 smoke 一致）")\n'
new_arg = ('    ap.add_argument("--wait", type=float, default=24.0, help="进图后稳定等待秒数（与 smoke 一致）")\n'
           '    ap.add_argument("--levels", default="0.75,0.65,0.55,0.45",\n'
           '                    help="逗号分隔的 SetAutoExposureMin 档位，默认 R424 五档（不含 w0 默认帧）")\n')
assert t.count(old_arg) == 1, t.count(old_arg)
t = t.replace(old_arg, new_arg)

old_seq = '''    seq = [
        ("w0_default", []),
        ("w1_min075", ["ent_fire tonemap_global SetAutoExposureMin 0.75"]),
        ("w2_min065", ["ent_fire tonemap_global SetAutoExposureMin 0.65"]),
        ("w3_min055", ["ent_fire tonemap_global SetAutoExposureMin 0.55"]),
        ("w4_min045", ["ent_fire tonemap_global SetAutoExposureMin 0.45"]),
    ]
'''
new_seq = '''    # 档位由 --levels 给出；w0 永远是未改动的默认帧（基线）
    levels = [x.strip() for x in args.levels.split(",") if x.strip()]
    seq = [("w0_default", [])]
    for i, lv in enumerate(levels, start=1):
        nm = "min" + lv.replace(".", "")
        seq.append((f"w{i}_{nm}", [f"ent_fire tonemap_global SetAutoExposureMin {lv}"]))
'''
assert t.count(old_seq) == 1, t.count(old_seq)
t = t.replace(old_seq, new_seq)

with open(p, 'wb') as f:
    f.write(t.encode('utf-8'))
print('POST_BYTES=', os.path.getsize(p))
