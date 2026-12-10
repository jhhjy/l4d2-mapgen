# =============================================================================
# bsp_vis_compare.py —— 比对两张 BSP 的 PVS/PAS 包含关系（R507b VVIS++ 质量闸门）
#
# 背景：VVIS++ 的 -fast 输出与 Valve vvis -fast 不是逐字节相同。
# 不能拿「体积差不多」当质量通过；必须逐簇检查：
#   - 候选 PVS 是否漏掉基线 PVS 的可见簇（漏 = 会出现物体突然消失/空洞，危险）
#   - 候选 PVS 是否多出基线没有的可见簇（多 = 只是多画，安全但费性能）
#   - PAS（声音传播）同样检查
#
# 用法：
#   py -3 tool\bsp_vis_compare.py --baseline <stock 全量 BSP> --candidate <VVIS++ BSP>
#   py -3 tool\bsp_vis_compare.py --baseline ... --candidate ... --allow-extra
#
# 退出码：0 = 候选是基线的保守超集（无漏簇）；1 = 有漏簇；2 = 参数/解析错误。
# =============================================================================

import argparse
import sys

try:
    from srctools.bsp import BSP
except Exception as exc:  # pragma: no cover - 环境缺依赖时给出明确提示
    print(f"需要 srctools：{exc}", file=sys.stderr)
    sys.exit(2)


def bits(row) -> set[int]:
    """把一簇的 PVS/PAS 位图转成簇号集合。"""
    return {i for i, value in enumerate(row) if value}


def check(baseline_path: str, candidate_path: str) -> int:
    base = BSP(baseline_path)
    cand = BSP(candidate_path)
    if base.visibility is None or cand.visibility is None:
        print("有一张 BSP 没有 VISIBILITY（vvis 未跑？）", file=sys.stderr)
        return 2

    b_pvs = base.visibility.potentially_visible
    c_pvs = cand.visibility.potentially_visible
    b_pas = base.visibility.potentially_audible
    c_pas = cand.visibility.potentially_audible
    if len(b_pvs) != len(c_pvs) or len(b_pas) != len(c_pas):
        print(
            f"簇数不一致：baseline PVS={len(b_pvs)} PAS={len(b_pas)}，"
            f"candidate PVS={len(c_pvs)} PAS={len(c_pas)}",
            file=sys.stderr,
        )
        return 2

    ok = True
    for label, base_rows, cand_rows in (
        ("PVS", b_pvs, c_pvs),
        ("PAS", b_pas, c_pas),
    ):
        missing_clusters = 0
        missing_bits = 0
        extra_clusters = 0
        extra_bits = 0
        max_missing = 0
        for i in range(len(base_rows)):
            bs = bits(base_rows[i])
            cs = bits(cand_rows[i])
            miss = bs - cs
            extra = cs - bs
            if miss:
                missing_clusters += 1
                missing_bits += len(miss)
                max_missing = max(max_missing, len(miss))
            if extra:
                extra_clusters += 1
                extra_bits += len(extra)
        print(
            f"{label}: baseline 簇={len(base_rows)}，"
            f"候选漏簇={missing_clusters}（{missing_bits} 位，单簇最多 {max_missing}），"
            f"候选多簇={extra_clusters}（{extra_bits} 位）"
        )
        if missing_clusters:
            ok = False

    if not ok:
        print("结果：FAIL（候选漏掉基线可见/可听簇，不能用于成品）")
        return 1
    print("结果：PASS（候选是基线的保守超集，无漏簇）")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="比对 BSP 的 PVS/PAS 包含关系")
    parser.add_argument("--baseline", required=True, help="基线 BSP（stock 全量 vvis）")
    parser.add_argument("--candidate", required=True, help="候选 BSP（VVIS++ 或其他）")
    parser.add_argument(
        "--allow-extra",
        action="store_true",
        help="允许候选多出可见簇（默认本来就允许；保留参数便于脚本语义清晰）",
    )
    args = parser.parse_args()
    return check(args.baseline, args.candidate)


if __name__ == "__main__":
    sys.exit(main())
