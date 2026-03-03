#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["questionary>=2.0", "pyyaml>=6.0", "httpx>=0.27"]
# ///
"""composarr CLI — lightweight prompt-based wizard for setting up a media server stack."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from flow import FlowRunner, compose_flow, setup_flow, sync_flow
from flow.util import Mode, detect_mode
from ui.cli import CliAdapter


def main():
    output_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    output_dir.mkdir(parents=True, exist_ok=True)

    mode = detect_mode(output_dir)
    if mode == Mode.COMPOSE:
        flow = compose_flow()
    elif mode == Mode.SETUP:
        flow = setup_flow(output_dir)
    else:
        flow = sync_flow(output_dir)

    adapter = CliAdapter()
    runner = FlowRunner(adapter)
    runner.run(flow, output_dir)

    print("\nDone!")


if __name__ == "__main__":
    main()
