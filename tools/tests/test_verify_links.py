import io
import sys
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import verify_links as vl  # noqa: E402


class FakeResponse(io.BytesIO):
    def __init__(self, status):
        super().__init__(b"ok")
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_classify_ok():
    assert vl.classify(200) == "ok"
    assert vl.classify(302) == "ok"


def test_classify_blocked():
    assert vl.classify(403) == "blocked"
    assert vl.classify(429) == "blocked"


def test_classify_error_and_unreachable():
    assert vl.classify(404) == "error"
    assert vl.classify(0) == "unreachable"


def test_probe_success():
    status, outcome = vl.probe("https://a.edu/x", opener=lambda req, timeout: FakeResponse(200))
    assert (status, outcome) == (200, "ok")


def test_probe_http_error_is_caught():
    def raise_403(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, None)

    assert vl.probe("https://a.edu/x", opener=raise_403) == (403, "blocked")


def test_probe_network_failure():
    def boom(req, timeout):
        raise OSError("no route")

    assert vl.probe("https://a.edu/x", opener=boom) == (0, "unreachable")


def test_probe_empty_url_skipped():
    assert vl.probe("") == (0, "skipped")


def test_collect_urls(tmp_path):
    (tmp_path / "admitigo-programs-sample.csv").write_text(
        "school,country,program_name,degree_level,degree_label,field_category,official_url\n"
        "A,US,MS,master,MS,cs,https://a.edu/1\n"
        "A,US,MS2,master,MS,cs,https://a.edu/1\n",
        encoding="utf-8",
    )
    (tmp_path / "admitigo-schools.csv").write_text(
        "school_id,school,country,website,programs_listed,degree_levels,field_topics\n"
        "a,A,US,https://a.edu/,2,master,1\n",
        encoding="utf-8",
    )
    urls, schools = vl.collect_urls(tmp_path)
    assert urls == ["https://a.edu/1"]
    assert schools == {"A": "https://a.edu/"}


def test_run_records_outcomes(tmp_path):
    (tmp_path / "admitigo-programs-sample.csv").write_text(
        "school,country,program_name,degree_level,degree_label,field_category,official_url\n"
        "A,US,MS,master,MS,cs,https://a.edu/1\n",
        encoding="utf-8",
    )
    report = vl.run(tmp_path, workers=1, opener=lambda req, timeout: FakeResponse(200), snapshot="test")
    assert report["program_urls_total"] == 1
    assert report["program_urls_by_outcome"] == {"ok": 1}
    assert report["snapshot"] == "test"


def test_probe_uses_verifying_ssl_context():
    import ssl

    assert isinstance(vl.SSL_CONTEXT, ssl.SSLContext)
    assert vl.SSL_CONTEXT.verify_mode == ssl.CERT_REQUIRED
