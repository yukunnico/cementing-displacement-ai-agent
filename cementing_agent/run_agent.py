from __future__ import annotations

import argparse
import json

from .agent import CementingSimulationAgent


def main() -> None:
    parser = argparse.ArgumentParser(description="Run cementing displacement efficiency AI Agent.")
    parser.add_argument("--case", required=True, help="Path to YAML case file.")
    parser.add_argument("--output", required=True, help="Output directory.")
    args = parser.parse_args()

    agent = CementingSimulationAgent()
    summary = agent.run_case(args.case, args.output)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
