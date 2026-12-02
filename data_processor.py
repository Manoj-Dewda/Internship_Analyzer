"""Load and clean the Internshala internship dataset.

Both the API (app.py) and the EDA report (eda.py) use load_data(), so every
number on the dashboard and in the report comes from the same cleaned frame.
"""

import logging
from pathlib import Path

import numpy as np
import pandas as pd

DATA_PATH = Path(__file__).resolve().parent / "data" / "internships.csv"

REQUIRED_COLUMNS = ["Company", "Location", "Job Title", "min_salary", "max_salary", "avg_salary"]
SALARY_COLUMNS = ["min_salary", "max_salary", "avg_salary"]
REMOTE = "Work from home"

# The scraped data spells some cities two ways.
CITY_ALIASES = {
    "Bengaluru": "Bangalore",
    "Gurugram": "Gurgaon",
    "New Delhi": "Delhi",
}

# Groups the 21 job titles into broader tracks for the EDA report.
ROLE_TRACKS = {
    "Data Scientist": "Data & AI",
    "Machine Learning Engineer": "Data & AI",
    "NLP Engineer": "Data & AI",
    "Data Engineer": "Data & AI",
    "Research Scientist": "Data & AI",
    "Web Development": "Web",
    "Full Stack Developer": "Web",
    "Software Engineer (Frontend)": "Web",
    "Software Engineer (Backend)": "Web",
    "Mobile Developer": "Mobile",
    "iOS Developer": "Mobile",
    "Android Developer": "Mobile",
    "DevOps Engineer": "Cloud & Infra",
    "Cloud Engineer": "Cloud & Infra",
    "Cybersecurity Analyst": "Cloud & Infra",
    "QA Engineer": "Other engineering",
    "Game Developer": "Other engineering",
    "Blockchain Developer": "Other engineering",
    "Junior Developer": "Other engineering",
    "UI/UX Designer": "Design & Writing",
    "Technical Writer": "Design & Writing",
}


def primary_city(location: str) -> str:
    """Return the first city of a listing ("Delhi, Noida" -> "Delhi"), with aliases merged."""
    first = str(location).split(",")[0].strip()
    return CITY_ALIASES.get(first, first)


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    """Clean a raw dataframe. Pure function, so it can be tested without the CSV."""
    missing = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
    if missing:
        raise ValueError(f"dataset is missing columns: {missing}")

    df = raw[REQUIRED_COLUMNS].copy()
    for col in ["Company", "Location", "Job Title"]:
        df[col] = df[col].astype(str).str.strip()

    # Non-numeric stipends become NaN, never 0: a 0 would drag every average down.
    for col in SALARY_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        df.loc[df[col] <= 0, col] = np.nan

    # Fill a missing average from the range, then drop rows with no usable stipend.
    needs_avg = df["avg_salary"].isna() & df["min_salary"].notna() & df["max_salary"].notna()
    df.loc[needs_avg, "avg_salary"] = (df.loc[needs_avg, "min_salary"] + df.loc[needs_avg, "max_salary"]) / 2
    df = df.dropna(subset=["avg_salary"])

    # The scrape contains repeated copies of the same posting.
    df = df.drop_duplicates().reset_index(drop=True)

    df["City"] = df["Location"].map(primary_city)
    df["is_remote"] = df["City"].eq(REMOTE)
    df["Track"] = df["Job Title"].map(ROLE_TRACKS).fillna("Other engineering")
    return df


def load_data(path: Path | str = DATA_PATH) -> pd.DataFrame:
    df = clean(pd.read_csv(path))
    logging.info("Loaded %d listings from %s", len(df), path)
    return df
