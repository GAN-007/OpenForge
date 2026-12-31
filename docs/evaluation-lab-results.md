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

The default six-turn exploration was intentionally interrupted at 17/100 Qwen 0.5B and 2/100 Qwen 1.5B cases to switch to the separately versioned fail-fast policy. The final paired comparison will be run on Qwen 0.5B and [SmolLM2 135M Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct) ([Apache-2.0 GGUF community quantization](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF)); original exploratory outcomes are preserved above. No final score is claimed yet.
