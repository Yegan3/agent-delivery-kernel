#!/usr/bin/env python3
"""四形态 demo 的回归测试（零依赖，只用标准库）。

重点测**负向行为**：该拒绝的时候是否真的拒绝。
只测「能跑通」的测试没有价值——所有 demo 都能跑通。
"""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "packages"


def run(rel: str, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(PKG / rel), *args],
        input=stdin, capture_output=True, text=True, encoding="utf-8",
        cwd=str(ROOT), timeout=60,
    )


class TestTriageKit(unittest.TestCase):
    def test_sufficient_evidence_concludes(self):
        r = run("mes-triage-kit/demo.py", "--sample")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("可出结论", r.stdout)
        self.assertIn("0.90", r.stdout)

    def test_weak_evidence_refuses(self):
        r = run("mes-triage-kit/demo.py", "--sample", "--weak")
        self.assertEqual(r.returncode, 1)
        self.assertIn("不下结论", r.stdout)

    def test_no_data_rows_blocks_conclusion(self):
        """负向核心：证据全强，但步骤 2 没数据行 → 仍不许下结论。"""
        case = {"evidence": [
            {"step": "1_location", "level": "ast"},
            {"step": "2_forensics", "level": "sql"},
            {"step": "3_baseline", "level": "snapshot"},
        ], "step2_data_rows": 0, "has_judgement": True}
        r = run("mes-triage-kit/demo.py", stdin=json.dumps(case, ensure_ascii=False))
        self.assertEqual(r.returncode, 1)
        out = json.loads(r.stdout)
        self.assertFalse(out["can_conclude"])
        self.assertIn("真实数据行", out["reason"])

    def test_judgement_does_not_score(self):
        """裁判（llm 0.30）不得计入证据分，否则任何排查都被压到门禁以下。"""
        case = {"evidence": [
            {"step": "1_location", "level": "sql"},
            {"step": "2_forensics", "level": "sql"},
            {"step": "4_judgement", "level": "llm"},
        ], "step2_data_rows": 2, "has_judgement": True}
        r = run("mes-triage-kit/demo.py", stdin=json.dumps(case))
        out = json.loads(r.stdout)
        self.assertTrue(out["can_conclude"])
        self.assertEqual(out["confidence"], 1.0)


class TestReportKit(unittest.TestCase):
    def test_incomplete_caliber_blocks_batch(self):
        r = run("mes-report-kit/demo.py", "--sample")
        self.assertEqual(r.returncode, 1)
        self.assertIn("capacity", r.stdout)
        self.assertIn("expected_row_shape", r.stdout)

    def test_all_confirmed_passes(self):
        case = {"calibers": [{
            "id": "yield_rate", "definition": "合格数/投入数",
            "expected_row_shape": "一工单每工序一行",
            "confirmed_by": "业务", "confirmed_at": "2026-12-01"}]}
        r = run("mes-report-kit/demo.py", stdin=json.dumps(case, ensure_ascii=False))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('"can_generate": true', r.stdout)


class TestInsightKit(unittest.TestCase):
    def test_low_level_goes_pending(self):
        r = run("mes-insight-kit/demo.py", "--sample", "--json")
        out = json.loads(r.stdout)
        self.assertEqual(out["stats"]["pending"], 1)
        self.assertEqual(out["stats"]["needs_human_review"], 1)
        texts = " ".join(p["text"] for p in out["pending_review"])
        self.assertIn("换模", texts)

    def test_missing_evidence_ref_downgrades(self):
        case = {"conclusions": [{"text": "某结论", "level": "sql", "evidence_ref": ""}]}
        r = run("mes-insight-kit/demo.py", stdin=json.dumps(case, ensure_ascii=False))
        out = json.loads(r.stdout)
        self.assertEqual(out["stats"]["confirmed"], 0)
        self.assertIn("缺证据引用", out["pending_review"][0]["gaps"])


class TestAgentKit(unittest.TestCase):
    def test_triage_query_routes(self):
        r = run("mes-agent-kit/demo.py", "--sample")
        self.assertEqual(r.returncode, 0)
        self.assertIn("mode3-triage", r.stdout)

    def test_report_query_out_of_scope(self):
        r = run("mes-agent-kit/demo.py", "--q", "帮我做个良率看板")
        out = json.loads(r.stdout)
        self.assertTrue(out["out_of_scope"])
        self.assertEqual(out["suggest"], "mes-report-kit")

    def test_dev_query_out_of_scope(self):
        r = run("mes-agent-kit/demo.py", "--q", "帮我新建模块写接口")
        out = json.loads(r.stdout)
        self.assertTrue(out["out_of_scope"])
        self.assertEqual(out["suggest"], "mes-agent-kit")

    def test_vague_query_asks_clarify(self):
        r = run("mes-agent-kit/demo.py", "--q", "这个不行")
        out = json.loads(r.stdout)
        self.assertEqual(out["route"], "need_clarify")
        self.assertIn("补对象", out["ask"])

    def test_english_report_query_out_of_scope(self):
        """中英双语词表：英文报表请求同样应被拒绝并指向 report-kit。"""
        r = run("mes-agent-kit/demo.py", "--q", "show me the yield dashboard")
        out = json.loads(r.stdout)
        self.assertTrue(out["out_of_scope"])
        self.assertEqual(out["suggest"], "mes-report-kit")

    def test_english_triage_query_routes(self):
        r = run("mes-agent-kit/demo.py", "--q", "why is this barcode stuck")
        out = json.loads(r.stdout)
        self.assertEqual(out["route"], "mode3-triage")
        self.assertFalse(out["out_of_scope"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
