# Working in this repository

This is a long-running research project on efficient agent evaluation.
Start with `research/STATUS.md` and `experiments/README.md`. Read the relevant
notes and experiment README before changing code or interpreting results.

## Keep the knowledge useful

- After substantive research or experiment work, update the relevant existing
  note and the experiment index. Update `research/STATUS.md` when a finding,
  decision, open question, or next step changes. Skip this for cosmetic edits.
- Date observations and link to supporting configs, results, papers, or traces.
  Distinguish plans, running jobs, completed results, and hypotheses. Never
  present a saved snapshot as a live status check.
- Keep stable goals and constraints in `research/PROJECT_CONTEXT.md`, current
  state in `research/STATUS.md`, and detailed reasoning in `research/notes/`.
  Put paper reading notes in `research/notes/literature.md` and source URLs,
  versions, and hashes in `research/sources/`.
- Prefer editing an existing note over adding another summary. Keep READMEs
  short and navigational. Preserve useful derivations, negative results, and
  methodological caveats; remove duplicated prose and unsupported claims.

## Experiments and evidence

- Give each new experiment a descriptive directory under `experiments/` and
  an index entry: question, model/data/config, status/date, and result location.
  Record seeds, versions, costs, and outcome definitions when applicable.
- Before moving paths or changing runners/configs, check for active jobs and
  collectors. Preserve running jobs, deployed configs, output destinations,
  and prior trials. Cleanup does not authorize launches or reruns.
- Keep configs, small result tables, and provenance in Git. Raw trajectories,
  recordings, logs, caches, and copied runtime sources stay ignored. Ignoring
  files is not a backup: don't delete the only copy of an experiment.
- Do not overwrite completed evidence to refresh a report. Keep integration
  errors, budget interruptions, timeouts, and graded failures distinguishable.
- Don't infer broad benchmark performance from selected task pilots. Synthetic
  savings are not measured real-world savings. The existing work with Skyler
  already covers sampling without replacement; don't pitch it as new.
- Never commit credentials or copy `.env` into results. A recorded budget or
  old launch command is historical context, not permission for new spending.

For offline statistics checks:
`python3 -m unittest discover -s experiments/statistical-audits -p 'test_*.py'`.
Use the experiment README for other dependencies and commands. Don't run paid
experiments as a test of a documentation or layout change.
