# Google Cloud run

Authorized cloud replacement for the interrupted local TB4 sample. All ten tasks
are attempted from scratch on x86 Linux. Local interrupted trials remain separate.

- Project: `harbor-efficient-evals-261008`
- VM: `harbor-tb4-qwen`, zone `us-central1-a`
- Machine: `e2-custom-12-49152` (12 vCPUs, 48 GiB RAM)
- Storage: 200 GB balanced persistent boot disk
- Billing: education credits, verified $50 remaining before provisioning
- Concurrency: 5; the project has a 12-vCPU global quota
- Runtime: native Harbor 0.24.0, Docker, TB4 package 4.0.0
- Agent/model: Terminus-2, OpenRouter Qwen3-Coder

Official task instructions, resource limits, eight-hour agent timeouts, verifiers,
and artifact transfer remain unchanged. The native job has no automatic trial
retries. The OpenRouter routing cap is $0.35/M input tokens and $2/M output tokens,
allowing Venice alongside the previously available Google and DeepInfra routes.
Default provider load balancing replaces forced price sorting to improve uptime.

The $4 cumulative TB4 model budget includes $0.2442637 from the local attempts.
The cloud watchdog stops on observed cumulative spend of $3.70 to leave headroom
for concurrent requests and delayed usage reporting. This is not a provider-side
hard limit: in-flight requests can still overshoot. Billing unavailability also
stops the job after three consecutive failed checks. Compute and storage charges
are separate and use Google Cloud credits.

The job is a detached systemd service, independent of the laptop. The VM shuts
down two minutes after the runner exits. A cloud-enforced 18-hour maximum runtime
is the fallback, accommodating two waves of eight-hour task budgets plus setup.
Stopping preserves the disk and traces; storage charges continue until deletion.
The service is not enabled at boot, preventing accidental reruns on retrieval.

Outputs persist in `/opt/harbor-evals/results` on the VM. Retrieve them with:

```bash
bash experiments/harbor-tb4/cloud/fetch_traces.sh
```

They are saved into `experiments/harbor-tb4/results/cloud/results` in the local
repository directory, ignored by Git until reviewed. If the VM has stopped,
start it for retrieval, fetch the traces, then stop it again. No cloud resources
should be deleted until the downloaded traces have been verified.

The API key is stored only in a root-readable file under `/etc/harbor`, outside
the output directory. The VM has no attached service account. No cloud keys or
model credentials are committed to Git or included in trace synchronization.
