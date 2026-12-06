from bs4 import BeautifulSoup


def parse_page(html: str, source_file: str) -> list[dict[str, str | int]]:
    """Розбирає HTML-сторінку та повертає список первинних записів."""
    soup = BeautifulSoup(html, "html.parser")
    container = soup.select_one("main#measurements")
    if container is None:
        raise ValueError(f"У файлі {source_file} відсутній контейнер main#measurements")

    cards = container.select("article.measurement")
    if not cards:
        raise ValueError(
            f"У файлі {source_file} не знайдено жодної картки article.measurement"
        )

    records: list[dict[str, str | int]] = []
    for index, card in enumerate(cards, start=1):
        record_id = card.get("data-id")
        time_el = card.select_one("time")
        observed_at = time_el.get("datetime") if time_el is not None else ""
        group_el = card.select_one(".group")
        x_el = card.select_one(".x")
        y_el = card.select_one(".y")

        records.append(
            {
                "source_file": source_file,
                "card_index": index,
                "record_id": str(record_id).strip() if record_id is not None else "",
                "observed_at": str(observed_at).strip()
                if observed_at is not None
                else "",
                "group": group_el.get_text(" ", strip=True)
                if group_el is not None
                else "",
                "x": x_el.get_text(" ", strip=True) if x_el is not None else "",
                "y": y_el.get_text(" ", strip=True) if y_el is not None else "",
            }
        )

    return records
