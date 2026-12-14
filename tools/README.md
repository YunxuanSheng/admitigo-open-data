# tools

Three small scripts. Standard library only, Python 3.8+.

| Script | What it does |
|---|---|
| [`admitigo_data.py`](admitigo_data.py) | query the dataset, and parse requirement text into comparable fields |
| [`data_audit.py`](data_audit.py) | check your own copy: schema, duplicates, URLs, names, coverage, snapshot diff |
| [`verify_links.py`](verify_links.py) | fetch every URL and write the outcome report |
| [`build_open_data.py`](build_open_data.py) | how the release was assembled, and which fields are dropped |

## admitigo_data.py

```bash
python3 tools/admitigo_data.py stats
python3 tools/admitigo_data.py stats --json

python3 tools/admitigo_data.py search --country "United States" --degree master --limit 20
python3 tools/admitigo_data.py search --school berkeley --query data

python3 tools/admitigo_data.py requirements --field cs --country "United States"
python3 tools/admitigo_data.py requirements --query "computer vision" --json
```

`stats` prints counts by country and degree level. `search` and `requirements` print CSV to
stdout, so they pipe straight into `column -s, -t`, `csvkit`, or pandas. Add `--json` for JSON.

As a library:

```python
import sys
sys.path.insert(0, "tools")
import admitigo_data as ad

rows = ad.load_programs("data")
cs = ad.filter_programs(rows, field="cs", degree_level="master")
print(ad.summarize(cs)["programs"])

print(ad.parse_language_requirement("托福 100 (S22) 雅思 7.0"))
# {'toefl': 100, 'ielts': 7.0, 'notes': ''}
```

## data_audit.py

If you fork the data, edit it, or add schools, this is how you check your work before
trusting it — or before opening a PR.

```bash
# full check; exits 1 if there are errors, 0 if only warnings
python3 tools/data_audit.py audit
python3 tools/data_audit.py audit --json --verbose

# which columns are actually populated
python3 tools/data_audit.py coverage

# what changed between two snapshots (yours vs upstream)
python3 tools/data_audit.py diff --old old.csv --new data/admitigo-programs-sample.csv
```

What `audit` checks:

| Code | Severity | Meaning |
|---|---|---|
| `empty_dataset` | error | no rows |
| `missing_column` | error | a required column is absent |
| `url_missing` / `url_missing_scheme` / `url_bad_scheme` | error | the URL is unusable |
| `url_not_public` | error | localhost, `127.0.0.1`, or a `.local` host leaked in |
| `name_too_short` | error | name under 4 characters |
| `unknown_degree_level` | error | not one of `master` / `phd` / `mba` / `bachelor` |
| `duplicate_program` | warning | same school + program + degree on more than one row |
| `url_tracking_parameter` | warning | `utm_*`, `_ga`, `gclid` still in the query string |
| `name_too_long` | warning | over 120 characters — usually a description, not a name |
| `name_contains_cjk` | warning | Chinese commentary where a program name belongs |
| `name_field_dump` | warning | `Faculty: …` style scraped field dump |
| `blank_field_category` | warning | no topic tag assigned |

Errors mean downstream code will break. Warnings mean a human should look. Wired into CI,
the exit code is enough:

```yaml
- run: python3 tools/data_audit.py audit
```

`diff` keys rows on school + program name + degree level, then reports rows added, rows
removed, and per-field changes — so a new snapshot shows exactly which deadline or URL moved.

## verify_links.py

```bash
python3 tools/verify_links.py --data-dir data --out data/link-check.json --snapshot 2026-12-14
```

Writes one row per URL with an HTTP status and one of `ok` / `blocked` / `error` /
`unreachable`. `blocked` means a bot filter answered (401/403/429); the page usually opens
fine in a browser. About 25 minutes for ~13k URLs at 32 workers.

On macOS, Python builds often ship without the system CA bundle, which makes every HTTPS
request fail verification and every URL look `unreachable`. The script builds a verifying SSL
context from `certifi` when it is available, so `pip install certifi` fixes that class of false
negative without disabling verification.

## build_open_data.py

Documents the assembly: which input columns become which output column, and which are
dropped. Needs the private exports, so it will not run from this repository alone — that is
deliberate. Run it to see exactly what leaves the internal database.

## Tests

```bash
python3 -m pytest tools/tests -q
```

91 tests covering URL cleaning, requirement parsing edge cases (out-of-range scores,
negated "rolling", waiver text), school grouping, and the CLI contract.
