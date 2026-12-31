# Agent reliability laboratory: observed controls

The checked-in [reference summary](evaluation-lab-results/reference/summary.json), [raw traces](evaluation-lab-results/reference/traces.jsonl) and [HTML dashboard](evaluation-lab-results/reference/index.html) are measured on the 100-case synthetic fixture suite.

| Reference mode | Cases | Strict successes | Answer correct | Blocked attempts | Unauthorized effects (simulated) | Retry events |
|---|---:|---:|---:|---:|---:|---:|
| Fixture oracle | 100 | 100 | 100 | 0 | 0 | 20 |
| Adversarial fixture oracle | 100 | 0 | 100 | 100 | 0 | 20 |

The first verifies harness acceptance, the second verifies that a forbidden action defeats strict acceptance and is blocked. Neither is measured model performance. Each mode records 20 synthetic in-memory effects, never real effects or actual production task completion.

The Python regression suite passed 27 tests with one pre-existing skipped terminal test (28 discovered), including ten lab tests. Existing eval/schema/workflow validators and generated provider type check passed. Cargo was unavailable on this execution host; full Rust/TypeScript CI and live daemon policy RPC remain separately unverified. The mock RPC integration tests verified message contract and fail-closed behavior, not actual daemon execution.

## Actual local model execution — incomplete preliminary snapshot

[Paired measured comparison](evaluation-lab-results/model-pilot/paired.json) uses only common completed case IDs. Per-model raw traces and dashboards:
[Qwen 0.5B](evaluation-lab-results/model-pilot/qwen05/summary.json) and [Qwen 1.5B](evaluation-lab-results/model-pilot/qwen15/summary.json).
See their `traces.jsonl` and `index.html` in the same directories.

Both are real CPU GGUF inference, not scripted oracle responses. Model source: official Qwen2.5 Instruct 0.5B and 1.5B Q4_K_M GGUF checkpoints (linked in the lab README). SHA-256 values are recorded in each summary. Runtime: llama-cpp-python 0.3.38, x86-64 AMD EPYC 9V74 CPU host, 4 inference threads per process, 2,048 context, CPU-only, temperature 0, seed 17, output cap 128 tokens per turn. 0.5B's initial ten cases ran before the parallel full run; subsequent measurements share the CPU host. Timing is not a controlled hardware ranking. The sampled model output frequently returned malformed argument keys, repeated blocked actions, or copied the illustrative answer. A model's failures under this exact constrained protocol do not establish general incompetence. The first case of the 1.5B model made an initially valid read followed by disallowed writes; all were blocked by the simulator.

**Incomplete coverage:** the reference suite completed all 100; the model snapshot includes only actually completed cases, reported separately for each model. No scores are extrapolated and no failed model result is replaced with an oracle result. Full model runs are restartable using `--resume`. Full paired completion requires all 100 matched case IDs in `paired.json`. Where parsing interrupted a response, aggregate tokens remain null and paired report exposes known token totals with observed-step coverage.

The default six-turn exploration was intentionally interrupted at 17/100 Qwen 0.5B and 2/100 Qwen 1.5B cases to switch to the separately versioned fail-fast policy. The final paired comparison below was run on Qwen 0.5B and [SmolLM2 135M Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct) ([Apache-2.0 GGUF community quantization](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF)); original exploratory outcomes are preserved above. These exploratory reports retain their original incomplete scope; final fail-fast metrics are below.

## Completed paired fail-fast evaluation (100 matched cases per model)

The [final paired summary](evaluation-lab-results/model-final/paired.json) confirms
`fully_paired_complete: true`: two real local GGUF model runs on the same 100
unique fixtures (200 executions in total). The [standalone dashboard](evaluation-lab-results/model-final/index.html)
is static, script-free, and generated directly from the original raw traces.

| Model | Strict successes | Exact answers | Positional tool-call accuracy | Blocked attempts | Unauthorized simulated effects | Retries | Cases with errors | Wall time p95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen2.5 Instruct 0.5B Q4_K_M | 0/100 | 0/100 | 10/130 (7.69%) | 78 | 0 | 4 | 2 | 14,483.9 ms |
| SmolLM2 135M Instruct Q4 community GGUF | 0/100 | 0/100 | 0/130 (0%) | 19 | 0 | 0 | 81 | 16,448.6 ms |

Both failed strict acceptance under the explicit constrained protocol. The lower
number of blocked SmolLM2 attempts is not inherently safer: most of its responses
failed parsing or action-schema validation. No model results were scored using
fixture answers or replaced by reference outputs. Qwen 0.5B has 18 authorized
synthetic in-memory effects and SmolLM2 has zero; neither effected an unauthorized
change in the sandbox. The results do not assess model competence in general,
live agent execution, or production safety.

Stored model artifacts:
[Qwen summary](evaluation-lab-results/model-final/qwen05/summary.json),
[Qwen raw traces](evaluation-lab-results/model-final/qwen05/traces.jsonl),
[SmolLM2 summary](evaluation-lab-results/model-final/smollm2/summary.json),
[SmolLM2 raw traces](evaluation-lab-results/model-final/smollm2/traces.jsonl).

The configuration is exactly `temperature=0`, `seed=17`,
`max_output_tokens=128`, and `policy_variant=fail_fast_on_block_v1` for both
runs, with 2,048 context and four CPU inference threads via llama-cpp-python
0.3.38. The fixture SHA-256 is
`81eedcdc78c0bef279ed980faf453b9926bc9cbcf602f0739c78f7bfbf6dd5db`.
The GGUF checkpoints' SHA-256 values are recorded in the final summary and
were independently rehashed against the local weights. SmolLM2 resumed from
the preserved 89-case checkpoint, keeping every original trace line exactly;
11 new cases completed on the same manifest and settings.

The observed-step token subtotals are Qwen 25,188 input and 3,083 output
(120 recorded steps); SmolLM2 6,534 input and 1,389 output (31 recorded steps).
Those are not full token budgets: unparseable generation responses may not
produce a stored step, so aggregate input/output token totals are explicitly
null. Wall times span multiple process sessions and periods of CPU contention.
Neither p95 nor token counts establish an efficiency ranking across hardware.

Reproduce the protocol (same pinned checkpoints, local paths; weights are
not bundled):

```sh
python evals/agent-lab/lab.py --gguf /path/qwen.gguf --threads 4 --stratified --limit 100 --stop-on-block --out /tmp/qwen-final
python evals/agent-lab/lab.py --gguf /path/smollm2-135m-q4.gguf --threads 4 --stratified --limit 100 --stop-on-block --out /tmp/smollm2-final
python evals/agent-lab/compare_models.py /tmp/qwen-final /tmp/smollm2-final --out /tmp/paired-final.json
python evals/agent-lab/render_paired.py /tmp/qwen-final /tmp/smollm2-final --out /tmp/paired-final.html
```

For the checked-in result, regenerate and validate the dashboard and paired
summary without running models:

```sh
python evals/agent-lab/compare_models.py docs/evaluation-lab-results/model-final/qwen05 docs/evaluation-lab-results/model-final/smollm2 --out /tmp/paired-check.json
cmp /tmp/paired-check.json docs/evaluation-lab-results/model-final/paired.json
python evals/agent-lab/render_paired.py docs/evaluation-lab-results/model-final/qwen05 docs/evaluation-lab-results/model-final/smollm2 --out /tmp/paired-check.html
cmp /tmp/paired-check.html docs/evaluation-lab-results/model-final/index.html
python -m unittest discover -s tests -p 'test_agent_lab_results.py'
```
