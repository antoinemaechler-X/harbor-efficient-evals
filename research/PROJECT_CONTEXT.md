# Project context

Stable background; see [STATUS.md](STATUS.md) for current findings and run state.

## User's intent and constraints

- Stanford CS329Z project; ambitious scope is welcome.
- Desired outcome (clarified 9 October 2026): a tested Harbor option for cheaper repeated evaluation, using historical outcomes, with FAQ as the core method and tinyBenchmarks/other methods as alternatives and a real upstream PR as a deliverable. Merge acceptance is not assumed.
- Team: Michael Li and Antoine Maechler, as listed in the teammate draft supplied on 9 October.
- Benchmark focus clarified on 9 October: TB-4 is primary; TB-Science and other available agent benchmarks are possible additions. Older historical banks can support separate replay studies but are not matching history for new task versions.
- Dataset scope clarified on 11 October: the next larger-bank study must use
  **agentic tasks with tool/environment interaction**. MMLU-Pro and other
  conventional question-answering banks are not suitable substitutes. Preserve
  completed math/GSM8K work as methodological background, not agentic evidence.
- Follow-up on 11 October: study FAQ with a practical cap of ten concurrent
  tasks, including initialization and cold start. Keep a frozen task bank,
  target/history split, budgets, seeds and outcome definition across comparisons;
  report changes explicitly. Provide a report with source/protocol detail and
  paper-style plots, always pairing interval efficiency with coverage. Statistical
  batch boundaries and the resource-safe shared queue are separate decisions.
- Proposal framing: bring existing efficient-evaluation methods into practical, scalable Harbor use through a concrete FAQ integration and upstream PR, laying foundations for later adoption of other methods rather than building a generic method-integration platform. User describes the foundation as year-long research involving Antoine Maechler, Skyler Wu, and Emmanuel Candès.
- Strengths: applied mathematics and statistics. Strong interest in analyzing agent traces.
- Three original directions: reduce number of evaluated tasks; stop long runs early; extract additional information from a few complex, long trajectories.
- Ludwig Schmidt's motivating question: what can be learned about generalization from one task on which an agent works for two days and generates millions of tokens?
- User worked with Skyler Wu on a **sampling-without-replacement extension** of FAQ. Skyler is potentially open to coauthoring new work. We have not seen that extension; do not assume its exact theorem, implementation, or experimental results.
- No existing trace bank supplied. A modest Stanford cluster may be available; hardware availability and the total model/API budget remain unspecified. Confirmed credit resources are listed below. Marin is a possible resource, not a confirmed source of compatible evaluation traces.
- User explicitly authorizes local files, literature caching, code, and in-depth exploration. Preserve evidence and avoid repeatedly refetching sources.
- Paid local and Google Cloud Harbor pilots have since been run; their protocols and results are in the [experiment index](../experiments/README.md). Historical credit observations below are not current balances.
- Scheduling preference (9 October 2026): future authorized runs should use a shared queue across task groups, filling available resource-safe slots without waiting for an entire group to finish. Preserve native task timeouts. Leave the currently running Luna experiment unchanged.

## Available compute and API credits

- **Tinker and OpenRouter:** project credits are available, as confirmed by the user. Credentials are configured locally and authentication has been verified; remaining credit amounts are not recorded here.
- **Google Cloud:** available alongside Tinker and OpenRouter for project work. Billing account `01C498-8A2989-8E9570` showed **$300.00 in free-trial credits**, **90 days remaining**, and **$0.00 spent this month** when inspected on 8 October 2026. The user identifies this as their personal Google account. These are trial credits, not a cash balance; recheck remaining credits and expiration before planning paid workloads.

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
3. As of 9 October, prioritize historical-data-assisted task selection in Harbor (FAQ plus a tinyBenchmarks-style candidate). EarlyEval/randomized continuation is a longer-term goal; the earlier prefix-first recommendation is background. Keep explicit score targets and cost accounting.
4. Start with retrospective replay and a modest live Harbor validation, not a large new training run.
5. Novelty and practical gain are hypotheses, not established findings. A valid, informative negative result is possible.
6. Before expensive experiments: determine usable task/model/scaffold coverage, prefix cost fidelity, exact resources, and maintainer interest. None of these prevents the present research work.

## Initial research baseline (4 October 2026)

Inspected pinned Harbor, FAQ, and EarlyEval source trees; read and cached core papers and related literature; audited public dataset metadata and two raw trace archives; ran 10,000 synthetic audit repetitions per scenario/bank size; implemented an exact stratified binary interval baseline; ran five mathematical tests; exactly enumerated a small interpretation-sensitive FAQ oracle-policy example. No real agent savings have yet been measured.
