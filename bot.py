COURSE = "625"
NETID = "jmcmah05"

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw charts to files; no screen needed
import matplotlib.patches
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np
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


# ---- Post-termination logins ------------------------------------------------
def post_termination_logins(logins, employees):
    """Every login dated at least 1 day after the employee's EndDate.

    Employees with a null EndDate (still employed) never match: comparing a
    date to null is False, so they are excluded rather than treated as 0.
    """
    joined = logins.merge(employees, on="UserName", how="inner")
    after = joined[(joined["Date"] - joined["EndDate"]).dt.days >= 1].copy()
    after["EmployeeName"] = after["FirstName"] + " " + after["LastName"]
    after["LoginDate"] = after["Date"]
    after["LogEntryNum"] = after["LogEntry"].astype(int)
    after = after.sort_values("LogEntryNum")
    return after[["LogEntry", "UserName", "EmployeeName", "EndDate", "LoginDate", "LoginSuccess"]]


# ---- Inactive accounts --------------------------------------------------------
INACTIVE_AS_OF = pd.Timestamp("2022-12-01")
INACTIVE_DAYS = 30


def inactive_employees(logins, employees):
    """Not-terminated employees (null EndDate) whose last successful login
    was 30+ days before Dec 1, 2022. Only employees with a login are considered.
    """
    current = employees.loc[employees["EndDate"].isna(), "UserName"]
    ok = logins[logins["UserName"].isin(current) & (logins["LoginSuccess"] == "Success")]
    last = ok.groupby("UserName")["Date"].max().rename("LastLoginDate").reset_index()
    last["TimeToLogin"] = (INACTIVE_AS_OF - last["LastLoginDate"]).dt.days
    last = last[last["TimeToLogin"] >= INACTIVE_DAYS]
    return last.sort_values(["TimeToLogin", "UserName"], ascending=[False, True])


# ---- Non-employee logins ------------------------------------------------------
def non_employee_logins(logins, employees):
    """Attempts whose UserName matches no employee: totals and failures by country."""
    unmatched = logins[~logins["UserName"].isin(employees["UserName"])]
    failures_by_country = (
        unmatched.loc[unmatched["LoginSuccess"] == "Failure", "Country"]
        .value_counts()
        .rename_axis("Country")
        .reset_index(name="FailedLogins")
        .sort_values(["FailedLogins", "Country"], ascending=[False, True])
    )
    return unmatched, failures_by_country


# ---- Missing log entries ------------------------------------------------------
def missing_log_entries(logins):
    """Every LogEntry number absent between the lowest and highest LogEntry.

    LogEntry should increase by exactly 1 per attempt, so any skipped number
    is a missing record. Also returns how many separate gaps they fall in.
    """
    ids = logins["LogEntry"].astype(int).sort_values()
    present = set(ids)
    missing = [n for n in range(ids.iloc[0], ids.iloc[-1] + 1) if n not in present]
    gaps = int((ids.diff() > 1).sum())
    return pd.DataFrame({"LogEntry": missing}), gaps


# ---- Holidays -----------------------------------------------------------------
HOLIDAYS = {
    "Memorial Day": pd.Timestamp("2022-05-30"),
    "Independence Day": pd.Timestamp("2022-07-04"),
    "Labor Day": pd.Timestamp("2022-09-05"),
    "Thanksgiving": pd.Timestamp("2022-11-24"),
}
BASELINE_WEEKS = 4  # same weekday, this many weeks before and after


def holiday_summary(logins):
    """Logins on each company holiday vs. a baseline.

    Baseline = average logins on the same weekday in the 4 weeks before and
    after the holiday, skipping other holidays and dates outside the log.
    """
    daily = logins.groupby("Date").size()
    first_day, last_day = logins["Date"].min(), logins["Date"].max()
    holiday_dates = set(HOLIDAYS.values())
    rows = []
    for name, day in HOLIDAYS.items():
        offsets = [k for k in range(-BASELINE_WEEKS, BASELINE_WEEKS + 1) if k != 0]
        comp = [day + pd.Timedelta(weeks=k) for k in offsets]
        comp = [d for d in comp if first_day <= d <= last_day and d not in holiday_dates]
        baseline = daily.reindex(comp, fill_value=0)
        that_day = logins[logins["Date"] == day]
        non_us = int((that_day["Country"] != "United States").sum())
        rows.append({
            "Holiday": name,
            "Date": fmt_date(day),
            "Weekday": day.day_name(),
            "BaselineDays": len(comp),
            "BaselineDates": " ".join(fmt_date(d) for d in comp),
            "BaselineAvgLogins": round(baseline.mean(), 2),
            "ActualLogins": len(that_day),
            "PctOfBaseline": round(len(that_day) / baseline.mean() * 100, 2),
            "SuccessfulLogins": int((that_day["LoginSuccess"] == "Success").sum()),
            "DistinctUsers": that_day["UserName"].nunique(),
            "NonUSAttempts": non_us,
            "ActualLoginsUSOnly": len(that_day) - non_us,
            "PctOfBaselineUSOnly": round((len(that_day) - non_us) / baseline.mean() * 100, 2),
        })
    return pd.DataFrame(rows)


def chart_holidays_vs_baseline(summary):
    """Grouped bars per holiday: baseline vs. actual (actual split US / non-US)."""
    CHART_DIR.mkdir(exist_ok=True)
    path = CHART_DIR / "holiday_logins_vs_baseline.png"
    x = range(len(summary))
    w = 0.38

    fig, ax = plt.subplots(figsize=(9, 5))
    base = ax.bar([i - w / 2 for i in x], summary["BaselineAvgLogins"], w,
                  color="#b0b0b0", label="Baseline: avg. same weekday, ±4 weeks")
    us = ax.bar([i + w / 2 for i in x], summary["ActualLoginsUSOnly"], w,
                color=EMPLOYEE_COLOR, label="Actual: from the US")
    ax.bar([i + w / 2 for i in x], summary["NonUSAttempts"], w, bottom=summary["ActualLoginsUSOnly"],
           color=NON_EMPLOYEE_COLOR, label="Actual: from outside the US")
    for i, r in enumerate(summary.itertuples()):
        ax.text(i - w / 2, r.BaselineAvgLogins + 120, f"{r.BaselineAvgLogins:,.0f}",
                ha="center", fontsize=8.5, color=TEXT_COLOR)
        label = f"{r.ActualLogins:,}"
        if r.NonUSAttempts:
            label += f"\n({r.NonUSAttempts:,} non-US,\n{r.ActualLoginsUSOnly:,} US)"
        ax.text(i + w / 2, r.ActualLogins + 120, label, ha="center", fontsize=8.5, color=TEXT_COLOR)
    ax.set_xticks(list(x))
    ax.set_xticklabels([f"{r.Holiday}\n{r.Date} ({r.Weekday[:3]})" for r in summary.itertuples()])
    ax.set_ylabel("Login attempts", color=MUTED_COLOR)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_ylim(0, max(summary["BaselineAvgLogins"].max(), summary["ActualLogins"].max()) * 1.3)
    ax.set_title("Holiday logins vs. a normal day", loc="left", fontsize=12)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path.relative_to(ROOT).as_posix()


# ---- Travel distance between consecutive U.S. logins --------------------------
EARTH_RADIUS_MILES = 3958.8
MAX_DRIVING_MPH = 65   # faster than this between logins would require flying
MIN_FLAG_MILES = 100   # ignore smaller moves: IP geolocation can be off by tens of miles
JET_MPH = 500          # reference line only: faster than this is impossible even by plane


def haversine_miles(lat1, lon1, lat2, lon2):
    """Great-circle distance in miles between two latitude/longitude points (degrees)."""
    lat1, lon1, lat2, lon2 = (np.radians(v) for v in (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * np.arcsin(np.sqrt(a))


def us_login_pairs(logins):
    """Each U.S. login paired with the same user's previous U.S. login.

    Logins are ordered by date/time (LogEntry breaks ties). Failed attempts are
    included, since they still show where the attempt came from.
    """
    us = logins[logins["Country"] == "United States"].copy()
    us["Timestamp"] = us["Date"] + pd.to_timedelta(us["LoginTime"])
    us["LogEntryNum"] = us["LogEntry"].astype(int)
    us["Lat"] = us["Latitude"].astype(float)
    us["Lon"] = us["Longitude"].astype(float)
    us = us.sort_values(["UserName", "Timestamp", "LogEntryNum"])
    prev = us.groupby("UserName")[["LogEntry", "Timestamp", "State", "Lat", "Lon", "LoginSuccess"]].shift(1)
    pairs = pd.DataFrame({
        "UserName": us["UserName"],
        "PrevLogEntry": prev["LogEntry"],
        "PrevDate": prev["Timestamp"].dt.strftime("%Y-%m-%d"),
        "PrevTime": prev["Timestamp"].dt.strftime("%H:%M:%S"),
        "PrevState": prev["State"],
        "PrevLatitude": prev["Lat"],
        "PrevLongitude": prev["Lon"],
        "PrevLoginSuccess": prev["LoginSuccess"],
        "LogEntry": us["LogEntry"],
        "Date": us["Timestamp"].dt.strftime("%Y-%m-%d"),
        "Time": us["Timestamp"].dt.strftime("%H:%M:%S"),
        "State": us["State"],
        "Latitude": us["Lat"],
        "Longitude": us["Lon"],
        "LoginSuccess": us["LoginSuccess"],
        "Miles": haversine_miles(prev["Lat"], prev["Lon"], us["Lat"], us["Lon"]),
        "HoursBetween": (us["Timestamp"] - prev["Timestamp"]).dt.total_seconds() / 3600,
    }).dropna(subset=["PrevLogEntry"])  # a user's first login has no previous login
    # Implied speed; a move with zero elapsed time counts as infinitely fast.
    pairs["MPH"] = np.where(pairs["HoursBetween"] > 0,
                            pairs["Miles"] / pairs["HoursBetween"].where(pairs["HoursBetween"] > 0),
                            np.where(pairs["Miles"] > 0, np.inf, 0.0))
    pairs["SameDay"] = pairs["PrevDate"] == pairs["Date"]
    return pairs


def distance_flags(pairs):
    """Pairs more than 100 miles apart that would need faster-than-driving travel."""
    flagged = pairs[(pairs["MPH"] > MAX_DRIVING_MPH) & (pairs["Miles"] > MIN_FLAG_MILES)].copy()
    flagged["LogEntryNum"] = flagged["LogEntry"].astype(int)
    flagged = flagged.sort_values(["UserName", "LogEntryNum"]).drop(columns="LogEntryNum")
    for col in ["Miles", "HoursBetween", "MPH"]:
        flagged[col] = flagged[col].round(2)
    return flagged


def chart_distance_vs_time(pairs, flagged):
    """Scatter of hours between logins vs. miles moved, for every pair over 100 miles."""
    CHART_DIR.mkdir(exist_ok=True)
    path = CHART_DIR / "distance_vs_time.png"
    far = pairs[pairs["Miles"] > MIN_FLAG_MILES]
    ordinary = far[~far.index.isin(flagged.index)]

    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.scatter(ordinary["HoursBetween"], ordinary["Miles"], s=14, color="#b0b0b0", alpha=0.6,
               edgecolor="none", label=f"Not flagged ({len(ordinary):,} pairs over {MIN_FLAG_MILES} miles)")
    ax.scatter(flagged["HoursBetween"], flagged["Miles"], s=40, color=NON_EMPLOYEE_COLOR,
               edgecolor="white", lw=0.6, zorder=3, label=f"Flagged ({len(flagged):,} pairs)")
    xmax = far["HoursBetween"].max() * 1.05
    ymax = far["Miles"].max() * 1.15
    for mph, style, text in [(MAX_DRIVING_MPH, "--", f"{MAX_DRIVING_MPH} mph (fastest realistic driving)"),
                             (JET_MPH, ":", f"{JET_MPH} mph (jet speed)")]:
        ax.plot([0, xmax], [0, mph * xmax], ls=style, color=MUTED_COLOR, lw=1, label=text)
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, ymax)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_xlabel("Hours since the user's previous U.S. login", color=MUTED_COLOR)
    ax.set_ylabel("Miles from the previous login location", color=MUTED_COLOR)
    ax.set_title("Distance vs. time between consecutive U.S. logins", loc="left", fontsize=12)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path.relative_to(ROOT).as_posix()


# ---- Part 7: same-second login records ----------------------------------------
RECORD_FIELDS = ["UserName", "Date", "LoginTime", "LoginSuccess", "IPAddress",
                 "Latitude", "Longitude", "State", "Country"]
GAP_CHART_MAX_SECONDS = 15


def same_second_logins(logins):
    """Seconds between each U.S. attempt and the same user's previous U.S. attempt.

    U.S. only, so the two known foreign attacks (Admin, EJeanneau51 from North
    Korea) don't swamp the timing. A gap of 0 seconds means two records for one
    user in the same second. Each such pair is classed as an exact duplicate
    (every field identical) or by how the outcome changed.
    Returns (all gaps in seconds, the same-second pairs).
    """
    us = logins[logins["Country"] == "United States"].copy()
    us["Timestamp"] = us["Date"] + pd.to_timedelta(us["LoginTime"])
    us["LogEntryNum"] = us["LogEntry"].astype(int)
    us = us.sort_values(["UserName", "Timestamp", "LogEntryNum"])
    keyed = us.assign(DateText=us["Date"].dt.strftime("%Y-%m-%d"))
    fields = ["DateText" if f == "Date" else f for f in RECORD_FIELDS]
    prev = keyed.groupby("UserName")[fields + ["LogEntryNum", "Timestamp"]].shift(1)
    us["GapSeconds"] = (us["Timestamp"] - prev["Timestamp"]).dt.total_seconds()
    us["PrevLogEntry"] = prev["LogEntryNum"]
    us["PrevLoginSuccess"] = prev["LoginSuccess"]
    us["ExactDuplicate"] = (keyed[fields] == prev[fields]).all(axis=1)

    same = us[us["GapSeconds"] == 0].copy()
    same["Pattern"] = np.select(
        [same["ExactDuplicate"],
         (same["PrevLoginSuccess"] == "Failure") & (same["LoginSuccess"] == "Success"),
         (same["PrevLoginSuccess"] == "Success") & (same["LoginSuccess"] == "Failure")],
        ["Exact duplicate", "Failure then success", "Success then failure"],
        default="Same outcome, other field differs",
    )
    same["AdjacentLogEntry"] = same["LogEntryNum"] - same["PrevLogEntry"] == 1
    return us["GapSeconds"].dropna(), same


def chart_seconds_between_attempts(gaps, same):
    """Bars of how many seconds pass between a user's consecutive U.S. attempts (0-15 s)."""
    CHART_DIR.mkdir(exist_ok=True)
    path = CHART_DIR / "seconds_between_attempts.png"
    seconds = list(range(GAP_CHART_MAX_SECONDS + 1))
    counts = gaps.value_counts().reindex(seconds, fill_value=0)
    n_dup = int((same["Pattern"] == "Exact duplicate").sum())
    n_other = len(same) - n_dup

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(seconds[1:], counts.values[1:], color="#b0b0b0", width=0.75, label="Attempts 1+ seconds apart")
    ax.bar(0, n_dup, color=NON_EMPLOYEE_COLOR, width=0.75, label="Same second: exact duplicate record")
    ax.bar(0, n_other, bottom=n_dup, color=EMPLOYEE_COLOR, width=0.75,
           label="Same second: different outcome or detail")
    for s, n in zip(seconds, counts.values):
        ax.text(s, n + 120, f"{n:,}", ha="center", fontsize=7.5, color=TEXT_COLOR, va="bottom")
    ax.set_xticks(seconds)
    ax.set_xlabel("Seconds since the same user's previous attempt", color=MUTED_COLOR)
    ax.set_ylabel("Login attempts", color=MUTED_COLOR)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_ylim(0, counts.max() * 1.5)  # headroom so the legend sits above the bars
    ax.set_title("How quickly users retry: seconds between consecutive U.S. login attempts",
                 loc="left", fontsize=12)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path.relative_to(ROOT).as_posix()


def fmt_date(d):
    return d.strftime("%Y-%m-%d")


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
    post_term = post_termination_logins(logins, employees)
    post_term_path = ROOT / "post_termination_logins.csv"
    post_term_out = post_term.drop(columns="UserName").copy()
    for col in ["EndDate", "LoginDate"]:
        post_term_out[col] = post_term_out[col].dt.strftime("%Y-%m-%d")
    post_term_out.to_csv(post_term_path, index=False)
    post_term_by_emp = (
        post_term.assign(Succeeded=post_term["LoginSuccess"] == "Success")
        .groupby(["UserName", "EmployeeName", "EndDate"])
        .agg(Logins=("LogEntry", "size"), Successful=("Succeeded", "sum"),
             First=("LoginDate", "min"), Last=("LoginDate", "max"))
        .reset_index()
        .sort_values(["Logins", "UserName"], ascending=[False, True])
    )

    inactive = inactive_employees(logins, employees)
    unmatched, unmatched_fail_by_country = non_employee_logins(logins, employees)
    unmatched_success = int((unmatched["LoginSuccess"] == "Success").sum())
    unmatched_failure = int((unmatched["LoginSuccess"] == "Failure").sum())

    missing, gap_count = missing_log_entries(logins)
    missing_path = ROOT / "missing_log_entries.csv"
    missing.to_csv(missing_path, index=False)

    holidays = holiday_summary(logins)
    holidays_path = ROOT / "holiday_summary.csv"
    holidays.to_csv(holidays_path, index=False)
    holidays_chart = chart_holidays_vs_baseline(holidays)

    pairs = us_login_pairs(logins)
    dist_flags = distance_flags(pairs)
    dist_flags_path = ROOT / "distance_flags.csv"
    dist_flags.to_csv(dist_flags_path, index=False)
    dist_chart = chart_distance_vs_time(pairs, dist_flags)
    fastest_unflagged = pairs.loc[
        (pairs["Miles"] > MIN_FLAG_MILES) & ~pairs.index.isin(dist_flags.index), "MPH"].max()

    gaps, same_sec = same_second_logins(logins)
    gap_chart = chart_seconds_between_attempts(gaps, same_sec)
    gap_counts = gaps.value_counts()
    pattern_counts = same_sec["Pattern"].value_counts()
    same_sec_by_month = same_sec["Date"].dt.strftime("%Y-%m").value_counts().sort_index()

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
        "",
        "## Post-termination logins",
        "",
        "Logins dated at least 1 day after the employee's EndDate "
        "(employees with a blank EndDate are still employed and never match).",
        "",
        f"- Logins after termination: **{len(post_term):,}**",
        f"- Successful: **{(post_term['LoginSuccess'] == 'Success').sum():,}**; "
        f"failed: **{(post_term['LoginSuccess'] == 'Failure').sum():,}**",
        f"- Employees involved: **{post_term['UserName'].nunique():,}**",
        f"- Full list (LogEntry, EmployeeName, EndDate, LoginDate, LoginSuccess; sorted by LogEntry): "
        f"[`{post_term_path.name}`]({post_term_path.name})",
        "",
        "| UserName | EmployeeName | EndDate | Logins after EndDate | Successful | First | Last |",
        "|---|---|---|---:|---:|---|---|",
        *[
            f"| {r.UserName} | {r.EmployeeName} | {fmt_date(r.EndDate)} | {r.Logins:,} | {r.Successful:,} "
            f"| {fmt_date(r.First)} | {fmt_date(r.Last)} |"
            for r in post_term_by_emp.itertuples()
        ],
        "",
        f"## Inactive accounts ({INACTIVE_DAYS}+ days, not terminated)",
        "",
        f"Employees with a blank EndDate and at least one successful login whose last successful "
        f"login was {INACTIVE_DAYS} or more days before {fmt_date(INACTIVE_AS_OF)}: "
        f"**{len(inactive):,}**.",
        "",
        "| UserName | LastLoginDate | TimeToLogin (days) |",
        "|---|---|---:|",
        *[f"| {r.UserName} | {fmt_date(r.LastLoginDate)} | {r.TimeToLogin:,} |" for r in inactive.itertuples()],
        "",
        "## Non-employee logins",
        "",
        f"- Attempts whose UserName matches no employee: **{len(unmatched):,}** "
        f"(usernames: {', '.join(f'`{u}`' for u in sorted(unmatched['UserName'].unique()))})",
        f"- Successful: **{unmatched_success:,}**; failed: **{unmatched_failure:,}**",
        f"- Countries the failures came from: **{len(unmatched_fail_by_country):,}**",
        "",
        "| Country | Failed logins |",
        "|---|---:|",
        *[f"| {r.Country} | {r.FailedLogins:,} |" for r in unmatched_fail_by_country.itertuples()],
        "",
        "## Missing log entries",
        "",
        "LogEntry should increase by exactly 1 for every attempt, with no gaps.",
        "",
        f"- Missing LogEntry numbers: **{len(missing):,}**",
        f"- Separate gaps they fall in: **{gap_count:,}**",
        f"- Range checked: {logins['LogEntry'].astype(int).min():,} to {logins['LogEntry'].astype(int).max():,}",
        f"- Full list, sorted ascending: [`{missing_path.name}`]({missing_path.name})",
        "",
        "## Holidays",
        "",
        f"Baseline: average logins on the same weekday in the {BASELINE_WEEKS} weeks before and after "
        "each holiday, skipping other holidays and dates outside the log "
        "(so Thanksgiving uses only the 4 weeks before). "
        f"Full results: [`{holidays_path.name}`]({holidays_path.name}).",
        "",
        "| Holiday | Date | Baseline avg (days) | Actual logins | % of baseline "
        "| Non-US attempts | US-only logins | US-only % of baseline | Successful | Users |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        *[
            f"| {r.Holiday} | {r.Date} ({r.Weekday[:3]}) | {r.BaselineAvgLogins:,.0f} ({r.BaselineDays}) "
            f"| {r.ActualLogins:,} | {r.PctOfBaseline:.2f}% | {r.NonUSAttempts:,} | {r.ActualLoginsUSOnly:,} "
            f"| {r.PctOfBaselineUSOnly:.2f}% | {r.SuccessfulLogins:,} | {r.DistinctUsers:,} |"
            for r in holidays.itertuples()
        ],
        "",
        f"![Holiday logins vs. baseline]({holidays_chart})",
        "",
        "## Travel distance between consecutive U.S. logins",
        "",
        "Each U.S. login is compared with the same user's previous U.S. login (ordered by date/time). "
        f"Distance uses the haversine formula (Earth radius {EARTH_RADIUS_MILES:,} miles); "
        "implied speed = miles ÷ hours between the two logins.",
        "",
        f"**Rule:** flag a pair if the implied speed is over **{MAX_DRIVING_MPH} mph** (faster than "
        f"anyone can realistically drive, so the trip would require a flight) and the distance is over "
        f"**{MIN_FLAG_MILES} miles** (smaller moves can be IP-geolocation noise).",
        "",
        f"- Consecutive U.S. login pairs checked: **{len(pairs):,}**",
        f"- Pairs with no change in location: **{(pairs['Miles'] == 0).sum():,}** "
        f"({(pairs['Miles'] == 0).mean() * 100:.2f}%)",
        f"- Pairs flagged: **{len(dist_flags):,}**",
        f"- Flagged pairs on the same day: **{int(dist_flags['SameDay'].sum()):,}**",
        f"- Users flagged: **{dist_flags['UserName'].nunique():,}** "
        f"({', '.join(f'`{u}`: {n:,}' for u, n in dist_flags['UserName'].value_counts().items())})",
        f"- Flagged pairs faster than {JET_MPH} mph (impossible even by jet): "
        f"**{(dist_flags['MPH'] > JET_MPH).sum():,}**",
        f"- Flagged implied speeds range from {dist_flags['MPH'].min():,.2f} to {dist_flags['MPH'].max():,.2f} mph; "
        f"the fastest unflagged pair over {MIN_FLAG_MILES} miles is {fastest_unflagged:,.2f} mph",
        f"- Full list: [`{dist_flags_path.name}`]({dist_flags_path.name})",
        "",
        f"![Distance vs. time between consecutive U.S. logins]({dist_chart})",
        "",
        "## Part 7: Same-second login records",
        "",
        "Seconds between each U.S. login attempt and the same user's previous U.S. attempt "
        "(U.S. only, so the two foreign attacks don't distort the timing). A person needs a few "
        "seconds to retype a password; two records for the same user in the same second are "
        "either a double-submit, an automated login, or the system recording one event twice.",
        "",
        f"- Consecutive U.S. attempt pairs checked: **{len(gaps):,}**",
        f"- Pairs in the same second (0 seconds apart): **{len(same_sec):,}** "
        f"({len(same_sec) / len(logins) * 100:.3f}% of all records), "
        f"from **{same_sec['UserName'].nunique():,}** users",
        f"- Same-second pairs that sit next to each other in LogEntry order: "
        f"**{int(same_sec['AdjacentLogEntry'].sum()):,}** of {len(same_sec):,}",
        "",
        "| Same-second pattern | Pairs |",
        "|---|---:|",
        *[f"| {p} | {n:,} |" for p, n in pattern_counts.items()],
        "",
        "Typical retry timing, for comparison:",
        "",
        "| Seconds apart | " + " | ".join(str(s) for s in range(0, 11)) + " |",
        "|---|" + "---:|" * 11,
        "| Attempts | " + " | ".join(f"{int(gap_counts.get(s, 0)):,}" for s in range(0, 11)) + " |",
        "",
        "Same-second pairs by month: "
        + ", ".join(f"{m}: {n:,}" for m, n in same_sec_by_month.items()),
        "",
        f"![Seconds between consecutive U.S. login attempts]({gap_chart})",
    ]
    write_facts(lines)
    print(f"Wrote {FACTS_PATH.name} and {chart}")


if __name__ == "__main__":
    main()
