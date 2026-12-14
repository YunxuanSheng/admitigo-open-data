import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import data_audit as da  # noqa: E402


def _write(tmp_path, name, rows, fields):
    path = tmp_path / name
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return path


PROGRAM_FIELDS = [
    "school",
    "country",
    "program_name",
    "degree_level",
    "degree_label",
    "field_category",
    "official_url",
]


def _row(**over):
    row = {
        "school": "A University",
        "country": "United States",
        "program_name": "Master of Science in Computer Science",
        "degree_level": "master",
        "degree_label": "MS",
        "field_category": "cs",
        "official_url": "https://a.edu/ms-cs",
    }
    row.update(over)
    return row


# ------------------------------------------------------------ schema check


def test_check_schema_ok():
    findings = da.check_schema([_row()], da.PROGRAM_REQUIRED_COLUMNS)
    assert findings == []


def test_check_schema_reports_missing_column():
    row = _row()
    del row["degree_label"]
    findings = da.check_schema([row], da.PROGRAM_REQUIRED_COLUMNS)
    assert [f["code"] for f in findings] == ["missing_column"]
    assert "degree_label" in findings[0]["detail"]


def test_check_schema_empty_dataset():
    findings = da.check_schema([], da.PROGRAM_REQUIRED_COLUMNS)
    assert [f["code"] for f in findings] == ["empty_dataset"]


# ------------------------------------------------------------- duplicates


def test_check_duplicates_finds_same_school_program_degree():
    rows = [_row(), _row()]
    findings = da.check_duplicates(rows)
    assert [f["code"] for f in findings] == ["duplicate_program"]
    assert findings[0]["count"] == 2


def test_check_duplicates_ignores_case_and_spacing():
    rows = [_row(), _row(school=" a university ", program_name="MASTER of Science in Computer Science")]
    findings = da.check_duplicates(rows)
    assert [f["code"] for f in findings] == ["duplicate_program"]


def test_check_duplicates_allows_different_degree():
    rows = [_row(), _row(degree_level="phd")]
    assert da.check_duplicates(rows) == []


# ---------------------------------------------------------------- URL check


def test_check_urls_accepts_https():
    assert da.check_urls([_row()]) == []


def test_check_urls_flags_missing_scheme():
    findings = da.check_urls([_row(official_url="a.edu/ms")])
    assert [f["code"] for f in findings] == ["url_missing_scheme"]


def test_check_urls_flags_non_http_scheme():
    findings = da.check_urls([_row(official_url="ftp://a.edu/ms")])
    assert [f["code"] for f in findings] == ["url_bad_scheme"]


def test_check_urls_flags_empty():
    findings = da.check_urls([_row(official_url="")])
    assert [f["code"] for f in findings] == ["url_missing"]


def test_check_urls_flags_tracking_parameters():
    findings = da.check_urls([_row(official_url="https://a.edu/ms?utm_source=news")])
    assert [f["code"] for f in findings] == ["url_tracking_parameter"]


def test_check_urls_flags_localhost():
    findings = da.check_urls([_row(official_url="http://localhost:3000/x")])
    assert [f["code"] for f in findings] == ["url_not_public"]


# --------------------------------------------------------------- name check


def test_check_names_accepts_normal():
    assert da.check_names([_row()]) == []


def test_check_names_flags_overlong():
    findings = da.check_names([_row(program_name="Master of Science " * 12)])
    assert [f["code"] for f in findings] == ["name_too_long"]


def test_check_names_flags_chinese_commentary():
    findings = da.check_names([_row(program_name="MS项目一般三学期上完，前两学期上课")])
    assert [f["code"] for f in findings] == ["name_contains_cjk"]


def test_check_names_flags_field_dump():
    findings = da.check_names([_row(program_name="Faculty: Engineering Type: Taught")])
    assert [f["code"] for f in findings] == ["name_field_dump"]


def test_check_names_flags_too_short():
    findings = da.check_names([_row(program_name="MS")])
    assert [f["code"] for f in findings] == ["name_too_short"]


# ------------------------------------------------------------- enum checks


def test_check_enums_flags_unknown_degree():
    findings = da.check_enums([_row(degree_level="diploma")])
    assert [f["code"] for f in findings] == ["unknown_degree_level"]


def test_check_enums_accepts_known_degree():
    for level in ("master", "phd", "mba", "bachelor"):
        assert da.check_enums([_row(degree_level=level)]) == []


def test_check_enums_flags_blank_field_category():
    findings = da.check_enums([_row(field_category="")])
    assert [f["code"] for f in findings] == ["blank_field_category"]


# ---------------------------------------------------------------- coverage


def test_coverage_reports_column_fill_rates():
    rows = [_row(), _row(degree_label="")]
    cov = da.coverage(rows, ["school", "degree_label"])
    assert cov["school"]["filled"] == 2
    assert cov["school"]["pct"] == 100.0
    assert cov["degree_label"]["filled"] == 1
    assert cov["degree_label"]["pct"] == 50.0


def test_coverage_empty():
    assert da.coverage([], ["school"]) == {}


# ------------------------------------------------------------------- diff


def test_diff_detects_added_and_removed():
    old = [_row(), _row(program_name="Master of Arts in History", official_url="https://a.edu/ma")]
    new = [_row()]
    result = da.diff_rows(old, new)
    assert result["added"] == []
    assert len(result["removed"]) == 1
    assert result["removed"][0]["program_name"] == "Master of Arts in History"


def test_diff_detects_changed_url():
    old = [_row()]
    new = [_row(official_url="https://a.edu/ms-cs-2027")]
    result = da.diff_rows(old, new)
    assert result["added"] == [] and result["removed"] == []
    assert len(result["changed"]) == 1
    assert result["changed"][0]["field"] == "official_url"


def test_diff_identical_is_empty():
    result = da.diff_rows([_row()], [_row()])
    assert result == {"added": [], "removed": [], "changed": []}


# ------------------------------------------------------------------- audit


def test_audit_aggregates_findings_and_exit_code():
    clean = [_row()]
    report = da.audit(clean, da.PROGRAM_REQUIRED_COLUMNS)
    assert report["ok"] is True
    assert report["error_count"] == 0

    dirty = [_row(degree_level="diploma")]
    report = da.audit(dirty, da.PROGRAM_REQUIRED_COLUMNS)
    assert report["ok"] is False
    assert report["error_count"] >= 1


def test_audit_warnings_do_not_fail():
    rows = [_row(field_category="")]
    report = da.audit(rows, da.PROGRAM_REQUIRED_COLUMNS)
    assert report["warning_count"] >= 1
    assert report["ok"] is True


def test_audit_groups_by_code():
    rows = [_row(official_url=""), _row(program_name="MS", official_url="https://b.edu/x")]
    report = da.audit(rows, da.PROGRAM_REQUIRED_COLUMNS)
    codes = {g["code"] for g in report["groups"]}
    assert {"url_missing", "name_too_short"} <= codes


# --------------------------------------------------------------------- CLI


import subprocess  # noqa: E402


def _cli(*args):
    return subprocess.run(
        [sys.executable, str(ROOT / "tools" / "data_audit.py"), *args],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )


def test_cli_audit_real_dataset_passes():
    p = _cli("audit", "--data-dir", str(ROOT / "data"))
    assert p.returncode == 0, p.stdout + p.stderr


def test_cli_audit_json():
    p = _cli("audit", "--data-dir", str(ROOT / "data"), "--json")
    assert p.returncode == 0, p.stderr
    payload = json.loads(p.stdout)
    assert payload["rows"] > 0
    assert "groups" in payload


def test_cli_audit_fails_on_broken_dataset(tmp_path):
    _write(tmp_path, "admitigo-programs-sample.csv", [_row(degree_level="diploma")], PROGRAM_FIELDS)
    p = _cli("audit", "--data-dir", str(tmp_path))
    assert p.returncode == 1
    assert "unknown_degree_level" in p.stdout


def test_cli_diff_against_snapshot(tmp_path):
    old = _write(tmp_path, "old.csv", [_row()], PROGRAM_FIELDS)
    new = _write(tmp_path, "new.csv", [_row(official_url="https://a.edu/new")], PROGRAM_FIELDS)
    p = _cli("diff", "--old", str(old), "--new", str(new))
    assert p.returncode == 0, p.stderr
    assert "official_url" in p.stdout


def test_cli_coverage(tmp_path):
    _write(tmp_path, "admitigo-programs-sample.csv", [_row(), _row(degree_label="")], PROGRAM_FIELDS)
    p = _cli("coverage", "--data-dir", str(tmp_path))
    assert p.returncode == 0, p.stderr
    assert "degree_label" in p.stdout
