# -*- coding: utf-8 -*-
"""逐块甄别：三处新插刷里到底哪一块把世界包围盒顶成 ±99999。
做法：每次只保留一块刷，其余两块剔除，各自 vbsp 一次，再读 model0 mins/maxs。
"""
import subprocess, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r521_c32_noins import drop_solid, SRC

GAME = r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
WORK = r'D:\L4D2_Work\_r517\_runs\r521_nav'
CASES = {
    'only_s2': (12808, (12815, 12822)),  # 只留 S2_step
    'only_s1': (12815, (12808, 12822)),  # 只留 S1_platform
    'only_s3': (12822, (12808, 12815)),  # 只留 S3_tread
}


def bbox(bsp_path):
    """读 model0 包围盒（6 个 float 在 MODELS 段前 24 字节）"""
    import srctools.bsp as B, numpy as np
    b = B.BSP(bsp_path); b.read()
    LM = b.lumps[B.BSP_LUMPS.MODELS].data
    mn = np.frombuffer(LM[:12], '<f4').round(1)
    mx = np.frombuffer(LM[12:24], '<f4').round(1)
    return list(mn), list(mx)


def main():
    base = open(SRC, encoding='utf-8', errors='replace').read()
    for tag, (keep, drop) in CASES.items():
        txt = base
        for b in drop:
            txt, ok = drop_solid(txt, b)
            if not ok:
                print(tag, '剔除失败', b); return
        p = os.path.join(WORK, 'exp_%s.vmf' % tag)
        open(p, 'w', encoding='utf-8').write(txt)
        r = subprocess.run([os.path.join(GAME, 'bin', 'vbsp.exe'), '-game', GAME, p],
                           capture_output=True, text=True, errors='replace')
        bsp = p[:-4] + '.bsp'
        warn = [l for l in r.stdout.splitlines() if 'no visible sides' in l or 'Brush 128' in l]
        mn, mx = bbox(bsp)
        broken = any(v > 16384 or v < -16384 for v in mn + mx)
        print('%s rc=%d 越界=%s min=%s max=%s' % (tag, r.returncode, broken, mn, mx))
        for w in warn[:3]:
            print('   告警:', w.strip())


if __name__ == '__main__':
    main()
