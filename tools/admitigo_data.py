#!/usr/bin/env python3
"""Small toolkit over the Admitigo open program dataset.

Standard library only, so it runs anywhere Python 3.8+ is available.

    python3 tools/admitigo_data.py stats
    python3 tools/admitigo_data.py search --country "United Kingdom" --degree master
    python3 tools/admitigo_data.py requirements --field cs --limit 20
"""

import argparse
import csv
import json
import re
import sys
from pathlib import Path

PROGRAM_FIELDS = [
    "school",
    "country",
    "program_name",
    "degree_level",
    "degree_label",
    "field_category",
    "official_url",
]

MONTHS = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}


# ---------------------------------------------------------------- loading


def load_programs(data_dir):
    """Read the program CSV from ``data_dir``."""
    path = Path(data_dir) / "admitigo-programs-sample.csv"
    if not path.exists():
        raise FileNotFoundError(path)
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def load_requirements(data_dir):
    """Read the requirement CSV, if the build has produced one."""
    path = Path(data_dir) / "admitigo-program-requirements.csv"
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


# --------------------------------------------------------------- filtering


def filter_programs(
    rows, country=None, degree_level=None, field=None, school=None, query=None
):
    """Filter rows. Every argument is optional; blanks are ignored."""
    out = []
    want_country = (country or "").strip().lower()
    want_degree = (degree_level or "").strip().lower()
    want_field = (field or "").strip().lower()
    want_school = (school or "").strip().lower()
    want_query = (query or "").strip().lower()

    for row in rows:
        if want_country and (row.get("country") or "").strip().lower() != want_country:
            continue
        if want_degree and (row.get("degree_level") or "").strip().lower() != want_degree:
            continue
        if want_field and (row.get("field_category") or "").strip().lower() != want_field:
            continue
        if want_school and want_school not in (row.get("school") or "").lower():
            continue
        if want_query:
            haystack = " ".join(
                [
                    row.get("program_name") or "",
                    row.get("school") or "",
                    row.get("field_category") or "",
                ]
            ).lower()
            if want_query not in haystack:
                continue
        out.append(row)
    return out


# ------------------------------------------------------------- summarising


def summarize(rows):
    """Aggregate counts. Blank countries and degree levels are skipped."""
    by_country = {}
    by_degree = {}
    schools = set()
    for row in rows:
        schools.add((row.get("school") or "").strip())
        country = (row.get("country") or "").strip()
        if country:
            by_country[country_key(country)] = by_country.get(country, 0) + 1
        degree = (row.get("degree_level") or "").strip()
        if degree:
            by_degree[degree] = by_degree.get(degree, 0) + 1
    schools.discard("")
    return {
        "programs": len(rows),
        "institutions": len(schools),
        "by_country": by_country,
        "by_degree": by_degree,
    }


def country_key(country):
    return country


# ---------------------------------------------------- requirement parsing


def parse_language_requirement(text):
    """Pull the minimum TOEFL and IELTS scores out of messy requirement text.

    Values outside a plausible range are ignored rather than guessed.
    """
    result = {"toefl": None, "ielts": None, "notes": ""}
    if not text:
        return result
    raw = str(text)
    lowered = raw.lower()

    toefl = re.search(r"(?:toefl[^0-9]{0,20}|托福[^0-9]{0,10})(\d{2,3})", lowered)
    if toefl:
        value = int(toefl.group(1))
        if 40 <= value <= 120:
            result["toefl"] = value

    ielts = re.search(r"(?:ielts[^0-9]{0,20}|雅思[^0-9]{0,10})(\d+(?:\.\d)?)(?![0-9])", lowered)
    if ielts:
        value = float(ielts.group(1))
        if 4.0 <= value <= 9.0:
            result["ielts"] = value

    if result["toefl"] is None and result["ielts"] is None:
        if "waiv" in lowered or "豁免" in raw:
            result["notes"] = "waiver mentioned"
    return result


def parse_gre_requirement(text):
    """Classify free text into required / not_required / optional / unknown."""
    if not text:
        return "unknown"
    lowered = str(text).lower()
    if re.search(r"not\s+(?:be\s+)?required|no\s+longer|not\s+accept|不需要|无需|免gre", lowered):
        return "not_required"
    if "optional" in lowered or "recommended" in lowered or "可选" in lowered:
        return "optional"
    if "required" in lowered or "必须" in lowered:
        return "required"
    return "unknown"


def parse_deadlines(text):
    """Extract deadline rounds, calendar months and whether rolling review applies."""
    result = {"rounds": 0, "months": [], "rolling": False}
    if not text:
        return result
    raw = str(text)
    lowered = raw.lower()
    negated = re.search(r"(?:不|非|no|non[-\s]?|not)\s*rolling", lowered)
    result["rolling"] = ("rolling" in lowered and not negated) or (
        "滚动" in raw and "不滚动" not in raw
    )

    months = set()
    numeric = re.findall(r"(?<![\d.])(\d{1,2})\s*[./-]\s*(\d{1,2})(?![\d.])", raw)
    for first, second in numeric:
        month = int(first)
        day = int(second)
        if 1 <= month <= 12 and 1 <= day <= 31:
            months.add(month)

    for token, month in MONTHS.items():
        if re.search(rf"\b{token}[a-z]*\.?\s*\d{{1,2}}", lowered):
            months.add(month)

    result["months"] = sorted(months)
    result["rounds"] = len(months)
    return result


def enrich_requirement(row):
    """Combine the three parsed views for one joined requirement row."""
    language = parse_language_requirement(row.get("language_requirement", ""))
    deadline = parse_deadlines(row.get("deadline_text", ""))
    return {
        **row,
        "toefl": language["toefl"] if language["toefl"] is not None else "",
        "ielts": language["ielts"] if language["ielts"] is not None else "",
        "language_notes": language["notes"],
        "gre_status": parse_gre_requirement(row.get("gre_requirement", "")),
        "deadline_rounds": deadline["rounds"],
        "deadline_months": ";".join(str(m) for m in deadline["months"]),
        "rolling": str(deadline["rolling"]).lower(),
    }


# -------------------------------------------------------------------- CLI


def _write_csv(rows, fieldnames, stream):
    writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)


def cmd_stats(args):
    rows = load_programs(args.data_dir)
    stats = summarize(rows)
    if args.json:
        print(json.dumps(stats, ensure_ascii=False, indent=2))
        return 0
    print(f"programs: {stats['programs']}")
    print(f"institutions: {stats['institutions']}")
    print("\nby country")
    for country, count in sorted(stats["by_country"].items(), key=lambda kv: -kv[1]):
        print(f"  {count:>5}  {country}")
    print("\nby degree level")
    for degree, count in sorted(stats["by_degree"].items(), key=lambda kv: -kv[1]):
        print(f"  {count:>5}  {degree}")
    return 0


def cmd_search(args):
    rows = load_programs(args.data_dir)
    rows = filter_programs(
        rows,
        country=args.country,
        degree_level=args.degree,
        field=args.field,
        school=args.school,
        query=args.query,
    )
    if args.limit:
        rows = rows[: args.limit]
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0
    _write_csv(rows, PROGRAM_FIELDS, sys.stdout)
    return 0


def cmd_requirements(args):
    rows = load_requirements(args.data_dir)
    if not rows:
        print(
            "admitigo-program-requirements.csv not found; run build_open_data.py first",
            file=sys.stderr,
        )
        return 1
    rows = filter_programs(rows, country=args.country, field=args.field, query=args.query)
    enriched = [enrich_requirement(row) for row in rows]
    if args.limit:
        enriched = enriched[: args.limit]
    fields = [
        "school",
        "country",
        "program_name",
        "degree_level",
        "field_category",
        "official_url",
        "toefl",
        "ielts",
        "gre_status",
        "deadline_rounds",
        "deadline_months",
        "rolling",
        "language_notes",
    ]
    if args.json:
        print(json.dumps([{f: r.get(f, "") for f in fields} for r in enriched], ensure_ascii=False, indent=2))
        return 0
    _write_csv(enriched, fields, sys.stdout)
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description="Query the Admitigo open program dataset.")
    parser.add_argument(
        "--data-dir",
        default=str(Path(__file__).resolve().parents[1] / "data"),
        help="directory holding the CSV files (default: ../data)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_stats = sub.add_parser("stats", help="counts by country and degree level")
    p_stats.add_argument("--json", action="store_true")
    p_stats.set_defaults(func=cmd_stats)

    p_search = sub.add_parser("search", help="filter programs and print CSV")
    p_search.add_argument("--country")
    p_search.add_argument("--degree")
    p_search.add_argument("--field")
    p_search.add_argument("--school")
    p_search.add_argument("--query")
    p_search.add_argument("--limit", type=int)
    p_search.add_argument("--json", action="store_true")
    p_search.set_defaults(func=cmd_search)

    p_req = sub.add_parser("requirements", help="parsed language, GRE and deadline facts")
    p_req.add_argument("--country")
    p_req.add_argument("--field")
    p_req.add_argument("--query")
    p_req.add_argument("--limit", type=int)
    p_req.add_argument("--json", action="store_true")
    p_req.set_defaults(func=cmd_requirements)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
