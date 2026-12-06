import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from labs.lab05.analysis import run_analysis
from labs.lab05.parsing import parse_page
from shared.student import VARIANT_NUMBER

THRESHOLD_Y = 20000


def main(argv: list[str] | None = None) -> int:
    """Точка входу CLI для лабораторної роботи №5."""
    if isinstance(VARIANT_NUMBER, bool) or VARIANT_NUMBER != 2:
        print(
            "Помилка: очікується VARIANT_NUMBER = 2 у shared/student.py.",
            file=sys.stderr,
        )
        return 2

    parser = argparse.ArgumentParser(
        description="Парсинг HTML та аналіз даних (ЛР №5)."
    )
    parser.add_argument(
        "--input-dir", required=True, help="Каталог із page_1.html та page_2.html"
    )
    parser.add_argument(
        "--output-dir", required=True, help="Новий або порожній каталог результатів"
    )

    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2

    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)

    if output_dir.exists():
        if not output_dir.is_dir():
            print(f"Помилка: {output_dir} не є каталогом.", file=sys.stderr)
            return 1
        if any(output_dir.iterdir()):
            print(
                f"Помилка: каталог результатів {output_dir} непорожній. Оберіть інший каталог.",
                file=sys.stderr,
            )
            return 1

    all_records: list[dict[str, str | int]] = []
    for filename in ("page_1.html", "page_2.html"):
        file_path = input_dir / filename
        try:
            html_text = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            print(f"Помилка читання файла {file_path}: {exc}", file=sys.stderr)
            return 1

        try:
            all_records.extend(parse_page(html_text, filename))
        except ValueError as exc:
            print(f"Помилка структури сторінки {file_path}: {exc}", file=sys.stderr)
            return 1

    raw_df = pd.DataFrame(all_records)
    try:
        clean_df, rejected_df, group_summary_df, summary = run_analysis(
            raw_df,
            variant=VARIANT_NUMBER,
            threshold=THRESHOLD_Y,
        )
    except ValueError as exc:
        print(f"Помилка аналізу даних: {exc}", file=sys.stderr)
        return 1

    if clean_df.empty:
        print(
            "Помилка: після очищення не залишилося жодного придатного рядка.",
            file=sys.stderr,
        )
        return 1

    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        clean_df.to_csv(output_dir / "clean.csv", index=False, encoding="utf-8")
        rejected_df.to_csv(output_dir / "rejected.csv", index=False, encoding="utf-8")
        group_summary_df.to_csv(
            output_dir / "group_summary.csv", index=False, encoding="utf-8"
        )
        (output_dir / "summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )
    except (OSError, ValueError) as exc:
        print(
            f"Помилка запису результатів у {output_dir} (результат може бути неповним): {exc}",
            file=sys.stderr,
        )
        return 1

    print(f"Успішно збережено 4 файли результатів у {output_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
