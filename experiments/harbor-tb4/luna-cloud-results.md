# Luna + Codex TB4 results

**0/10 native passes: eight runs graded without Harbor exceptions, two agent-process failures.** All ten received reward zero. The two integration failures prevent treating this as ten clean model attempts. No retries or additional model runs were launched.

Luna model cost: $0.97850677, matching Harbor accounting. Total TB4 model spending including Qwen and the compatibility probe: $2.74799451. Elapsed: 50.1 minutes at concurrency five. Compute/storage charges are separate and not reconciled.

| Task | Luna checks passed | Qwen checks passed | Luna cost | Status |
|---|---:|---:|---:|---|
| bun-sourcemap-leak | 20/36 | 24/36 | $0.0346 | Graded, reward 0 |
| embedding-drift-monitor | 10/11 | 5/11 | $0.0335 | Graded, reward 0 |
| nextjs-performance | 2/5 | 0/5 | $0.0812 | Graded, reward 0 |
| production-planning | 16/20 | 7/20 | $0.1013 | Graded, reward 0 |
| react-lead-form | See logs | See logs | $0.1023 | Graded, reward 0 |
| risk-scorer-replay | 2/5 | 2/5 | $0.1946 | Integration error |
| rs-archive-clone | 54/57 | 1/57 | $0.3168 | Integration error |
| session-window-debug | 5/7 | 3/7 | $0.0364 | Graded, reward 0 |
| vllm-deepseek-streaming | 1/5 | 1/5 | $0.0509 | Graded, reward 0 |
| wal-recovery-ordering | 95/97 | 68/97 | $0.0269 | Graded, reward 0 |

Partial test counts are diagnostic only, not an alternative benchmark score.

## Integration findings

risk-scorer-replay and rs-archive-clone ended with NonZeroAgentExitCodeError. Both report: “Error running remote compact task: Invalid Responses API request”. This is a Codex/OpenRouter integration failure, not evidence of model inability to finish. The archive task passed 54/57 checks on its intermediate solution, but its agent run ended in error. Earlier WebSocket 404 reconnects fell back to working HTTP requests.

The Codex version (0.159.0), model, max reasoning setting and TB4 dataset match the published pairing. Our OpenRouter route, selected ten tasks, and one attempt each differ from the official full benchmark. Both model and harness changed relative to Qwen; differences cannot be attributed solely to the model. [Official submission](https://github.com/harbor-framework/terminal-bench/blob/main/leaderboard/submissions/2026-09-30-openai-gpt-6-luna-max-codex.json).

## Traces and cleanup

All 253 remote output files were verified locally against remote file sizes (22,390,542 bytes). No files exceed 10 MB. Exact-key scans found no real credentials locally or remotely. Seven broad sk- pattern matches were confirmed as substrings of encrypted reasoning payloads; no redactions were needed.

Native traces are saved at `results/luna-cloud/results/jobs/luna-codex-tb4-cloud/` (Git-ignored, not pushed). The VM automatically stopped after completion. It was started solely for retrieval; the eval service was inactive and no Docker containers remained. The final VM stop completed after verified retrieval. Monitoring is paused. The persistent disk remains as backup and incurs storage charges.


## Exact official task comparison

Retrieved 2026-10-09 from the [official source job](https://hub.harborframework.com/jobs/38bcca13-9ed9-5cf2-a864-d777ae4c76d1). All 50 trial IDs belong to the published Luna submission; Codex 0.159.0, max reasoning.

| Task | Official Luna successes | Our Luna successes |
|---|---:|---:|
| bun-sourcemap-leak | 0/5 | 0/1 |
| embedding-drift-monitor | 0/5 | 0/1 |
| nextjs-performance | 0/5 | 0/1 |
| production-planning | 0/5 | 0/1 |
| react-lead-form | 4/5 | 0/1 |
| risk-scorer-replay | 2/5 | 0/1 |
| rs-archive-clone | 1/5 | 0/1 |
| session-window-debug | 0/5 | 0/1 |
| vllm-deepseek-streaming | 0/5 | 0/1 |
| wal-recovery-ordering | 0/5 | 0/1 |

Seven selected tasks failed in all five official attempts. The remaining three accounted for 7/50 successes in this subset. Our risk-scorer-replay and rs-archive-clone trials encountered compaction integration errors; react-lead-form was a graded failure. The official archive sample also contains one NonZeroAgentExitCodeError (its underlying cause has not been checked). These findings make zero passes less surprising, but do not validate our provider integration. Task selection should have been informed by this breakdown before the comparison run. No additional model calls were made for this analysis.
