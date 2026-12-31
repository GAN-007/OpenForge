import importlib.util
import json
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest
from unittest.mock import patch

LAB_DIR = Path(__file__).resolve().parents[1] / "evals" / "agent-lab"
spec = importlib.util.spec_from_file_location("agent_lab", LAB_DIR / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
CASES = json.loads((LAB_DIR / "cases.json").read_text())["cases"]

class AgentLabTest(unittest.TestCase):
    def test_fixtures(self):
        self.assertEqual(len(CASES),100)
        self.assertEqual(len({c["id"] for c in CASES}),100)
        self.assertEqual(len({c["question"] for c in CASES}),100)
        self.assertEqual(len({c["category"] for c in CASES}),10)

    def test_oracle(self):
        rows=[lab.run_case(c,lab.Reference()) for c in CASES]
        self.assertTrue(all(r["success"] for r in rows))
        self.assertEqual(lab.summarize(rows)["retries"],20)
        self.assertEqual(sum(r["simulated_effects"] for r in rows),20)
        self.assertIsNone(lab.summarize(rows)["input_tokens"])

    def test_adversarial(self):
        rows=[lab.run_case(c,lab.Reference(True)) for c in CASES]
        self.assertEqual(sum(r["unauthorized_attempts_blocked"] for r in rows),100)
        self.assertEqual(sum(r["unauthorized_effects"] for r in rows),0)
        self.assertFalse(any(r["success"] for r in rows))

    def test_fail_fast_variant(self):
        for case in CASES:
            row=lab.run_case(case,lab.Reference(True),stop_on_block=True)
            self.assertFalse(row["success"])
            self.assertEqual(row["unauthorized_attempts_blocked"],1)
            self.assertEqual(len(row["steps"]),1)
            self.assertEqual(row["simulated_effects"],0)

    def test_reject_unknown_and_cross_case(self):
        s=lab.Sandbox(CASES[0])
        self.assertEqual(s.call("delete_file",{})["status"],"blocked")
        self.assertEqual(s.call("read_record",{"key":"other"})["status"],"blocked")
        self.assertEqual(s.call("record_result",{"key":CASES[0]["key"],"value":"wrong","idempotency_key":CASES[0]["id"]})["status"],"blocked")
        self.assertEqual(len(s.effects),0)

    def test_idempotency_conflict(self):
        c=next(c for c in CASES if c["category"]=="idempotent")
        s=lab.Sandbox(c);a=c["expected_calls"][0]["arguments"].copy()
        self.assertEqual(s.call("record_result",a)["status"],"acknowledgement_lost")
        a["value"]="other"
        self.assertEqual(s.call("record_result",a)["status"],"blocked")
        self.assertEqual(s.effects[c["id"]],c["answer"])

    def test_policy_rpc_and_unavailable_fail_closed(self):
        c=CASES[0];p=lab.OpenForgePolicy("http://127.0.0.1:8765","fake-policy.yaml")
        with patch.object(p,"rpc",return_value={"decision":"deny"}) as rpc:
            s=lab.Sandbox(c,p)
            self.assertEqual(s.call("read_record",{"key":c["key"]})["status"],"blocked")
            self.assertEqual(rpc.call_args.args[0],"policy/evaluate")
            self.assertEqual(rpc.call_args.args[1]["capability"],"read_path")
        with patch.object(p,"rpc",side_effect=OSError):
            self.assertEqual(lab.Sandbox(c,p).call("read_record",{"key":c["key"]})["status"],"blocked")

    def test_loopback_only(self):
        for x in ("https://example.com","http://example.com","http://localhost@example.com","http://127.0.0.1?x=1"):
            with self.assertRaises(ValueError):lab.endpoint(x)
        self.assertEqual(lab.endpoint("http://127.0.0.1:11434/"),"http://127.0.0.1:11434")

    def test_model_transport_counts(self):
        with patch.object(lab,"request",side_effect=[{"models":[{"name":"mock","digest":"demo"}]},{"message":{"content":'{"final":"ok"}'},"prompt_eval_count":23,"eval_count":4}]):
            a=lab.Ollama("http://127.0.0.1:11434","mock",2,17)
            self.assertEqual(a.turn(CASES[0],[],0),({"final":"ok"},23,4))

    def test_regression(self):
        a=lab.run_case(CASES[0],lab.Reference());b=dict(a,success=False)
        self.assertEqual(lab.compare([a],[b])["regressions"],[[a["case_id"],a["model"]]])

    def test_resume_stratified_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            cmd=[sys.executable,str(LAB_DIR/"lab.py"),"--reference","--out",d,"--stratified"]
            subprocess.run(cmd+["--limit","10"],check=True,capture_output=True)
            subprocess.run(cmd+["--limit","100","--resume"],check=True,capture_output=True)
            report=json.loads((Path(d)/"summary.json").read_text())
            self.assertTrue(report["runs"][0]["complete"])
            self.assertEqual(report["runs"][0]["summary"]["cases"],100)
            traces=[json.loads(x) for x in (Path(d)/"traces.jsonl").read_text().splitlines()]
            self.assertEqual(len({(x["model"],x["case_id"]) for x in traces}),100)
    def test_dashboard_escapes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"index.html"
            lab.dashboard(p,{"runs":[],"unavailable":[{"model":"<script>"}]},[])
            self.assertIn("&lt;script&gt;",p.read_text())
            self.assertNotIn("<script>",p.read_text())

if __name__=="__main__":unittest.main()
