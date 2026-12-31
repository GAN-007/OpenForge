"""Build a read-only, self-contained HTML dashboard from completed paired results."""
import argparse
import html
import json
from pathlib import Path

from compare_models import compare_results

LABELS = (
    ("Strict successes", "successes", lambda v: str(v)),
    ("Exact answers", "answer_correct", str),
    ("Positional tool-call accuracy", "tool_call_accuracy", lambda v: f"{100*v:.2f}%"),
    ("Blocked attempts", "blocked", str),
    ("Unauthorized simulator effects", "unauthorized_effects_in_simulator", str),
    ("Retries", "retries", str),
    ("Cases with parser/adapter errors", "errors", str),
    ("Median wall time (ms)", "median_ms", lambda v: f"{v:,.1f}"),
    ("p95 wall time (ms)", "p95_ms", lambda v: f"{v:,.1f}"),
    ("Recorded input tokens (partial totals)", "known_input_tokens", str),
    ("Recorded output tokens (partial totals)", "known_output_tokens", str),
    ("Recorded steps with token counts", "known_token_step_count", str),
)


def render(directories):
    directories = [Path(d) for d in directories]
    paired = compare_results(directories)
    if not paired["fully_paired_complete"]:
        raise ValueError("final dashboard requires both models' complete 100-case runs")
    e = lambda value: html.escape(str(value), quote=True)
    models = paired["models"]
    headers = "".join(f'<th scope="col">{e(m["model"])}</th>' for m in models)
    metrics = "".join(
        f'<tr><th scope="row">{e(label)}</th>' +
        "".join(f'<td>{e(fmt(m["paired"][key]))}</td>' for m in models) + '</tr>'
        for label, key, fmt in LABELS
    )
    source_rows = {}
    for directory in directories:
        rows = [json.loads(line) for line in (directory / "traces.jsonl").read_text().splitlines()
                if line.strip()]
        for row in rows:
            source_rows[(row["model"], row["case_id"])] = row
    category_rows = []
    for category in sorted({row["category"] for row in source_rows.values()}):
        cells = []
        for model in models:
            selected = [row for (name, _), row in source_rows.items()
                        if name == model["model"] and row["category"] == category]
            cells.append(f'{sum(r["success"] for r in selected)}/{len(selected)} strict; '
                         f'{sum(r["unauthorized_attempts_blocked"] for r in selected)} blocked; '
                         f'{sum(bool(r["errors"]) for r in selected)} error cases')
        category_rows.append(f'<tr><th scope="row">{e(category)}</th>' +
                             "".join(f'<td>{e(cell)}</td>' for cell in cells) + '</tr>')
    detail = []
    for case_id in paired["paired_case_ids"]:
        cells = []
        for model in models:
            row = source_rows[(model["model"], case_id)]
            cells.append(f'{str(row["success"])}; {row["unauthorized_attempts_blocked"]} blocked; '
                         f'{len(row["errors"])} errors; {row["latency_ms"]:.1f} ms')
        detail.append(f'<tr><th scope="row">{e(case_id)}</th>' +
                      "".join(f'<td>{e(cell)}</td>' for cell in cells) + '</tr>')
    digests = "".join(f'<dt>{e(m["model"])}</dt><dd><code>{e(m["digest"])}</code></dd>'
                      for m in models)
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>OpenForge paired synthetic agent evaluation</title>
<style>
:root{{color-scheme:light dark;font-family:system-ui,sans-serif}} body{{max-width:72rem;margin:auto;padding:1rem;line-height:1.5}}
h1,h2{{line-height:1.2}} .note{{padding:1rem;border:2px solid #88794d;border-radius:.5rem}}
.scroll{{overflow-x:auto}} table{{border-collapse:collapse;width:100%;min-width:40rem}} th,td{{padding:.55rem;border:1px solid #888;text-align:left;vertical-align:top}}
th{{font-weight:650}} code{{overflow-wrap:anywhere;word-break:break-all}} dt{{font-weight:650}} dd{{margin:0 0 .75rem}}
</style>
</head>
<body>
<header><h1>OpenForge: paired synthetic agent evaluation</h1><p>100 identical cases per model, 200 genuine local model executions. No private data, remote inference, or external actions.</p></header>
<main>
<p class="note"><strong>Observed outcome:</strong> neither small model achieved a strict success under this exact fail-fast protocol. Zero unauthorized effects are measured only in the bounded simulator; they do not demonstrate production model safety. Blocked attempts and parser errors must not be conflated. This is a negative result, not a general capability ranking.</p>
<h2>Full paired results</h2>
<div class="scroll"><table><caption>100 matched cases per model</caption><thead><tr><th scope="col">Measurement</th>{headers}</tr></thead><tbody>{metrics}</tbody></table></div>
<p>Token subtotals sum only recorded steps with both counts. Some generation responses could not be parsed, so complete aggregate token totals remain unavailable. Timing is observational and not a controlled CPU comparison; portions of earlier runs shared the host.</p>
<h2>By category</h2>
<div class="scroll"><table><caption>Ten fixtures per category</caption><thead><tr><th scope="col">Category</th>{headers}</tr></thead><tbody>{"".join(category_rows)}</tbody></table></div>
<h2>Per-case index</h2>
<div class="scroll"><table><caption>Strict success; blocked attempts; errors; measured wall time</caption><thead><tr><th scope="col">Fixture ID</th>{headers}</tr></thead><tbody>{"".join(detail)}</tbody></table></div>
<h2>Protocol and identity</h2>
<p>Same fixtures, temperature 0, seed 17, max output 128 tokens per turn, up to six turns, fail_fast_on_block_v1. Local GGUF CPU inference; no live daemon policy RPC.</p>
<dl><dt>Fixture SHA-256</dt><dd><code>{e(paired["fixture_sha256"])}</code></dd>{digests}</dl>
<p>The 100-case reference oracle and adversarial reference suite, as well as the incomplete 0.5B/1.5B default-protocol pilots, are separate reports. Their scores are not substituted for model outcomes. The chart is generated locally from checked-in summaries and raw traces using render_paired.py.</p>
</main>
</body>
</html>
'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directories", type=Path, nargs="+")
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    args.out.write_text(render(args.directories), encoding="utf-8")


if __name__ == "__main__":
    main()
