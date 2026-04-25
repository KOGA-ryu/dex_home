from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="dex-data")
    subparsers = parser.add_subparsers(dest="command", required=True)

    ingest = subparsers.add_parser("ingest-alpha-vantage", help="Ingest daily adjusted bars from Alpha Vantage.")
    ingest.add_argument("--symbol", required=True)
    ingest.add_argument("--out-root", default="data")
    ingest.add_argument("--start-date")
    ingest.add_argument("--end-date")
    ingest.add_argument("--outputsize", choices=["compact", "full"], default="compact")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "ingest-alpha-vantage":
        from dex_data.pipelines.ingest_alpha_vantage import ingest_daily_bars

        summary = ingest_daily_bars(
            symbol=str(args.symbol).upper(),
            out_root=Path(args.out_root).expanduser().resolve(),
            start_date=_parse_date(args.start_date),
            end_date=_parse_date(args.end_date),
            outputsize=str(args.outputsize),
        )
        print(json.dumps(summary.model_dump(mode="json"), indent=2, sort_keys=True))
        return 0

    parser.error(f"Unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
