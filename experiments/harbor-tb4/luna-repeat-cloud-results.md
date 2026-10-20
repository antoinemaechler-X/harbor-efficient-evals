# Corrected Luna experiment results

Completed 2026-10-09. This is a saved final result, not a live monitor. Native Harbor 0.24.0 / TB4 4.0.0 / Codex 0.159.0, Luna max via custom OpenRouter provider and local compaction. Native task settings and eight-hour agent timeouts were preserved.

**Easier batch: 3/5 passed. Repeat batch: 5/15 passed. All 20 attempts completed; 12 graded zeros, zero final Harbor exceptions, zero pending or budget-interrupted attempts.**

| Task | This run | Official selected final attempts |
|---|---:|---:|
| coq-block-bound | 1/1 | 5/5 |
| fin-saccr-rwa | 0/1 | 4/5 |
| freecad-platform-drawing | 0/1 | 4/5 |
| layout-config-recreation2 | 1/1 | 5/5 |
| mp-checkpoint-consolidation | 1/1 | 5/5 |
| react-lead-form | 1/5 | 4/5 |
| risk-scorer-replay | 4/5 | 2/5 |
| rs-archive-clone | 0/5 | 1/5 |

## Cost and runtime

Provider usage delta: **$8.20323688**, including the compatibility preflight. Harbor trajectory total: **$8.19952063**. Difference: $0.00371625; do not assign the entire difference to a specific cause without request-level reconciliation. Including earlier TB4 spending, cumulative model cost is **$10.95123138**, below the $20 ceiling. Google compute/storage costs are separate and not reconciled here.

Runner elapsed: 7.22 hours. Finished at 2026-10-09T23:06:40.736453+00:00. The sequential easy/repeat batch boundary left slots unused while Coq finished. Future runs should use a shared queue; this run was not changed.

## Interpretation and evidence

These outcomes are native rewards, not a blanket attribution of every zero to model capability. The [frozen independent audit](audit-2026-10-09/report.md) verifies matching task contents and sustained local compaction, but identifies provider-comparability unknowns, recovered runtime issues, and grader/specification ambiguities. Its interim counts remain a historical snapshot. The risk attempt with recovered code-mode issues (`gpUDfjt`) ultimately passed. React has 1/5 successes, risk 4/5, archive 0/5; five repeats do not establish true success probabilities. Easy tasks were selected based on official success. No benchmark-wide performance or causal improvement claim is justified.

Finance failed numerical checks; FreeCAD scored 0.8804 against a 0.9 geometry threshold despite 19/19 specification checks. Two React failures (`pjGVMe6`, `qzvwass`) passed all unit tests but failed the additional ledger-repair contract. Retain the audit caveats when interpreting these zeros. Other repeat failures remain native graded zeros; detailed causal attribution is not complete.

Official source: [Harbor job](https://hub.harborframework.com/jobs/38bcca13-9ed9-5cf2-a864-d777ae4c76d1), [saved task selection](cloud/luna-repeat/official-task-selection.json). Official results include replacement history described by the audit; ours had no automatic trial retries.

## Retrieval and credentials

Downloaded **509 files, 369,494,414 bytes**. Every original file size and SHA-256 matched the remote manifest before redaction. Three files from `rs-archive-clone__JufiZZ5` contained the actual OpenRouter credential; exact-key redaction was applied locally and a follow-up scan found zero known-key matches. Rotate that credential. Original evidence remains on the VM disk; do not re-fetch these originals over sanitized copies without reapplying redaction. Five files exceed 10 MiB, including a 186.7 MB model artifact. All raw outputs remain ignored; nothing was pushed.

[Machine summary](luna-repeat-cloud-summary.json); raw traces: `results/luna-repeat-cloud/results/`; manifest and verification: `results/luna-repeat-cloud/`. The service was inactive and disabled at retrieval, with no running Docker containers. VM status confirmed TERMINATED after retrieval; disk preserved. Monitor automation paused.
