"""Command line for local replay. A fresh checkout also works as a static website."""

import argparse
import csv
import json
from pathlib import Path

import uvicorn

from .api.main import create_app
from .config import Settings
from .ingestion.counts import generate, load_csv, write_csv
from .snapshot import build, serialize


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="pol-horizon", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve", help="Serve the forecast and API on localhost.")
    serve.add_argument("--port", type=int, default=8006)
    evaluate = commands.add_parser(
        "evaluate", help="Fit the model and print its two-week evaluation."
    )
    sample = commands.add_parser("generate", help="Create a synthetic hourly count file.")
    export = commands.add_parser(
        "snapshot", help="Recompute the portable data file from synthetic counts."
    )
    for command in (serve, evaluate):
        command.add_argument("--input", type=Path, help="Read a local aggregate CSV.")
    for command in (sample, export):
        command.add_argument("--output", type=Path, required=True)
        command.add_argument("--seed", type=int, default=Settings().seed)
    args = parser.parse_args(argv)
    try:
        if args.command in ("snapshot", "generate"):
            settings = Settings(seed=args.seed)
            text = serialize(build(settings)) if args.command == "snapshot" else None
            with args.output.open("x", encoding="utf-8", newline="") as stream:
                if text is not None:
                    stream.write(text)
                else:
                    write_csv(generate(settings), stream)
            print(f"Created {args.output}")
            return
        if args.command == "serve" and not 1 <= args.port <= 65535:
            parser.error("Choose a port between 1 and 65535.")
        result = build(data=load_csv(args.input)) if args.input else None
        if args.command == "serve":
            uvicorn.run(create_app(result), host="127.0.0.1", port=args.port)
        else:
            snapshot = result if result is not None else build()
            print(
                json.dumps(
                    {
                        "source": snapshot["source"],
                        "rows": snapshot["rows"],
                        "duplicates": snapshot["duplicates"],
                        "validation_start": snapshot["validationStart"],
                        "origin": snapshot["origin"],
                        "domains": {k: v["validation"] for k, v in snapshot["domains"].items()},
                    },
                    indent=2,
                    allow_nan=False,
                )
            )
    except (ValueError, OverflowError, OSError, csv.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
