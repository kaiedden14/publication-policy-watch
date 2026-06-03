"""Command-line interface.

  policywatch discover --month 2026-04     # find candidates -> candidates CSV (you approve)
  policywatch enrich   --month 2026-04     # enrich included rows -> pending queue (store.json)
  policywatch review   [--status pending]  # list entries in the store
  policywatch publish  --id <id>           # publish an entry -> feed + tracker
  policywatch reject   --id <id>           # reject an entry

With no ANTHROPIC_API_KEY set, enrichment runs in dry-run mode (free, stubbed output).
The dashboard (dashboard/app.py) drives the same pipeline from a UI.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import load_config
from .enrich import Enricher
from .pipeline import discover_candidates, enrich_to_pending, get_store, publish, reject
from .review import read_included, write_candidates


def _parse_month(value: str) -> tuple[int, int]:
    try:
        year, month = value.split("-")
        return int(year), int(month)
    except ValueError:
        raise SystemExit(f"--month must be YYYY-MM, got: {value!r}")


def _candidates_path(cfg, month_str: str, override: str | None) -> Path:
    if override:
        return Path(override)
    return cfg.output_dir / f"candidates_{month_str}.csv"


def cmd_discover(args) -> None:
    cfg = load_config(args.config)
    year, month = _parse_month(args.month)
    print(f"Discovering publications for {args.month}...")
    pubs = discover_candidates(cfg, year, month)
    out = _candidates_path(cfg, args.month, args.out)
    write_candidates(out, pubs)
    print(f"\nFound {len(pubs)} candidate(s). Written to: {out}")
    print(f"Edit the 'include' column (yes/no), then run: policywatch enrich --month {args.month}")


def cmd_enrich(args) -> None:
    cfg = load_config(args.config)
    _parse_month(args.month)
    candidates = _candidates_path(cfg, args.month, args.candidates)
    if not candidates.exists():
        raise SystemExit(f"candidates file not found: {candidates}\nRun 'discover' first.")
    pubs = read_included(candidates)
    if not pubs:
        raise SystemExit("No included candidates (set 'include' to 'yes' in the CSV).")

    enricher = Enricher(cfg)
    mode = "DRY-RUN (no API key)" if enricher.is_dry_run else f"Claude ({cfg.llm.get('model')})"
    print(f"Enriching {len(pubs)} publication(s) in mode: {mode}\n")
    entries = enrich_to_pending(
        cfg, pubs, args.month, enricher=enricher, progress=lambda m: print(f"- {m}")
    )
    print(f"\nAdded {len(entries)} entr(y/ies) to the pending queue: {cfg.store_path}")
    print(f"Review them: policywatch review --status pending   (or open the dashboard)")


def cmd_review(args) -> None:
    cfg = load_config(args.config)
    store = get_store(cfg)
    entries = store.list(status=args.status)
    if not entries:
        print("No entries.")
        return
    for e in entries:
        print(f"{e.id}  [{e.status:9}] {e.relevance_rating:6} {e.source_org:16} {e.title[:60]}")
    print(f"\n{len(entries)} entr(y/ies).")


def cmd_publish(args) -> None:
    cfg = load_config(args.config)
    entry = publish(cfg, args.id, in_place=args.in_place)
    if entry is None:
        raise SystemExit(f"entry not found: {args.id}")
    print(f"Published {entry.id}: {entry.title}")


def cmd_reject(args) -> None:
    cfg = load_config(args.config)
    entry = reject(cfg, args.id)
    if entry is None:
        raise SystemExit(f"entry not found: {args.id}")
    print(f"Rejected {entry.id}: {entry.title}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="policywatch", description=__doc__)
    parser.add_argument("--config", default=None, help="path to config.yaml")
    sub = parser.add_subparsers(dest="command", required=True)

    d = sub.add_parser("discover", help="find candidate publications for a month")
    d.add_argument("--month", required=True, help="YYYY-MM, e.g. 2026-04")
    d.add_argument("--out", default=None, help="candidates CSV output path")
    d.set_defaults(func=cmd_discover)

    e = sub.add_parser("enrich", help="enrich included candidates into the pending queue")
    e.add_argument("--month", required=True, help="YYYY-MM, e.g. 2026-04")
    e.add_argument("--candidates", default=None, help="candidates CSV path")
    e.set_defaults(func=cmd_enrich)

    r = sub.add_parser("review", help="list entries in the store")
    r.add_argument("--status", default=None, choices=["pending", "published", "rejected"])
    r.set_defaults(func=cmd_review)

    p = sub.add_parser("publish", help="publish an entry to the feed and tracker")
    p.add_argument("--id", required=True)
    p.add_argument("--in-place", action="store_true",
                   help="append to the LIVE tracker instead of a copy (use with care)")
    p.set_defaults(func=cmd_publish)

    j = sub.add_parser("reject", help="reject an entry")
    j.add_argument("--id", required=True)
    j.set_defaults(func=cmd_reject)
    return parser


def main(argv=None) -> None:
    args = build_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main(sys.argv[1:])
