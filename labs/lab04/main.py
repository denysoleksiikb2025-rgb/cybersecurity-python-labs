import argparse
import json
import re
import sys

from labs.lab04.analysis import build_report, extract_record
from labs.lab04.api_client import fetch_response
from shared.student import VARIANT_NUMBER


def load_response(path: str) -> dict:
    """Читає JSON з локального файлу (синтетична відповідь)."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        print(f"Помилка читання файлу: {e}", file=sys.stderr)
        raise RuntimeError("File read error") from e


def main(argv=None) -> int:
    """Головна функція (CLI). Повертає код завершення 0, 1 або 2."""
    if VARIANT_NUMBER not in range(1, 16):
        print("Помилка: неправильний номер варіанта.", file=sys.stderr)
        return 2

    parser = argparse.ArgumentParser(
        description="Утиліта для отримання вразливостей NVD."
    )
    parser.add_argument(
        "--cve", required=True, help="Ідентифікатор CVE (напр. CVE-2021-44228)"
    )
    parser.add_argument(
        "--input", help="Шлях до локального JSON-файлу (замість інтернет-запиту)"
    )

    try:
        args = parser.parse_args(argv)
    except SystemExit as e:
        return e.code  # argparse за замовчуванням генерує SystemExit(2) при помилках

    # Сувора перевірка ідентифікатора CVE
    if not re.match(r"^CVE-[0-9]{4}-[0-9]{4,}$", args.cve):
        print("Помилка: неправильний формат ідентифікатора CVE.", file=sys.stderr)
        return 2

    try:
        if args.input:
            payload = load_response(args.input)
        else:
            payload = fetch_response(args.cve)
    except RuntimeError:
        return 1  # Помилка завантаження/мережі

    try:
        record = extract_record(payload, args.cve)
        report = build_report(record, args.cve, VARIANT_NUMBER)
        # Виводимо JSON у консоль
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    except (TypeError, ValueError) as e:
        print(f"Помилка обробки даних: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
