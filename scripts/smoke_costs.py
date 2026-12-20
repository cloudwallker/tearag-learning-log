"""Calculate graph and online token shares and average calls per completed example from a recorded smoke summary. The output carries the original sample size and limitations."""
import argparse
import json
from pathlib import Path


def summarize(data):
    total, graph, online = (data[key] for key in ("input_and_output_tokens", "kg_tokens", "online_tokens"))
    completed, calls = data["completed"], data["model_calls"]
    if data["usage_complete"] is not True:
        raise ValueError("token accounting is incomplete")
    if any(type(v) is not int or v < 0 for v in (total, graph, online, completed, calls, data["n"])):
        raise ValueError("counts must be non-negative integers")
    if graph + online != total or completed > data["n"]:
        raise ValueError("inconsistent summary totals")
    extraction = data.get("kg_extraction_calls")
    if "kg_extraction_calls" in data and (type(extraction) is not int or not 0 <= extraction <= calls):
        raise ValueError("kg_extraction_calls must be an integer between zero and model_calls")
    online_calls = calls - extraction if extraction is not None else None
    return {"sample_size": data["n"], "completed": completed,
            "graph_token_share": graph / total if total else None,
            "online_token_share": online / total if total else None,
            "model_calls_per_completed": calls / completed if completed else None,
            "tokens_per_completed": total / completed if completed else None,
            "graph_calls": extraction,
            "online_calls": online_calls,
            "graph_tokens_per_call": graph / extraction if extraction else None,
            "online_tokens_per_call": online / online_calls if online_calls else None,
            "limitation": data["limitation"]}


def reuse_scenario(data, runs):
    """Model repeated runs of exactly the same workload using one graph."""
    if type(runs) is not int or runs < 1:
        raise ValueError("runs must be a positive integer")
    result = summarize(data)
    rebuild_tokens = data["input_and_output_tokens"] * runs
    reused_tokens = data["kg_tokens"] + data["online_tokens"] * runs
    saved_tokens = rebuild_tokens - reused_tokens
    graph_calls = result["graph_calls"]
    saved_calls = graph_calls * (runs - 1) if graph_calls is not None else None
    result["reuse_scenario"] = {
        "assumption": "Same recorded workload and online cost each run, graph built once.",
        "runs": runs,
        "rebuild_tokens": rebuild_tokens,
        "reuse_tokens": reused_tokens,
        "tokens_saved": saved_tokens,
        "fraction_saved": saved_tokens / rebuild_tokens if rebuild_tokens else None,
        "calls_saved": saved_calls,
    }
    return result


def budget_capacity(data, budget):
    """Maximum whole runs for a fixed budget. A free run has no finite cap."""
    if type(budget) is not int or budget < 0:
        raise ValueError("budget must be a non-negative integer")
    result = summarize(data)
    total, graph, online = data["input_and_output_tokens"], data["kg_tokens"], data["online_tokens"]
    result["capacity"] = {
        "budget": budget,
        "rebuild_runs": budget // total if total else None,
        "reuse_runs": 0 if budget < graph else ((budget - graph) // online if online else None),
    }
    return result


def refresh_scenario(data, runs, refresh_every):
    """Rebuild before the first workload of each group, including a partial last group."""
    if type(refresh_every) is not int or refresh_every < 1:
        raise ValueError("refresh interval must be a positive integer")
    result = reuse_scenario(data, runs)
    baseline = result["reuse_scenario"]
    builds = (runs + refresh_every - 1) // refresh_every
    total = builds * data["kg_tokens"] + runs * data["online_tokens"]
    calls = result["graph_calls"]
    result["refresh_scenario"] = {
        "refresh_every": refresh_every,
        "graph_builds": builds,
        "total_tokens": total,
        "saved_vs_rebuild": baseline["rebuild_tokens"] - total,
        "extra_vs_reuse": total - baseline["reuse_tokens"],
        "calls_saved_vs_rebuild": None if calls is None else (runs - builds) * calls,
    }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="path to the saved input file")
    scenario = parser.add_mutually_exclusive_group()
    scenario.add_argument("--budget", type=int, help="token budget for whole repeated runs")
    scenario.add_argument("--runs", type=int,
                        help="estimate savings if one graph served this many identical runs")
    parser.add_argument("--refresh-every", type=int, metavar="N",
                        help="rebuild the graph every N workloads, requires --runs")
    args = parser.parse_args()
    if args.refresh_every is not None and args.runs is None:
        parser.error("--refresh-every requires --runs")
    try:
        with args.input.open(encoding="utf-8-sig") as source:
            data = json.load(source)
        if args.refresh_every is not None:
            result = refresh_scenario(data, args.runs, args.refresh_every)
        elif args.budget is not None:
            result = budget_capacity(data, args.budget)
        else:
            result = summarize(data) if args.runs is None else reuse_scenario(data, args.runs)
        output = json.dumps(result, ensure_ascii=True, indent=2, allow_nan=False)
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        parser.exit(2, f"Invalid input: {exc}\n")
    print(output)


if __name__ == "__main__":
    main()
