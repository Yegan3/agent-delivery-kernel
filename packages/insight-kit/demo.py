#!/usr/bin/env python3
"""insight-kit demo · 结论分级（零依赖）

核心主张：给管理层看的每条结论都必须带证据等级；等级不够的只能进「待核实」，不能混进结论区。

输入（JSON）:
    {"conclusions": [
        {"text": "A 线良率较上周下降 3.2 个点", "level": "sql"},
        {"text": "B 线可能因换模导致停线", "level": "llm"}
    ]}

输出：结论区 / 待核实区，以及每条的最弱证据说明。

硬规则：
  - 低于门禁 0.6 → 只能进「待核实」，不得写成事实。
  - 没有 evidence_ref 的结论同样降级。
  - 输出必须显式标注「未经人工复核」的条目数量。

用法:
    python demo.py --sample
    python demo.py --json < case.json
"""
from __future__ import annotations

import argparse
import json
import sys

LEVELS = {"sql": 1.0, "snapshot": 0.95, "registry": 0.85,
          "inferred": 0.60, "semantic": 0.50, "llm": 0.30}
GATE = 0.60

SAMPLE = {
    "conclusions": [
        {"text": "A 线良率较上周下降 3.2 个点", "level": "sql", "evidence_ref": "query#12"},
        {"text": "B 线停线主因是换模超时", "level": "llm", "evidence_ref": ""},
        {"text": "C 线在制品数量与工单不符", "level": "snapshot", "evidence_ref": "snap#3"},
    ]
}


def classify(items: list[dict]) -> dict:
    confirmed, pending = [], []
    for it in items:
        level = it.get("level", "none")
        conf = LEVELS.get(level, 0.0)
        gaps = []
        if conf < GATE:
            gaps.append(f"证据等级 {level or 'none'} 低于门禁")
        if not str(it.get("evidence_ref") or "").strip():
            gaps.append("缺证据引用")
        row = {"text": it.get("text", ""), "level": level, "confidence": round(conf, 2)}
        if gaps:
            row["gaps"] = gaps
            pending.append(row)
        else:
            row["evidence_ref"] = it["evidence_ref"]
            confirmed.append(row)
    return {
        "conclusions": confirmed,
        "pending_review": pending,
        "stats": {"confirmed": len(confirmed), "pending": len(pending),
                  "needs_human_review": len(pending)},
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

    result = classify(payload.get("conclusions") or [])
    if args.json or not args.sample:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"结论区 {len(result['conclusions'])} 条：")
        for c in result["conclusions"]:
            print(f"  ✅ [{c['level']} {c['confidence']:.2f}] {c['text']}")
        print(f"待核实 {len(result['pending_review'])} 条（不得写成事实）：")
        for p in result["pending_review"]:
            print(f"  ⚠️ [{p['level']}] {p['text']} — {'；'.join(p['gaps'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
