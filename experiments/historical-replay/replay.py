"""Frozen historical prediction + randomized residual correction on public labels.

This is NOT a reproduction of adaptive FAQ or a live cost-saving experiment.
All prediction, tuning, strata and allocation use historical columns only.
The target labels are accessed for evaluation only after the design is frozen.
Requires NumPy. Compact inputs/results are versionable; raw downloads are ignored.
"""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sys
import time

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RESULTS = HERE / "results"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(path, rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    blob = stream.getvalue().encode()
    if path.exists():
        if path.read_bytes() != blob:
            raise FileExistsError(f"Refusing to overwrite completed evidence: {path}")
    else:
        path.write_bytes(blob)


def metadata_scalar(text, field):
    match = re.search(r"^  " + re.escape(field) + r": ([^\n]+)$", text, re.M)
    if match is None:
        raise ValueError(f"Missing metadata field {field}")
    return match.group(1).strip()


def load_swe():
    manifest = json.loads((RESULTS / "swe_download_manifest.json").read_text())
    by_run = {}
    for entry in manifest["files"]:
        if entry["file"]:
            path = HERE / entry["file"]
            if sha256(path) != entry["sha256"]:
                raise ValueError(f"Source changed: {path}")
            by_run.setdefault(entry["run"], {})[path.name] = path
    audit, accepted = [], []
    for run in manifest["runs"]:
        paths = by_run[run]
        metadata = paths["metadata.yaml"].read_text()
        published = float(metadata_scalar(metadata, "resolved")) / 100
        entry = dict(run=run, published_resolved=published,
                     provider=metadata_scalar(metadata, "model_org"),
                     agent_version=metadata_scalar(metadata, "mini-swe-agent_version"),
                     attempts=int(re.search(r"^    attempts: (\d+)$", metadata, re.M).group(1)))
        if "per_instance_details.json" not in paths:
            entry.update(status="excluded_missing_per_instance_table")
            audit.append(entry)
            continue
        rows = json.loads(paths["per_instance_details.json"].read_text())
        if any(set(row) != {"resolved", "cost", "api_calls"} for row in rows.values()):
            raise ValueError("Unexpected schema; audit before proceeding")
        if any(type(row["resolved"]) is not bool for row in rows.values()):
            raise ValueError("Do not coerce missing outcomes into failures")
        if any(not np.isfinite(row["cost"]) or row["cost"] < 0 for row in rows.values()):
            raise ValueError("Invalid costs")
        score = sum(row["resolved"] for row in rows.values()) / len(rows)
        entry.update(tasks=len(rows), per_instance_resolved=score,
                     reported_cost_usd=sum(row["cost"] for row in rows.values()),
                     zero_cost_tasks=sum(row["cost"] == 0 for row in rows.values()),
                     zero_call_tasks=sum(row["api_calls"] == 0 for row in rows.values()))
        # Fixed quality gate, independent of method efficacy: match aggregate to
        # its published one-decimal-percent precision and preserve all 500 IDs.
        if len(rows) != 500 or abs(score - published) > 0.00051:
            entry.update(status="excluded_aggregate_conflict_or_incomplete")
        elif entry["attempts"] != 1 or entry["agent_version"] != "2.0.0":
            entry.update(status="excluded_protocol_metadata")
        else:
            entry.update(status="accepted")
            accepted.append((run, entry["provider"], rows))
        audit.append(entry)
    ids = sorted(accepted[0][2])
    if any(set(rows) != set(ids) for _, _, rows in accepted):
        raise ValueError("Task-ID mismatch; never silently intersect banks")
    names = [run.split("_mini-v2.0.0_", 1)[1] for run, _, _ in accepted]
    y = np.array([[rows[item]["resolved"] for _, _, rows in accepted] for item in ids], dtype=float)
    costs = np.array([[rows[item]["cost"] for _, _, rows in accepted] for item in ids])
    bank = dict(name="swe_v2", ids=ids, models=names, groups=[p for _, p, _ in accepted],
                labels=y, costs=costs, unit="reported_historical_usd")
    write_csv(RESULTS / "swe_v2_outcomes.csv", [dict(task_id=item, **dict(zip(names, y[i]))) for i, item in enumerate(ids)])
    write_csv(RESULTS / "swe_v2_costs.csv", [dict(task_id=item, **dict(zip(names, costs[i]))) for i, item in enumerate(ids)])
    (RESULTS / "swe_source_audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    return bank


def load_stage_e():
    path = ROOT / "experiments/data-audits/results/marin_delphi_gsm8k_flexible.csv"
    with path.open() as stream:
        reader = csv.DictReader(stream)
        names = reader.fieldnames[1:]
        rows = list(reader)
    ids = [row["doc_hash"] for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate document hash")
    labels = np.array([[float(row[name]) for name in names] for row in rows])
    if not np.isin(labels, [0, 1]).all():
        raise ValueError("Expected the observed binary flexible-extract metric")
    return dict(name="marin_stage_e_gsm8k", ids=ids, models=names, groups=names,
                labels=labels, costs=np.ones_like(labels), unit="observed_question_labels")


def historical_design(history):
    """Freeze f, historical power tuning, strata, and residual variance proxy.

    Each historical pseudo-target is predicted from the other historical
    columns. Centering across tasks removes irrelevant model-level intercepts.
    None of these operations inspect the held-out current model.
    """
    if history.ndim != 2 or history.shape[1] < 2:
        raise ValueError("At least two historical columns needed for honest power tuning")
    f = history.mean(axis=1)
    pseudo = (history.sum(axis=1, keepdims=True) - history) / (history.shape[1] - 1)
    centered_p = pseudo - pseudo.mean(axis=0)
    centered_y = history - history.mean(axis=0)
    denominator = np.sum(centered_p ** 2)
    lam = float(np.clip(np.sum(centered_p * centered_y) / denominator, 0, 1)) if denominator else 0.0
    # Stable ID-order tie-breaks; order is independent of target outcomes.
    order = np.argsort(f, kind="stable")
    strata = [np.sort(group) for group in np.array_split(order, 5)]
    historical_residuals = history - lam * pseudo
    variances = np.array([np.mean(np.var(historical_residuals[h], axis=0, ddof=1)) for h in strata])
    return f, lam, strata, np.maximum(variances, 1e-4)


def allocate(sizes, budget, variances=None, proportional_floor=0.):
    """Integer proportional or historical Neyman allocation, >=2 per stratum.

    Use diminishing squared-allocation error when rounding; deterministic and
    independent of current labels/costs. Saturated strata stay at census.
    """
    sizes = np.asarray(sizes, dtype=int)
    if not 2 * len(sizes) <= budget <= sizes.sum():
        raise ValueError("Budget must allow two observations per stratum")
    weights = sizes.astype(float)
    if variances is not None:
        weights *= np.sqrt(variances)
    allocation = np.minimum(sizes, np.maximum(2, np.floor(proportional_floor * budget * sizes / sizes.sum()).astype(int)))
    if allocation.sum() > budget:
        raise ValueError("Budget too small for requested per-stratum floors")
    for _ in range(int(budget - allocation.sum())):
        # Increment minimizing separable sum(w_h^2/n_h), the variance objective.
        # For proportional allocation use w_h=N_h; for Neyman N_h*S_h.
        gain = np.where(allocation < sizes, weights ** 2 / (allocation * (allocation + 1)), -np.inf)
        allocation[int(np.argmax(gain))] += 1
    return allocation


def exact_variance(values, groups, counts):
    """Design variance of a stratified SRSWOR weighted mean, ddof=1."""
    population = len(values)
    variance = 0.0
    for indices, n in zip(groups, counts):
        size = len(indices)
        if n < size:
            variance += (size / population) ** 2 * (1 - n / size) * np.var(values[indices], ddof=1) / n
    return float(variance)


def normal_and_serfling(y, f, lam, costs, groups, counts, permutations):
    """Draw only fixed-design labels, then compute estimates and intervals."""
    population = len(y)
    reps = len(permutations[0])
    estimate = np.full(reps, lam * f.mean())
    variance = np.zeros(reps)
    cost = np.zeros(reps)
    radius = 0.0
    for indices, n, permutations_h in zip(groups, counts, permutations):
        size = len(indices)
        weight = size / population
        selected = indices[permutations_h[:, :n]]
        observed = y[selected] - lam * f[selected]
        estimate += weight * observed.mean(axis=1)
        cost += costs[selected].sum(axis=1)
        if n < size:
            variance += weight ** 2 * (1 - n / size) * observed.var(axis=1, ddof=1) / n
            # Union bound across H strata. This bounded, fixed-budget guarantee
            # does not license adaptive stopping. f in [0,1], lambda in [0,1].
            width_range = 1 + lam * np.ptp(f[indices])
            rho = 1 - (n - 1) / size
            radius += weight * width_range * math.sqrt(rho * math.log(2 * len(groups) / 0.05) / (2 * n))
    return estimate, 1.959963984540054 * np.sqrt(variance), radius, cost


def scenario_history(bank, target, scenario):
    if scenario == "leave_model_out":
        return [j for j in range(len(bank["models"])) if j != target]
    if scenario == "leave_provider_out":
        return [j for j, provider in enumerate(bank["groups"]) if provider != bank["groups"][target]]
    raise ValueError(scenario)


def replay_bank(bank, reps, seed):
    ybank = bank["labels"]
    population = len(ybank)
    budgets = [20, 50, 100, 200, 400, population]
    scenarios = ["leave_model_out"] + (["leave_provider_out"] if bank["name"] == "swe_v2" else [])
    outputs, diagnostics = [], []
    for scenario in scenarios:
        for target, model in enumerate(bank["models"]):
            history_indices = scenario_history(bank, target, scenario)
            history = ybank[:, history_indices]
            f, lam, strata, proxy = historical_design(history)
            # Freeze design before reading the target column.
            y = ybank[:, target]
            costs = bank["costs"][:, target]
            diagnostic = dict(bank=bank["name"], scenario=scenario, target=model,
                              population=population, historical_models=len(history_indices),
                              truth=y.mean(), history_prediction=f.mean(),
                              uncorrected_prediction_bias=f.mean() - y.mean(),
                              lambda_history=lam, variance_y=np.var(y, ddof=1),
                              variance_residual_unit=np.var(y-f, ddof=1),
                              variance_residual_power=np.var(y-lam*f, ddof=1),
                              target_predictor_correlation=np.corrcoef(y,f)[0,1],
                              target_full_cost=costs.sum(), cost_unit=bank["unit"],
                              history_names="|".join(bank["models"][j] for j in history_indices))
            diagnostics.append(diagnostic)
            key = f"{seed}|{bank['name']}|{scenario}|{model}".encode()
            rng = np.random.default_rng(int.from_bytes(hashlib.sha256(key).digest()[:8], "little"))
            srs_permutations = [np.argsort(rng.random((reps, population)), axis=1)]
            strat_permutations = [np.argsort(rng.random((reps, len(group))), axis=1) for group in strata]
            for n in budgets:
                prop = allocate([len(h) for h in strata], n)
                neyman = allocate([len(h) for h in strata], n, proxy)
                guarded = allocate([len(h) for h in strata], n, proxy, proportional_floor=.5)
                methods = [
                    ("uniform", 0., [np.arange(population)], [n], srs_permutations),
                    ("difference_unit", 1., [np.arange(population)], [n], srs_permutations),
                    ("difference_power", lam, [np.arange(population)], [n], srs_permutations),
                    ("stratified", 0., strata, prop, strat_permutations),
                    ("stratified_power", lam, strata, prop, strat_permutations),
                    ("stratified_neyman_power", lam, strata, neyman, strat_permutations),
                    ("stratified_neyman_guarded_power", lam, strata, guarded, strat_permutations),
                ]
                baseline_variance = exact_variance(y, [np.arange(population)], [n])
                for method, coefficient, groups, counts, permutations in methods:
                    estimates, halfwidth, serfling, observed_cost = normal_and_serfling(y, f, coefficient, costs, groups, counts, permutations)
                    errors = estimates - y.mean()
                    design_variance = exact_variance(y - coefficient*f, groups, counts)
                    expected_cost = sum(nh / len(h) * costs[h].sum() for h, nh in zip(groups, counts))
                    outputs.append(dict(bank=bank["name"], scenario=scenario, target=model,
                                        n=n, population=population, method=method, repetitions=reps,
                                        mean_error=float(errors.mean()), rmse=float(np.sqrt(np.mean(errors**2))),
                                        exact_rmse=math.sqrt(design_variance),
                                        variance_ratio_to_uniform=design_variance/baseline_variance if baseline_variance else 0.,
                                        normal_coverage=float(np.mean(np.abs(errors) <= halfwidth + 1e-12)),
                                        normal_mean_halfwidth=float(halfwidth.mean()),
                                        serfling_coverage=float(np.mean(np.abs(errors) <= serfling + 1e-12)),
                                        serfling_halfwidth=serfling,
                                        expected_cost=expected_cost,
                                        mean_sampled_cost=float(observed_cost.mean()),
                                        sampled_cost_p10=float(np.quantile(observed_cost, .1)),
                                        sampled_cost_p90=float(np.quantile(observed_cost, .9)),
                                        full_cost=costs.sum(), cost_unit=bank["unit"],
                                        count_fraction=n/population,
                                        expected_cost_fraction=expected_cost/costs.sum(),
                                        lambda_used=coefficient, allocations="|".join(map(str, counts))))
    return outputs, diagnostics


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repetitions", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=20261011)
    parser.add_argument("--output-tag", default="2026-10-11")
    args = parser.parse_args()
    target = RESULTS / args.output_tag
    # Never overwrite completed evidence while refreshing a report.
    if target.exists():
        raise FileExistsError(f"Use a new --output-tag; preserving {target}")
    start = time.monotonic()
    RESULTS.mkdir(exist_ok=True)
    banks = [load_swe(), load_stage_e()]
    target.mkdir()
    rows, diagnostics = [], []
    for bank in banks:
        result, diagnostic = replay_bank(bank, args.repetitions, args.seed)
        rows.extend(result)
        diagnostics.extend(diagnostic)
        print(f"Completed {bank['name']}: {bank['labels'].shape}", flush=True)
    write_csv(target / "replay.csv", rows)
    write_csv(target / "target_diagnostics.csv", diagnostics)
    manifest = dict(date_local="2026-10-11", created_utc="2026-10-12",
                    seed=args.seed, repetitions=args.repetitions,
                    python=sys.version, numpy=np.__version__, elapsed_seconds=time.monotonic()-start,
                    estimand="Mean of each fixed, already-observed per-task outcome column",
                    selection="Uniform/stratified fixed-budget sampling without replacement",
                    labels="Observed official resolved boolean; Marin GSM8K flexible-extract exact match",
                    interval_note="Normal intervals approximate; fixed-budget Serfling intervals conservative",
                    costs="Historical reported model USD for SWE; counts for Marin. No paid execution or measured deployment savings.",
                    sources={str(p.relative_to(ROOT)):sha256(p) for p in [
                        HERE / "replay.py", RESULTS / "swe_download_manifest.json",
                        ROOT / "experiments/data-audits/results/marin_delphi_gsm8k_flexible.csv"]})
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    print(json.dumps(dict(rows=len(rows), elapsed_seconds=manifest["elapsed_seconds"])))


if __name__ == "__main__":
    main()
