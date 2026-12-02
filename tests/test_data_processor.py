import pandas as pd
import pytest

from data_processor import clean, load_data, primary_city


def raw(**overrides):
    row = {"Company": " Acme ", "Location": "Bengaluru, Chennai", "Job Title": "Data Scientist ",
           "min_salary": 5000, "max_salary": 7000, "avg_salary": 6000}
    row.update(overrides)
    return row


def test_primary_city_takes_first_city_and_merges_aliases():
    assert primary_city("Delhi, Noida") == "Delhi"
    assert primary_city("Bengaluru") == "Bangalore"
    assert primary_city("Work from home") == "Work from home"


def test_clean_strips_text_and_derives_columns():
    df = clean(pd.DataFrame([raw()]))
    row = df.iloc[0]
    assert row["Company"] == "Acme"
    assert row["Job Title"] == "Data Scientist"
    assert row["City"] == "Bangalore"
    assert not row["is_remote"]
    assert row["Track"] == "Data & AI"


def test_missing_average_is_filled_from_range_not_zero():
    df = clean(pd.DataFrame([raw(avg_salary=None)]))
    assert df.iloc[0]["avg_salary"] == 6000


def test_rows_without_any_stipend_are_dropped():
    df = clean(pd.DataFrame([raw(), raw(min_salary=None, max_salary=0, avg_salary="n/a")]))
    assert len(df) == 1


def test_exact_duplicates_are_removed():
    df = clean(pd.DataFrame([raw(), raw(), raw(Company="Other")]))
    assert len(df) == 2


def test_missing_column_is_an_error():
    with pytest.raises(ValueError):
        clean(pd.DataFrame([{"Company": "x"}]))


def test_real_dataset_loads_cleanly():
    df = load_data()
    assert len(df) == 802
    assert df["avg_salary"].gt(0).all()
    assert not df.duplicated().any()
