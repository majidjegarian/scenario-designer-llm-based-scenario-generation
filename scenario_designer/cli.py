"""Command line: run the Scenario Designer without the chat UI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from scenario_designer.request import ENV_TYPES, MAX_SCENARIOS, ROAD_TYPES, ROAD_USERS, ScenarioRequest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="scenario-designer", description="Generate abstract driving scenarios.")
    parser.add_argument("query", nargs="?", help="natural-language scenario request")
    parser.add_argument("--request", type=Path, help="JSON file with the full request payload")
    parser.add_argument("--env", choices=ENV_TYPES, help="ODD environment")
    parser.add_argument("--road-type", choices=ROAD_TYPES, help="ODD road type")
    parser.add_argument("--road-users", choices=ROAD_USERS, help="type of other road users")
    parser.add_argument("--goal", default="", help="scenario intent or goal")
    parser.add_argument("-n", "--scenarios", type=int, default=1, help=f"number of scenarios (1-{MAX_SCENARIOS})")
    parser.add_argument("--model", help="Hugging Face model id (default: Llama 3.1 8B Instruct)")
    parser.add_argument("--no-quantize", action="store_true", help="load the model without 4-bit quantization")
    parser.add_argument("--max-new-tokens", type=int, default=3000)
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--demo", action="store_true", help="replay a recorded response instead of loading a model")
    parser.add_argument("--out", type=Path, help="write the output to this file")
    return parser


def request_from_args(args: argparse.Namespace) -> ScenarioRequest:
    if args.request:
        data = json.loads(args.request.read_text(encoding="utf-8"))
        if args.query:
            data["user_query"] = args.query
        return ScenarioRequest.from_dict(data)
    if not args.query:
        raise SystemExit("error: give a query or --request")
    return ScenarioRequest(
        env_type=args.env,
        road_type=args.road_type,
        road_users=args.road_users,
        user_goal=args.goal,
        no_of_scenarios=args.scenarios,
        user_query=args.query,
    )


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    request = request_from_args(args)

    from scenario_designer.designer import ScenarioDesigner

    if args.demo:
        from scenario_designer.demo import demo_chat_model

        chat_model = demo_chat_model()
    else:
        from scenario_designer.llm import DEFAULT_MODEL_ID, GenerationConfig, load_chat_model

        config = GenerationConfig(max_new_tokens=args.max_new_tokens, temperature=args.temperature)
        chat_model = load_chat_model(args.model or DEFAULT_MODEL_ID, config, quantize=not args.no_quantize)

    output = ScenarioDesigner(chat_model).design(request)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(output, encoding="utf-8")
    else:
        sys.stdout.write(output + "\n")
    return 0
