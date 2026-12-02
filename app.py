"""Flask API for Internship Insights.

Loads the cleaned dataset once at startup and answers every request with a
pandas aggregation over that in-memory frame. Also serves the static
dashboard in frontend/, so one process runs the whole app.
"""

import logging
import math
import os
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_from_directory
from flask_cors import CORS

from data_processor import load_data

logging.basicConfig(level=logging.INFO)

FRONTEND_DIR = Path(__file__).resolve().parent / "frontend"
TOP_N = 10


def create_app(df=None):
    app = Flask(__name__, static_folder=None)
    origins = os.environ.get("CORS_ORIGINS", "*")
    CORS(app, resources={r"/api/*": {"origins": origins.split(",") if origins != "*" else "*"}})

    data = load_data() if df is None else df

    def counts(column, key):
        series = data[column].value_counts().head(TOP_N)
        return [{key: name, "count": int(n)} for name, n in series.items()]

    def money(value):
        return None if value is None or math.isnan(value) else round(float(value), 2)

    def domain_summary(name):
        rows = data[data["Job Title"] == name]
        return {
            "name": name,
            "count": len(rows),
            "avg_salary": money(rows["avg_salary"].mean()),
            "median_salary": money(rows["avg_salary"].median()),
            "min_salary": money(rows["min_salary"].mean()),
            "max_salary": money(rows["max_salary"].mean()),
            "top_companies": {k: int(v) for k, v in rows["Company"].value_counts().head(5).items()},
            "top_locations": {k: int(v) for k, v in rows["City"].value_counts().head(5).items()},
        }

    @app.get("/api/health")
    def health():
        return jsonify(status="ok", listings=len(data))

    @app.get("/api/top-domains")
    def top_domains():
        return jsonify(counts("Job Title", "domain"))

    @app.get("/api/jobs-by-city")
    def jobs_by_city():
        return jsonify(counts("City", "city"))

    @app.get("/api/company-hiring")
    def company_hiring():
        return jsonify(counts("Company", "company"))

    @app.get("/api/salary-insights")
    def salary_insights():
        grouped = (
            data.groupby("Job Title")["avg_salary"]
            .agg(avg_salary="mean", median_salary="median", count="size")
            .sort_values("avg_salary", ascending=False)
            .head(TOP_N)
        )
        return jsonify([
            {"domain": name, "avg_salary": money(r.avg_salary),
             "median_salary": money(r.median_salary), "count": int(r["count"])}
            for name, r in grouped.iterrows()
        ])

    @app.get("/api/salary-ranges")
    def salary_ranges():
        grouped = data.groupby("Job Title")[["min_salary", "max_salary", "avg_salary"]].mean().round(2)
        return jsonify(grouped.reset_index().to_dict(orient="records"))

    @app.get("/api/domains")
    def domains():
        return jsonify(sorted(data["Job Title"].unique().tolist()))

    @app.get("/api/locations")
    def locations():
        return jsonify(data["City"].value_counts().index.tolist())

    @app.get("/api/filter-data")
    def filter_data():
        rows = data
        domain = request.args.get("domain")
        location = request.args.get("location")
        min_salary = request.args.get("min_salary")
        if domain and domain != "All":
            rows = rows[rows["Job Title"] == domain]
        if location and location != "All":
            rows = rows[rows["City"] == location]
        if min_salary:
            try:
                rows = rows[rows["avg_salary"] >= float(min_salary)]
            except ValueError:
                return jsonify(error="min_salary must be a number"), 400
        columns = ["Company", "City", "Job Title", "min_salary", "max_salary", "avg_salary"]
        return jsonify(rows[columns].to_dict(orient="records"))

    @app.get("/api/compare-domains")
    def compare_domains():
        names = [request.args.get("domain1"), request.args.get("domain2")]
        if not all(names):
            return jsonify(error="Both domain1 and domain2 are required"), 400
        known = set(data["Job Title"])
        unknown = [n for n in names if n not in known]
        if unknown:
            return jsonify(error=f"Unknown domain: {', '.join(unknown)}"), 404
        return jsonify(domain1=domain_summary(names[0]), domain2=domain_summary(names[1]))

    @app.get("/api/key-insights")
    def key_insights():
        by_title = data.groupby("Job Title")["avg_salary"].mean()
        return jsonify(
            top_paying_domain=by_title.idxmax(),
            top_hiring_domain=data["Job Title"].value_counts().idxmax(),
            top_hiring_company=data["Company"].value_counts().idxmax(),
            top_location=data["City"].value_counts().idxmax(),
            avg_internship_salary=money(data["avg_salary"].mean()),
            median_internship_salary=money(data["avg_salary"].median()),
            remote_share=round(float(data["is_remote"].mean()), 3),
            total_companies=int(data["Company"].nunique()),
            total_domains=int(data["Job Title"].nunique()),
            total_listings=len(data),
        )

    @app.errorhandler(500)
    def server_error(_):
        return jsonify(error="Internal server error"), 500

    @app.get("/", defaults={"path": "index.html"})
    @app.get("/<path:path>")
    def frontend(path):
        if path.startswith("api/"):
            abort(404)
        if (FRONTEND_DIR / path).is_file():
            return send_from_directory(FRONTEND_DIR, path)
        return send_from_directory(FRONTEND_DIR, "index.html")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)),
            debug=os.environ.get("FLASK_DEBUG") == "1")
