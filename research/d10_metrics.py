"""D10 offline metrics. Only complete matched triplets contribute to estimates."""
from collections import defaultdict
from itertools import product
import math
import random
from statistics import mean, median


def quantile(values, probability):
    ordered = sorted(values)
    point = (len(ordered) - 1) * probability
    lower, upper = math.floor(point), math.ceil(point)
    return ordered[lower] + (point - lower) * (ordered[upper] - ordered[lower])


def distribution(values):
    return {"median_ns": median(values), "p90_ns": quantile(values, .90),
            "p95_ns": quantile(values, .95), "mean_ns": mean(values), "n": len(values)}


def latencies(completions, sessions):
    return [completions[session.id] - session.arrival_ns for session in sessions]


def online_summary(record, sessions, model_ns, tool_ns):
    events = {event["event_id"]: event for event in record["events"]}
    origin = record["origin_ns"]
    arrival_errors = {session.id: events[session.event(0)]["ready_ns"] - origin - session.arrival_ns
                      for session in sessions}
    completions = {session.id: events[session.event(2)]["end_ns"] - origin
                   for session in sessions}
    tool_events = [event for event in events.values() if event["stage"] == "Tool"]
    model_events = [event for event in events.values() if event["stage"] != "Tool"]
    waiting = [event["start_ns"] - event["enqueue_ns"] for event in tool_events]
    service = [event["end_ns"] - event["start_ns"] for event in tool_events]
    start = origin + quantile([session.arrival_ns for session in sessions], .10)
    end = origin + quantile([session.arrival_ns for session in sessions], .90)

    def busy(subset):
        overlap = [max(0, min(event["end_ns"], end) - max(event["start_ns"], start))
                   for event in subset]
        return sum(overlap) / (end - start)

    model_drift = [event["end_ns"] - event["start_ns"]
                   - model_ns[event["workload"]["requested_sleep_ns"]] for event in model_events]
    tool_drift = [value - tool_ns[event["workload"]["class"]]
                  for event, value in zip(tool_events, service)]
    return {
        "mean_latency_ns": mean(latencies(completions, sessions)),
        "p95_latency_ns": quantile(latencies(completions, sessions), .95),
        "tool_wait": distribution(waiting),
        "tool_service": distribution(service),
        "tool_service_by_class": {
            str(label): distribution([value for event, value in zip(tool_events, service)
                                      if event["workload"]["class"] == label])
            for label in sorted({event["workload"]["class"] for event in tool_events})
        },
        "tool_service_by_session_ns": {event["session_id"]: value
                                       for event, value in zip(tool_events, service)},
        "tool_service_minus_calibration": distribution(tool_drift),
        "model_service_minus_calibration": {
            label: distribution([value for event, value in zip(model_events, model_drift)
                                 if event["stage"] == label]) for label in ("G1", "G2")
        },
        "arrival_error": distribution(list(arrival_errors.values())),
        "arrival_error_by_session_ns": arrival_errors,
        "tool_arrival_ns": {event["session_id"]: event["enqueue_ns"] - origin
                            for event in tool_events},
        "tool_work_concurrency_mean": busy(tool_events),
        "model_busy_fraction": busy(model_events),
        "completions_ns": completions,
    }


def seed_summary(case, raw, sessions, model_ns, tool_ns, replay, methods):
    statuses = {}
    for slot, role in enumerate(case["roles"]):
        trial = raw.get(slot)
        keys = ("status", "errors", "finished_sessions", "missing_events", "right_censored_sessions")
        statuses[role] = {key: trial[key] for key in keys} if trial else {"status": "not_run"}
    result = {"trial_status": statuses, "seed": case["seed"]}
    if any(status["status"] != "ok" for status in statuses.values()):
        return result
    paired = {role: raw[slot] for slot, role in enumerate(case["roles"])}
    online = {role: online_summary(record, sessions, model_ns, tool_ns)
              for role, record in paired.items()}
    result["online"] = online
    recorded = paired["record_fcfs"]
    origin = recorded["origin_ns"]
    reference = {event["event_id"]: {"end_ns": event["end_ns"] - origin}
                 for event in recorded["events"]}
    fcfs, sjf = online["score_fcfs"], online["score_sjf"]
    actual_delta = sjf["mean_latency_ns"] - fcfs["mean_latency_ns"]
    actual_p95_delta = sjf["p95_latency_ns"] - fcfs["p95_latency_ns"]
    tool_arrival_differences = [sjf["tool_arrival_ns"][session.id] - fcfs["tool_arrival_ns"][session.id]
                                for session in sessions]
    fcfs_order, sjf_order = (sorted(entry["tool_arrival_ns"], key=entry["tool_arrival_ns"].get)
                             for entry in (fcfs, sjf))
    result.update({
        "online_delta_ns": actual_delta,
        "online_p95_delta_ns": actual_p95_delta,
        "record_score_drift_fraction": abs(online["record_fcfs"]["mean_latency_ns"]
                                            - fcfs["mean_latency_ns"]) / fcfs["mean_latency_ns"],
        "tool_arrival_absolute_change": distribution(list(map(abs, tool_arrival_differences))),
        "tool_arrival_changed_positions": sum(a != b for a, b in zip(fcfs_order, sjf_order)),
        "replay": {},
    })
    for method in methods:
        by_policy = {}
        for policy, actual in (("FCFS", fcfs), ("SJF", sjf)):
            prediction = replay(sessions, policy, method, reference, model_ns, tool_ns,
                                case["dedicated"])
            predicted = latencies(prediction["completions_ns"], sessions)
            completion_error = [prediction["completions_ns"][session.id]
                                - actual["completions_ns"][session.id] for session in sessions]
            by_policy[policy] = {
                "mean_latency_ns": mean(predicted), "p95_latency_ns": quantile(predicted, .95),
                "completion_absolute_error": distribution(list(map(abs, completion_error))),
                "completion_signed_error": distribution(completion_error),
                "absolute_clip_count": prediction["clip_count"],
                "absolute_clip_rate": prediction["clip_count"] / len(sessions),
            }
        predicted_delta = by_policy["SJF"]["mean_latency_ns"] - by_policy["FCFS"]["mean_latency_ns"]
        predicted_p95_delta = by_policy["SJF"]["p95_latency_ns"] - by_policy["FCFS"]["p95_latency_ns"]
        by_policy.update({
            "delta_ns": predicted_delta, "p95_delta_ns": predicted_p95_delta,
            "absolute_delta_error_ns": abs(predicted_delta - actual_delta),
            "wrong_policy_loss_ns": max(0, -actual_delta if predicted_delta >= 0 else actual_delta),
        })
        result["replay"][method] = by_policy
    return result


def aggregate(seeds, methods, bootstrap_seed):
    scored = [seed for seed in seeds if "online_delta_ns" in seed]
    if not scored:
        return {}
    rng = random.Random(f"d10/bootstrap/{bootstrap_seed}")
    resamples = [tuple(rng.randrange(len(scored)) for _ in scored) for _ in range(10_000)]

    def paired(values):
        draws = [sum(values[i] for i in sample) / len(sample) for sample in resamples]
        return {"mean": mean(values), "ci95": [quantile(draws, .025), quantile(draws, .975)]}

    def collect(key):
        return [seed[key] for seed in scored]

    fcfs = [seed["online"]["score_fcfs"]["mean_latency_ns"] for seed in scored]
    differences = collect("online_delta_ns")
    leave_one = [mean(differences[:i] + differences[i + 1:]) for i in range(len(scored))
                 if len(scored) > 1]
    sign_choices = tuple(product((-1, 1), repeat=len(differences)))
    sign_p = sum(abs(sum(sign * value for sign, value in zip(signs, differences)))
                 >= abs(sum(differences)) for signs in sign_choices) / len(sign_choices)

    results = {
        "scored_seed_count": len(scored), "incomplete_seed_count": len(seeds) - len(scored),
        "online_delta_ns": paired(differences), "online_p95_delta_ns": paired(collect("online_p95_delta_ns")),
        "online_delta_leave_one_out_ns": leave_one, "online_delta_sign_flip_p": sign_p,
        "fcfs_latency_ns": mean(fcfs),
        "sjf_latency_ns": mean(seed["online"]["score_sjf"]["mean_latency_ns"] for seed in scored),
        "record_score_drift_fraction": mean(collect("record_score_drift_fraction")),
        "tool_wait_p95_ns": mean(seed["online"][role]["tool_wait"]["p95_ns"]
                                 for seed in scored for role in ("score_fcfs", "score_sjf")),
        "tool_concurrency": mean(seed["online"][role]["tool_work_concurrency_mean"]
                                 for seed in scored for role in ("score_fcfs", "score_sjf")),
        "replay": {},
    }
    for method in methods:
        values = [seed["replay"][method] for seed in scored]
        predictions = [value["delta_ns"] for value in values]
        average_prediction = mean(predictions)
        average_online = mean(differences)
        results["replay"][method] = {
            "delta_ns": paired(predictions),
            "p95_delta_ns": paired([value["p95_delta_ns"] for value in values]),
            "absolute_delta_error_ns": mean(value["absolute_delta_error_ns"] for value in values),
            "delta_minus_online_ns": paired([a - b for a, b in zip(predictions, differences)]),
            "delta_minus_online_fraction_of_fcfs": paired([(a - b) / base for a, b, base
                                                            in zip(predictions, differences, fcfs)]),
            "mean_seed_policy_loss_ns": mean(value["wrong_policy_loss_ns"] for value in values),
            "cell_policy_loss_ns": max(0, -average_online if average_prediction >= 0 else average_online),
            "cell_policy_loss_fraction": max(0, -average_online if average_prediction >= 0 else average_online)
            / mean(fcfs),
            "FCFS": {key: mean(value["FCFS"][key] for value in values)
                     for key in ("mean_latency_ns", "p95_latency_ns", "absolute_clip_rate")},
            "SJF": {key: mean(value["SJF"][key] for value in values)
                    for key in ("mean_latency_ns", "p95_latency_ns", "absolute_clip_rate")},
        }
    return results


def compare_pool(pool, shared):
    shared_by_seed = {entry["seed"]: entry for entry in shared if "online" in entry}
    paired = []
    for seed in pool:
        if "online" not in seed or seed["seed"] not in shared_by_seed:
            continue
        source = shared_by_seed[seed["seed"]]["online"]
        for role in ("score_fcfs", "score_sjf"):
            left, right = source[role], seed["online"][role]
            paired.append((seed["seed"], role, left, right))
    if not paired:
        return {}

    def shift(left, right):
        return {key: right[key] / left[key] - 1
                for key in ("median_ns", "p90_ns", "p95_ns")}

    matched = []
    overall_shared, overall_pool = [], []
    for seed, role, left, right in paired:
        baseline = left["tool_service_by_session_ns"]
        comparison = right["tool_service_by_session_ns"]
        overall_shared.extend(baseline.values())
        overall_pool.extend(comparison.values())
        matched.append({"seed": seed, "role": role, "overall": shift(left["tool_service"], right["tool_service"]),
                        "by_class": {label: shift(values, right["tool_service_by_class"][label])
                                     for label, values in left["tool_service_by_class"].items()}})
    return {"relative_service_change": shift(distribution(overall_shared), distribution(overall_pool)),
            "by_seed_role": matched}


def analyse(trials, raw, model_ns, tool_ns, replay, methods, session_type):
    indexed = defaultdict(dict)
    for record in raw:
        indexed[record["case_id"]][record["run_slot"]] = record
    groups = defaultdict(list)
    for index, case in enumerate(trials):
        key = (case["tool"], case["rho"], case["dedicated"])
        sessions = [session_type(**spec) for spec in case["sessions"]]
        groups[key].append(seed_summary(case, indexed[index], sessions, model_ns, tool_ns[key[0]],
                                        replay, methods))
    cells = []
    for key, seeds in groups.items():
        tool, rho, dedicated = key
        cells.append({"tool": tool, "rho": rho, "dedicated": dedicated, "seeds": seeds,
                      "aggregate": aggregate(seeds, methods, key),
                      "pool_service_comparison": compare_pool(seeds, groups[tool, rho, False])
                      if dedicated else None})
    return {"primary_tool": "sqlite", "cells": cells}
