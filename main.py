"""CLI entry point — wires up concrete defaults and runs Composarr."""

import sys
from pathlib import Path

from composarr import Composarr
from prompts import QuestionaryPrompt
from services import ALL_SERVICES


class DefaultComposarr(Composarr):
    prompt_service_class = QuestionaryPrompt


def main():
    output_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    DefaultComposarr(output_dir=output_dir, registry=ALL_SERVICES).run()


if __name__ == "__main__":
    main()
