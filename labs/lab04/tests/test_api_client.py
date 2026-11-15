from unittest.mock import Mock

import pytest
import requests

from labs.lab04 import api_client


def test_fetch_uses_expected_request(monkeypatch):
    payload = {"vulnerabilities": []}
    response = Mock(spec=requests.Response)
    response.status_code = 200
    response.json.return_value = payload

    fake_get = Mock(return_value=response)
    monkeypatch.setattr(api_client.requests, "get", fake_get)

    assert api_client.fetch_response("CVE-2099-10001") == payload
    fake_get.assert_called_once_with(
        "https://services.nvd.nist.gov/rest/json/cves/2.0",
        params={"cveId": "CVE-2099-10001"},
        headers={"Accept": "application/json"},
        timeout=(3.05, 10),
        allow_redirects=False,
    )


def test_fetch_timeout_error(monkeypatch):
    fake_get = Mock(side_effect=requests.exceptions.Timeout("Timeout"))
    monkeypatch.setattr(api_client.requests, "get", fake_get)

    with pytest.raises(RuntimeError, match="Timeout error"):
        api_client.fetch_response("CVE-2099-10001")


def test_fetch_http_error(monkeypatch):
    response = Mock(spec=requests.Response)
    response.status_code = 404

    fake_get = Mock(return_value=response)
    # Імітуємо, що raise_for_status піднімає помилку
    response.raise_for_status.side_effect = requests.exceptions.HTTPError(
        response=response
    )
    monkeypatch.setattr(api_client.requests, "get", fake_get)

    with pytest.raises(RuntimeError, match="HTTP error"):
        api_client.fetch_response("CVE-2099-10001")
