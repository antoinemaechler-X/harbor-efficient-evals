# Luna easier-task and repeat experiment

Completed **2026-10-09**: easy 3/5, repeats 5/15, no final Harbor exceptions. [Final results and caveats](../../luna-repeat-cloud-results.md), [machine summary](../../luna-repeat-cloud-summary.json). All 509 files were retrieved and verified; three local traces were credential-redacted. Do not overwrite sanitized copies with another raw fetch without repeating redaction. No push performed.

Authorized 2026-10-09: five easier tasks once each, then five fresh attempts each on react-lead-form, risk-scorer-replay, and rs-archive-clone (20 trials total). Three concurrent trials fit the VM's 12 CPUs even when 4-CPU tasks coincide. Use native Harbor 0.24.0, TB4 4.0.0, Codex 0.159.0, GPT-6 Luna at max reasoning. Instructions, graders, resources, and eight-hour agent timeouts are unchanged. No automatic trial retries.

Easy tasks selected from the same official Luna job: layout-config-recreation2 5/5, coq-block-bound 5/5, mp-checkpoint-consolidation 5/5, freecad-platform-drawing 4/5, fin-saccr-rwa 4/5. Selection is deliberately based on observed success, not representative benchmark sampling. Repeat tasks had 4/5, 2/5 and 1/5 successes respectively. Five attempts give an exploratory estimate of variability, not proof of the underlying success probability.

The previous route set OPENAI_BASE_URL to OpenRouter while retaining Codex's built-in OpenAI provider. In pinned Codex source, that provider enables remote compaction and WebSockets. The failed runs report Invalid Responses API request during remote compaction. The corrected config declares a custom OpenRouter provider, disables WebSockets, and selects Codex's built-in local summarization path. This changes compaction relative to the official direct-OpenAI route; record it when comparing results. We do not disable compaction or raise context limits.

Source: https://github.com/openai/codex/blob/rust-v0.159.0/codex-rs/model-provider/src/provider.rs (Configured provider capabilities). Forced-compaction preflight must succeed before launch; results stored as preflight-result.json. The preflight's temporary low compaction threshold is NOT used by benchmark jobs.

Existing completed trials remain untouched. Separate remote base /opt/harbor-luna-repeat, service harbor-luna-repeat (not enabled at boot), automatic shutdown two minutes after exit. Existing 18-hour cloud runtime fallback remains. The watchdog covers both sequential native jobs, includes prior TB4 spending $2.747994505 plus the preflight, and polls a live $20 cumulative budget ($19.70 stop threshold). Billing failures stop the job. Costs may overshoot observed threshold while calls are in flight. Compute/storage charged separately to Google credits.

Fetch results with cloud/luna-repeat/fetch_traces.sh from this experiment directory, or bash experiments/harbor-tb4/cloud/luna-repeat/fetch_traces.sh from the repo root. Traces go to Git-ignored results/luna-repeat-cloud/results. Never publish credentials or overwrite previous runs. No push requested.

## Scheduling follow-up

User decision, **2026-10-09**: leave this active run and its native timeouts unchanged. For the next authorized experiment, use a shared queue across task groups so free resource-safe slots can take pending attempts immediately. Preserve group labels for analysis, per-task settings, attempt counts, and cumulative budget enforcement. This is a future implementation requirement, not a deployed runner change or authorization for another run. The existing sequential job boundary is implemented in [run_jobs.py](run_jobs.py).
