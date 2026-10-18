import argparse
import logging
import sys
from collections.abc import Sequence
from pathlib import Path

from streamlog.models import EventDecodeError
from streamlog.streams import events_from_path
from streamlog.summary import render_summary, summarize


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    logger = logging.getLogger("streamlog.cli")
    try:
        summary = summarize(events_from_path(args.source))
        report = render_summary(summary)
        if args.output:
            args.output.write_text(report, encoding="utf-8")
        else:
            sys.stdout.write(report)
    except (OSError, EventDecodeError) as error:
        logger.error("stream summary failed source=%s error=%s", args.source, error)
        return 2
    return 0


def entrypoint() -> int:
    return main()
