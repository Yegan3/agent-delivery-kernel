#!/usr/bin/env python3
"""triage-kit demo · 短板法与降级判定（零依赖）

核心主张：结论可信度 = 各证据分的最小值，不是平均值；证据不足就不下结论。

输入（JSON）:
    {"evidence": [{"step": "1_location", "level": "ast", "degraded": false}, ...],
     "step2_data_rows": 3,
     "has_judgement": true}

输出：置信度 / 最弱环节 / 能否下结论 / 降级项。

硬规则：
  - 步骤 2 没有真实数据行 → 一律不下结论，无论其它证据多强。
  - 置信度低于门禁 0.6 → 走澄清，不出结论。
  - degraded 步骤不计入证据，但必须逐条报出。

用法:
    python demo.py --sample            # 跑内置样例（证据充分）
    python demo.py --sample --weak     # 跑证据不足样例（应拒绝下结论）
    python demo.py --json < case.json  # 从 stdin 读入
"""
from __future__ import annotations

import argparse
import json
import sys

LEVELS = {"sql": 1.0, "snapshot": 0.95, "ast": 0.90, "registry": 0.85,
          "inferred": 0.60, "semantic": 0.50, "llm": 0.30, "none": 0.0}
GATE = 0.60
# 只有步骤 1/2/3 是「证据」；步骤 0/0.5 是流程、步骤 4 是裁判，均不计分。
# 若把裁判（LLM 0.30）计入，任何排查都会被永久压到门禁以下。
EVIDENCE_PREFIXES = ("1_", "2_", "3_")

SAMPLE_OK = {
    "evidence": [
        {"step": "1_location", "level": "ast"},
        {"step": "2_forensics", "level": "sql"},
        {"step": "3_baseline", "level": "snapshot"},
        {"step": "4_judgement", "level": "llm"},
    ],
    "step2_data_rows": 3,
    "has_judgement": True,
}

SAMPLE_WEAK = {
    "evidence": [
        {"step": "1_location", "level": "llm"},
        {"step": "2_forensics", "level": "none", "degraded": True},
        {"step": "3_baseline", "level": "none", "degraded": True},
    ],
    "step2_data_rows": 0,
    "has_judgement": False,
}


def score(level: str) -> float:
    return LEVELS.get(level, 0.0)


def assess(payload: dict) -> dict:
    evidence = payload.get("evidence") or []
    rows = int(payload.get("step2_data_rows") or 0)
    has_judgement = bool(payload.get("has_judgement"))

    usable = [e for e in evidence
              if not e.get("degraded")
              and str(e.get("step", "")).startswith(EVIDENCE_PREFIXES)]
    degraded = [e.get("step") for e in evidence if e.get("degraded")]

    if not usable:
        return {"confidence": 0.0, "weakest_link": None, "can_conclude": False,
                "reason": "步骤 1/2/3 无可计分证据（全部 degraded 或缺失）",
                "degraded": degraded, "evidence_gate": f"0.00/{GATE}"}

    weakest = min(usable, key=lambda e: score(e.get("level", "none")))
    confidence = score(weakest.get("level", "none"))

    blockers = []
    if rows <= 0:
        blockers.append("步骤 2 未取到真实数据行")
    if confidence < GATE:
        blockers.append(f"置信度 {confidence:.2f} 低于门禁 {GATE}")
    if not has_judgement:
        blockers.append("缺语义裁判（步骤 4 未产出 judgement）")

    return {
        "confidence": round(confidence, 2),
        "weakest_link": weakest.get("step"),
        "can_conclude": not blockers,
        "reason": "；".join(blockers) if blockers else "证据充分，可出结论",
        "degraded": degraded,
        "evidence_gate": f"{confidence:.2f}/{GATE}",
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--weak", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    payload = SAMPLE_WEAK if args.weak else SAMPLE_OK
    if not args.sample:
        raw = sys.stdin.read().strip()
        if not raw:
            print("需要 --sample 或从 stdin 提供 JSON", file=sys.stderr)
            return 2
        payload = json.loads(raw)

    result = assess(payload)
    if args.json or not args.sample:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        label = "可出结论" if result["can_conclude"] else "不下结论"
        print(f"[{label}] 置信度 {result['confidence']:.2f}（门禁 {GATE}）")
        print(f"最弱环节：{result['weakest_link'] or '无'}")
        if result["degraded"]:
            print(f"降级步骤：{', '.join(result['degraded'])}")
        print(f"理由：{result['reason']}")
    return 0 if result["can_conclude"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
