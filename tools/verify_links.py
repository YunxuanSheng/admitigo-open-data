#!/usr/bin/env python3
"""Check that every URL in the open dataset responds, and record the result.

    python3 tools/verify_links.py --data-dir data --out data/link-check.json

Uses only the standard library. A 403 or 429 is recorded as ``blocked`` rather
than ``error``: many university sites sit behind a bot filter that answers
automated requests this way while working fine in a browser.
"""

import argparse
import csv
import json
import ssl
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

def default_ssl_context():
    """Return a verifying SSL context that works on Pythons without system CA wiring.

    macOS Python builds often ship without the system trust store, which makes every
    HTTPS request fail certificate verification. Prefer certifi when it is installed.
    """
    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


SSL_CONTEXT = default_ssl_context()

USER_AGENT = "Mozilla/5.0 (compatible; admitigo-open-data-check/1.0; +https://github.com/YunxuanSheng/admitigo-open-data)"
TIMEOUT = 20


def classify(status):
    """Map an HTTP status to a coarse outcome."""
    if status == 0:
        return "unreachable"
    if status in (401, 403, 429):
        return "blocked"
    if 200 <= status < 400:
        return "ok"
    return "error"


def probe(url, opener=None):
    """Return (status_code, outcome). Network failures return (0, 'unreachable')."""
    if not url:
        return 0, "skipped"
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT}, method="GET")
    open_url = opener or urllib.request.urlopen
    try:
        if opener is None:
            with urllib.request.urlopen(request, timeout=TIMEOUT, context=SSL_CONTEXT) as response:
                return response.status, classify(response.status)
        with open_url(request, timeout=TIMEOUT) as response:
            return response.status, classify(response.status)
    except urllib.error.HTTPError as exc:
        return exc.code, classify(exc.code)
    except Exception:
        return 0, "unreachable"


def collect_urls(data_dir):
    """Every distinct program URL plus every school website in the dataset."""
    data_dir = Path(data_dir)
    program_urls = set()
    with open(data_dir / "admitigo-programs-sample.csv", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            if row.get("official_url"):
                program_urls.add(row["official_url"])

    school_urls = {}
    schools_csv = data_dir / "admitigo-schools.csv"
    if schools_csv.exists():
        with open(schools_csv, encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                if row.get("website"):
                    school_urls[row["school"]] = row["website"]
    return sorted(program_urls), school_urls


def run(data_dir, workers=16, opener=None, snapshot=None):
    program_urls, school_urls = collect_urls(data_dir)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda u: (u, *probe(u, opener)), program_urls))
        school_results = list(
            pool.map(lambda kv: (kv[0], kv[1], *probe(kv[1], opener)), school_urls.items())
        )

    outcomes = {}
    for _, _, outcome in results:
        outcomes[outcome] = outcomes.get(outcome, 0) + 1

    return {
        "snapshot": snapshot or "",
        "program_urls_total": len(program_urls),
        "program_urls_by_outcome": outcomes,
        "schools": [
            {"school": name, "website": url, "url_http_status": status, "outcome": outcome}
            for name, url, status, outcome in school_results
        ],
        "program_urls": [
            {"url": url, "url_http_status": status, "outcome": outcome}
            for url, status, outcome in results
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check dataset URLs and write a report.")
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--out", default="data/link-check.json")
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--snapshot", default="", help="label stored in the report")
    args = parser.parse_args(argv)

    report = run(args.data_dir, workers=args.workers, snapshot=args.snapshot)
    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    counts = report["program_urls_by_outcome"]
    print(
        f"program urls={report['program_urls_total']} " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())),
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
