import csv
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import admitigo_data as ad  # noqa: E402

DATA = ROOT / "data"


# ---------- loading ----------


def test_load_programs_returns_rows():
    rows = ad.load_programs(DATA)
    assert len(rows) > 0
    assert {"school", "country", "program_name", "degree_level", "official_url"} <= set(rows[0])


def test_load_programs_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        ad.load_programs(Path("/nonexistent/dir"))


# ---------- filtering ----------


def _rows():
    return [
        {
            "school": "A University",
            "country": "United States",
            "program_name": "MS in Data Science",
            "degree_level": "master",
            "degree_label": "MS",
            "field_category": "data_science",
            "official_url": "https://a.edu/ds",
        },
        {
            "school": "B University",
            "country": "United Kingdom",
            "program_name": "MSc in Economics",
            "degree_level": "master",
            "degree_label": "MSc",
            "field_category": "business",
            "official_url": "https://b.ac.uk/econ",
        },
        {
            "school": "C University",
            "country": "United States",
            "program_name": "PhD in Physics",
            "degree_level": "phd",
            "degree_label": "PhD",
            "field_category": "science",
            "official_url": "https://c.edu/physics",
        },
    ]


def test_filter_by_country():
    out = ad.filter_programs(_rows(), country="United States")
    assert [r["school"] for r in out] == ["A University", "C University"]


def test_filter_by_degree_level():
    out = ad.filter_programs(_rows(), degree_level="phd")
    assert len(out) == 1 and out[0]["school"] == "C University"


def test_filter_by_school_is_case_insensitive_substring():
    out = ad.filter_programs(_rows(), school="b univ")
    assert len(out) == 1 and out[0]["country"] == "United Kingdom"


def test_filter_by_field():
    out = ad.filter_programs(_rows(), field="business")
    assert len(out) == 1 and out[0]["program_name"] == "MSc in Economics"


def test_filter_query_matches_name_and_school():
    assert len(ad.filter_programs(_rows(), query="data")) == 1
    assert len(ad.filter_programs(_rows(), query="econom")) == 1
    assert len(ad.filter_programs(_rows(), query="zzz")) == 0


def test_filter_without_args_returns_everything():
    rows = _rows()
    assert ad.filter_programs(rows) == rows


def test_filter_empty_input():
    assert ad.filter_programs([], country="United States") == []


# ---------- summarising ----------


def test_summarize_counts_by_country_and_degree():
    s = ad.summarize(_rows())
    assert s["programs"] == 3
    assert s["institutions"] == 3
    assert s["by_country"]["United States"] == 2
    assert s["by_degree"]["master"] == 2


def test_summarize_skips_blank_country():
    rows = _rows() + [{"school": "D", "country": "", "degree_level": "", "program_name": "x"}]
    s = ad.summarize(rows)
    assert "" not in s["by_country"]


def test_summarize_empty():
    s = ad.summarize([])
    assert s == {"programs": 0, "institutions": 0, "by_country": {}, "by_degree": {}}


# ---------- requirement parsing ----------


def test_toefl_score_extracted():
    assert ad.parse_language_requirement("托福 100 (S22；R20 L15; W 20) 雅思 7.0") == {
        "toefl": 100,
        "ielts": 7.0,
        "notes": "",
    }


def test_toefl_score_word_order():
    assert ad.parse_language_requirement("TOEFL iBT 92, IELTS 6.5 overall") == {
        "toefl": 92,
        "ielts": 6.5,
        "notes": "",
    }


def test_language_requirement_waiver_detected():
    out = ad.parse_language_requirement("Waived for applicants with a degree taught in English")
    assert out["toefl"] is None and out["ielts"] is None
    assert out["notes"] == "waiver mentioned"


def test_language_requirement_empty():
    assert ad.parse_language_requirement("") == {"toefl": None, "ielts": None, "notes": ""}


def test_language_requirement_out_of_range_ignored():
    out = ad.parse_language_requirement("TOEFL 999 and IELTS 42")
    assert out["toefl"] is None and out["ielts"] is None


def test_gre_required_not_required():
    assert ad.parse_gre_requirement("Required") == "required"
    assert ad.parse_gre_requirement("Not required") == "not_required"
    assert ad.parse_gre_requirement("Optional GRE - Neither") == "optional"
    assert ad.parse_gre_requirement("We are no longer either requiring GRE") == "not_required"
    assert ad.parse_gre_requirement("") == "unknown"


def test_deadline_months_extracted():
    out = ad.parse_deadlines("Fall: 12.1, 1.15, 3.1\nSpring: 10.15 (之后rolling)")
    assert out["rounds"] == 4
    assert out["months"] == [1, 3, 10, 12]
    assert out["rolling"] is True


def test_deadline_text_dates():
    out = ad.parse_deadlines("Dec.1st 不rolling, Jan 15")
    assert out["months"] == [1, 12]
    assert out["rolling"] is False


def test_deadline_empty():
    assert ad.parse_deadlines("") == {"rounds": 0, "months": [], "rolling": False}


def test_deadline_ignores_impossible_values():
    out = ad.parse_deadlines("13.45 and 0.0")
    assert out["rounds"] == 0


# ---------- CLI ----------


def _cli(*args):
    return subprocess.run(
        [sys.executable, str(ROOT / "tools" / "admitigo_data.py"), *args],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )


def test_cli_stats_runs():
    p = _cli("stats")
    assert p.returncode == 0, p.stderr
    assert "programs" in p.stdout.lower()


def test_cli_stats_json_is_parseable():
    p = _cli("stats", "--json")
    assert p.returncode == 0, p.stderr
    payload = json.loads(p.stdout)
    assert payload["programs"] > 0


def test_cli_search_filters_and_emits_csv():
    p = _cli("search", "--country", "United States", "--limit", "5")
    assert p.returncode == 0, p.stderr
    lines = [l for l in p.stdout.strip().splitlines() if l]
    assert lines[0].startswith("school,country,program_name")
    assert len(lines) <= 6


def test_cli_search_no_match_exits_zero_with_header_only():
    p = _cli("search", "--query", "zzzzzzzz")
    assert p.returncode == 0
    assert len([l for l in p.stdout.strip().splitlines() if l]) == 1


def test_cli_requirements_outputs_parsed_fields():
    p = _cli("requirements", "--limit", "3")
    assert p.returncode == 0, p.stderr
    header = p.stdout.splitlines()[0]
    assert "toefl" in header and "gre_status" in header


def test_cli_unknown_command_exits_nonzero():
    p = _cli("bogus")
    assert p.returncode != 0
