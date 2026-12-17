# -*- coding: utf-8 -*-
# =============================================================================
# tool/r563_pack_manifest.py —— 十五图放量产物的「打包 + 战役清单（manifest）」一步到位
#
# 输入：批跑根目录（默认 D:\L4D2_Work\_r563_final）下每张图的
#   <name>\<name>.bsp / navgen\<name>.gen.nav / gate_full.json / nav_stats.json / shots_b1_score.json
# 输出（全部落在 D:\L4D2_Work\_r563_pack\，不进仓库）：
#   addons\<theme>_r563\                  —— addon 目录形态：addoninfo.txt + maps\*.bsp|.nav + missions\<theme>_r563.txt
#   vpk\<theme>_r563_campaign.vpk         —— 用游戏自带 vpk.exe 打的战役包（5 主题各一个）
#   manifest.json                         —— 总账：每图门禁数字 + 文件大小/哈希 + 章节映射 + VPK 信息
#
# 用法：
#   python tool\r563_pack_manifest.py --root D:\L4D2_Work\_r563_final --out D:\L4D2_Work\_r563_pack
# =============================================================================
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

GAME = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
VPK_EXE = os.path.join(GAME, "bin", "vpk.exe")

# 15 张图 = 5 主题 × 3 关（与 tool/batch15.ps1 的 $specs 一致）
SPECS = [
    ("city_c1", "city", 2001), ("city_c2", "city", 2002), ("city_c3", "city", 2003),
    ("metro_c1", "metro", 2011), ("metro_c2", "metro", 2012), ("metro_c3", "metro", 2013),
    ("island_c1", "island", 2021), ("island_c2", "island", 2022), ("island_c3", "island", 2023),
    ("wheat_c1", "farm", 2031), ("wheat_c2", "farm", 2032), ("wheat_c3", "farm", 2033),
    ("maze_c1", "maze", 2041), ("maze_c2", "maze", 2042), ("maze_c3", "maze", 2043),
]
# 主题（战役）级信息：显示名 + 三关章节名
THEMES = {
    "city":   {"title": "城市：三关战役（R563 终态）", "chapters": ["街区入口", "楼群推进", "天台终局"]},
    "metro":  {"title": "地铁：三关战役（R563 终态）", "chapters": ["站台入口", "隧道推进", "控制室终局"]},
    "island": {"title": "海岛：三关战役（R563 终态）", "chapters": ["海岸登陆", "丛林推进", "高地撤离"]},
    "farm":   {"title": "麦田：三关战役（R563 终态）", "chapters": ["麦田边缘", "农舍推进", "信号塔终局"]},
    "maze":   {"title": "迷宫：三关战役（R563 终态）", "chapters": ["城市迷宫", "洞窟迷宫", "机械核心"]},
}


def sha256(path):
    """算大文件的 sha256（分块读，别一口气读 20MB+ 的 bsp 也行，但统一分块更稳）。"""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=r"D:\L4D2_Work\_r563_final")
    ap.add_argument("--out", default=r"D:\L4D2_Work\_r563_pack")
    args = ap.parse_args()
    root, out = args.root, args.out

    maps = []
    bad = []
    for name, theme, seed in SPECS:
        w = os.path.join(root, name)
        bsp = os.path.join(w, name + ".bsp")
        nav = os.path.join(w, "navgen", name + ".gen.nav")
        gf = os.path.join(w, "gate_full.json")
        rec = {"name": name, "theme": theme, "seed": seed,
               "gate_full": os.path.relpath(gf, root) if os.path.exists(gf) else None}
        if not (os.path.exists(bsp) and os.path.exists(nav) and os.path.exists(gf)):
            bad.append(name + "（缺 bsp/nav/gate_full）")
            continue
        g = read_json(gf)
        rec["gate_full"] = {
            "path": gf,
            "generated": g.get("generated"),
            "quality_score": g.get("quality_score"),
            "not_met": g.get("counts", {}).get("not_met"),
            "unknown": g.get("counts", {}).get("unknown"),
        }
        if os.path.exists(os.path.join(w, "nav_stats.json")):
            n = read_json(os.path.join(w, "nav_stats.json"))
            rec["nav"] = {"areas": n.get("areas"), "main_ratio": n.get("main_ratio"),
                          "components": n.get("components")}
        if os.path.exists(os.path.join(w, "shots_b1_score.json")):
            s = read_json(os.path.join(w, "shots_b1_score.json"))
            rec["shots"] = {"count": s.get("count"), "group_mean": s.get("group_mean"),
                            "dark_count": s.get("dark_count"), "worst_over": s.get("worst_over")}
        rec["bsp"] = {"bytes": os.path.getsize(bsp), "sha256": sha256(bsp)}
        rec["navfile"] = {"bytes": os.path.getsize(nav), "sha256": sha256(nav)}
        maps.append(rec)

    if bad:
        print("!! 缺件，不能打包：", bad, file=sys.stderr)
        sys.exit(2)

    # ---------- 1) 每主题一个 addon 目录（addoninfo.txt + maps + missions） ----------
    pack_stamp = time.strftime("%Y%m%d_%H%M%S")
    addons = []
    for theme, info in THEMES.items():
        base = "%s_r563" % theme
        stage = os.path.join(out, "addons", base)          # addon 目录形态（vpk.exe 会对同名目录打包）
        if os.path.isdir(stage):
            shutil.rmtree(stage)                            # 打包 staging 是代价极低的中间目录（可重建），直接覆盖
        os.makedirs(os.path.join(stage, "maps"), exist_ok=True)
        os.makedirs(os.path.join(stage, "missions"), exist_ok=True)
        lv = [m for m in maps if m["theme"] == theme]
        for m in lv:
            w = os.path.join(root, m["name"])
            shutil.copy2(os.path.join(w, m["name"] + ".bsp"), os.path.join(stage, "maps", m["name"] + ".bsp"))
            shutil.copy2(os.path.join(w, "navgen", m["name"] + ".gen.nav"),
                         os.path.join(stage, "maps", m["name"] + ".nav"))
        # addoninfo.txt（L4D2 addon 目录形态的最小必需字段）
        addon = ('"AddonInfo"\n{\n\t"addonTitle"\t"%s"\n\t"addonName"\t"%s"\n'
                 '\t"addonVersion"\t"563"\n\t"addonAuthor"\t"jhhjy"\n'
                 '\t"addonDescription"\t"L4D2 随机地图生成器 R563 终态 15 图放量产物"\n}\n'
                 % (info["title"], base))
        write_text(os.path.join(stage, "addoninfo.txt"), addon)
        # missions\<base>.txt（章节映射：第几章 → 哪张地图）
        blocks = []
        for i, m in enumerate(lv):
            blocks.append('\t\t\t"%d"\n\t\t\t{\n\t\t\t\t"Map"\t"%s"\n\t\t\t\t"DisplayName"\t"%d: %s"\n\t\t\t}\n'
                          % (i + 1, m["name"], i + 1, info["chapters"][i]))
        mission = ('"mission"\n{\n\t"Name"\t"%s"\n\t"Version"\t"1"\n\t"Author"\t"jhhjy"\n'
                   '\t"DisplayTitle"\t"%s"\n\t"Description"\t"R563 终态"\n\t"modes"\n\t{\n\t\t"coop"\n\t\t{\n%s\t\t}\n\t}\n}\n'
                   % (base.replace("_", ""), info["title"], "".join(blocks)))
        write_text(os.path.join(stage, "missions", base + ".txt"), mission)
        addons.append({"theme": theme, "base": base, "dir": stage,
                       "levels": [m["name"] for m in lv],
                       "chapters": [{"chapter": i + 1, "map": m["name"], "display": info["chapters"][i]} for i, m in enumerate(lv)]})
        print("addon 目录 →", stage)

    # ---------- 2) vpk.exe 打战役包 ----------
    vpk_out = os.path.join(out, "vpk")
    os.makedirs(vpk_out, exist_ok=True)
    for a in addons:
        stage = a["dir"]
        r = subprocess.run([VPK_EXE, stage], cwd=os.path.join(out, "addons"), capture_output=True, text=True, errors="replace")
        built = stage + ".vpk"
        if r.returncode != 0 or not os.path.exists(built):
            print("!! vpk.exe 失败：", a["base"], r.stdout[-500:], r.stderr[-300:], file=sys.stderr)
            sys.exit(3)
        dst = os.path.join(vpk_out, a["base"] + "_campaign.vpk")
        if os.path.exists(dst):
            os.replace(dst, dst + ".old" + pack_stamp)     # 旧包留着不删（重名时备份）
        shutil.move(built, dst)
        a["vpk"] = {"path": dst, "bytes": os.path.getsize(dst), "sha256": sha256(dst)}
        print("VPK →", dst, a["vpk"]["bytes"], "B")

    # ---------- 3) manifest 总账 ----------
    manifest = {
        "schema": "r563_pack_manifest/1",
        "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "root": root,
        "summary": {"maps": len(maps), "all_gate_full_100": all(m["gate_full"]["quality_score"] == 100 for m in maps),
                    "not_met_total": sum(m["gate_full"]["not_met"] or 0 for m in maps),
                    "themes": list(THEMES.keys())},
        "maps": maps,
        "campaigns": addons,
    }
    mf = os.path.join(out, "manifest.json")
    write_text(mf, json.dumps(manifest, ensure_ascii=False, indent=1))
    print("manifest →", mf)
    print("汇总：%d 图 / gate_full 全 100=%s / not_met 合计=%d"
          % (manifest["summary"]["maps"], manifest["summary"]["all_gate_full_100"], manifest["summary"]["not_met_total"]))


if __name__ == "__main__":
    main()