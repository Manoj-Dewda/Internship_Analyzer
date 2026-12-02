import pandas as pd
import pytest

from app import create_app
from data_processor import clean

ROWS = [
    ("A", "Work from home", "Data Scientist", 5000, 7000, 6000),
    ("A", "Delhi, Noida", "Data Scientist", 9000, 11000, 10000),
    ("B", "Mumbai", "Web Development", 3000, 5000, 4000),
]


@pytest.fixture
def client():
    df = clean(pd.DataFrame(ROWS, columns=["Company", "Location", "Job Title",
                                           "min_salary", "max_salary", "avg_salary"]))
    return create_app(df).test_client()


def test_health(client):
    assert client.get("/api/health").get_json() == {"status": "ok", "listings": 3}


def test_top_domains(client):
    assert client.get("/api/top-domains").get_json()[0] == {"domain": "Data Scientist", "count": 2}


def test_salary_insights_sorted_with_median_and_count(client):
    first = client.get("/api/salary-insights").get_json()[0]
    assert first == {"domain": "Data Scientist", "avg_salary": 8000.0, "median_salary": 8000.0, "count": 2}


def test_jobs_by_city_uses_cleaned_city(client):
    cities = {r["city"] for r in client.get("/api/jobs-by-city").get_json()}
    assert cities == {"Work from home", "Delhi", "Mumbai"}


def test_filter_data(client):
    rows = client.get("/api/filter-data?domain=Data Scientist&location=Delhi").get_json()
    assert len(rows) == 1 and rows[0]["City"] == "Delhi"
    assert len(client.get("/api/filter-data?min_salary=5000").get_json()) == 2


def test_filter_data_rejects_bad_number(client):
    assert client.get("/api/filter-data?min_salary=abc").status_code == 400


def test_compare_domains(client):
    body = client.get("/api/compare-domains?domain1=Data Scientist&domain2=Web Development").get_json()
    assert body["domain1"]["count"] == 2
    assert body["domain2"]["avg_salary"] == 4000.0


def test_compare_domains_errors(client):
    assert client.get("/api/compare-domains?domain1=Data Scientist").status_code == 400
    assert client.get("/api/compare-domains?domain1=Data Scientist&domain2=Nope").status_code == 404


def test_key_insights(client):
    body = client.get("/api/key-insights").get_json()
    assert body["total_listings"] == 3
    assert body["top_paying_domain"] == "Data Scientist"
    assert body["remote_share"] == pytest.approx(0.333, abs=1e-3)


def test_unknown_api_path_is_404_not_the_spa(client):
    assert client.get("/api/nope").status_code == 404


def test_frontend_is_served(client):
    assert b"Internship Insights" in client.get("/").data
    assert client.get("/js/api-client.js").status_code == 200
