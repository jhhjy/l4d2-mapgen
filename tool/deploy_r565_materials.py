# -*- coding: utf-8 -*-
# R565 材质部署/校验脚本
# 职责：把仓库 materials/coord2map 下本轮 8 组材质（.vmt / .vtf / 可选 _n.vtf）镜像到游戏目录，
# 逐文件 MD5 校验；不一致自动重拷一次并复验；输出「全部一致 / N 不一致」清单。
# 纪律：开拍/编译前必须先跑本脚本，存在 DIFF 不许进图。
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
REPO_MAT = REPO / "materials" / "coord2map"
GAME_MAT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2") / "materials" / "coord2map"

# 本轮归属本线维护的材质白名单（别的子代理不动）
MATERIAL_NAMES = [
    "brick", "facade_concrete", "roof", "shopfront", "window_glass",
    "window_lit_warm", "window_lit_cool", "window_boarded", "curtain_glass",
]
# 每个材质需要同步的文件后缀（_n.vtf 仅在法线存在时同步）
EXT_PATTERNS = ["{name}.vmt", "{name}.vtf", "{name}_n.vtf"]


def md5(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    GAME_MAT.mkdir(parents=True, exist_ok=True)
    rows = []
    diffs = []

    for name in MATERIAL_NAMES:
        for pat in EXT_PATTERNS:
            rel = pat.format(name=name)
            rp = REPO_MAT / rel
            if not rp.exists():
                continue  # 法线可选，缺则跳过
            gp = GAME_MAT / rel

            def verify() -> tuple[bool, str, str]:
                if not gp.exists():
                    return False, "", md5(rp)
                return md5(rp) == md5(gp), md5(rp), md5(gp)

            same, rh, gh = verify()
            action = "copy" if not same else "verify"
            if not same:
                shutil.copy2(rp, gp)  # 不一致：重拷一次
                same, rh, gh = verify()
            status = "SAME" if same else "DIFF"
            if not same:
                diffs.append(rel)
            rows.append({
                "file": rel, "status": status, "repo_md5": rh, "game_md5": gh, "action": action,
            })

    report = {
        "repo_mat": str(REPO_MAT),
        "game_mat": str(GAME_MAT),
        "total": len(rows),
        "diff_count": len(diffs),
        "diffs": diffs,
        "rows": rows,
    }
    out = REPO / "reports" / "r565_deploy_verify.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{'状态':5s} {'动作':6s} {'文件'}")
    for r in rows:
        print(f"{r['status']:5s} {r['action']:6s} {r['file']}")
    if diffs:
        print(f"!! 仍有 {len(diffs)} 个不一致: {diffs}")
        return 1
    print(f"全部一致（{len(rows)} 个文件），校验清单 -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
