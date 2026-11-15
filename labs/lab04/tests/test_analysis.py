import pytest

from labs.lab04.analysis import build_report, extract_record


@pytest.fixture
def base_record():
    return {
        "cve": {"id": "CVE-2099-10001"},
        "vulnStatus": "Analyzed",
        "metrics": {
            "cvssMetricV31": [
                {
                    "type": "Primary",
                    "cvssData": {
                        "version": "3.1",
                        "baseScore": 8.0,
                        "attackComplexity": "LOW",
                    },
                }
            ]
        },
    }


def test_extract_record_found():
    payload = {"vulnerabilities": [{"cve": {"id": "CVE-TEST"}}]}
    assert extract_record(payload, "CVE-TEST") == {"id": "CVE-TEST"}


def test_extract_record_not_found():
    assert extract_record({"vulnerabilities": []}, "CVE-TEST") is None


def test_build_report_review(base_record):
    report = build_report(base_record, "CVE-2099-10001", 2)
    assert report["decision"] == "review"


def test_build_report_other_score_too_low(base_record):
    base_record["metrics"]["cvssMetricV31"][0]["cvssData"]["baseScore"] = 7.9
    report = build_report(base_record, "CVE-2099-10001", 2)
    assert report["decision"] == "other"


def test_build_report_other_wrong_complexity(base_record):
    base_record["metrics"]["cvssMetricV31"][0]["cvssData"]["attackComplexity"] = "HIGH"
    report = build_report(base_record, "CVE-2099-10001", 2)
    assert report["decision"] == "other"


def test_build_report_rejected(base_record):
    base_record["vulnStatus"] = "Rejected"
    report = build_report(base_record, "CVE-2099-10001", 2)
    assert report["decision"] == "rejected"


def test_build_report_insufficient_data(base_record):
    # Видаляємо поле attackComplexity
    del base_record["metrics"]["cvssMetricV31"][0]["cvssData"]["attackComplexity"]
    report = build_report(base_record, "CVE-2099-10001", 2)
    assert report["decision"] == "insufficient_data"
