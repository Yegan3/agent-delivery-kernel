#!/usr/bin/env python3
"""report-kit demo · 口径确认门（零依赖）

核心主张：口径不是猜出来的，是被业务逐条确认出来的。
没有基准报表时，靠「业务预期行形状 + 确认人签字」代替对账；缺一项就不许生成。

输入（JSON）:
    {"calibers": [
        {"id": "yield_rate", "definition": "...", "expected_row_shape": "一个工单一行",
         "confirmed_by": "业务-张工", "confirmed_at": "2026-12-01"},
        {"id": "capacity", "definition": "...", "expected_row_shape": "", "confirmed_by": ""}
    ]}

输出：可生成的条目 / 被拦截的条目及缺什么。

硬规则：
  - 缺 definition / expected_row_shape / confirmed_by / confirmed_at 任一 → blocked。
  - 全部 blocked 时不得进入生成阶段。
  - 无基准报表时，结论必须标「未经基准报表核对」。

用法:
    python demo.py --sample          # 跑内置样例（一条通过、一条被拦）
    python demo.py --json < case.json
"""
from __future__ import annotations

import argparse
import json
import sys

REQUIRED = ("definition", "expected_row_shape", "confirmed_by", "confirmed_at")


def check(calibers: list[dict]) -> dict:
    ready, blocked = [], []
    for c in calibers:
        missing = [k for k in REQUIRED if not str(c.get(k) or "").strip()]
        if missing:
            blocked.append({"id": c.get("id") or "(未命名)", "missing": missing,
                            "action": "补齐后重新确认，不得先生成"})
        else:
            ready.append({"id": c["id"], "confirmed_by": c["confirmed_by"],
                          "confirmed_at": c["confirmed_at"],
                          "note": "未经基准报表核对（无基准场景）"})
    return {
        "can_generate": bool(ready) and not blocked,
        "ready": ready,
        "blocked": blocked,
        "summary": f"{len(ready)} 条可生成 / {len(blocked)} 条被拦截",
    }


SAMPLE = {
    "calibers": [
        {"id": "yield_rate", "definition": "合格数 / 投入数，按完工时间归属",
         "expected_row_shape": "一个工单在每道工序一行",
         "confirmed_by": "业务-张工", "confirmed_at": "2026-12-01"},
        {"id": "capacity", "definition": "按站点统计的小时产能",
         "expected_row_shape": "", "confirmed_by": ""},
    ]
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    payload = SAMPLE
    if not args.sample:
        raw = sys.stdin.read().strip()
        if not raw:
            print("需要 --sample 或从 stdin 提供 JSON", file=sys.stderr)
            return 2
        payload = json.loads(raw)

    result = check(payload.get("calibers") or [])
    if args.json or not args.sample:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"口径门：{result['summary']}")
        for r in result["ready"]:
            print(f"  ✅ {r['id']}（{r['confirmed_by']} @ {r['confirmed_at']}）")
        for b in result["blocked"]:
            print(f"  ⛔ {b['id']} 缺：{', '.join(b['missing'])}")
        print(f"可进入生成：{'是' if result['can_generate'] else '否'}")
    return 0 if result["can_generate"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
