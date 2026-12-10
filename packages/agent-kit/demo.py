#!/usr/bin/env python3
"""agent-kit demo · 单模式路由与越界拒绝（零依赖）

核心主张：单模式包比全量包更可靠——但前提是它认得自己的边界，并且明确拒绝越界请求。

输入（JSON）:
    {"query": "这个条码为什么过站不了"}

输出：路由结果 / 置信度 / 是否需澄清 / 是否越界。

硬规则：
  - 命中开发/报表类词 → out_of_scope，给出应使用的包，不硬接。
  - 既无对象也无现象词 → need_clarify，反问而不猜。
  - 词表由 profile 提供，内核不内置业务词；本 demo 用合成词表演示。

用法:
    python demo.py --sample
    python demo.py --q "记录提交了却查不到"
    python demo.py --json < case.json
"""
from __future__ import annotations

import argparse
import json
import sys

# 合成词表：真实包的词表来自项目 profile，不在内核里
# 中英双语只为演示国际化；真实词表按现场语言配置
WORDS = {
    "triage": ["为什么", "卡住", "过站不了", "查不到", "没生效", "没生成", "对不上", "锁不上",
               "why", "stuck", "not found", "failed"],
    "dev": ["新建模块", "改代码", "写接口", "插件", "怎么实现",
            "build", "implement", "plugin", "new module"],
    "report": ["报表", "看板", "良率", "产能", "口径",
               "report", "dashboard", "yield", "capacity"],
}
GATE = 0.5


def route(query: str) -> dict:
    q = query or ""
    hits = {k: sum(1 for w in ws if w in q) for k, ws in WORDS.items()}
    total = sum(hits.values())

    if hits["dev"] or hits["report"]:
        target = "mes-agent-kit" if hits["dev"] else "mes-report-kit"
        return {"route": "out_of_scope", "out_of_scope": True,
                "suggest": target,
                "reason": "本包只做运维排查；该请求属开发/报表链",
                "hits": hits}

    if total == 0:
        return {"route": "need_clarify", "out_of_scope": False, "confidence": 0.0,
                "ask": "补对象（条码/SN/工单/站点）与现象（过站不了/查不到/数值异常）",
                "hits": hits}

    conf = round(hits["triage"] / total, 2)
    return {"route": "mode3-triage", "out_of_scope": False, "confidence": conf,
            "need_clarify": conf < GATE, "hits": hits}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--q", default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.q is not None:
        query = args.q
    elif args.sample:
        query = "这个条码为什么过站不了"
    else:
        raw = sys.stdin.read().strip()
        if not raw:
            print("需要 --sample / --q / stdin JSON", file=sys.stderr)
            return 2
        query = (json.loads(raw) or {}).get("query", "")

    result = route(query)
    if args.json or not args.sample:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"问题：{query}")
        print(f"路由：{result['route']}（越界：{'是' if result['out_of_scope'] else '否'}）")
        if result.get("suggest"):
            print(f"建议改用：{result['suggest']}")
        if result.get("ask"):
            print(f"需澄清：{result['ask']}")
        if "confidence" in result:
            print(f"置信度：{result['confidence']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
