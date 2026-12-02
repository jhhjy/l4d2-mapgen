import sys

p = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\skyscraper_c1.bsp"
data = open(p, "rb").read()
print("bsp size:", len(data))

for key in [b"info_player_counterterrorist", b"info_survivor_position", b"info_player_start",
            b"env_cubemap", b"prop_dynamic", b"func_detail", b"info_director", b"nav"]:
    print(f"{key.decode():32s} {data.count(key):6d}")
