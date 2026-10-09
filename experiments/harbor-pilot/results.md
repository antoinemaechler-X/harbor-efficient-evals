# TB2 pilot results

## First results

The first two runs completed with no infrastructure errors. Total model cost
reported by Harbor was $0.10959016, about eleven cents.

| Task | Native reward | Total trial time | Agent turns | Model cost |
| --- | --- | --- | --- | --- |
| fix-git | 1 (pass) | 134.76 seconds | 22 | $0.02508422 |
| nginx-request-logging | 0 (fail) | 144.26 seconds | 41 | $0.08450594 |

Nginx passed seven of eight verifier checks. The log-format check failed:
the generated log lines contained literal backslashes before the status code
and other values. We preserved the failed result without intervention or rerun.
See `summary.json` for tokens, timings, and local trace paths.

The example traces are retained locally under ignored `results/jobs/`:

- [Successful Git recovery trajectory](results/jobs/qwen-fix-git/fix-git__U4sdXTR/agent/trajectory.json)
- [Failed Nginx trajectory](results/jobs/qwen-nginx-request-logging/nginx-request-logging__jHGcsqo/agent/trajectory.json)
- [Nginx verifier output](results/jobs/qwen-nginx-request-logging/nginx-request-logging__jHGcsqo/verifier/test-stdout.txt)

## Ten-task results

All ten selected tasks finished with no agent or verifier timeout and no Harbor
execution exception. Two passed the native binary grader. Total model cost was
**$0.40792628**, confirmed by both Harbor and OpenRouter. The eight additional
tasks cost $0.29833612. Total trial time across both batches was 44 minutes
44 seconds; the SQL verifier alone took 12 minutes 35 seconds.

| Task | Reward | Checks passed | Trial time | Cost |
| --- | --- | --- | --- | --- |
| fix-git | 1 | 2/2 | 2m 15s | $0.0251 |
| nginx-request-logging | 0 | 7/8 | 2m 24s | $0.0845 |
| log-summary-date-ranges | 0 | 1/2 | 1m 58s | $0.0354 |
| cancel-async-tasks (hard) | 1 | 6/6 | 3m 56s | $0.0187 |
| db-wal-recovery | 0 | 5/7 | 4m 8s | $0.0220 |
| fix-code-vulnerability (hard) | 0 | 4/6 | 4m 17s | $0.0713 |
| openssl-selfsigned-cert | 0 | 5/6 | 1m 43s | $0.0117 |
| build-cython-ext | 0 | 9/11 | 5m 46s | $0.0607 |
| query-optimize | 0 | 5/6 | 14m 24s | $0.0074 |
| polyglot-c-py | 0 | 0/1 | 3m 53s | $0.0711 |

Failure observations (the original rewards have not been changed):

- Nginx: literal backslashes in the log fields caused the format check to fail.
- Log aggregation: counts differed from the verifier, including today's ERROR
  count (414 produced versus 370 expected). Root cause has not been independently audited.
- Database recovery: missing records and WAL recovery checks failed; the trace
  shows the agent resorting to guessed values after unsuccessful recovery.
- Vulnerability repair: the agent changed expression loading, while the verifier
  expected CWE-93 reporting and rejection of invalid HTTP header names.
- Certificate: five certificate/file checks passed; the script depended on
  `cryptography`, unavailable in the verifier's Python environment. This deserves
  a separate environment/dependency diagnosis before attributing the failure.
- Cython: the example worked, but a remaining NumPy compatibility error and one
  repository test failed.
- SQL: outputs matched, but median runtime was 1.459s versus the reference's
  1.051s (required at most 1.05 times reference). These are local emulated timings.
- Polyglot: after repeated attempts, the agent submitted C code that did not
  also execute correctly as Python.

See [summary-10.json](summary-10.json) for exact metrics and trace paths. Regenerate
it with `python3 experiments/harbor-pilot/summarize.py`. These ten selected tasks
are a diagnostic pilot, not a representative overall Terminal-Bench score.
