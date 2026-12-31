# OpenForge

OpenForge is an open-source AI engineering operating system: a protocol-first control plane for secure, auditable, multi-agent software engineering across CLI, desktop, IDE, web, API, local and remote execution environments.


## What is implemented

The repository contains a working Rust control plane and CLI, SQLite WAL event/state store, hash-linked audit ledger, deterministic DAG scheduler, concurrent task worktrees, integration-branch merge coordinator, policy engine, Docker/local execution backends, model fabric, cost accounting, explicit memory, MCP/ACP process clients, repository indexing, browser worker, TypeScript/Python SDKs, web console, Tauri desktop shell, VS Code extension with inline completion, and JetBrains client.

Model providers currently supported by the built-in fabric are:

- native Ollama HTTP with model discovery/preflight, `keep_alive`, `num_ctx` and `num_gpu`;
- OpenAI-compatible HTTP endpoints, including Ollama's compatibility endpoint, vLLM, LM Studio, OpenRouter-compatible gateways and compatible hosted APIs;
- Anthropic Messages API;
- Google Gemini generateContent API;
- AWS Bedrock Converse through the authenticated AWS CLI.

The provider abstraction is intentionally independent of the canonical OpenForge run/event state.

## Security model

OpenForge separates authorization from containment. Agent policy decides whether an action is allowed, denied or requires approval. Autonomous mode additionally requires an isolated runner. A Git worktree is used for concurrency and review; it is never treated as a malicious-code sandbox.

The daemon binds to `127.0.0.1:8765` by default. Browser CORS is restricted to the local development and Tauri origins compiled into the daemon. Do not expose the local daemon directly to an untrusted network; place remote/team deployments behind authenticated TLS ingress.

The default development policy denies common secret paths, host Git metadata, privilege escalation, SSH, pushes, destructive cluster commands and production-like secret access.

## Quick start

Run `./setup.sh` to install missing local dependencies, build OpenForge, and choose terminal, IDE, native GUI, or browser. Use `./setup.sh --check` for a read-only prerequisite report. See [installation and interface selection](docs/setup.md).

The CLI now connects to the shared daemon by default, including the Sevi connection entered in the GUI. Start the daemon first (or use setup); pass `--standalone` to retain direct-engine operation.

Requirements:

- Rust 1.89 or newer;
- Git;
- one configured model provider;
- Docker when using autonomous mode;
- Node 22 and pnpm 10 for the web/desktop/VS Code surfaces;
- Python 3.10+ for the Python SDK.

Build and test the Rust workspace:

```bash
cargo fmt --all --check
cargo check --workspace --all-targets
cargo test --workspace
```

Initialize OpenForge in an existing Git repository:

```bash
cargo run -p openforge -- init /absolute/path/to/repository
```

The checked-in `openforge.yaml` is local-first and uses the native Ollama provider with Qwen/DeepSeek coding models. The daemon preflights installed models and local RAM, the fabric falls back across eligible candidates, and the web/desktop model panel can pull missing models through the local Ollama MCP server. See [Ollama provider](docs/providers/ollama.md).

Run an engineering objective:

```bash
cargo run -p openforge -- run "Fix the failing tests and verify the application" /absolute/path/to/repository --budget 10 --mode execute
```

Autonomous execution requires the Docker runner:

```bash
docker build -t ghcr.io/gan-007/openforge-runner:latest runners/docker
cargo run -p openforge -- run "Implement and verify the requested change" /absolute/path/to/repository --mode autonomous --docker
```

Start the control-plane API:

```bash
cargo run -p openforge-daemon -- --config openforge.yaml --listen 127.0.0.1:8765
```

Verify the complete local Ollama path:

```bash
./verify-ollama-openforge.sh
```

Build the TypeScript clients:

```bash
corepack enable
pnpm install
pnpm typecheck
pnpm build
```

Build and test the Python SDK:

```bash
python -m pip install -e "python[dev]"
pytest python/tests
```

## AI Evaluation & Observability Lab

Explore [the local synthetic agent benchmark](evals/agent-lab/README.md): 100 distinct cases, local Ollama/GGUF adapters, deterministic safety controls, structured traces, regression comparison, and a standalone HTML dashboard. No hosted API keys required. Reference controls are explicitly separated from measured model inference.

## Sevi gateway setup

In the web or desktop app, open **Model connection → Sevi model gateway**, paste your key, and select **Test & connect**. The preset uses `https://model.sevi.io/cursor` and `auto-select`. The daemon remembers a successfully tested key in an owner-only user configuration file and restores it after restart. See [setup and usage limits](docs/providers/sevi.md).

## Runtime integration surface

The daemon exposes privileged runtime services through policy-gated JSON-RPC: expiring secret leases and revocation, managed ACP processes, MCP tools/resources/prompts, persistent budget reservations and settlement, streamed content-addressed artifact uploads, validated plugin discovery/capability inspection, repository-aware planning, and selectable local, Docker, or Kubernetes execution backends.

The TypeScript and Python SDKs mirror these routes so IDE, web, desktop, CLI, and automation clients share the same control-plane boundary. Kubernetes execution requires explicit workspace/PVC configuration, and autonomous execution still rejects the unisolated local backend.

## Engineering flow

A run is pinned to an immutable base SHA. The planner produces a validated DAG. Runnable independent tasks start from the same accepted integration SHA and execute in separate task worktrees. Successful tasks must satisfy their acceptance commands before they can produce a commit. The merge coordinator cherry-picks accepted task commits into `of/integration/<run-id>`, reruns the relevant acceptance checks against the combined state, and records every step in the event ledger.

The user's original branch is not implicitly modified.

## Memory

Memory is explicit and inspectable. Supported scopes are `session`, `project`, `repository`, `user_rules`, and `agent_experience`.

```bash
openforge memory put --scope project --key architecture --value-json '{"decision":"daemon-first"}'
openforge memory search daemon --scope project
openforge memory forget architecture --scope project
```

## Repository layout

- `crates/`: Rust control plane, execution, routing, policy, protocol, MCP/ACP and CLI/daemon crates.
- `packages/`: TypeScript SDK, UI, web console, desktop frontend, browser worker and VS Code extension.
- `python/`: Python SDK and tests.
- `jetbrains/`: Kotlin IntelliJ-platform client.
- `schemas/`: stable protocol/event/task/plugin contracts.
- `plugins/`: built-in capability-manifested plugins.
- `runners/`: Docker, DevContainer and Kubernetes execution definitions.
- `docs/`: architecture, protocol, security, provider and contribution documentation.
- `evals/`: regression suites for routing, security, repository understanding and multi-agent execution.
- `tests/`: cross-component integration and protocol tests.

## Protocol

The public protocol version is `openforge.protocol.v2`. The daemon exposes JSON-RPC 2.0 at `POST /v1/rpc`, a health endpoint at `GET /health`, authenticated REST adapters, and resumable audit streams at `GET /v1/runs/{id}/events/stream`. See [API documentation](docs/protocols/json-rpc.md). MCP and ACP are implemented as separate interoperability boundaries rather than being confused with the OpenForge canonical API.

See the [repository audit and roadmap](docs/audit/2026-09-20.md) for verified fixes, remaining gaps, the file inventory, and branch/PR analysis.

## License

OpenForge is licensed under Apache-2.0. See `LICENSE`, `NOTICE`, and `THIRD_PARTY_LICENSES/README.md`.
