import os
import sys

import requests

API_URL = "https://services.nvd.nist.gov/rest/json/cves/2.0"


def build_headers() -> dict:
    """
    Формує заголовки для HTTP-запиту.
    Зчитує ключ з NVD_API_KEY безпосередньо під час виклику.
    """
    headers = {"Accept": "application/json"}

    # Зчитуємо змінну середовища
    api_key = os.getenv("NVD_API_KEY")

    # Перевіряємо, чи ключ присутній і не складається лише з пробілів
    if api_key and api_key.strip():
        headers["apiKey"] = api_key.strip()

    return headers


def fetch_response(cve_id: str) -> dict:
    """
    Виконує GET-запит до NVD API та повертає словник (JSON-відповідь).
    Обробляє мережеві помилки та виводить повідомлення у stderr.
    """
    headers = build_headers()
    params = {"cveId": cve_id}

    try:
        response = requests.get(
            API_URL,
            params=params,
            headers=headers,
            timeout=(3.05, 10),  # (час з'єднання, час очікування читання)
            allow_redirects=False,  # Вимикаємо перенаправлення
        )

        # Перевіряємо на наявність HTTP-помилок (наприклад, 403, 404, 500)
        response.raise_for_status()

        # Перевіряємо, чи статус точно 200
        if response.status_code != 200:
            print(
                f"Помилка: неочікуваний HTTP статус {response.status_code}",
                file=sys.stderr,
            )
            raise RuntimeError("Unexpected status code")

        # Декодуємо тіло як JSON
        return response.json()

    except requests.exceptions.Timeout:
        print(
            "Помилка: перевищено час очікування відповіді від сервера (таймаут).",
            file=sys.stderr,
        )
        raise RuntimeError("Timeout error")

    except requests.exceptions.HTTPError as e:
        print(
            f"Помилка HTTP: отримано статус {e.response.status_code}", file=sys.stderr
        )
        raise RuntimeError("HTTP error")

    except requests.exceptions.RequestException:
        print(
            "Помилка мережевого з'єднання (відсутній інтернет або сервер недоступний).",
            file=sys.stderr,
        )
        raise RuntimeError("Network connection error")

    except requests.exceptions.JSONDecodeError:
        print("Помилка: отримано некоректний JSON від сервера.", file=sys.stderr)
        raise RuntimeError("JSON decode error")
