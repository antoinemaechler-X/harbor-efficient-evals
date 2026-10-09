# Project context

Stable background; see [STATUS.md](STATUS.md) for current findings and run state.

## User's intent and constraints

- Stanford CS329Z project; ambitious scope is welcome.
- Desired outcome: worthwhile research on efficient agent evaluation, preferably with a useful open-source Harbor contribution.
- Strengths: applied mathematics and statistics. Strong interest in analyzing agent traces.
- Three original directions: reduce number of evaluated tasks; stop long runs early; extract additional information from a few complex, long trajectories.
- Ludwig Schmidt's motivating question: what can be learned about generalization from one task on which an agent works for two days and generates millions of tokens?
- User worked with Skyler Wu on a **sampling-without-replacement extension** of FAQ. Skyler is potentially open to coauthoring new work. We have not seen that extension; do not assume its exact theorem, implementation, or experimental results.
- No existing trace bank supplied. A modest Stanford cluster may be available; hardware and model/API budget remain unspecified. Marin is a possible resource, not a confirmed source of compatible evaluation traces.
- User explicitly authorizes local files, literature caching, code, and in-depth exploration. Preserve evidence and avoid repeatedly refetching sources.
- Paid local and Google Cloud Harbor pilots have since been run; their protocols and results are in the [experiment index](../experiments/README.md).

## Course facts checked on 4 October 2026

From the [course deadlines](https://cs329z.stanford.edu/index.html#deadlines) and [project requirements](https://cs329z.stanford.edu/project.html):

| Milestone | Deadline | Format |
|---|---|---|
| Proposal | Friday 9 October, 11:59 p.m. | 1–2 pages, ICLR format; references excluded |
| Midpoint demo | Wednesday 4 November, 11:59 p.m. | Recorded working prototype, repository link |
| Midway report | Friday 6 November, 11:59 p.m. | 3–4 pages |
| Final report and demo | Finals week, 7–11 December; exact time TBA | 8-page report, reproducible code |

Use Pacific time for planning; recheck deadlines before submitting. Every written milestone requires an AI-use disclosure. The course permits rigorous evaluation work; confirm the proposed evaluator's fit with the project mentor rather than adding an unnecessary LLM controller just to call it an agent.

## Decisions and unresolved questions

1. Do not repackage the existing without-replacement extension as the new project.
2. Do not pitch prefix outcome prediction alone: EarlyEval directly addresses it.
3. Prioritize randomized continuation with explicit score targets and cost accounting; keep checkpoint interventions as a distinct, more ambitious alternative.
4. Start with retrospective replay and a modest live Harbor validation, not a large new training run.
5. Novelty and practical gain are hypotheses, not established findings. A valid, informative negative result is possible.
6. Before expensive experiments: determine usable task/model/scaffold coverage, prefix cost fidelity, exact resources, and maintainer interest. None of these prevents the present research work.

## Initial research baseline (4 October 2026)

Inspected pinned Harbor, FAQ, and EarlyEval source trees; read and cached core papers and related literature; audited public dataset metadata and two raw trace archives; ran 10,000 synthetic audit repetitions per scenario/bank size; implemented an exact stratified binary interval baseline; ran five mathematical tests; exactly enumerated a small interpretation-sensitive FAQ oracle-policy example. No real agent savings have yet been measured.
