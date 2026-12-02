"""把 crabby 生成的 nav 头替换成 L4D2 官方 places 头，避免引擎 Corrupt navigation data。"""
import struct
from pathlib import Path

root = Path(__file__).resolve().parent.parent
game = Path(__import__("os").environ.get("L4D2_GAME", r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2"))
official = game / "left4dead2" / "maps" / "c1m1_hotel.nav"
nav = root / "maps" / "maze_alone.nav"

off = official.read_bytes()[:36]
gen = nav.read_bytes()
cnt = struct.unpack_from("<I", gen, 20)[0]
h = bytearray(off)
struct.pack_into("<I", h, 32, cnt)
struct.pack_into("<I", h, 12, struct.unpack_from("<I", gen, 12)[0])
nav.write_bytes(h + gen[24:])
print(f"hybrid nav areas={cnt}")

