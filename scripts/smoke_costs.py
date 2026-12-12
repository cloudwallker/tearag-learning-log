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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="path to the saved input file")
    args = parser.parse_args()
    try:
        with args.input.open(encoding="utf-8-sig") as source:
            data = json.load(source)
        result = summarize(data)
        output = json.dumps(result, ensure_ascii=True, indent=2, allow_nan=False)
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        parser.exit(2, f"Invalid input: {exc}\n")
    print(output)


if __name__ == "__main__":
    main()
