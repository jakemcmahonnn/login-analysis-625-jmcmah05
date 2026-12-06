COURSE = "625"
NETID = "jmcmah05"

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw charts to files; no screen needed
import matplotlib.patches
import matplotlib.pyplot as plt
import matplotlib.ticker
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
CHART_DIR = ROOT / "charts"
FACTS_PATH = ROOT / "FACTS.md"

DAYS_OF_WEEK = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def load_data():
    """Read the login log (straight from the .gz) and the employee list.

    Only truly blank cells become null; text like "NA" stays as text.
    Nulls are never treated as 0: a blank EndDate stays null (NaT).
    """
    read = dict(dtype=str, keep_default_na=False, na_values=[""])
    logins = pd.read_csv(DATA_DIR / "login_log.csv.gz", **read)
    employees = pd.read_csv(DATA_DIR / "employee_data.csv", **read)
    logins["Date"] = pd.to_datetime(logins["Date"], format="%Y-%m-%d")
    for col in ["StartDate", "EndDate"]:
        employees[col] = pd.to_datetime(employees[col], format="%m/%d/%Y")  # blank -> NaT
    return logins, employees


# ---- Part (a) ---------------------------------------------------------------
def total_login_attempts(logins):
    """Every row in the log counts as one attempt (duplicates and Admin included)."""
    return len(logins)


# ---- Part (b) ---------------------------------------------------------------
def failure_rate_pct(logins):
    """Percentage of all attempts whose LoginSuccess is 'Failure', to 2 decimals."""
    failures = (logins["LoginSuccess"] == "Failure").sum()
    return round(failures / len(logins) * 100, 2)


# ---- Part (c) ---------------------------------------------------------------
def attempts_by_day_of_week(logins):
    """Count of attempts for each day of the week, Monday through Sunday."""
    return logins["Date"].dt.day_name().value_counts().reindex(DAYS_OF_WEEK, fill_value=0)


def chart_attempts_by_day_of_week(counts):
    """Bar chart of attempts by day of week; returns the path relative to the repo."""
    CHART_DIR.mkdir(exist_ok=True)
    path = CHART_DIR / "logins_by_day_of_week.png"

    fig, ax = plt.subplots(figsize=(8, 4.5))
    bars = ax.bar(counts.index, counts.values, color="#4C72B0")
    ax.bar_label(bars, labels=[f"{v:,}" for v in counts.values], padding=3, fontsize=9)
    ax.set_title("Login attempts by day of week")
    ax.set_ylabel("Login attempts")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.spines[["top", "right"]].set_visible(False)
    ax.margins(y=0.12)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path.relative_to(ROOT).as_posix()


# ---- Part (d) ---------------------------------------------------------------
def avg_attempts_per_employee_active_day(logins, employees):
    """Employee attempts / employee-active days, to 2 decimals.

    An active day is a (UserName, Date) pair with at least one attempt.
    Usernames not in the employee list (e.g. 'Admin') are excluded.
    """
    emp_logins = logins[logins["UserName"].isin(employees["UserName"])]
    active_days = emp_logins.groupby(["UserName", "Date"]).ngroups
    return round(len(emp_logins) / active_days, 2), len(emp_logins), active_days


# ---- Employee login counts --------------------------------------------------
def employee_login_counts(logins, employees):
    """One row per employee with successful/failed login totals.

    Left join from the employee list, so employees with no logins are kept
    (their counts are 0 because no log rows matched) and non-employee
    usernames such as 'Admin' are left out.
    """
    counts = pd.crosstab(logins["UserName"], logins["LoginSuccess"])
    table = employees.merge(counts, left_on="UserName", right_index=True, how="left")
    table["EmployeeName"] = table["FirstName"] + " " + table["LastName"]
    table["SuccessfulLogins"] = table["Success"].fillna(0).astype(int)
    table["FailedLogins"] = table["Failure"].fillna(0).astype(int)
    table = table.sort_values(["SuccessfulLogins", "UserName"], ascending=[False, True])
    return table[["UserName", "EmployeeName", "SuccessfulLogins", "FailedLogins"]]


# ---- Failure rate by username -----------------------------------------------
def username_failure_rates(logins, employees):
    """Failure rate (failed / total attempts) for every username in the log.

    Includes usernames that don't match any employee. Every username here has
    at least one attempt, so there is no division by zero.
    """
    table = (
        logins.assign(Failed=logins["LoginSuccess"] == "Failure")
        .groupby("UserName")
        .agg(TotalAttempts=("Failed", "size"), FailedLogins=("Failed", "sum"))
        .reset_index()
    )
    table["IsEmployee"] = table["UserName"].isin(employees["UserName"])
    table["FailureRatePct"] = (table["FailedLogins"] / table["TotalAttempts"] * 100).round(2)
    table = table.sort_values(["FailureRatePct", "UserName"], ascending=[False, True])
    return table[["UserName", "IsEmployee", "TotalAttempts", "FailedLogins", "FailureRatePct"]]


# Colors for failure-rate charts: employees vs. usernames not in the employee list.
EMPLOYEE_COLOR = "#257de0"
NON_EMPLOYEE_COLOR = "#f47230"
TEXT_COLOR = "#191919"
MUTED_COLOR = "#666666"


def chart_failure_rate_top15(rates):
    """Horizontal bar chart of the 15 highest failure rates; returns relative path."""
    CHART_DIR.mkdir(exist_ok=True)
    path = CHART_DIR / "username_failure_rates_top15.png"
    median = rates["FailureRatePct"].median()
    top = rates.head(15).iloc[::-1]  # reverse so the highest is drawn at the top

    fig, ax = plt.subplots(figsize=(9, 6.2))
    colors = [EMPLOYEE_COLOR if e else NON_EMPLOYEE_COLOR for e in top["IsEmployee"]]
    ax.barh(top["UserName"], top["FailureRatePct"], color=colors, height=0.72)
    for y, r in enumerate(top.itertuples()):
        ax.text(r.FailureRatePct + 1, y, f"{r.FailureRatePct:.1f}%   ({r.FailedLogins:,} of {r.TotalAttempts:,})",
                va="center", fontsize=8.5, color=TEXT_COLOR)
    ax.axvline(median, color=MUTED_COLOR, ls="--", lw=1)
    ax.text(median + 0.6, -0.95, f"median, all {len(rates):,} usernames: {median:.1f}%",
            fontsize=8.5, color=MUTED_COLOR, va="center")
    ax.set_xlim(0, 125)
    ax.set_ylim(-1.5, len(top) - 0.4)
    ax.set_xticks(range(0, 101, 20))
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(decimals=0))
    ax.set_xlabel("Failure rate (failed ÷ total attempts)", color=MUTED_COLOR)
    ax.set_title("Highest failure rates by username (top 15)", loc="left", fontsize=12)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.legend(handles=[matplotlib.patches.Patch(color=NON_EMPLOYEE_COLOR, label="Not in employee list"),
                       matplotlib.patches.Patch(color=EMPLOYEE_COLOR, label="Employee")],
              loc="lower right", frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path.relative_to(ROOT).as_posix()


def chart_failure_rate_vs_volume(rates):
    """Scatter of failure rate vs. total attempts for every username; returns relative path."""
    CHART_DIR.mkdir(exist_ok=True)
    path = CHART_DIR / "username_failure_rate_vs_volume.png"
    median = rates["FailureRatePct"].median()
    emp, non = rates[rates["IsEmployee"]], rates[~rates["IsEmployee"]]

    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.scatter(emp["TotalAttempts"], emp["FailureRatePct"], s=22, color=EMPLOYEE_COLOR, alpha=0.7,
               edgecolor="white", lw=0.5, label="Employee")
    ax.scatter(non["TotalAttempts"], non["FailureRatePct"], s=60, color=NON_EMPLOYEE_COLOR,
               edgecolor="white", lw=0.8, label="Not in employee list", zorder=3)
    ax.axhline(median, color=MUTED_COLOR, ls="--", lw=1, label=f"Median failure rate ({median:.1f}%)")
    for r in rates.head(2).itertuples():  # label the two highest failure rates
        ax.annotate(f"{r.UserName}\n{r.FailureRatePct:.1f}% of {r.TotalAttempts:,}",
                    (r.TotalAttempts, r.FailureRatePct), xytext=(10, -4),
                    textcoords="offset points", fontsize=8.5, va="top")
    ax.set_ylim(0, 108)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(decimals=0))
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_xlabel("Total login attempts", color=MUTED_COLOR)
    ax.set_ylabel("Failure rate", color=MUTED_COLOR)
    ax.set_title(f"Failure rate vs. login volume, all {len(rates):,} usernames in the log",
                 loc="left", fontsize=12)
    ax.grid(axis="y", color="#d9d9d9", lw=0.6)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=9, loc="upper center")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path.relative_to(ROOT).as_posix()


# ---- Output -----------------------------------------------------------------
def write_facts(lines):
    FACTS_PATH.write_text("\n".join(lines) + "\n")


def main():
    logins, employees = load_data()

    total = total_login_attempts(logins)
    fail_pct = failure_rate_pct(logins)
    by_day = attempts_by_day_of_week(logins)
    chart = chart_attempts_by_day_of_week(by_day)
    avg_per_day, emp_attempts, active_days = avg_attempts_per_employee_active_day(logins, employees)

    emp_counts = employee_login_counts(logins, employees)
    emp_counts_path = ROOT / "employee_logins.csv"
    emp_counts.to_csv(emp_counts_path, index=False)

    fail_rates = username_failure_rates(logins, employees)
    fail_rates_path = ROOT / "username_failure_rates.csv"
    fail_rates.to_csv(fail_rates_path, index=False)
    top15 = fail_rates.head(15)
    top15_chart = chart_failure_rate_top15(fail_rates)
    volume_chart = chart_failure_rate_vs_volume(fail_rates)

    lines = [
        "# FACTS",
        "",
        f"Course: {COURSE} | NetID: {NETID}",
        "",
        "_Generated by `bot.py`. Do not edit by hand; rerun `python bot.py` instead._",
        "",
        "## a. Total login attempts",
        "",
        f"**{total:,}** login attempts (every row in the log).",
        "",
        "## b. Percentage of logins that failed",
        "",
        f"**{fail_pct:.2f}%**",
        "",
        "## c. Login attempts by day of week",
        "",
        "| Day | Login attempts |",
        "|---|---:|",
        *[f"| {day} | {n:,} |" for day, n in by_day.items()],
        "",
        f"![Login attempts by day of week]({chart})",
        "",
        "## d. Average login attempts per employee per active day",
        "",
        f"**{avg_per_day:.2f}** attempts per employee per active day "
        f"({emp_attempts:,} employee attempts / {active_days:,} employee-active days; "
        "non-employee usernames such as `Admin` excluded).",
        "",
        "## Employee login counts",
        "",
        f"[`{emp_counts_path.name}`]({emp_counts_path.name}) has **{len(emp_counts):,} rows**, "
        "one per employee (employees with no logins show 0; non-employee usernames excluded), "
        "sorted by SuccessfulLogins descending.",
        "",
        "## Failure rate by username (top 15)",
        "",
        f"Failure rate = failed ÷ total attempts, for all {len(fail_rates):,} usernames in the log "
        f"(employees or not). Full ranking: [`{fail_rates_path.name}`]({fail_rates_path.name}).",
        "",
        "| # | UserName | Employee? | Total attempts | Failed | Failure rate |",
        "|---:|---|---|---:|---:|---:|",
        *[
            f"| {i} | {r.UserName} | {'Yes' if r.IsEmployee else 'No'} | {r.TotalAttempts:,} "
            f"| {r.FailedLogins:,} | {r.FailureRatePct:.2f}% |"
            for i, r in enumerate(top15.itertuples(), start=1)
        ],
        "",
        f"![Highest failure rates by username (top 15)]({top15_chart})",
        "",
        f"![Failure rate vs. login volume for every username]({volume_chart})",
    ]
    write_facts(lines)
    print(f"Wrote {FACTS_PATH.name} and {chart}")


if __name__ == "__main__":
    main()
