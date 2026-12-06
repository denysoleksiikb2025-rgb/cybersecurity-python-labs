import pandas as pd
import pytest

from labs.lab05.analysis import clean_records, compute_correlations, run_analysis
from labs.lab05.parsing import parse_page


def test_parse_page_ignores_outside_container():
    html = """
    <html>
      <body>
        <article class="measurement" data-id="OUT-001">
          <time datetime="2026-10-19">2026-10-19</time>
          <span class="group">group-1</span>
          <span class="x">10</span>
          <span class="y">100</span>
        </article>
        <main id="measurements">
          <article class="measurement" data-id="IN-001">
            <time datetime="2026-10-19">2026-10-19</time>
            <span class="group"> group-1 </span>
            <span class="x"> 45,5 </span>
            <span class="y"> 15000 </span>
          </article>
        </main>
      </body>
    </html>
    """
    records = parse_page(html, "page_1.html")
    assert len(records) == 1
    assert records[0]["record_id"] == "IN-001"
    assert records[0]["x"] == "45,5"
    assert records[0]["y"] == "15000"


def test_clean_records_comma_missing_and_invalid():
    raw_df = pd.DataFrame(
        [
            {
                "source_file": "page_1.html",
                "card_index": 1,
                "record_id": "V02-001",
                "observed_at": "2026-10-19",
                "group": "group-1",
                "x": "42,5",
                "y": "18500,50",
            },
            {
                "source_file": "page_1.html",
                "card_index": 2,
                "record_id": "V02-002",
                "observed_at": "2026-10-19",
                "group": "group-1",
                "x": "50",
                "y": "",
            },
            {
                "source_file": "page_1.html",
                "card_index": 3,
                "record_id": "V02-003",
                "observed_at": "2026-10-19",
                "group": "group-1",
                "x": "50",
                "y": "abc",
            },
        ]
    )

    clean_df, rejected_df, quality = clean_records(raw_df)

    assert quality["raw_count"] == 3
    assert quality["rejected_count"] == 1
    assert quality["duplicate_count"] == 0
    assert quality["clean_count"] == 2
    assert quality["missing_y_count"] == 1

    assert clean_df.loc[0, "x"] == pytest.approx(42.5)
    assert clean_df.loc[0, "y"] == pytest.approx(18500.5)
    assert pd.isna(clean_df.loc[1, "y"])
    assert rejected_df.loc[0, "record_id"] == "V02-003"


def test_clean_records_duplicates_keep_first():
    raw_df = pd.DataFrame(
        [
            {
                "source_file": "page_1.html",
                "card_index": 1,
                "record_id": "DUP-01",
                "observed_at": "2026-10-19",
                "group": "group-1",
                "x": "30",
                "y": "10000",
            },
            {
                "source_file": "page_2.html",
                "card_index": 5,
                "record_id": "DUP-01",
                "observed_at": "2026-10-20",
                "group": "group-2",
                "x": "99",
                "y": "99999",
            },
        ]
    )

    clean_df, _, quality = clean_records(raw_df)

    assert quality["duplicate_count"] == 1
    assert quality["clean_count"] == 1
    assert clean_df.loc[0, "source_file"] == "page_1.html"
    assert clean_df.loc[0, "x"] == pytest.approx(30.0)


def test_control_example_section_6_2():
    raw_df = pd.DataFrame(
        [
            {
                "source_file": "page_1.html",
                "card_index": 1,
                "record_id": "C-1",
                "observed_at": "2026-10-19",
                "group": "group-1",
                "x": "1",
                "y": "10",
            },
            {
                "source_file": "page_1.html",
                "card_index": 2,
                "record_id": "C-2",
                "observed_at": "2026-10-19",
                "group": "group-1",
                "x": "2",
                "y": "",
            },
            {
                "source_file": "page_1.html",
                "card_index": 3,
                "record_id": "C-3",
                "observed_at": "2026-10-19",
                "group": "group-1",
                "x": "3",
                "y": "30",
            },
        ]
    )

    _, _, group_summary_df, summary = run_analysis(raw_df, variant=2, threshold=30)

    row = group_summary_df.iloc[0]
    assert row["rows"] == 3
    assert row["known_y"] == 2
    assert row["missing_y"] == 1
    assert row["mean_y"] == pytest.approx(20.0)
    assert row["median_y"] == pytest.approx(20.0)
    assert row["above_count"] == 1

    assert summary["numpy_summary"]["mean_y"] == pytest.approx(20.0)
    assert summary["numpy_summary"]["std_y"] == pytest.approx(10.0)
    assert summary["correlation"]["overall"] == {
        "pairs": 2,
        "r": None,
        "status": "insufficient_data",
    }


def test_correlation_negative_one():
    clean_df = pd.DataFrame(
        {
            "group": ["group-1", "group-1", "group-1"],
            "x": [1.0, 2.0, 3.0],
            "y": [3.0, 2.0, 1.0],
        }
    )

    corr = compute_correlations(clean_df)
    assert corr["overall"]["status"] == "ok"
    assert corr["overall"]["pairs"] == 3
    assert corr["overall"]["r"] == pytest.approx(-1.0)
