"""Pair only measured local-model traces from identical fixtures across results folders."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from lab import summarize

def compare_results(directories):
    meta=[];rows_by_model=defaultdict(dict);hashes=set();configs=set()
    for directory in directories:
        summary=json.loads((directory/"summary.json").read_text())
        hashes.add(summary["fixture_sha256"])
        configs.add(json.dumps(summary["model_inference"],sort_keys=True))
        run_meta={r["model"]:r for r in summary["runs"] if r["kind"]=="local_model"}
        model_rows=[json.loads(line) for line in (directory/"traces.jsonl").read_text().splitlines() if line.strip()]
        for model,r in run_meta.items():
            key=r["model_digest"] or model
            if key in rows_by_model:raise ValueError("duplicate model digest")
            for row in model_rows:
                if row["model"]!=model or row["adapter_kind"]!="local_model":continue
                if row["case_id"] in rows_by_model[key]:raise ValueError("duplicate trace case")
                rows_by_model[key][row["case_id"]]=row
            meta.append({"model":model,"digest":r["model_digest"],"key":key,"complete":r.get("complete",False),"requested_cases":r.get("requested_cases",len(summary["sample_case_ids"]))})
    if len(hashes)!=1 or len(configs)!=1:raise ValueError("incomparable fixture/inference configurations")
    if len(meta)<2:raise ValueError("comparison needs two measured local models")
    common=sorted(set.intersection(*(set(rows_by_model[m["key"]]) for m in meta)))
    for m in meta:
        rows=list(rows_by_model[m["key"]].values())
        paired=[rows_by_model[m["key"]][case] for case in common]
        m["all_measured"]=summarize(rows)
        m["paired"]=summarize(paired)
        for label,subset in [("all_measured",rows),("paired",paired)]:
            steps=[step for row in subset for step in row["steps"]]
            known=[s for s in steps if s["input_tokens"] is not None and s["output_tokens"] is not None]
            m[label]["known_token_step_count"]=len(known)
            m[label]["observed_step_count"]=len(steps)
            m[label]["known_input_tokens"]=sum(s["input_tokens"] for s in known)
            m[label]["known_output_tokens"]=sum(s["output_tokens"] for s in known)
    return {"fixture_sha256":next(iter(hashes)),"inference":json.loads(next(iter(configs))),
            "paired_case_ids":common,"models":meta,"fully_paired_complete":len(common)==100 and all(m["complete"] for m in meta)}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directories",type=Path,nargs="+")
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    data=json.dumps(compare_results(a.directories),indent=2)+"\n"
    if a.out:a.out.write_text(data)
    print(data)
