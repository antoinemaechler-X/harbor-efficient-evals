# Research status

Updated **2026-10-09**, from saved repository evidence. This page is not a live
cloud monitor. The [experiment index](../experiments/README.md) links each run.

## What we know

- The working direction is cost-efficient estimation of an unchanged agent's
  full-budget score using partial traces and randomized continuation. The
  estimator draws on established statistics; novelty and practical gain remain
  open. [Design](notes/statistical-design.md).
- Synthetic checks and exact enumerations exist. We have not measured real
  agent evaluation savings. [Evidence](notes/experiments-and-data.md).
- The TB2 Qwen pilot finished at 2/10. Cloud TB4 Qwen finished at 0/10; the first
  Luna run also returned 0/10, with two integration failures. These are selected
  diagnostic tasks, not estimates of overall benchmark performance.
- The corrected Luna run was still active in the **19:06–19:09 UTC Oct 9**
  snapshot: 3 passes, 4 graded zeros, 3 running, 10 pending. Successful local
  compactions support the provider correction; they do not explain every
  failure. [Dated audit](../experiments/harbor-tb4/audit-2026-10-09/report.md).
- OpenThoughts provides a potentially useful multi-model bank, but timeouts and
  task/protocol identity require explicit treatment. Marin has useful static
  outcome data; a dense same-run checkpoint history remains unverified.
  [Data assessment](notes/evaluation-data-sources.md).

## Next questions

1. Preserve and summarize the corrected Luna results when the existing run
   finishes; classify graded failures separately from integration/interruption.
2. Choose the score target and timeout policy before constructing a retrospective
   evaluation bank. Verify task revisions and harness comparability.
3. Test whether prefix information yields savings beyond simpler sampling
   baselines, accounting for prefix costs and uncertainty.
4. Narrow the Harbor contribution once the data and operational constraints are
   clear. Avoid committing to new infrastructure before that evidence exists.

Recorded credit balances and budgets are historical observations. Recheck them
before planning new paid work; see each cloud run's config for its own budget.
