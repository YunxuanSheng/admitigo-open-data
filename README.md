# Admitigo

**AI-assisted study-abroad application workspace and Chrome extension · Product case study**

[![Website](https://img.shields.io/badge/Website-admitigo.com-blue)](https://www.admitigo.com/)
[![Chrome Web Store](https://img.shields.io/badge/Chrome%20Web%20Store-Install-green?logo=googlechrome&logoColor=white)](https://chromewebstore.google.com/detail/admitigo-application-assi/dpbgghbehofagmncaclgaboebdcogioj)
[![Built with](https://img.shields.io/badge/Built%20with-Next.js%20%C2%B7%20TypeScript%20%C2%B7%20Prisma-black)](ENGINEERING.md)

Admitigo keeps school research, profile details, essays, and deadlines in one place, and its Chrome extension helps fill repetitive application forms while the applicant stays in control of submission.

[Visit the product](https://www.admitigo.com/) · [Open data](data/README.md) · [About the builder](https://github.com/YunxuanSheng) · [Guided visual demo](DEMO.md) · [Engineering note](ENGINEERING.md)

> **中文简介：** Admitigo 是一个面向留学申请的 AI 辅助工作台，把选校调研、个人背景、文书和截止日期放在一起；配套 Chrome 插件可识别网申页面字段、建议匹配信息，由申请人确认后填写，提交始终由本人完成。本仓库为产品案例文档，应用源码不公开。

If this case study is useful to you, a star helps others find it.

## Open data

A link-checked sample of **1,146 graduate programs from 44 institutions** (US, UK, Canada, Australia, New Zealand, Hong Kong, Singapore), each pointing to the institution's own program page. Free to download and reuse under CC BY 4.0.

[**Browse the dataset →**](data/README.md) · [CSV](data/admitigo-programs-sample.csv) · [JSON](data/admitigo-programs-sample.json)

This is a sample, not the full database, and contains no rankings, admission statistics, or tuition. 开放数据：留学研究生项目子集，可下载，附学校官网链接。

## Screenshots and walkthrough

![Product interface](assets/admitigo-home.jpg)

*Captured December 11, 2026. See the walkthrough for scope and context.*

## Published Chrome extension

[Install Admitigo Application Assistant](https://chromewebstore.google.com/detail/admitigo-application-assi/dpbgghbehofagmncaclgaboebdcogioj)

The extension scans application-page fields, suggests matching profile information, and lets the applicant review and fill selected values. Submission remains with the applicant. The connected workspace keeps reusable profile details, essays, schools, and deadlines together.

![Admitigo extension overview](https://www.admitigo.com/extension-showcase/en/hero-overview.png)

*Existing product promotional artwork; interface details may differ from the current release. Platform logos in the artwork do not imply endorsement or verified compatibility with every application flow.*

## The problem

Applying to universities involves school research, personal background information, writing, deadlines, and repeated updates. These activities can become fragmented across documents and tools. Admitigo brings them into a shared application workspace.

## My role

I am the founder and full-stack developer. My work covers product workflows, frontend interfaces, application services, AI integration, and deployment. I use AI coding tools in development and take responsibility for reviewing and validating the resulting product changes.

## Product workflow

1. Organize a student's background and application context.
2. Explore university options and build an application plan.
3. Draft and revise application documents with AI assistance.
4. Track tasks and deadlines as the application progresses.

The product requires an account for its application workspace. AI-generated suggestions require user judgment; they are not admissions guarantees.

## Engineering overview

```mermaid
flowchart LR
    A[Browser workspace] --> B[Next.js application]
    B --> C[Application and document workflows]
    B --> D[AI provider integrations]
    B --> E[Prisma and PostgreSQL]
    B --> F[Usage and credit accounting]
```

The private application uses TypeScript, React, Next.js, Prisma, and PostgreSQL. Supporting work includes authentication, AI usage accounting, payment integrations, and automated release workflows.

## Decisions and tradeoffs

- **Workflow context:** school research, planning, and writing share application context so that users can move between related tasks.
- **AI as assistance:** generated text remains editable and should be checked against the student's actual experience and university requirements.
- **Operational ownership:** authentication, usage accounting, and deployment are part of delivering the product, alongside its interface.
- **Private implementation:** this repository documents the product without distributing application source, customer information, or infrastructure configuration.

## Evidence and current limits

The live product is linked above. This case study was prepared from the private repository and project records in December 2026. It describes implemented product areas, not a claim that every workflow has been independently audited. No user-count, revenue, admissions-outcome, or performance claims are made here.

The Chrome Web Store listing and existing product artwork provide public product evidence. A visual walkthrough of the public product pages is available below. A real form-filling demonstration with fictional applicant data remains future work. No account credentials or private application documents are supplied in this repository.

## Contact

[Yunxuan Sheng on LinkedIn](https://www.linkedin.com/in/yunxuan-sheng-1aa119241) · [Email](mailto:yunxuansheng@outlook.com)
