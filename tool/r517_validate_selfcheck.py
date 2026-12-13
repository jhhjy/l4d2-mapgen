# -*- coding: utf-8 -*-
"""R517 Validate 段 schema 自检脚本（全中文注释）。

用途：
1. 用 Draft202012Validator.check_schema 校验 schema 自身是否合法；
2. 用合法样例 r517_validate_example.json 验证应被接受；
3. 用故意写坏的 r517_validate_broken.json 验证必须被拒绝，并逐条打印错误。

运行：py -3 tool\\r517_validate_selfcheck.py
依赖：jsonschema（已装 4.26.0；缺则 pip install --user jsonschema）
"""

import json
import sys
from pathlib import Path

# 仓库根 = 本脚本上两级（tool\\ 的上级）
ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"

SCHEMA_PATH = REPORTS / "r517_validate_schema.json"
EXAMPLE_PATH = REPORTS / "r517_validate_example.json"
BROKEN_PATH = REPORTS / "r517_validate_broken.json"


def load_json(path: Path):
    """读取 UTF-8 JSON 文件。"""
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def main() -> int:
    # 延迟导入，便于在缺包时给出可读提示
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        print("缺少 jsonschema，请先执行：py -3 -m pip install --user jsonschema")
        return 2

    failures = 0

    # 第一步：schema 自身 check_schema（jsonschema 4.x 合法时返回 None，非法时抛 SchemaError）
    schema = load_json(SCHEMA_PATH)
    print("=" * 60)
    print("[1] Draft202012Validator.check_schema(schema)")
    try:
        Draft202012Validator.check_schema(schema)
        check_errors = []
    except Exception as e:  # 含 jsonschema.exceptions.SchemaError
        check_errors = [e]
    if check_errors:
        failures += 1
        print("  结果：FAIL（schema 自身不合法）")
        for e in check_errors:
            path = "/".join(map(str, getattr(e, "absolute_path", [])))
            print(f"  - {path}: {e.message}")
    else:
        print("  结果：PASS（schema 通过 check_schema）")

    # 第二步：合法样例必须被接受
    print("=" * 60)
    print("[2] 合法样例 r517_validate_example.json 应通过")
    validator = Draft202012Validator(schema)
    example = load_json(EXAMPLE_PATH)
    errs = sorted(validator.iter_errors(example), key=lambda e: list(e.absolute_path))
    if errs:
        failures += 1
        print("  结果：FAIL（合法样例被误拒）")
        for e in errs:
            print(f"  - {'/'.join(map(str, e.absolute_path))}: {e.message}")
    else:
        print("  结果：PASS（合法样例被接受）")

    # 第三步：故意写坏样例必须被拒绝
    print("=" * 60)
    print("[3] 坏样例 r517_validate_broken.json 必须被拒")
    broken = load_json(BROKEN_PATH)
    errs = sorted(validator.iter_errors(broken), key=lambda e: list(e.absolute_path))
    if not errs:
        failures += 1
        print("  结果：FAIL（坏样例竟然被接受）")
    else:
        print(f"  结果：PASS（共拒绝 {len(errs)} 条）")
        for e in errs:
            loc = "/".join(map(str, e.absolute_path)) or "<root>"
            print(f"  - [{loc}] {e.message}")

    print("=" * 60)
    print("总结：" + ("FAIL（存在未通过项）" if failures else "全部 PASS"))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
