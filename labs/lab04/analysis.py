def extract_record(payload: dict, cve_id: str) -> dict | None:
    """Витягує запис конкретної CVE з JSON-відповіді."""
    if not isinstance(payload, dict):
        raise TypeError("Payload має бути словником")

    vulns = payload.get("vulnerabilities")
    if not vulns or not isinstance(vulns, list) or len(vulns) == 0:
        return None

    cve_data = vulns[0].get("cve", {})
    if cve_data.get("id") == cve_id:
        return cve_data
    return None


def build_report(record: dict | None, cve_id: str, variant: int) -> dict:
    """Будує JSON-звіт та приймає рішення (decision) на основі варіанта."""
    # Правило для Варіанта 2
    rule = {"threshold": 8.0, "field": "attackComplexity", "expected": "LOW"}

    report = {
        "cve_id": cve_id,
        "variant": variant,
        "description": None,
        "vuln_status": None,
        "cvss_version": None,
        "score": None,
        "score_source": None,
        "vector": None,
        "rule": rule,
        "observed": None,
        "decision": "not_found",
    }

    if not record:
        return report

    # Шукаємо англійський опис
    for desc in record.get("descriptions", []):
        if desc.get("lang") == "en" and desc.get("value"):
            report["description"] = desc["value"]
            break

    vuln_status = record.get("vulnStatus")
    if vuln_status:
        report["vuln_status"] = vuln_status

    if vuln_status == "Rejected":
        report["decision"] = "rejected"
        return report

    if not vuln_status:
        report["decision"] = "insufficient_data"
        return report

    # Отримуємо оцінки CVSS v3.1
    cvss_list = record.get("metrics", {}).get("cvssMetricV31", [])
    if not cvss_list or not isinstance(cvss_list, list):
        report["decision"] = "insufficient_data"
        return report

    # Вибираємо оцінку (Primary або першу)
    selected_metric = next(
        (m for m in cvss_list if m.get("type") == "Primary"), cvss_list[0]
    )
    cvss_data = selected_metric.get("cvssData", {})

    if cvss_data.get("version") == "3.1":
        report["cvss_version"] = "3.1"
    if cvss_data.get("vectorString"):
        report["vector"] = cvss_data["vectorString"]
    if selected_metric.get("source"):
        report["score_source"] = selected_metric["source"]

    score = cvss_data.get("baseScore")
    if (
        not isinstance(score, (int, float))
        or isinstance(score, bool)
        or not (0 <= score <= 10)
    ):
        report["decision"] = "insufficient_data"
        return report

    report["score"] = float(score)

    observed = cvss_data.get(rule["field"])
    if observed is None:
        report["decision"] = "insufficient_data"
        return report

    report["observed"] = observed

    # Логіка прийняття рішення (Варіант 2)
    if report["score"] >= rule["threshold"] and observed == rule["expected"]:
        report["decision"] = "review"
    else:
        report["decision"] = "other"

    return report
