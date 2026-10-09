# Terminal-Bench 4.0 Qwen pilot

Ten selected tasks from the native Harbor Hub package `terminal-bench/terminal-bench@4.0.0`, using Terminus-2 and `openrouter/qwen/qwen3-coder`. One attempt per task, sequential local Docker execution. This is an exploratory sample, not a representative benchmark score.

None of the original ten TB2 task names appear in TB4. These replacements cover related skills, but differ in difficulty and requirements; their scores are not paired comparisons.

| TB4 task | Work exercised |
| --- | --- |
| session-window-debug | Event processing, late events, state cleanup |
| wal-recovery-ordering | Storage repair and write-ahead log recovery |
| bun-sourcemap-leak | Security repair in a TypeScript build pipeline |
| embedding-drift-monitor | Statistical monitoring and alert debugging |
| vllm-deepseek-streaming | Streaming protocol and tool-call parsing repair |
| react-lead-form | TypeScript form, validation, and data workflow repair |
| nextjs-performance | Web application performance with behavior preservation |
| risk-scorer-replay | Reconstruct behavior from probes and repair a data pipeline |
| production-planning | Database inspection and SQL writeback artifacts |
| rs-archive-clone | Reverse engineering an archive tool by black-box probing |

The official task prompts, agent/verifier timeouts, graders, artifact transfer, container images and resource allocations are unchanged. TB4 uses separate agent and verifier environments; all selected tasks are CPU-only with 4 GiB memory limits per environment. Most request 2 CPUs; `rs-archive-clone` requests 4. All have the official 28,800-second agent timeout. Local AMD64 emulation on an ARM Mac can affect speed and performance-based grading.

## Budget and monitoring

The batch targets $2 and stops on observed spending above $4, measured from its own OpenRouter starting usage. The earlier TB2 pilot is excluded. The external watchdog checks provider usage and Harbor trajectory costs every five seconds; billing latency and an in-flight request can cause overshoot. It also stops after three consecutive billing-check failures. No artificial model turn cap or shortened task timeout is used.

Run from the repository root with credentials in ignored `.env`:

```bash
python3 experiments/harbor-tb4/run.py --limit 4 session-window-debug wal-recovery-ordering bun-sourcemap-leak embedding-drift-monitor vllm-deepseek-streaming react-lead-form nextjs-performance risk-scorer-replay production-planning rs-archive-clone
python3 experiments/harbor-tb4/status.py
python3 experiments/harbor-tb4/summarize.py
harbor view experiments/harbor-tb4/results/jobs --host 127.0.0.1 --port 8089 --no-build
```

The runner refuses to overwrite existing jobs. Native job lockfiles record exact package versions and image identities. Raw results are ignored until reviewed for credentials and size before publication.
