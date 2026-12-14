# Admitigo Open Data: Graduate Program Directory

An open sample of graduate program listings plus the application requirements Admitigo has extracted for them: deadlines, English test minimums, and GRE/GMAT policy. Every row points to the institution's own program page.

- **12,624 programs** from **242 institutions** in 14 countries and regions
- **2,384 programs** carry extracted requirement text (deadline, language, GRE)
- Snapshot: **2026-12-14**
- Formats: CSV · JSON · a small Python toolkit ([`tools/`](../tools))
- License: [CC BY 4.0](LICENSE)
- Every URL checked on the snapshot date: see [`link-check.json`](link-check.json)

数据说明（中文）：这是 Admitigo 留学数据库的公开子集。除了项目清单，还包含从官网整理出的**申请截止日期、托福/雅思最低分、GRE/GMAT 要求**——这三项是公开数据集里最缺的字段。所有链接在 2026-12-14 逐条探测并记录了结果。另外附了一个只用标准库的 Python 小工具，把杂乱的原始文本解析成可比较的字段。

## Files

| File | Rows | What it holds |
|---|---:|---|
| [`admitigo-programs-sample.csv`](admitigo-programs-sample.csv) | 12,624 | one row per program: school, country, program name, degree level, field tag, official URL |
| [`admitigo-programs-sample.json`](admitigo-programs-sample.json) | 12,624 | same rows as JSON |
| [`admitigo-program-requirements.csv`](admitigo-program-requirements.csv) | 2,384 | the same programs joined to raw requirement text |
| [`admitigo-schools.csv`](admitigo-schools.csv) | 242 | one row per institution: website, program count, degree levels, topic count |
| [`link-check.json`](link-check.json) | 11,900 distinct URLs | HTTP status and outcome for every URL |
| [`manifest.json`](manifest.json) | — | snapshot label, row counts, per-country totals |
| [`../tools/admitigo_data.py`](../tools/admitigo_data.py) | — | query and parse the above, standard library only |

## Getting anything useful out of it

The raw requirement text is messy on purpose — it is what the university page actually said. `tools/admitigo_data.py` turns it into comparable fields:

```bash
# counts by country and degree level
python3 tools/admitigo_data.py stats

# every US computer-science program with TOEFL/IELTS/GRE/deadline parsed out
python3 tools/admitigo_data.py requirements --country "United States" --field cs

# find programs by free text, then filter
python3 tools/admitigo_data.py search --query robotics --degree master --limit 50
```

Trimmed real output from the second command:

```
school,program_name,toefl,ielts,gre_status,deadline_rounds,deadline_months
American University,Computer Science MS,100,7.0,optional,2,3;11
Arizona State University,MS in Computer Science,,,optional,2,8;12
Arizona State University,MS program in software engineering,,,required,2,1;9
```

That second row is the point of the dataset: test minimums and GRE policy as structured values, not prose you have to read once per school.

## Coverage

| Country / region | Institutions | Programs | With requirements |
|---|---:|---:|---:|
| United States | 162 | 8,348 | 2,082 |
| United Kingdom | 33 | 3,211 | 229 |
| Canada | 15 | 488 | 22 |
| Hong Kong SAR, China | 7 | 226 | 26 |
| Singapore | 3 | 115 | 10 |
| Australia | 8 | 115 | 9 |
| New Zealand | 2 | 106 | 0 |
| Other (MO, NL, SE, CH, BE, DE, JP) | 8 | 15 | 0 |

Degree levels: 9,055 master · 3,400 phd · 158 mba · 11 bachelor.

Requirement extraction is uneven: dense for US graduate programs, thin outside them. That is a limit of this release, not a claim about the schools.

## Columns

### `admitigo-programs-sample.csv`

| Column | Meaning |
|---|---|
| `school` | Institution name |
| `country` | Country or region |
| `program_name` | Program name as listed by the source page |
| `degree_level` | `master`, `phd`, `mba`, or `bachelor` |
| `degree_label` | Short label such as MS, MSc, PhD |
| `field_category` | Coarse topic tag assigned by Admitigo (`cs`, `ece`, `statistics`, `finance`, …); `unspecified` when not classified |
| `official_url` | Link to the institution's own program or catalog page |

### `admitigo-program-requirements.csv`

The same seven columns, plus:

| Column | Meaning |
|---|---|
| `deadline_text` | Deadline text as found on the source page, including round dates |
| `language_requirement` | English requirement text as found on the source page |
| `gre_requirement` | GRE/GMAT requirement text as found on the source page |

### Checking it yourself

```bash
python3 tools/data_audit.py audit       # exits 1 on errors, 0 on warnings only
python3 tools/data_audit.py coverage    # fill rate per column
python3 tools/data_audit.py diff --old your_old_copy.csv --new data/admitigo-programs-sample.csv
```

`audit` covers schema, duplicate school+program+degree rows, URL shape (including tracking
parameters and leaked localhost hosts), program-name quality, and degree-level enums. This
release passes with zero errors and zero warnings; if you edit the data, run it before you
trust your own edits. Full table of checks in [`tools/README.md`](../tools/README.md).

### Parsed fields (from the toolkit, not stored in the CSV)

| Field | Derivation |
|---|---|
| `toefl` | First 2–3 digit number after "TOEFL" or 托福, kept only if 40–120 |
| `ielts` | First score after "IELTS" or 雅思, kept only if 4.0–9.0 |
| `gre_status` | `required` / `not_required` / `optional` / `unknown`, from keyword rules |
| `deadline_months` | Calendar months mentioned in the deadline text |
| `deadline_rounds` | Number of distinct deadline months |
| `rolling` | Whether the text mentions rolling review (negations handled) |

These are regular-expression heuristics. Right often enough to sort and filter by, wrong often enough that you should open `deadline_text` before trusting a date. That is why both layers ship.

## How the data was built

1. Program records collected from institutional catalogs and program pages; only records with an official page URL kept.
2. Requirement text captured from those pages for deadlines, English tests, and GRE/GMAT policy.
3. Duplicate records removed; tracking parameters (`utm_*`, `_ga`, `gclid`) stripped from URLs.
4. Every URL fetched; programs whose page returned 404 or 410 were dropped before release. Outcomes for the published URLs are in `link-check.json`, where `blocked` means a bot filter answered the automated request (401/403/429) — those pages normally open in a browser.
5. [`tools/build_open_data.py`](../tools/build_open_data.py) assembles the release from internal exports and documents exactly which fields are published.

## Deliberate omissions

Not in this dataset, on purpose:

- **Ranking positions** (QS, US News, THE). Licensed products; this release carries no rank values.
- **Admission statistics and admission cases.** Cases describe real applicants.
- **Tuition.** It varies by residency, program length, and year in ways a single column misrepresents.
- **Anything applicant-specific.** No profiles, essays, or personal data of any kind.

## Limits

- A **sample**, not the full database, and not a ranking of any sort.
- Requirement text is captured, not re-verified weekly. Deadlines move. Confirm on the institution's page before relying on a date.
- Extracted values are automated. Spot-check before publishing anything derived from them.
- Institution coverage follows where the source data was dense; it is not a systematic census.
- Program names and URLs are factual pointers to third-party pages; page content belongs to each institution.

## Contributing

Wrong link, wrong requirement, a school we missed? [Open an issue](https://github.com/YunxuanSheng/admitigo-open-data/issues) with the row and the correct value.

If you open a pull request against the data, run `python3 tools/data_audit.py audit` and
`python3 -m pytest tools/tests -q` first. CI runs both, so a passing local run means a passing
build.

## License

Data files: [CC BY 4.0](LICENSE) — attribution "Admitigo, github.com/YunxuanSheng/admitigo-open-data". The license covers this compilation and its annotations, not the third-party pages linked from it. Code in `tools/`: MIT.
