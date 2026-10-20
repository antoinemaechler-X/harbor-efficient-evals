# Luna + Codex TB4 comparison

Ten identical TB4 tasks to the previous Qwen experiment, one attempt each, five concurrent native Harbor Docker trials on the existing Google Cloud VM. Dataset 4.0.0 and task instructions, timeouts, resources, and verifiers remain unchanged.

Codex is pinned to 0.159.0 and reasoning effort max, matching the official GPT-6 Luna submission (official-submission.json). Inference uses the OpenRouter Responses endpoint with the existing key, rather than the direct OpenAI endpoint. The shorthand model ID gpt-6-luna resolved to openai/gpt-6-luna in a successful $0.0000035 compatibility probe. This is a selected paired system comparison, not a reproduction of the full 330-trial leaderboard; both model and harness differ from our Qwen run.

The runner maps the protected OpenRouter environment variable to OPENAI_API_KEY in memory for Harbor's Codex adapter. No key is included in configuration files. Prior TB4 spend plus probe is $1.76948774. The user raised the cumulative model ceiling to $20 after launch; the watchdog requests termination at $19.70 observed. In-flight calls and reporting lag prevent an exact hard limit. Three consecutive billing failures also stop the run. Compute/storage charges are separate and use Google Cloud credits.

Service harbor-luna is not enabled at boot. Outputs are separate at /opt/harbor-luna/results. The old Qwen service stays inactive. Automatic shutdown occurs two minutes after service exit, with the existing 18-hour VM runtime fallback.

Fetch traces with `bash experiments/harbor-tb4/cloud/luna/fetch_traces.sh`. They are saved under the Git-ignored experiments/harbor-tb4/results/luna-cloud/results. The three-minute monitor will retrieve final traces, summarize results and stop the VM. No push is required.

The budget increase was applied by replacing only the supervisor with adopt_watchdog.py. The original Harbor PID 1935 and trials continued uninterrupted. The systemd override uses KillMode=process and ExecStart=/usr/bin/python3 /opt/harbor-luna/adopt_watchdog.py. Budget settings are reloaded from budget.json each polling cycle. Do not relaunch run_cloud.py or create duplicate trials.
