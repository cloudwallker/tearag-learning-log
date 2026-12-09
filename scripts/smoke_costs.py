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
    return {"sample_size": data["n"], "completed": completed,
            "graph_token_share": graph / total if total else None,
            "online_token_share": online / total if total else None,
            "model_calls_per_completed": calls / completed if completed else None,
            "limitation": data["limitation"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="path to the saved input file")
    args = parser.parse_args()
    try:
        with args.input.open(encoding="utf-8-sig") as source:
            data = json.load(source)
        result = summarize(data)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.exit(2, f"Invalid input: {exc}\n")
    print(json.dumps(result, ensure_ascii=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
