import pytest
from app.services.release_processor import release_processor

def test_clean_content_removes_html():
    raw_html = "<h1>FastAPI 0.115.0</h1><p>New features and <script>alert(1)</script> improvements.</p>"
    cleaned = release_processor.clean_content(raw_html)
    assert "<script>" not in cleaned
    assert "alert(1)" not in cleaned
    assert "FastAPI 0.115.0" in cleaned
    assert "New features" in cleaned

def test_extract_version():
    assert release_processor.extract_version("Release v3.12.2 Latest") == "3.12.2"
    assert release_processor.extract_version("FastAPI 0.115.0 is here!") == "0.115.0"
    assert release_processor.extract_version("v15.0.0-rc.1") == "15.0.0-rc.1"

def test_normalize_date():
    assert release_processor.normalize_date("2024-10-07T12:00:00Z") == "2024-10-07"
    assert release_processor.normalize_date("October 7, 2024") == "2024-10-07"
    assert release_processor.normalize_date(None) is None

def test_detect_security():
    sec_text = "Patched CVE-2024-1234 in authentication handler to prevent vulnerability."
    non_sec = "Updated README typography and bumped minor build dependencies."
    assert release_processor.detect_security(sec_text) is True
    assert release_processor.detect_security(non_sec) is False

def test_detect_breaking():
    breaking_text = "Breaking Change: Deprecated and removed legacy database session format."
    non_breaking = "Added support for Python 3.12 syntax extensions."
    assert release_processor.detect_breaking(breaking_text) is True
    assert release_processor.detect_breaking(non_breaking) is False

def test_process_release_data_preserves_raw():
    raw = "## Python 3.12.3\nPatched CVE-2024-5555. Backward incompatible change in ssl."
    processed = release_processor.process_release_data(
        software_name="Python",
        title="Python 3.12.3",
        raw_text=raw,
        source_url="https://github.com/python/cpython/releases",
        date_str="2024-04-09"
    )

    assert processed["software_name"] == "Python"
    assert processed["version"] == "3.12.3"
    assert processed["raw_content"] == raw
    assert processed["has_security_updates"] is True
    assert processed["has_breaking_changes"] is True
    assert processed["release_date"] == "2024-04-09"
