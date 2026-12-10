# =============================================================================
# r508_vbsp_trial.py —— 带超时的 vbsp 反复试验器（判断崩溃是否确定性）
#
# 背景：同一份 metro c2 VMF，一次 0xC0000005 崩溃 + 一次成功出 BSP，
#       需要判定到底是内容问题还是 32 位 vbsp 在堆压力下的不稳定。
# 用法：py -3 tool\r508_vbsp_trial.py <x.vmf> [--n 3] [--timeout 120]
# =============================================================================
import os
import shutil
import subprocess
import sys
import time

GAME = r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
VBSP = os.path.join(GAME, 'bin', 'vbsp.exe')


def main():
    path = sys.argv[1]
    n = int(sys.argv[sys.argv.index('--n') + 1]) if '--n' in sys.argv else 3
    timeout = int(sys.argv[sys.argv.index('--timeout') + 1]) if '--timeout' in sys.argv else 120
    tag = os.path.splitext(os.path.basename(path))[0]

    for i in range(1, n + 1):
        bsp = os.path.splitext(path)[0] + '.bsp'
        prt = os.path.splitext(path)[0] + '.prt'
        for q in (bsp, prt):
            if os.path.exists(q):
                os.remove(q)
        t0 = time.time()
        try:
            r = subprocess.run([VBSP, '-game', os.path.join(GAME, 'left4dead2'), path],
                               capture_output=True, text=True, errors='replace', timeout=timeout)
            code = r.returncode
            out = (r.stdout or '') + (r.stderr or '')
            unb = 'unbounded volume' in out
            heap = 'small block heap' in out
            note = f'exit={code} unbounded={unb} heap={heap}'
        except subprocess.TimeoutExpired:
            note = f'超时 {timeout}s（判定为卡死）'
        dt = time.time() - t0
        size = os.path.getsize(bsp) if os.path.exists(bsp) else 0
        print(f'[{tag}] 第 {i} 次 {dt:6.2f}s  {note}  bsp={size:,}')


if __name__ == '__main__':
    main()
