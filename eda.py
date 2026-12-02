"""Exploratory data analysis of the internship dataset.

Run `python eda.py`. It cleans the data with the same code the API uses,
then writes charts to reports/figures/ and a summary to reports/summary.md.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # render to files, no display needed
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from data_processor import DATA_PATH, load_data  # noqa: E402

REPORT_DIR = Path(__file__).resolve().parent / "reports"
FIG_DIR = REPORT_DIR / "figures"
MIN_LISTINGS = 10  # roles with fewer listings are too noisy to rank by pay

BLUE, ORANGE, GREY = "#2a6fdb", "#e8833a", "#8a8f98"

plt.rcParams.update({
    "figure.dpi": 120,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titleweight": "bold",
    "axes.titlesize": 12,
})


def rupees(x, _pos=None):
    return f"₹{x / 1000:.1f}".rstrip("0").rstrip(".") + "k"


def pay_by_role(df: pd.DataFrame) -> pd.DataFrame:
    """Median stipend per role with the interquartile range, for roles with enough listings."""
    stats = df.groupby("Job Title")["avg_salary"].agg(
        listings="size",
        median="median",
        mean="mean",
        q1=lambda s: np.percentile(s, 25),
        q3=lambda s: np.percentile(s, 75),
    )
    return stats[stats["listings"] >= MIN_LISTINGS].sort_values("median")


def plot_stipend_distribution(df, path):
    stipends = df["avg_salary"].to_numpy()
    fig, ax = plt.subplots(figsize=(8, 4.2))
    bins = np.arange(0, stipends.max() + 2500, 2500)
    ax.hist(stipends, bins=bins, color=BLUE, alpha=0.85, edgecolor="white")
    ax.axvline(np.median(stipends), color=ORANGE, lw=2, label=f"median {rupees(np.median(stipends))}")
    ax.axvline(stipends.mean(), color=GREY, lw=2, ls="--", label=f"mean {rupees(stipends.mean())}")
    ax.xaxis.set_major_formatter(rupees)
    ax.set(title="Monthly stipend distribution", xlabel="Stipend per month", ylabel="Listings")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_pay_by_role(stats, path):
    fig, ax = plt.subplots(figsize=(8, 0.42 * len(stats) + 1.2))
    y = np.arange(len(stats))
    err = np.vstack([stats["median"] - stats["q1"], stats["q3"] - stats["median"]])
    ax.barh(y, stats["median"], color=BLUE, alpha=0.85)
    ax.errorbar(stats["median"], y, xerr=err, fmt="none", ecolor="#333", capsize=3, lw=1)
    ax.set_yticks(y, [f"{t}  (n={n})" for t, n in zip(stats.index, stats["listings"])])
    ax.xaxis.set_major_formatter(rupees)
    ax.set(title="Median stipend by role",
           xlabel=f"Stipend per month (whiskers: 25th-75th percentile; roles with n ≥ {MIN_LISTINGS})")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_top_locations(df, path, top=12):
    onsite = df.loc[~df["is_remote"], "City"].value_counts().head(top).sort_values()
    remote_share = df["is_remote"].mean()
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.barh(onsite.index, onsite.to_numpy(), color=BLUE, alpha=0.85)
    for i, v in enumerate(onsite.to_numpy()):
        ax.text(v + 0.5, i, str(v), va="center", fontsize=9)
    ax.set(title="Top hiring cities for on-site internships",
           xlabel=f"Listings ({remote_share:.0%} of all listings are work-from-home and not shown)")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_remote_vs_onsite(df, path):
    groups = [df.loc[df["is_remote"], "avg_salary"], df.loc[~df["is_remote"], "avg_salary"]]
    fig, ax = plt.subplots(figsize=(6, 4.2))
    box = ax.boxplot(groups, tick_labels=["Remote", "On-site"], patch_artist=True, showfliers=False,
                     medianprops={"color": "black"})
    for patch, colour in zip(box["boxes"], [BLUE, ORANGE]):
        patch.set_facecolor(colour)
        patch.set_alpha(0.75)
    ax.yaxis.set_major_formatter(rupees)
    ax.set(title="Stipend: remote vs on-site (outliers hidden)", ylabel="Stipend per month")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_tracks(df, path):
    tracks = df.groupby("Track")["avg_salary"].agg(listings="size", median="median").sort_values("listings")
    fig, ax1 = plt.subplots(figsize=(8, 4.2))
    y = np.arange(len(tracks))
    ax1.barh(y, tracks["listings"], color=BLUE, alpha=0.85)
    ax1.set_yticks(y, tracks.index)
    ax1.set_xlabel("Listings")
    for i, (n, med) in enumerate(zip(tracks["listings"], tracks["median"])):
        ax1.text(n + 3, i, f"{n} · median {rupees(med)}", va="center", fontsize=9)
    ax1.set_xlim(0, tracks["listings"].max() * 1.45)
    ax1.set_title("Listings and median stipend by role track")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def write_summary(raw_rows, df, stats, path):
    s = df["avg_salary"]
    top_paid = stats.sort_values("median", ascending=False).head(3)
    onsite = df.loc[~df["is_remote"], "City"].value_counts().head(5)
    remote_med = df.loc[df["is_remote"], "avg_salary"].median()
    onsite_med = df.loc[~df["is_remote"], "avg_salary"].median()
    lines = [
        "# Internship market: EDA summary",
        "",
        "Generated by `python eda.py`. Do not edit by hand.",
        "",
        "## Data",
        f"- {raw_rows} raw rows; {raw_rows - len(df)} exact duplicates removed; **{len(df)} listings** analysed.",
        f"- {df['Company'].nunique()} companies, {df['Job Title'].nunique()} roles, "
        f"{df['City'].nunique()} locations (first city of each listing).",
        "",
        "## Stipends (₹ per month)",
        f"- Median **₹{s.median():,.0f}**, mean ₹{s.mean():,.0f}: the mean is pulled up by a few high offers, "
        "so the median is the better 'typical' figure.",
        f"- 25th-75th percentile: ₹{np.percentile(s, 25):,.0f} to ₹{np.percentile(s, 75):,.0f}. "
        f"Max ₹{s.max():,.0f}.",
        f"- Remote median ₹{remote_med:,.0f} vs on-site median ₹{onsite_med:,.0f}.",
        "",
        f"## Highest-paying roles (median, roles with ≥ {MIN_LISTINGS} listings)",
        *[f"- {role}: ₹{r['median']:,.0f} (n={int(r['listings'])})" for role, r in top_paid.iterrows()],
        "",
        "## Where the internships are",
        f"- **{df['is_remote'].mean():.0%} are work-from-home.**",
        "- Top on-site cities: " + ", ".join(f"{c} ({n})" for c, n in onsite.items()) + ".",
        f"- Most listed role: {df['Job Title'].value_counts().idxmax()} "
        f"({df['Job Title'].value_counts().max()} listings).",
        "",
        "## Charts",
        "![Stipend distribution](figures/stipend_distribution.png)",
        "![Pay by role](figures/pay_by_role.png)",
        "![Top locations](figures/top_locations.png)",
        "![Remote vs on-site](figures/remote_vs_onsite.png)",
        "![Role tracks](figures/role_tracks.png)",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def main():
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    raw_rows = len(pd.read_csv(DATA_PATH))
    df = load_data()
    stats = pay_by_role(df)

    plot_stipend_distribution(df, FIG_DIR / "stipend_distribution.png")
    plot_pay_by_role(stats, FIG_DIR / "pay_by_role.png")
    plot_top_locations(df, FIG_DIR / "top_locations.png")
    plot_remote_vs_onsite(df, FIG_DIR / "remote_vs_onsite.png")
    plot_tracks(df, FIG_DIR / "role_tracks.png")
    write_summary(raw_rows, df, stats, REPORT_DIR / "summary.md")
    print(f"Wrote {len(list(FIG_DIR.glob('*.png')))} charts and reports/summary.md")


if __name__ == "__main__":
    main()
