# 麦田 c2 室外取景图：复用旧 view 图的相机位置，换成新的暖黄昏光照。
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
src = ROOT / "maps" / "campaign" / "wheat_c2.vmf"
dst = ROOT / "maps" / "campaign" / "wheat_c2_color_test.vmf"

text = src.read_text(errors="ignore")
# 找到第一个 info_player_start 的 origin 行
anchor = '"classname" "info_player_start"'
idx = text.find(anchor)
if idx < 0:
    raise SystemExit("no player start")
line_end = text.find("\n", idx)
next_line_start = line_end + 1
origin_end = text.find("\n", next_line_start)
# 下一行应为 origin
origin_line = text[next_line_start:origin_end]
if '"origin"' not in origin_line:
    raise SystemExit(f"unexpected line: {origin_line}")
text = text[:next_line_start] + '\t"origin" "6200 6200 551"\n\t"angles" "0 270 0"' + text[origin_end:]
dst.write_text(text)
print("wheat_c2_color_test.vmf written")
