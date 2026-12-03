"""B07 finite-panel evaluation of seed alignment in τ²-bench Retail."""

import argparse
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from itertools import combinations
import json
import math
import os
from pathlib import Path
import random
from statistics import NormalDist


PROJECT = Path(__file__).resolve().parents[1]
REVISION = "989d3285ae669e49503324bdb9981bf14fccedeb"
SOURCE = "sierra-research/tau2-bench"
MODEL_FILES = ("retail-gpt41.json", "retail-o4.json")
MODELS = ("gpt-4.1-2025-04-14", "o4-mini-2025-04-16")
TOTAL_TASKS = 114
DEVELOPMENT_TASKS = 38
TRIALS = 4
BUNDLE_SIZES = range(1, TRIALS + 1)
BOOTSTRAP_SEED = 707031
BOOTSTRAP_REPS = 10_000
TARGET_GAIN = 0.25
MAX_UNDEFINED_SHARE = 0.05
MIN_K3_SUPPORT = 5
SUCCESS_TOLERANCE = 1e-6
INFRASTRUCTURE_ERROR = "infrastructure_error"
TERMINATION_REASONS = frozenset((
    "user_stop", "agent_stop", "max_steps", "timeout", "too_many_errors", "agent_error",
    "user_error", INFRASTRUCTURE_ERROR, "context_window_exceeded", "unexpected_error",
))
DESIGNS = ("unpaired", "shared_task", "shared_task_and_seed")
BOOTSTRAP_METRICS = (
    "variance_unpaired",
    "variance_shared_task",
    "variance_shared_task_and_seed",
    "gain_seed_over_task",
    "variance_reduction_seed_vs_task",
)


class InputError(ValueError):
    """The pinned inputs or run setup require review."""


@dataclass(frozen=True)
class BundleCounts:
    passes_gpt41: int
    passes_o4: int
    joint_aligned: int
    joint_disjoint: int


@dataclass(frozen=True)
class TaskCounts:
    bundles: tuple[BundleCounts, ...]
    k3_same_failure: int
    k3_different_failure: int


def split_tasks(task_ids):
    ordered = sorted(
        task_ids,
        key=lambda task_id: sha256(f"B07-split-v1|{task_id}".encode("utf-8")).digest(),
    )
    return ordered[:DEVELOPMENT_TASKS], ordered[DEVELOPMENT_TASKS:]


def task_counts(gpt41, o4):
    """Enumerate all bundles of distinct runs for one matched task."""
    if any(len(runs) != TRIALS for runs in (gpt41, o4)):
        raise ValueError("Each model must supply four run outcomes per task")
    counts = []
    for size in BUNDLE_SIZES:
        subsets = [frozenset(indices) for indices in combinations(range(TRIALS), size)]
        passes_gpt41 = [all(gpt41[index] for index in subset) for subset in subsets]
        passes_o4 = [all(o4[index] for index in subset) for subset in subsets]
        counts.append(BundleCounts(
            passes_gpt41=sum(passes_gpt41),
            passes_o4=sum(passes_o4),
            joint_aligned=sum(a and b for a, b in zip(passes_gpt41, passes_o4)),
            joint_disjoint=sum(
                a and b
                for first, a in zip(subsets, passes_gpt41)
                for second, b in zip(subsets, passes_o4)
                if first.isdisjoint(second)
            ),
        ))
    both_three = sum(gpt41) == sum(o4) == 3
    same_failure = both_three and all(a == b for a, b in zip(gpt41, o4))
    return TaskCounts(tuple(counts), int(same_failure), int(both_three and not same_failure))


def ratio(numerator, denominator):
    return None if denominator == 0 else numerator / denominator


def bundle_statistics(tasks, size):
    """Use exact integer numerators for the task-uniform finite population."""
    n = len(tasks)
    if not n:
        raise ValueError("At least one task is required")

    counts = [task.bundles[size - 1] for task in tasks]
    bundles = math.comb(TRIALS, size)
    denominator = n * bundles
    squared_denominator = denominator ** 2
    marginal_gpt41 = sum(count.passes_gpt41 for count in counts)
    marginal_o4 = sum(count.passes_o4 for count in counts)
    joint_task = sum(count.passes_gpt41 * count.passes_o4 for count in counts)
    joint_seed = sum(count.joint_aligned for count in counts)
    covariance_task = n * joint_task - marginal_gpt41 * marginal_o4
    covariance_seed = denominator * joint_seed - n * joint_task
    variance_unpaired = (
        marginal_gpt41 * (denominator - marginal_gpt41)
        + marginal_o4 * (denominator - marginal_o4)
    )
    variance_task = variance_unpaired - 2 * covariance_task
    variance_seed = variance_task - 2 * covariance_seed
    if min(variance_unpaired, variance_task, variance_seed) < 0:
        raise ArithmeticError("Negative variance in exact enumeration")

    # Each design has the same marginal bundle distribution on each side.
    stats = {
        "k": size,
        "tasks": n,
        "bundles_per_model_per_task": bundles,
        "runs_per_difference": 2 * size,
        "gpt41_all_success_mean": marginal_gpt41 / denominator,
        "o4_all_success_mean": marginal_o4 / denominator,
        "mean_difference_all_designs": (marginal_gpt41 - marginal_o4) / denominator,
        "variance_unpaired": variance_unpaired / squared_denominator,
        "variance_shared_task": variance_task / squared_denominator,
        "variance_shared_task_and_seed": variance_seed / squared_denominator,
        "covariance_task": covariance_task / squared_denominator,
        "covariance_seed": covariance_seed / squared_denominator,
        "variance_reduction_seed_vs_task": 2 * covariance_seed / squared_denominator,
        "absolute_variance_change_seed_vs_task": abs(2 * covariance_seed) / squared_denominator,
        "gain_task_over_unpaired": ratio(2 * covariance_task, variance_unpaired),
        "gain_seed_over_unpaired": ratio(2 * (covariance_task + covariance_seed), variance_unpaired),
        "gain_seed_over_task": ratio(2 * covariance_seed, variance_task),
        "undefined_seed_gain_reason": "shared_task_variance_zero" if variance_task == 0 else None,
    }
    if 2 * size <= TRIALS:
        disjoint_choices = math.comb(TRIALS - size, size)
        # The same number of disjoint partners is available for every subset.
        joint_disjoint = sum(count.joint_disjoint for count in counts)
        variance_disjoint = disjoint_choices * (
            (marginal_gpt41 + marginal_o4) * denominator - (marginal_gpt41 - marginal_o4) ** 2
        ) - 2 * joint_disjoint * denominator
        stats["shared_task_disjoint_indices"] = {
            "ordered_bundle_pairs_per_task": bundles * disjoint_choices,
            "variance": variance_disjoint / (squared_denominator * disjoint_choices),
        }
    if size == 3:
        same = sum(task.k3_same_failure for task in tasks)
        different = sum(task.k3_different_failure for task in tasks)
        if 16 * n * covariance_seed != (3 * same - different) * squared_denominator:
            raise ArithmeticError("The k=3 failure-key formula disagrees with enumeration")
        oracle_reduction_numerator = 6 * (same + different) * n
        stats.update(
            k3_same_failure_key=same,
            k3_different_failure_key=different,
            k3_support_tasks=same + different,
            oracle_variance_reduction=oracle_reduction_numerator / squared_denominator,
            oracle_gain=ratio(oracle_reduction_numerator, variance_task),
            oracle_below_target_on_panel=(
                None if variance_task == 0 else 4 * oracle_reduction_numerator < variance_task
            ),
        )
    if size == TRIALS and covariance_seed != 0:
        raise ArithmeticError("k=4 must have zero seed covariance")
    return stats


def percentile_interval(values):
    ordered = sorted(values)
    if not ordered:
        return None

    def interpolate(probability):
        rank = (len(ordered) - 1) * probability
        lower = math.floor(rank)
        upper = math.ceil(rank)
        return ordered[lower] + (rank - lower) * (ordered[upper] - ordered[lower])

    return {"lower": interpolate(0.05), "upper": interpolate(0.95)}


def bootstrap(tasks, repetitions=BOOTSTRAP_REPS):
    rng = random.Random(BOOTSTRAP_SEED)
    distributions = {
        size: {metric: [] for metric in BOOTSTRAP_METRICS} for size in BUNDLE_SIZES
    }
    differences = {1: [], 2: []}
    for _ in range(repetitions):
        sample = rng.choices(tasks, k=len(tasks))
        draw = {size: bundle_statistics(sample, size) for size in BUNDLE_SIZES}
        for size in BUNDLE_SIZES:
            for metric in BOOTSTRAP_METRICS:
                value = draw[size][metric]
                if value is not None:
                    distributions[size][metric].append(value)
        primary = draw[3]["gain_seed_over_task"]
        for size in differences:
            exploratory = draw[size]["gain_seed_over_task"]
            if primary is not None and exploratory is not None:
                differences[size].append(exploratory - primary)

    return {
        "seed": BOOTSTRAP_SEED,
        "repetitions": repetitions,
        "analysis_unit": "task with all four runs for both models",
        "interval": "90% two-sided percentile with linear interpolation",
        "by_k": {
            size: {
                "intervals": {metric: percentile_interval(values) for metric, values in metrics.items()},
                "defined_seed_gain_draws": len(metrics["gain_seed_over_task"]),
                "undefined_seed_gain_share": (
                    repetitions - len(metrics["gain_seed_over_task"])
                ) / repetitions,
            }
            for size, metrics in distributions.items()
        },
        "exploratory_gain_minus_k3": {
            size: {
                "interval": percentile_interval(values),
                "defined_draws": len(values),
                "undefined_share": (repetitions - len(values)) / repetitions,
            }
            for size, values in differences.items()
        },
    }


def assess_primary(stats, bootstrap_result):
    result = bootstrap_result["by_k"][3]
    interval = result["intervals"]["gain_seed_over_task"]
    limitations = []
    if stats["gain_seed_over_task"] is None:
        limitations.append("shared_task_variance_zero")
    if result["undefined_seed_gain_share"] > MAX_UNDEFINED_SHARE:
        limitations.append("undefined_bootstraps_exceed_five_percent")
    if stats["k3_support_tasks"] < MIN_K3_SUPPORT:
        limitations.append("fewer_than_five_seed_sensitive_tasks")
    if interval is None:
        limitations.append("no_defined_bootstrap_interval")

    outcome = "evidence_insufficient"
    if not limitations:
        if interval["lower"] >= TARGET_GAIN:
            outcome = "passes_first_round"
        elif interval["upper"] < TARGET_GAIN:
            outcome = "practical_gain_falsified"
    return {
        "outcome": outcome,
        "threshold": TARGET_GAIN,
        "limitations": limitations,
        "upper_bound_at_or_below_zero": interval["upper"] <= 0 if not limitations else None,
        "oracle_below_target_on_panel": stats["oracle_below_target_on_panel"],
    }


def power_plan(primary):
    normal = NormalDist()
    critical = normal.inv_cdf(0.95) + normal.inv_cdf(0.80)
    costs = {}
    for design in DESIGNS:
        variance = primary[f"variance_{design}"]
        costs[design] = {
            "difference_draws_by_effect": {
                str(effect): math.ceil(critical ** 2 * variance / effect ** 2)
                for effect in (0.03, 0.05)
            },
            "minimum_detectable_difference_at_panel_size": critical * math.sqrt(variance / primary["tasks"]),
            "task_draws_per_difference": 2 if design == "unpaired" else 1,
            "degenerate_variance": variance == 0,
        }
    return {
        "one_sided_alpha": 0.05,
        "power": 0.80,
        "difference_draws_for_minimum_detectable_difference": primary["tasks"],
        "runs_per_difference": primary["runs_per_difference"],
        "by_design": costs,
    }


def json_digest(value):
    return sha256(json.dumps(value, sort_keys=True).encode("utf-8")).hexdigest()


def read_json(path):
    try:
        raw = path.read_bytes()
        return raw, json.loads(raw)
    except (OSError, ValueError) as error:
        raise InputError(f"Cannot read valid JSON from {path.name}") from error


def validate_config(info, expected, model_file):
    try:
        actual = {
            "generation_git_commit": info["git_commit"],
            "number_trials": info["num_trials"],
            "max_steps": info["max_steps"],
            "max_errors": info["max_errors"],
            "user_model": info["user_info"]["llm"],
            "user_model_temperature": info["user_info"]["llm_args"]["temperature"],
            "agent_model": info["agent_info"]["llm"],
            "declared_seed": info["seed"],
            "user_configuration_sha256": json_digest(info["user_info"]),
            "environment_configuration_sha256": json_digest(info["environment_info"]),
        }
    except (KeyError, TypeError) as error:
        raise InputError(f"Missing required generation configuration in {model_file}") from error
    for field, value in actual.items():
        if value != expected.get(field):
            raise InputError(f"Generation configuration mismatch for {field} in {model_file}")
    if actual["number_trials"] != TRIALS or expected.get("domain") != "retail":
        raise InputError(f"Unexpected run design in {model_file}")
    return actual


def index_runs(payload, model_file):
    try:
        definitions = payload["tasks"]
        simulations = payload["simulations"]
    except (KeyError, TypeError) as error:
        raise InputError(f"Missing task or simulation data in {model_file}") from error
    if not isinstance(definitions, list) or not isinstance(simulations, list):
        raise InputError(f"Invalid task or simulation container in {model_file}")

    definitions_by_id = {}
    for task in definitions:
        task_id = task.get("id") if isinstance(task, dict) else None
        if not isinstance(task_id, str) or not task_id or task_id in definitions_by_id:
            raise InputError(f"Missing or invalid task definition ID in {model_file}")
        definitions_by_id[task_id] = task

    by_task = {task_id: {} for task_id in definitions_by_id}
    for run in simulations:
        try:
            task_id, trial, seed = run["task_id"], run["trial"], run["seed"]
        except (KeyError, TypeError) as error:
            raise InputError(f"Missing required run key in {model_file}") from error
        if not isinstance(task_id, str) or task_id not in by_task:
            raise InputError(f"Simulation without a matching task definition in {model_file}")
        if type(trial) is not int or type(seed) is not int:
            raise InputError(f"Invalid trial or seed in {model_file} for task {task_id}")
        key = trial, seed
        if key in by_task[task_id]:
            raise InputError(f"Duplicate (task_id, trial, seed) in {model_file} for task {task_id}")
        by_task[task_id][key] = run

    for task_id, runs in by_task.items():
        if len(runs) != TRIALS or len({trial for trial, _ in runs}) != TRIALS:
            raise InputError(f"Expected four distinct trial keys in {model_file} for task {task_id}")
    return definitions_by_id, by_task


def load_pinned_panel(data_dir, provenance_path):
    provenance_raw, provenance = read_json(provenance_path)
    if not isinstance(provenance, dict) or (
        provenance.get("revision"), provenance.get("source")
    ) != (REVISION, SOURCE):
        raise InputError("Unexpected input provenance or release revision")

    receipts = {}
    definitions_by_model = []
    runs_by_model = []
    configs = []
    for model, model_file in zip(MODELS, MODEL_FILES):
        try:
            file_receipt = provenance["files"][model_file]
            config = provenance["generation_metadata"][model_file]
            expected_hash, expected_bytes = file_receipt["sha256"], file_receipt["bytes"]
            raw = (data_dir / model_file).read_bytes()
            actual_hash = sha256(raw).hexdigest()
            if len(raw) != expected_bytes or actual_hash != expected_hash:
                raise InputError(f"Pinned length or SHA256 mismatch for {model_file}")
            payload = json.loads(raw)
            observed_config = validate_config(payload["info"], config, model_file)
        except (KeyError, TypeError, OSError, json.JSONDecodeError, UnicodeError) as error:
            raise InputError(f"Missing or invalid pinned input data for {model_file}") from error

        if observed_config["agent_model"] != model:
            raise InputError(f"Unexpected model identity in {model_file}")
        definitions, runs = index_runs(payload, model_file)
        tasks = len(runs)
        run_count = sum(map(len, runs.values()))
        if tasks != TOTAL_TASKS or tasks != file_receipt.get("tasks"):
            raise InputError(f"Unexpected number of tasks in {model_file}")
        if run_count != file_receipt.get("runs") or run_count != file_receipt.get("unique_task_trial_seed"):
            raise InputError(f"Unexpected number of run keys in {model_file}")
        receipts[model_file] = {"sha256": actual_hash, "bytes": len(raw), "tasks": tasks, "runs": run_count}
        definitions_by_model.append(definitions)
        runs_by_model.append(runs)
        configs.append(observed_config)

    first_defs, second_defs = definitions_by_model
    if first_defs != second_defs:
        raise InputError("Task definitions differ between models")
    first_config, second_config = configs
    for field in first_config.keys() - {"agent_model"}:
        if first_config[field] != second_config[field]:
            raise InputError(f"Generation configuration differs between models for {field}")

    first_runs, second_runs = runs_by_model
    for task_id in first_defs:
        if first_runs[task_id].keys() != second_runs[task_id].keys():
            raise InputError(f"Run keys differ between models for task {task_id}")

    receipts["provenance_sha256"] = sha256(provenance_raw).hexdigest()
    receipts["generation_configuration_by_model"] = dict(zip(MODELS, configs))
    return first_runs, second_runs, receipts


def finite_json_number(value):
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def official_success(reward):
    return 1 - SUCCESS_TOLERANCE <= reward <= 1 + SUCCESS_TOLERANCE


def run_reward(run):
    reward_info = run.get("reward_info")
    return reward_info.get("reward") if isinstance(reward_info, dict) else None


def audit_runs(task_ids, panel):
    """Inspect required fields for the selected tasks without scoring runs."""
    audit = {}
    for model, runs_by_task in zip(MODELS, panel):
        issues = Counter()
        reasons = Counter()
        examples = []
        for task_id in task_ids:
            for (trial, seed), run in sorted(runs_by_task[task_id].items()):
                reason = run.get("termination_reason")
                problems = []
                if not isinstance(reason, str) or reason not in TERMINATION_REASONS:
                    problems.append("missing_or_unrecognized_termination_reason")
                else:
                    reasons[reason] += 1
                if reason == INFRASTRUCTURE_ERROR:
                    problems.append("infrastructure_error")
                if not finite_json_number(run_reward(run)):
                    problems.append("missing_or_invalid_reward")
                issues.update(problems)
                if problems:
                    examples.append({"task_id": task_id, "trial": trial, "seed": seed, "issues": problems})
        audit[model] = {
            "runs": len(task_ids) * TRIALS,
            "termination_reasons": dict(reasons),
            "issues": dict(issues),
            "affected_runs": examples,
        }
    return audit


def score_tasks(task_ids, panel):
    scores = []
    nonbinary = Counter()
    for task_id in task_ids:
        outcomes = []
        for model, runs_by_task in zip(MODELS, panel):
            runs = sorted(runs_by_task[task_id].items())
            rewards = [run_reward(run) for _, run in runs]
            nonbinary[model] += sum(reward not in (0, 1) for reward in rewards)
            outcomes.append(tuple(official_success(reward) for reward in rewards))
        scores.append(task_counts(*outcomes))
    return scores, dict(nonbinary)


def summarize_costs(task_ids, panel):
    fields = ("duration", "agent_cost", "user_cost")
    per_run = {}
    for model, runs_by_task in zip(MODELS, panel):
        runs = [run for task_id in task_ids for run in runs_by_task[task_id].values()]
        per_run[model] = {}
        for field in fields:
            valid = [run[field] for run in runs if finite_json_number(run.get(field)) and run[field] >= 0]
            per_run[model][field] = {
                "observed_runs": len(valid),
                "mean": math.fsum(valid) / len(runs) if len(valid) == len(runs) else None,
            }

    def combined_mean(selected_fields):
        means = [per_run[model][field]["mean"] for model in MODELS for field in selected_fields]
        return None if None in means else math.fsum(means)

    duration = combined_mean(("duration",))
    cost = combined_mean(("agent_cost", "user_cost"))
    return {
        "observed_per_run_by_model": per_run,
        "expected_per_difference_all_designs_by_k": {
            size: {
                "runs": 2 * size,
                "summed_recorded_duration": None if duration is None else size * duration,
                "summed_recorded_agent_and_user_cost": None if cost is None else size * cost,
            }
            for size in BUNDLE_SIZES
        },
    }


def verify_development_report(path, report):
    _, development = read_json(path)
    if not isinstance(development, dict) or (
        development.get("phase") != "development"
        or development.get("status") != "development_audit_passed"
    ):
        raise InputError("A successful development audit is required for holdout scoring")
    for field in ("code_sha256", "inputs", "split_sha256"):
        if development.get(field) != report[field]:
            raise InputError(f"Development and holdout disagree on {field}")


def evaluate(phase, data_dir, provenance_path, development_report=None):
    report = {
        "phase": phase,
        "code_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "pinned_release_revision": REVISION,
    }
    try:
        first_runs, second_runs, receipts = load_pinned_panel(data_dir, provenance_path)
        panel = first_runs, second_runs
        development, holdout = split_tasks(first_runs)
        task_ids = development if phase == "development" else holdout
        report["inputs"] = receipts
        report["split_sha256"] = json_digest({"development": development, "holdout": holdout})
        report["task_ids"] = task_ids
        report["task_count"] = len(task_ids)
        report["tasks_with_reused_numeric_seed"] = sum(
            len({seed for _, seed in first_runs[task_id]}) < TRIALS for task_id in task_ids
        )
        if phase == "holdout":
            verify_development_report(development_report, report)
        audit = audit_runs(task_ids, panel)
        report["audit"] = audit
        if any(model_audit["issues"] for model_audit in audit.values()):
            raise InputError("The selected task panel contains unscorable runs; see the input audit")
    except InputError as error:
        report.update(status="blocked_input_review", decision="INCONCLUSIVE", input_error=str(error))
        return report

    if phase == "development":
        report["status"] = "development_audit_passed"
        return report

    tasks, nonbinary = score_tasks(task_ids, panel)
    scans = {size: bundle_statistics(tasks, size) for size in BUNDLE_SIZES}
    primary = scans[3]
    uncertainty = bootstrap(tasks)
    for size in (1, 2):
        gain, primary_gain = scans[size]["gain_seed_over_task"], primary["gain_seed_over_task"]
        scans[size]["exploratory_gain_minus_k3"] = None if None in (gain, primary_gain) else gain - primary_gain
    report.update(
        status="holdout_evaluation_completed",
        comparison_direction=f"{MODELS[0]} minus {MODELS[1]}",
        shared_task_and_seed_label="shared task and aligned (trial, seed) rerun keys",
        raw_nonbinary_rewards_by_model=nonbinary,
        by_k=scans,
        bootstrap=uncertainty,
        primary_decision=assess_primary(primary, uncertainty),
        fixed_sample_power_plan_k3=power_plan(primary),
        cost=summarize_costs(task_ids, panel),
    )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("development", "holdout"))
    parser.add_argument("--output", type=Path, help="default: b07.json under ICML_RUN_DIR")
    parser.add_argument("--data-dir", type=Path, default=PROJECT / "data" / "tau2")
    parser.add_argument("--provenance", type=Path, default=PROJECT / "research" / "input_provenance.json")
    parser.add_argument("--development-report", type=Path)
    args = parser.parse_args()
    if args.phase == "holdout" and args.development_report is None:
        parser.error("holdout requires --development-report from the locked script")
    if args.output is None:
        run_dir = os.environ.get("ICML_RUN_DIR")
        if not run_dir:
            parser.error("specify --output or set ICML_RUN_DIR")
        args.output = Path(run_dir) / "b07.json"
    if args.output.exists():
        parser.error("--output must be a new path")
    if not args.output.parent.is_dir():
        parser.error("--output requires an existing parent directory")
    report = evaluate(args.phase, args.data_dir, args.provenance, args.development_report)
    with args.output.open("x", encoding="utf-8") as destination:
        json.dump(report, destination, indent=2, ensure_ascii=False, allow_nan=False)
        destination.write("\n")
    print(f"{report['status']}: {args.output}")
    return 2 if report["status"] == "blocked_input_review" else 0


if __name__ == "__main__":
    raise SystemExit(main())
