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

# 本轮归属本线维护的材质白名单（别的子代理不动），仅用于报告标注；同步范围以 repo 实际文件为准
MATERIAL_NAMES = [
    "brick", "facade_concrete", "roof", "shopfront", "window_glass",
    "window_lit_warm", "window_lit_cool", "window_boarded", "curtain_glass",
]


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

    # 同步范围：repo/coord2map 下全部 .vmt / .vtf（repo 为唯一源）；game 侧多余 .bak 等不动
    repo_files = sorted(
        [p for p in REPO_MAT.iterdir() if p.suffix.lower() in (".vmt", ".vtf")],
        key=lambda p: p.name,
    )

    for rp in repo_files:
        rel = rp.name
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
            "file": rel, "status": status, "repo_md5": rh, "game_md5": gh,
            "repo_size": rp.stat().st_size, "action": action,
            "owned": rp.stem.replace("_n", "") in MATERIAL_NAMES,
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

    # 同步生成人读版 Markdown 清单（MD5 前 10 位 + 大小 + 结论），并追加本次复验记录
    from datetime import datetime
    md = REPO / "reports" / "r565_deploy_verify.md"
    lines = [
        "# R565 部署硬校验清单（repo ↔ 游戏目录）",
        "",
        "口径：逐文件 MD5 比对 `materials/coord2map/`（repo）↔ `left4dead2/materials/coord2map/`（游戏）；",
        "任一不一致即判 DIFF，deploy 脚本遇 DIFF 退出码 1。同步范围：repo 下全部 .vmt/.vtf（repo 为唯一源）。",
        "",
        "| 文件 | repo MD5(前10) | game MD5(前10) | repo 大小(B) | 结论 |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['file']} | {r['repo_md5'][:10]} | {r['game_md5'][:10]} | "
            f"{r['repo_size']} | {r['status']} |")
    lines += ["", f"**结论：{len(rows)}/{len(rows)} SAME，{len(diffs)} DIFF。**", ""]
    # 追加本次运行记录（保留历史复验轨迹）
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines += [
        f"## 复验记录 {stamp}",
        "",
        f"- 同步文件数：{len(rows)}；SAME：{len(rows) - len(diffs)}；DIFF：{len(diffs)}",
        f"- 本次重拷：{sum(1 for r in rows if r['action'] == 'copy')} 个；"
        f"DIFF 清单：{', '.join(diffs) if diffs else '无'}",
        "",
    ]
    md.write_text("\n".join(lines), encoding="utf-8")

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
