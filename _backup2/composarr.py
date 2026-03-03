#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["textual>=1.0", "pyyaml>=6.0", "httpx>=0.27"]
# ///
"""composarr TUI — terminal wizard for setting up a media server stack."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ui.tui import ComposarrApp


def main():
    output_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    output_dir.mkdir(parents=True, exist_ok=True)
    app = ComposarrApp(output_dir)
    app.run()


if __name__ == "__main__":
    main()
