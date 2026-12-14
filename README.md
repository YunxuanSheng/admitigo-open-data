# Admitigo Open Data

**Graduate program dataset with deadlines, English test minimums and GRE policy, plus a zero-dependency toolkit to query, audit and re-verify it. From the builder of [Admitigo](https://www.admitigo.com/), an AI study-abroad application workspace.**

[![Data: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-blue)](data/LICENSE)
[![Code: MIT](https://img.shields.io/badge/code-MIT-green)](tools/LICENSE)
[![data audit](https://github.com/YunxuanSheng/admitigo-open-data/actions/workflows/data-audit.yml/badge.svg)](https://github.com/YunxuanSheng/admitigo-open-data/actions/workflows/data-audit.yml)
[![Python 3.8+ stdlib only](https://img.shields.io/badge/python-3.8%2B%20stdlib%20only-informational)](tools/README.md)

| What is here | |
|---|---|
| **Dataset** | 12,624 graduate programs · 242 institutions · 14 countries and regions; 2,384 with extracted requirements → [data/](data/README.md) |
| **Toolkit** | query and parse (`admitigo_data.py`), audit and diff (`data_audit.py`), link re-check (`verify_links.py`) → [tools/](tools/README.md) |
| **Product** | the application workspace and Chrome extension this data powers → [below](#the-product-behind-the-data) |

> **中文简介：** 留学研究生项目开放数据集：12,624 个项目、242 所学校，其中 2,384 个附带从官网整理的申请截止日期、托福/雅思最低分和 GRE/GMAT 要求。附一套零依赖的 Python 工具，可以查询、解析、巡检数据，并重新校验所有链接，方便拿到数据后自己维护和迭代。数据来自 Admitigo（AI 留学申请工作台 + 网申填表 Chrome 插件），产品源码不公开。

If this is useful to you, a star helps other applicants find it.

## Quick start

**12,624 graduate programs · 242 institutions · 14 countries and regions.** Each row links to the institution's own program page. For 2,384 of them the dataset also carries the deadline, English test minimum, and GRE/GMAT policy we extracted from those pages — the fields public university datasets usually leave as free text.

```bash
git clone https://github.com/YunxuanSheng/admitigo-open-data.git && cd admitigo-open-data
python3 tools/admitigo_data.py stats
python3 tools/admitigo_data.py requirements --country "United States" --field cs
```

```
school,program_name,toefl,ielts,gre_status,deadline_rounds,deadline_months
American University,Computer Science MS,100,7.0,optional,2,3;11
Arizona State University,MS in Computer Science,,,optional,2,8;12
```

Test minimums and GRE policy land in columns you can sort and filter on, next to the messy source text they came from — the second row's GRE is optional, and the first needs TOEFL 100 / IELTS 7.0.

Standard library only, no install. Every URL was fetched on the snapshot date and the result is published alongside the data ([`link-check.json`](data/link-check.json)).

Editing the data, or adding a school? Check your work first — the audit tool exits non-zero on anything that would break downstream code:

```bash
python3 tools/data_audit.py audit      # schema, duplicates, URL shape, names, enums
python3 tools/data_audit.py coverage   # fill rate per column
python3 tools/data_audit.py diff --old before.csv --new after.csv   # what moved
```

[**Dataset and column reference →**](data/README.md) · [Toolkit docs](tools/README.md) · [CSV](data/admitigo-programs-sample.csv) · [requirements CSV](data/admitigo-program-requirements.csv)

No rankings, no admission statistics, no tuition, no applicant data.

## The product behind the data

Admitigo keeps school research, profile details, essays, and deadlines in one place, and its Chrome extension helps fill repetitive application forms while the applicant stays in control of submission. [Visit the product](https://www.admitigo.com/) · [Visual walkthrough](DEMO.md) · [Engineering note](ENGINEERING.md)

### Screenshots and walkthrough

![Product interface](assets/admitigo-home.jpg)

*Captured December 11, 2026. See the walkthrough for scope and context.*

### Published Chrome extension

[Install Admitigo Application Assistant](https://chromewebstore.google.com/detail/admitigo-application-assi/dpbgghbehofagmncaclgaboebdcogioj)

The extension scans application-page fields, suggests matching profile information, and lets the applicant review and fill selected values. Submission remains with the applicant. The connected workspace keeps reusable profile details, essays, schools, and deadlines together.

![Admitigo extension overview](https://www.admitigo.com/extension-showcase/en/hero-overview.png)

*Existing product promotional artwork; interface details may differ from the current release. Platform logos in the artwork do not imply endorsement or verified compatibility with every application flow.*

### The problem

A graduate application is not one task. It is school research, checking whether a program wants the GRE, tracking four different deadline rounds, keeping a profile consistent across a dozen portals, and rewriting the same essay for a different prompt. Each of those lives somewhere else: a spreadsheet, a bookmark folder, a notes app, a PDF, and the applicant's memory.

The result is predictable. A deadline gets missed because it was on a page nobody reopened. A form gets filled with a version of the profile from three months ago. A shortlist gets built on rankings rather than on whether the requirements are actually reachable.

### What Admitigo does

Four surfaces around one shared application context:

| Surface | What it does |
|---|---|
| **Program research** | Browse programs by country, degree level, and field, with deadline, English requirement, and GRE policy attached to each one |
| **Application plan** | Turn a shortlist into a dated plan: which round, which documents, which requirements need work |
| **Document workspace** | Draft and revise essays with AI assistance, keeping each version next to the prompt it answers |
| **Chrome extension** | On a live application portal, scan the form fields, suggest matching profile values, let the applicant confirm and fill |

The connecting idea is that the same facts — your GPA, your test scores, a program's deadline — should be entered once and reused everywhere, instead of retyped per portal.

### Product workflow

1. Organize a student's background and application context.
2. Explore university options and build an application plan.
3. Draft and revise application documents with AI assistance.
4. Track tasks and deadlines as the application progresses.

The product requires an account for its application workspace. AI-generated suggestions require user judgment; they are not admissions guarantees.

### My role

Founder and full-stack developer, working alone. That covers the product workflows, the frontend, the application services, AI integration, deployment, authentication, usage accounting, and paying for the infrastructure out of pocket. I build with AI coding tools and take responsibility for reviewing and validating what lands — the [dataset toolkit](tools/README.md) in this repository is the same code style applied to something you can read and run.

### Where the dataset fits

The requirement fields in the [open dataset](#quick-start) are the same facts the product runs on. They come from reading institutional program pages and extracting what each one says about deadlines, English tests, and GRE policy — the part of the research that is tedious, repetitive, and easy to get wrong. Research without that layer is a list of school names. With it, a shortlist becomes a plan you can actually execute.

Extraction is imperfect by design: the raw text ships next to the parsed values so you can see what the parser read. The same honesty applies inside the product.

### Engineering overview

```mermaid
flowchart LR
    A[Browser workspace] --> B[Next.js application]
    B --> C[Application and document workflows]
    B --> D[AI provider integrations]
    B --> E[Prisma and PostgreSQL]
    B --> F[Usage and credit accounting]
```

The private application uses TypeScript, React, Next.js, Prisma, and PostgreSQL. Supporting work includes authentication, AI usage accounting, payment integrations, and automated release workflows.

### Decisions and tradeoffs

- **Workflow context:** school research, planning, and writing share application context so that users can move between related tasks.
- **AI as assistance:** generated text remains editable and should be checked against the student's actual experience and university requirements.
- **Operational ownership:** authentication, usage accounting, and deployment are part of delivering the product, alongside its interface.
- **Data as the hard part:** the interface is the visible work, but the extraction layer is what makes it useful. That is why the dataset and its parser are open and the surrounding app is not.
- **Private implementation:** this repository documents the product without distributing application source, customer information, or infrastructure configuration.

### Evidence and current limits

The live product is linked above. This section was prepared from the private repository and project records in December 2026. It describes implemented product areas, not a claim that every workflow has been independently audited. No user-count, revenue, admissions-outcome, or performance claims are made here.

What you can verify here without an account: the live site, the Chrome Web Store listing, the open dataset with its link report, and the toolkit with its test suite. `python3 -m pytest tools/tests -q` runs offline.

A real form-filling demonstration with fictional applicant data remains future work. No account credentials or private application documents are supplied in this repository.

## Contributing

Wrong link, wrong requirement, a school we missed? [Open an issue](https://github.com/YunxuanSheng/admitigo-open-data/issues) with the row and the correct value.

Pull requests touching `data/` or `tools/` run the unit tests and the data audit on every push ([`.github/workflows/data-audit.yml`](.github/workflows/data-audit.yml)). Run these two locally and CI will pass:

```bash
python3 -m pytest tools/tests -q
python3 tools/data_audit.py audit
```

## License

Data: CC BY 4.0. Code in `tools/`: MIT. Neither covers the third-party pages the data links to.

## Contact

[Yunxuan Sheng on LinkedIn](https://www.linkedin.com/in/yunxuan-sheng-1aa119241) · [Email](mailto:yunxuansheng@outlook.com)
