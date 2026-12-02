# 连续抓两张游戏窗口截图，用于对比 BOT 是否真的在移动。
# 复用 r144_launch_capture 里已验证过的 find_window / screenshot，避免重复造轮子。
# 用法：python r287_bot_pair.py <第一张路径> <第二张路径> [间隔秒数]
import sys
import time
from pathlib import Path

# 把 tool 目录加进搜索路径，直接复用上轮验证过的窗口查找与截图函数
sys.path.insert(0, str(Path(__file__).resolve().parent))
import r144_launch_capture as cap  # noqa: E402

hwnd = cap.find_window()
if not hwnd:
    print("NO_GAME_WINDOW")
    raise SystemExit(2)

out_a = Path(sys.argv[1])
out_b = Path(sys.argv[2])
gap = float(sys.argv[3]) if len(sys.argv) > 3 else 12.0

size_a = cap.screenshot(hwnd, out_a)
print(f"SAVED_A {out_a} {size_a[0]}x{size_a[1]}")
time.sleep(gap)
size_b = cap.screenshot(hwnd, out_b)
print(f"SAVED_B {out_b} {size_b[0]}x{size_b[1]}")
print(f"GAP_SECONDS={gap}")
