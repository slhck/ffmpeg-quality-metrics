"""Standalone CLI for viewing saved JSON and CSV results."""

import argparse
import logging
from pathlib import Path

from . import __version__
from .__main__ import setup_logger
from .gui import load_clip, write_report
from .utils import same_file

logger = logging.getLogger("ffmpeg-quality-metrics")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=f"ffmpeg-quality-metrics GUI v{__version__} - Compare saved results in your browser",
        prog="ffmpeg-quality-metrics-gui",
    )
    parser.add_argument("input_files", nargs="+", type=Path, help="JSON or CSV results")
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Show verbose output"
    )
    parser.add_argument("--host", help=argparse.SUPPRESS)
    parser.add_argument("--port", type=int, help=argparse.SUPPRESS)
    parser.add_argument("--framerate", type=float, help="Frame rate for the time axis")
    parser.add_argument(
        "--html", type=Path, help="Save the report without opening a browser"
    )
    args = parser.parse_args()
    setup_logger(logging.DEBUG if args.verbose else logging.INFO)
    if args.host is not None or args.port is not None:
        logger.warning(
            "--host and --port are deprecated and ignored. Use --html to save a report for remote viewing."
        )
    if args.html and any(same_file(args.html, path) for path in args.input_files):
        parser.error("--html must differ from the input files")
    try:
        clips = [load_clip(path) for path in args.input_files]
        write_report(clips, args.framerate, args.html, open_browser=args.html is None)
    except Exception as e:
        logger.error("Could not create report: %s", e, exc_info=args.verbose)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
