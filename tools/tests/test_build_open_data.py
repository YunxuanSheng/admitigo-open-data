import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import build_open_data as bd  # noqa: E402


def test_clean_url_strips_tracking():
    assert bd.clean_url("https://A.edu/x/?utm_source=gh&_ga=123&id=7") == "https://a.edu/x?id=7"


def test_clean_url_handles_empty():
    assert bd.clean_url("") == ""


def test_registrable_domain_ac_uk():
    assert bd.registrable_domain("www.cs.ox.ac.uk") == "ox.ac.uk"


def test_registrable_domain_edu():
    assert bd.registrable_domain("cs.mit.edu") == "mit.edu"


def test_slug_strips_punctuation():
    assert bd.slug("The University of Hong Kong") == "the-university-of-hong-kong"


def test_build_programs_sorts_and_fills_category():
    rows = [
        {"school": "B", "country": "UK", "program_name_en": "MSc X;", "degree_level": "master",
         "degree_label": "MSc", "field_category": "", "official_url": "https://b.ac.uk/x"},
        {"school": "A", "country": "US", "program_name_en": "MS Y", "degree_level": "master",
         "degree_label": "MS", "field_category": "cs", "official_url": "https://a.edu/y"},
    ]
    out = bd.build_programs(rows)
    assert [r["school"] for r in out] == ["B", "A"]
    assert out[0]["field_category"] == "unspecified"
    assert out[0]["program_name"] == "MSc X"


def test_build_requirements_joins_on_clean_url():
    programs = [{"school": "A", "country": "US", "program_name": "MS", "degree_level": "master",
                 "field_category": "cs", "official_url": "https://a.edu/x"}]
    details = [{"url": "https://a.edu/x/?utm_source=x", "deadline": "Dec 1", "language": "TOEFL 100", "gre": "Required"}]
    out = bd.build_requirements(programs, details)
    assert len(out) == 1
    assert out[0]["deadline_text"] == "Dec 1"


def test_build_requirements_skips_unmatched():
    programs = [{"school": "A", "country": "US", "program_name": "MS", "degree_level": "master",
                 "field_category": "cs", "official_url": "https://a.edu/x"}]
    assert bd.build_requirements(programs, []) == []


def test_build_schools_skips_non_institutional_hosts():
    programs = [
        {"school": "A", "country": "US", "program_name": "MS", "degree_level": "master", "field_category": "cs", "official_url": "https://a.edu/1"},
        {"school": "A", "country": "US", "program_name": "MS2", "degree_level": "phd", "field_category": "cs", "official_url": "https://a.edu/2"},
        {"school": "B", "country": "US", "program_name": "MS", "degree_level": "master", "field_category": "cs", "official_url": "https://evil.test/1"},
    ]
    out = {r["school"]: r for r in bd.build_schools(programs)}
    assert out["A"]["website"] == "https://a.edu/"
    assert out["B"]["website"] == "https://evil.test/"
    assert out["A"]["programs_listed"] == 2
    assert out["A"]["degree_levels"] == "master;phd"


def test_is_publishable_name_accepts_a_normal_name():
    assert bd.is_publishable_name("Master of Science in Computer Science") is True


def test_field_dump_is_recovered_then_published():
    raw = "Programme name: MSc in Finance Faculty: Business Type: Taught"
    assert bd.is_publishable_name(bd.clean_program_name(raw)) is True


def test_is_publishable_name_rejects_chinese_commentary():
    assert bd.is_publishable_name("MS项目一般3学期上完，前两个学期主要是上课") is False


def test_is_publishable_name_rejects_overlong_dump():
    assert bd.is_publishable_name("Master of A " * 20) is False


def test_is_publishable_name_rejects_too_short():
    assert bd.is_publishable_name("MS") is False


def test_clean_program_name_unwraps_field_dump():
    assert bd.clean_program_name(
        "Programme name: Doctor of Clinical Psychology Faculty: Science Type: Doctoral degree"
    ) == "Doctor of Clinical Psychology"


def test_clean_program_name_leaves_normal_name():
    assert bd.clean_program_name("Master of Science in Computer Science") == "Master of Science in Computer Science"


def test_clean_program_name_handles_empty():
    assert bd.clean_program_name("") == ""


def test_load_dead_urls_picks_404_only(tmp_path):
    import json as _json

    report = {
        "program_urls": [
            {"url": "https://a.edu/gone", "url_http_status": 404, "outcome": "error"},
            {"url": "https://a.edu/moved", "url_http_status": 410, "outcome": "error"},
            {"url": "https://a.edu/blocked", "url_http_status": 403, "outcome": "blocked"},
            {"url": "https://a.edu/ok", "url_http_status": 200, "outcome": "ok"},
        ]
    }
    path = tmp_path / "link-check.json"
    path.write_text(_json.dumps(report), encoding="utf-8")
    assert bd.load_dead_urls(path) == {"https://a.edu/gone", "https://a.edu/moved"}


def test_build_programs_skips_dead_urls():
    rows = [
        {"school": "A", "country": "US", "program_name_en": "Master of Science in X",
         "degree_level": "master", "degree_label": "MS", "field_category": "cs",
         "official_url": "https://a.edu/dead"},
        {"school": "A", "country": "US", "program_name_en": "Master of Science in Y",
         "degree_level": "master", "degree_label": "MS", "field_category": "cs",
         "official_url": "https://a.edu/live"},
    ]
    out = bd.build_programs(rows, {"https://a.edu/dead"})
    assert [r["official_url"] for r in out] == ["https://a.edu/live"]


def test_load_dead_urls_empty_path():
    assert bd.load_dead_urls("") == set()
