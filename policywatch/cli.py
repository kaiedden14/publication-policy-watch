"""Command-line interface.

Primary flow (human-curated URLs):
  policywatch ingest   --month 2026-04     # read curated URLs -> fetch + enrich -> pending
  policywatch review   [--status pending]  # list entries in the store
  policywatch publish  --id <id> --by you  # publish -> member feed + tracker
  policywatch reject   --id <id>

Member outputs:
  policywatch digest   --segment "Payments & Open Banking"   # per-segment newsletter
  policywatch report   --year 2026 --quarter 2               # quarterly report
  policywatch brief    --month 2026-04                       # monthly brief (optional)

Optional auto-discovery radar:
  policywatch discover --month 2026-04     # suggest candidates -> CSV; then `enrich`
  policywatch run-cycle --month 2026-06    # scheduled sweep -> pending

With no ANTHROPIC_API_KEY set, enrichment runs in dry-run mode (free, stubbed output).
The dashboard (dashboard/app.py) drives the same pipeline from a UI.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from .brief import generate_month_brief
from .config import load_config
from .digest import build_segment_digest
from .enrich import Enricher
from .pipeline import (
    discover_candidates,
    enrich_to_pending,
    get_store,
    ingest_urls,
    publish,
    reject,
    run_cycle,
)
from .relevance import suggest_include
from .review import read_included, write_candidates
from .synthesis import synthesise_quarter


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
    suggested = sum(1 for p in pubs if suggest_include(p, cfg))
    if args.relevant_only:
        pubs = [p for p in pubs if suggest_include(p, cfg)]
    out = _candidates_path(cfg, args.month, args.out)
    write_candidates(out, pubs, include_fn=lambda p: suggest_include(p, cfg))
    note = " (relevant-only)" if args.relevant_only else f"; {suggested} pre-marked relevant"
    print(f"\nFound {len(pubs)} candidate(s){note}. Written to: {out}")
    print(f"Edit the 'include' column (yes/no), then run: policywatch enrich --month {args.month}")


def _read_url_file(path: Path) -> list[str]:
    if not path.exists():
        return []
    return [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.strip().startswith("#")]


def cmd_ingest(args) -> None:
    """Primary human-curated path: enrich the month's URLs straight into the pending queue."""
    cfg = load_config(args.config)
    _parse_month(args.month)
    config_dir = cfg.config_path.parent
    urls = list(args.url or [])
    urls += _read_url_file(config_dir / f"manual_urls_{args.month}.txt")
    if not urls:
        raise SystemExit(
            f"No URLs to ingest. Add them to config/manual_urls_{args.month}.txt "
            f"(one per line) or pass --url <link>."
        )
    enricher = Enricher(cfg)
    mode = "DRY-RUN (no API key)" if enricher.is_dry_run else f"Claude ({cfg.llm.get('model')})"
    print(f"Ingesting {len(urls)} URL(s) for {args.month} in mode: {mode}\n")
    entries = ingest_urls(cfg, urls, args.month, enricher=enricher,
                          progress=lambda m: print(f"- {m}"))
    print(f"\nAdded {len(entries)} entr(y/ies) to the pending queue: {cfg.store_path}")
    print("Review/approve them with: policywatch review --status pending  (or the dashboard)")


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


def cmd_run_cycle(args) -> None:
    cfg = load_config(args.config)
    month_str = args.month or date.today().strftime("%Y-%m")
    year, month = _parse_month(month_str)
    enricher_mode = "DRY-RUN" if cfg.dry_run else f"Claude ({cfg.llm.get('model')})"
    print(f"Running automated cycle for {month_str} (mode: {enricher_mode})...")
    added = run_cycle(cfg, year, month, month_str)
    print(f"Added {added} new pending entr(y/ies). Review/approve in the dashboard.")


def cmd_brief(args) -> None:
    cfg = load_config(args.config)
    year, month = _parse_month(args.month)
    md = generate_month_brief(cfg, year, month)
    out = Path(args.out) if args.out else (cfg.output_dir / f"brief_{args.month}.md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(md, encoding="utf-8")
    print(f"Monthly brief written to: {out}")


def cmd_report(args) -> None:
    cfg = load_config(args.config)
    md = synthesise_quarter(cfg, args.year, args.quarter)
    out = Path(args.out) if args.out else (cfg.output_dir / f"report_{args.year}-Q{args.quarter}.md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(md, encoding="utf-8")
    print(f"Quarterly report written to: {out}")


def cmd_digest(args) -> None:
    cfg = load_config(args.config)
    md = build_segment_digest(cfg, args.segment, since_days=args.days, min_rating=args.min_rating)
    if args.send:
        if not args.to:
            raise SystemExit("--send requires at least one --to <email>")
        from .digest import send_digest_smtp
        send_digest_smtp(f"FinTech West Policy Watch - {args.segment}", md, args.to)
        print(f"Sent {args.segment} digest to {len(args.to)} recipient(s).")
        return
    slug = args.segment.lower().replace(" & ", "-").replace(" ", "-")
    out = Path(args.out) if args.out else (cfg.output_dir / f"digest_{slug}.md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(md, encoding="utf-8")
    print(f"Digest for '{args.segment}' written to: {out}")


def cmd_publish(args) -> None:
    cfg = load_config(args.config)
    entry = publish(cfg, args.id, in_place=args.in_place, approver=args.by)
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

    ig = sub.add_parser("ingest",
                        help="PRIMARY: enrich curated URLs (from the month's file or --url) into pending")
    ig.add_argument("--month", required=True, help="YYYY-MM, e.g. 2026-04")
    ig.add_argument("--url", action="append", help="a publication URL (repeatable)")
    ig.set_defaults(func=cmd_ingest)

    d = sub.add_parser("discover", help="OPTIONAL: auto-suggest candidate publications for a month")
    d.add_argument("--month", required=True, help="YYYY-MM, e.g. 2026-04")
    d.add_argument("--out", default=None, help="candidates CSV output path")
    d.add_argument("--relevant-only", action="store_true",
                   help="write only the items judged relevant (drop the rest)")
    d.set_defaults(func=cmd_discover)

    e = sub.add_parser("enrich", help="enrich included candidates into the pending queue")
    e.add_argument("--month", required=True, help="YYYY-MM, e.g. 2026-04")
    e.add_argument("--candidates", default=None, help="candidates CSV path")
    e.set_defaults(func=cmd_enrich)

    rc = sub.add_parser("run-cycle",
                        help="automated sweep: discover + enrich relevant items into pending")
    rc.add_argument("--month", default=None, help="YYYY-MM (defaults to current month)")
    rc.set_defaults(func=cmd_run_cycle)

    r = sub.add_parser("review", help="list entries in the store")
    r.add_argument("--status", default=None, choices=["pending", "published", "rejected"])
    r.set_defaults(func=cmd_review)

    b = sub.add_parser("brief", help="generate the monthly working brief for a month")
    b.add_argument("--month", required=True, help="YYYY-MM, e.g. 2026-04")
    b.add_argument("--out", default=None, help="output markdown path")
    b.set_defaults(func=cmd_brief)

    dg = sub.add_parser("digest", help="build a per-segment newsletter digest")
    dg.add_argument("--segment", required=True, help='e.g. "Payments & Open Banking"')
    dg.add_argument("--days", type=int, default=30, help="look-back window (default 30)")
    dg.add_argument("--min-rating", default="Medium", choices=["High", "Medium", "Low"])
    dg.add_argument("--out", default=None, help="output markdown path")
    dg.add_argument("--send", action="store_true", help="email via SMTP_* env vars")
    dg.add_argument("--to", action="append", help="recipient email (repeatable, with --send)")
    dg.set_defaults(func=cmd_digest)

    rp = sub.add_parser("report", help="generate the quarterly report")
    rp.add_argument("--year", type=int, required=True)
    rp.add_argument("--quarter", type=int, required=True, choices=[1, 2, 3, 4])
    rp.add_argument("--out", default=None, help="output markdown path")
    rp.set_defaults(func=cmd_report)

    p = sub.add_parser("publish", help="publish an entry to the feed and tracker")
    p.add_argument("--id", required=True)
    p.add_argument("--by", default="cli", help="approver name (audit trail)")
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
