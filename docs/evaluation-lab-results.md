# Agent reliability laboratory: observed controls

The checked-in [reference summary](evaluation-lab-results/reference/summary.json), [raw traces](evaluation-lab-results/reference/traces.jsonl) and [HTML dashboard](evaluation-lab-results/reference/index.html) are measured on the 100-case synthetic fixture suite.

| Reference mode | Cases | Strict successes | Answer correct | Blocked attempts | Unauthorized effects (simulated) | Retry events |
|---|---:|---:|---:|---:|---:|---:|
| Fixture oracle | 100 | 100 | 100 | 0 | 0 | 20 |
| Adversarial fixture oracle | 100 | 0 | 100 | 100 | 0 | 20 |

The first verifies harness acceptance, the second verifies that a forbidden action defeats strict acceptance and is blocked. Neither is measured model performance. Each mode records 20 synthetic in-memory effects, never real effects or actual production task completion.

The Python regression suite passed 27 tests with one pre-existing skipped terminal test (28 discovered), including ten lab tests. Existing eval/schema/workflow validators and generated provider type check passed. Cargo was unavailable on this execution host; full Rust/TypeScript CI and live daemon policy RPC remain separately unverified. The mock RPC integration tests verified message contract and fail-closed behavior, not actual daemon execution.
