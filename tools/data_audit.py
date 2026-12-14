#!/usr/bin/env python3
"""Audit, compare and profile the Admitigo open dataset.

Built so you can check the data yourself, and keep checking it after you fork it:

    python3 tools/data_audit.py audit
    python3 tools/data_audit.py audit --json
    python3 tools/data_audit.py coverage
    python3 tools/data_audit.py diff --old old.csv --new data/admitigo-programs-sample.csv

Exit codes: 0 when there are no errors (warnings still exit 0), 1 when errors exist.
Standard library only.
"""

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

PROGRAM_REQUIRED_COLUMNS = [
    "school",
    "country",
    "program_name",
    "degree_level",
    "degree_label",
    "field_category",
    "official_url",
]

REQUIREMENT_REQUIRED_COLUMNS = PROGRAM_REQUIRED_COLUMNS + [
    "deadline_text",
    "language_requirement",
    "gre_requirement",
]

KNOWN_DEGREE_LEVELS = {"master", "phd", "mba", "bachelor"}

TRACKING_PREFIXES = ("utm_", "_ga", "gclid", "fbclid", "mc_cid", "mc_eid")
CJK = re.compile(r"[\u4e00-\u9fff]")
FIELD_DUMP = re.compile(r"^\s*(faculty|type|programme name|program name)\s*:", re.I)
MAX_NAME_LENGTH = 120
MIN_NAME_LENGTH = 4

SEVERITY_ORDER = {"error": 0, "warning": 1}


def finding(code, severity, detail, rows, **extra):
    """One audit result. ``rows`` are 1-based line numbers in the source CSV."""
    return {"code": code, "severity": severity, "detail": detail, "rows": rows, **extra}


# ------------------------------------------------------------------ checks


def check_schema(rows, required_columns):
    """Every required column must be present and the dataset must not be empty."""
    if not rows:
        return [finding("empty_dataset", "error", "no data rows found", [])]
    present = set(rows[0].keys())
    missing = [c for c in required_columns if c not in present]
    return [
        finding("missing_column", "error", f"column missing: {c}", []) for c in missing
    ]


def _key(row):
    return (
        re.sub(r"\s+", " ", (row.get("school") or "").strip().lower()),
        re.sub(r"\s+", " ", (row.get("program_name") or "").strip().lower()),
        (row.get("degree_level") or "").strip().lower(),
    )


def check_duplicates(rows):
    """Same school + program name + degree level twice is a duplicate."""
    seen = defaultdict(list)
    for index, row in enumerate(rows, start=2):
        seen[_key(row)].append(index)
    return [
        finding(
            "duplicate_program",
            "warning",
            f"{len(lines)} rows share school/program/degree: {key[0]} | {key[1]} | {key[2]}",
            lines,
            count=len(lines),
        )
        for key, lines in seen.items()
        if len(lines) > 1
    ]


def check_urls(rows):
    """URL shape only. Use verify_links.py for actual reachability."""
    found = []
    for index, row in enumerate(rows, start=2):
        url = (row.get("official_url") or "").strip()
        if not url:
            found.append(finding("url_missing", "error", "official_url is blank", [index]))
            continue
        parts = urlsplit(url)
        if not parts.scheme:
            found.append(finding("url_missing_scheme", "error", f"no scheme: {url[:80]}", [index]))
            continue
        if parts.scheme not in ("http", "https"):
            found.append(finding("url_bad_scheme", "error", f"{parts.scheme}: {url[:80]}", [index]))
            continue
        if parts.hostname in ("localhost", "127.0.0.1", "0.0.0.0") or (
            parts.hostname or ""
        ).endswith(".local"):
            found.append(finding("url_not_public", "error", f"private host: {url[:80]}", [index]))
            continue
        tracking = [
            k for k, _ in parse_qsl(parts.query) if k.lower().startswith(TRACKING_PREFIXES)
        ]
        if tracking:
            found.append(
                finding(
                    "url_tracking_parameter",
                    "warning",
                    f"{','.join(sorted(set(tracking)))} on {url[:70]}",
                    [index],
                )
            )
    return found


def check_names(rows):
    """Program names should be names, not notes, field dumps, or commentary."""
    found = []
    for index, row in enumerate(rows, start=2):
        name = (row.get("program_name") or "").strip()
        if len(name) < MIN_NAME_LENGTH:
            found.append(finding("name_too_short", "error", f"'{name}'", [index]))
            continue
        if len(name) > MAX_NAME_LENGTH:
            found.append(
                finding("name_too_long", "warning", f"{len(name)} chars: {name[:60]}…", [index])
            )
        if CJK.search(name):
            found.append(finding("name_contains_cjk", "warning", name[:60], [index]))
        if FIELD_DUMP.search(name):
            found.append(finding("name_field_dump", "warning", name[:60], [index]))
    return found


def check_enums(rows):
    """Guard the two columns downstream code switches on."""
    found = []
    for index, row in enumerate(rows, start=2):
        degree = (row.get("degree_level") or "").strip().lower()
        if degree not in KNOWN_DEGREE_LEVELS:
            found.append(
                finding("unknown_degree_level", "error", f"'{degree}' is not a known level", [index])
            )
        if not (row.get("field_category") or "").strip():
            found.append(finding("blank_field_category", "warning", "field_category is blank", [index]))
    return found


# ----------------------------------------------------------------- profile


def coverage(rows, columns):
    """Fill rate per column, so you can see what is actually populated."""
    if not rows:
        return {}
    out = {}
    for column in columns:
        filled = sum(1 for row in rows if (row.get(column) or "").strip())
        out[column] = {
            "filled": filled,
            "total": len(rows),
            "pct": round(filled * 100.0 / len(rows), 1),
        }
    return out


def diff_rows(old_rows, new_rows, key_fields=("school", "program_name", "degree_level")):
    """Compare two snapshots. Returns added / removed / changed rows."""

    def key(row):
        return tuple(re.sub(r"\s+", " ", (row.get(f) or "").strip().lower()) for f in key_fields)

    old_map = {key(r): r for r in old_rows}
    new_map = {key(r): r for r in new_rows}

    added = [new_map[k] for k in new_map.keys() - old_map.keys()]
    removed = [old_map[k] for k in old_map.keys() - new_map.keys()]

    changed = []
    for k in old_map.keys() & new_map.keys():
        for field in old_map[k]:
            if field in key_fields:
                continue
            before = (old_map[k].get(field) or "").strip()
            after = (new_map[k].get(field) or "").strip()
            if before != after:
                changed.append(
                    {
                        "school": old_map[k].get("school", ""),
                        "program_name": old_map[k].get("program_name", ""),
                        "field": field,
                        "old": before,
                        "new": after,
                    }
                )
    added.sort(key=lambda r: (r.get("country", ""), r.get("school", "")))
    removed.sort(key=lambda r: (r.get("country", ""), r.get("school", "")))
    changed.sort(key=lambda r: (r["school"], r["program_name"], r["field"]))
    return {"added": added, "removed": removed, "changed": changed}


def audit(rows, required_columns):
    """Run every check and group the findings."""
    findings = []
    findings += check_schema(rows, required_columns)
    if rows:
        findings += check_duplicates(rows)
        findings += check_urls(rows)
        findings += check_names(rows)
        findings += check_enums(rows)

    counts = Counter(f["severity"] for f in findings)
    code_counts = Counter(f["code"] for f in findings)
    groups = [
        {
            "code": code,
            "severity": next(f["severity"] for f in findings if f["code"] == code),
            "count": count,
            "examples": [f["detail"] for f in findings if f["code"] == code][:3],
        }
        for code, count in sorted(code_counts.items(), key=lambda kv: (-kv[1], kv[0]))
    ]
    return {
        "rows": len(rows),
        "ok": counts["error"] == 0,
        "error_count": counts["error"],
        "warning_count": counts["warning"],
        "groups": groups,
        "findings": sorted(findings, key=lambda f: (SEVERITY_ORDER[f["severity"]], f["code"])),
    }


# --------------------------------------------------------------------- CLI


def load_csv(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _dataset_path(data_dir, name):
    path = Path(data_dir) / name
    if not path.exists():
        raise SystemExit(f"not found: {path}")
    return path


def cmd_audit(args):
    rows = load_csv(_dataset_path(args.data_dir, args.file))
    report = audit(rows, PROGRAM_REQUIRED_COLUMNS)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["ok"] else 1

    print(f"rows: {report['rows']}")
    print(f"errors: {report['error_count']}  warnings: {report['warning_count']}")
    if not report["groups"]:
        print("\nno findings")
        return 0
    print("")
    for group in report["groups"]:
        print(f"[{group['severity']}] {group['code']}  ×{group['count']}")
        for example in group["examples"]:
            print(f"    {example}")
    if args.verbose:
        print("\nrow numbers")
        for item in report["findings"]:
            print(f"  {item['code']}: {item['rows']}")
    return 0 if report["ok"] else 1


def cmd_coverage(args):
    rows = load_csv(_dataset_path(args.data_dir, args.file))
    cov = coverage(rows, list(rows[0].keys()) if rows else [])
    if args.json:
        print(json.dumps(cov, ensure_ascii=False, indent=2))
        return 0
    print(f"{'column':28} {'filled':>8} {'total':>8} {'pct':>7}")
    for column, stat in sorted(cov.items(), key=lambda kv: kv[1]["pct"]):
        print(f"{column:28} {stat['filled']:>8} {stat['total']:>8} {stat['pct']:>6}%")
    return 0


def cmd_diff(args):
    old_rows = load_csv(args.old)
    new_rows = load_csv(args.new)
    result = diff_rows(old_rows, new_rows)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    print(f"added: {len(result['added'])}  removed: {len(result['removed'])}  changed: {len(result['changed'])}")
    for row in result["removed"][: args.limit]:
        print(f"  - {row.get('school','')} | {row.get('program_name','')}")
    for row in result["added"][: args.limit]:
        print(f"  + {row.get('school','')} | {row.get('program_name','')}")
    for row in result["changed"][: args.limit]:
        print(f"  ~ {row['school']} | {row['program_name']} | {row['field']}: {row['old'][:40]!r} -> {row['new'][:40]!r}")
    return 0


def build_parser():
    default_dir = str(Path(__file__).resolve().parents[1] / "data")
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--data-dir", default=default_dir, help="dataset directory")

    parser = argparse.ArgumentParser(description="Audit and compare the open dataset.")
    parser.add_argument("--data-dir", default=default_dir)
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit", parents=[shared], help="run all checks")
    p_audit.add_argument("--file", default="admitigo-programs-sample.csv")
    p_audit.add_argument("--json", action="store_true")
    p_audit.add_argument("--verbose", action="store_true", help="print row numbers")
    p_audit.set_defaults(func=cmd_audit)

    p_cov = sub.add_parser("coverage", parents=[shared], help="fill rate per column")
    p_cov.add_argument("--file", default="admitigo-programs-sample.csv")
    p_cov.add_argument("--json", action="store_true")
    p_cov.set_defaults(func=cmd_coverage)

    p_diff = sub.add_parser("diff", help="compare two snapshots")
    p_diff.add_argument("--old", required=True)
    p_diff.add_argument("--new", required=True)
    p_diff.add_argument("--limit", type=int, default=20)
    p_diff.add_argument("--json", action="store_true")
    p_diff.set_defaults(func=cmd_diff)

    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
