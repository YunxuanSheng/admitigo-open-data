#!/usr/bin/env python3
"""Build the open dataset from the private Admitigo database exports.

This script is documented for transparency: it shows exactly which fields are
published and which are dropped. It expects inputs that are not distributed
with this repository, so running it requires the private exports.

Inputs (not in this repository):
    --programs    CSV with school / country / program_name_en / degree_level /
                  degree_label / field_category / official_url / is_active
    --details     JSON list with url / school / program / deadline / language / gre
                  extracted from the internal program worksheets

Outputs (written to --out):
    admitigo-programs-sample.csv   one row per published program
    admitigo-program-requirements.csv   parsed requirement facts
    admitigo-schools.csv           one row per institution
"""

import argparse
import csv
import json
import re
import sys
import unicodedata
import urllib.parse as urlparse
from collections import Counter, defaultdict
from pathlib import Path

MULTI_PART_SUFFIXES = ("ac.uk", "edu.au", "ac.nz", "edu.sg", "edu.hk", "co.uk", "com.au")
TRACKING_PREFIXES = ("utm_", "_ga", "gclid", "fbclid", "mc_cid", "mc_eid")

# Hosts that appear in program links but are never an institution's own site.
NON_INSTITUTIONAL_DOMAINS = {
    "google.com", "drive.google.com", "docs.google.com", "youtube.com",
    "facebook.com", "linkedin.com", "twitter.com", "x.com", "instagram.com",
    "t.co", "bit.ly", "adobe.com", "dropbox.com", "box.com", "squarespace.com",
    "wixsite.com", "wordpress.com", "github.io", "medium.com", "substack.com",
}

PUBLISHED_PROGRAM_FIELDS = [
    "school",
    "country",
    "program_name",
    "degree_level",
    "degree_label",
    "field_category",
    "official_url",
]

REQUIREMENT_FIELDS = [
    "school",
    "country",
    "program_name",
    "degree_level",
    "degree_label",
    "field_category",
    "official_url",
    "deadline_text",
    "language_requirement",
    "gre_requirement",
]


def clean_url(url):
    """Drop tracking parameters so the same page de-duplicates reliably."""
    raw = (url or "").strip()
    if not raw:
        return ""
    parts = urlparse.urlsplit(raw)
    kept = [
        (k, v)
        for k, v in urlparse.parse_qsl(parts.query, keep_blank_values=True)
        if not k.lower().startswith(TRACKING_PREFIXES)
    ]
    path = parts.path.rstrip("/") or "/"
    return urlparse.urlunsplit(
        (parts.scheme or "https", parts.netloc.lower(), path, urlparse.urlencode(kept), "")
    )


def registrable_domain(host):
    parts = host.split(".")
    if len(parts) >= 3 and ".".join(parts[-2:]) in MULTI_PART_SUFFIXES:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


# Program names that are actually notes, multi-degree dumps, or Chinese commentary.
CJK = re.compile(r"[\u4e00-\u9fff]")
NAME_PREFIX_JUNK = re.compile(r"^\s*(programme name|program name|title|faculty)\s*:", re.I)


FIELD_DUMP = re.compile(
    r"^\s*(?:programme name|program name|title)\s*:\s*(.*?)(?:\s+faculty\s*:|\s+type\s*:|$)",
    re.I,
)


def clean_program_name(name):
    """Recover the program name from "Programme name: X Faculty: Y" style dumps."""
    name = (name or "").strip()
    match = FIELD_DUMP.match(name)
    if match and match.group(1).strip():
        return match.group(1).strip()
    return name


def is_publishable_name(name):
    """Reject names that are notes, multi-program dumps, or commentary rather than a name.

    A usable program name is short, free of Chinese commentary, and not a
    "Faculty: ..." style field dump.
    """
    if not name or len(name) < 4:
        return False
    if len(name) > 120:
        return False
    if CJK.search(name):
        return False
    if re.match(r"^\s*(faculty|type)\s*:", name, re.I):
        return False
    return True


def slug(text):
    normalised = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", normalised.lower()).strip("-")


def name_key(text):
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def load_programs(path):
    with open(path, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    return [r for r in rows if (r.get("is_active") or "").lower() in ("t", "true", "1") and r.get("country")]


def dedupe_programs(rows):
    seen = set()
    out = []
    for row in rows:
        row["official_url"] = clean_url(row["official_url"])
        key = (name_key(row["school"]), name_key(row["program_name_en"]), row["official_url"])
        if key in seen:
            continue
        seen.add(key)
        out.append(row)
    return out


def load_dead_urls(path):
    """Read a link-check report and return URLs that no longer resolve.

    404 and 410 mean the page is gone, which is different from a bot filter
    answering 403 on a page that works in a browser.
    """
    if not path:
        return set()
    with open(path, encoding="utf-8") as fh:
        report = json.load(fh)
    return {
        row["url"]
        for row in report.get("program_urls", [])
        if row.get("url_http_status") in (404, 410)
    }


def build_programs(rows, dead_urls=frozenset()):
    records = []
    for row in rows:
        if row["official_url"] in dead_urls:
            continue
        name = clean_program_name(row["program_name_en"])
        if not is_publishable_name(name):
            continue
        records.append(
            {
                "school": row["school"].strip(),
                "country": row["country"].strip(),
                "program_name": name.rstrip(";"),
                "degree_level": row["degree_level"].strip(),
                "degree_label": (row.get("degree_label") or "").strip(),
                "field_category": (row.get("field_category") or "").strip() or "unspecified",
                "official_url": row["official_url"],
            }
        )
    records.sort(key=lambda r: (r["country"], r["school"], r["program_name"]))
    return records


def build_requirements(program_rows, detail_rows):
    """Join internal requirement text onto published programs, by cleaned URL."""
    by_url = {}
    for row in detail_rows:
        key = clean_url(row.get("url", ""))
        entry = by_url.setdefault(
            key, {"deadline_text": "", "language_requirement": "", "gre_requirement": ""}
        )
        for field, source in (
            ("deadline_text", "deadline"),
            ("language_requirement", "language"),
            ("gre_requirement", "gre"),
        ):
            value = (row.get(source) or "").strip()
            if len(value) > len(entry[field]):
                entry[field] = value

    out = []
    for row in program_rows:
        detail = by_url.get(clean_url(row["official_url"]))
        if not detail:
            continue
        if not any(detail.values()):
            continue
        out.append({**row, **detail})
    return out


def build_schools(program_rows):
    grouped = defaultdict(list)
    for row in program_rows:
        grouped[row["school"]].append(row)
    records = []
    for school, rows in grouped.items():
        hosts = Counter(
            urlparse.urlsplit(r["official_url"]).netloc.lower() for r in rows
        )
        domains = Counter(registrable_domain(h) for h in hosts)
        domain = next(
            (d for d, c in domains.most_common() if d not in NON_INSTITUTIONAL_DOMAINS), ""
        )
        records.append(
            {
                "school_id": slug(school),
                "school": school,
                "country": rows[0]["country"],
                "website": f"https://{domain}/" if domain else "",
                "programs_listed": len(
                    {(r["program_name"].lower(), r["official_url"]) for r in rows}
                ),
                "degree_levels": ";".join(sorted({r["degree_level"] for r in rows if r["degree_level"]})),
                "field_topics": len({r["field_category"] for r in rows if r["field_category"] != "unspecified"}),
            }
        )
    records.sort(key=lambda r: (r["country"], r["school"]))
    return records


def write_csv(path, rows, fields):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, rows):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rows, fh, ensure_ascii=False, indent=1)


def build_manifest(out, programs, requirements, schools, snapshot, source):
    """A small fingerprint file so anyone can tell when the data moved."""
    counts = Counter(row["country"] for row in programs)
    versions = {
        "programs": len(programs),
        "with_requirements": len(requirements),
        "schools": len(schools),
    }
    by_country = {
        "programs": dict(sorted(counts.items(), key=lambda kv: -kv[1])),
    }
    return {
        "snapshot": snapshot,
        "generated_from": source,
        "row_counts": versions,
        "by_country": by_country,
        "degree_levels": dict(
            sorted(Counter(r["degree_level"] for r in programs).items(), key=lambda kv: -kv[1])
        ),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--programs", required=True, help="program export CSV")
    parser.add_argument("--details", required=True, help="requirement detail JSON")
    parser.add_argument("--out", default="data", help="output directory")
    parser.add_argument("--snapshot", default="", help="snapshot label stored in manifest.json")
    parser.add_argument(
        "--drop-dead-links",
        default="",
        help="link-check.json; programs whose URL returned 404/410 are dropped",
    )
    parser.add_argument(
        "--allow-licence",
        action="append",
        default=[],
        help="licence header names to strip from URL query strings",
    )
    args = parser.parse_args(argv)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    dead = load_dead_urls(args.drop_dead_links)
    programs = build_programs(dedupe_programs(load_programs(args.programs)), dead)
    with open(args.details, encoding="utf-8") as fh:
        details = json.load(fh)
    requirements = build_requirements(programs, details)
    schools = build_schools(programs)

    write_csv(out / "admitigo-programs-sample.csv", programs, PUBLISHED_PROGRAM_FIELDS)
    write_json(out / "admitigo-programs-sample.json", programs)
    write_csv(out / "admitigo-program-requirements.csv", requirements, REQUIREMENT_FIELDS)
    write_csv(out / "admitigo-schools.csv", schools, list(schools[0].keys()) if schools else [])

    manifest = build_manifest(out, programs, requirements, schools, args.snapshot, Path(args.programs).name)
    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8"
    )

    print(
        f"programs={len(programs)} with_requirements={len(requirements)} schools={len(schools)}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
