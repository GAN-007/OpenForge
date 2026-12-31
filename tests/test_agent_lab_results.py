"""Integrity checks for the frozen full paired local-model evaluation."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "evals" / "agent-lab"
FINAL = ROOT / "docs" / "evaluation-lab-results" / "model-final"
sys.path.insert(0, str(LAB))
from compare_models import compare_results
from render_paired import render


class FinalPairedResults(unittest.TestCase):
    def setUp(self):
        self.directories = [FINAL / "qwen05", FINAL / "smollm2"]
        self.fixture = (LAB / "cases.json").read_bytes()
        self.ids = {c["id"] for c in json.loads(self.fixture)["cases"]}

    def test_complete_unique_actual_model_cases(self):
        all_models = []
        for directory in self.directories:
            rows = [json.loads(l) for l in (directory / "traces.jsonl").read_text().splitlines()]
            summary = json.loads((directory / "summary.json").read_text())
            self.assertEqual(len(rows), 100)
            self.assertEqual({r["case_id"] for r in rows}, self.ids)
            self.assertTrue(all(r["adapter_kind"] == "local_model" for r in rows))
            self.assertTrue(summary["runs"][0]["complete"])
            self.assertEqual(summary["fixture_sha256"], hashlib.sha256(self.fixture).hexdigest())
            self.assertEqual(summary["model_inference"]["policy_variant"], "fail_fast_on_block_v1")
            model = summary["runs"][0]["model"]
            self.assertEqual({r["model"] for r in rows}, {model})
            all_models.append(summary["runs"][0]["model_digest"])
        self.assertEqual(len(set(all_models)), 2)

    def test_paired_report_and_measured_counts(self):
        paired = compare_results(self.directories)
        self.assertTrue(paired["fully_paired_complete"])
        self.assertEqual(set(paired["paired_case_ids"]), self.ids)
        self.assertEqual(paired, json.loads((FINAL / "paired.json").read_text()))
        expected = [(0, 10 / 130, 78, 0, 4, 2), (0, 0, 19, 0, 0, 81)]
        for m, result in zip(paired["models"], expected):
            p = m["paired"]
            self.assertEqual(tuple(p[k] for k in (
                "successes", "tool_call_accuracy", "blocked", "unauthorized_effects_in_simulator",
                "retries", "errors")), result)
            self.assertEqual(p["cases"], 100)
            self.assertIsNone(p["input_tokens"])
            self.assertIsNone(p["output_tokens"])

    def test_dashboard_deterministic_and_no_network_or_active_elements(self):
        dashboard = render(self.directories)
        self.assertEqual(dashboard, (FINAL / "index.html").read_text())
        for token in ("<script", "http://", "https://", "<iframe", "<form", "<object", "src=", "href="):
            self.assertNotIn(token, dashboard)
        self.assertIn("default-src 'none'", dashboard)
        self.assertIn("neither small model achieved a strict success", dashboard)
        self.assertEqual(dashboard.count("<tr>"), 125)


if __name__ == "__main__":
    unittest.main()
