# Admitigo Open Data: Graduate Program Directory (Sample)

A small, link-checked sample of graduate program listings from the Admitigo study-abroad database. Each row points to the institution's own program page.

- **1,146 programs** from **44 institutions** in 7 countries and regions
- Snapshot: **2026-12-14**
- Formats: [CSV](admitigo-programs-sample.csv) · [JSON](admitigo-programs-sample.json) · [school summary](admitigo-schools-sample.csv)
- License: [CC BY 4.0](LICENSE) (attribution: "Admitigo, github.com/YunxuanSheng/admitigo-showcase")

数据说明（中文）：这是 Admitigo 留学数据库的一个公开子集，共 1,146 个研究生项目，每条都附带学校官网的项目页面链接，可直接下载用于分析。数据为 2026-12-14 的快照，请以学校官网为准。

## Coverage

| Country / region | Institutions | Programs |
|---|---:|---:|
| United States | 21 | 537 |
| United Kingdom | 9 | 316 |
| Canada | 5 | 90 |
| Australia | 2 | 43 |
| New Zealand | 1 | 39 |
| Hong Kong SAR, China | 4 | 96 |
| Singapore | 2 | 25 |

Degree levels: master 900, phd 229, mba 15, bachelor 2.

## Columns

| Column | Meaning |
|---|---|
| `school` | Institution name |
| `country` | Country or region |
| `program_name` | Program name as listed by the source page |
| `degree_level` | `master`, `phd`, `mba`, or `bachelor` |
| `degree_label` | Short label such as MS, MA, PhD |
| `field_category` | Coarse topic tag assigned by Admitigo; `unspecified` when not classified |
| `official_url` | Link to the institution's own program or catalog page |

## How the sample was built

1. Started from Admitigo's program database, keeping active records that have an official page URL.
2. Removed duplicate records and stripped tracking parameters (`utm_*`, `_ga`, `gclid`) from URLs.
3. Took a seeded random sample of up to 40 programs from each of 55 institutions with large program listings.
4. Fetched every URL. A row is published only if the page returned HTTP 200 **and** most of the distinctive words in the program name appear on the page. Rows that failed, were blocked, or did not match were left out of this release.

## Limits

- This is a **sample, not the full database** and not a ranking of any kind. It does not include ranking positions, admission statistics, or tuition.
- The name match is an automated text check, not a human review. Some links may point to a department or catalog page that covers several programs, or may have moved since the snapshot.
- Institutions were chosen by how many programs the database holds for them, so coverage is uneven across countries.
- Always confirm requirements and deadlines on the institution's website before applying.
- Program names and links are factual pointers to third-party pages. Page content belongs to each institution.

Found a wrong or dead link? [Open an issue](../../issues) with the row and the correct URL.
