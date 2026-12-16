"""Data logic (no UI). Run `python core.py` once to download the demo data."""
from pathlib import Path
from urllib.request import urlretrieve
import pandas as pd

URL = "https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv"
DEMO = Path(__file__).parent / "data" / "telco.csv"

def load_demo():
    if not DEMO.exists():
        DEMO.parent.mkdir(exist_ok=True)
        tmp = DEMO.with_suffix(".part")  # a failed download never leaves a broken CSV
        urlretrieve(URL, tmp)
        tmp.replace(DEMO)
    return pd.read_csv(DEMO)

def clean(raw):
    """Return (clean data, list of every change)."""
    df, log = raw.copy(), []
    for c in df.select_dtypes(exclude=["number", "bool", "datetime"]):
        old = df[c]
        s = old.map(lambda v: v.strip() if isinstance(v, str) else v)
        s = s.mask(s.isin(["", "?", "N/A", "NA", "null", "None"]))
        n = int((old.notna() & (old != s)).sum())
        if n:
            log.append(f"{c}: trimmed spaces or marked blanks as missing in {n} cells")
        df[c] = s
        vals = s.dropna().astype(str)
        if vals.empty or vals.str.match(r"0\d").any():  # keep codes such as 00123 as text
            continue
        num = pd.to_numeric(vals, errors="coerce")
        kind = None
        if num.notna().mean() >= 0.95:
            kind, new = "number", pd.to_numeric(s, errors="coerce")
        elif any(w in c.lower() for w in ("date", "time")):
            new = pd.to_datetime(s, errors="coerce", format="mixed")
            if new.notna().sum() >= 0.95 * len(vals):
                kind = "date"
        if kind:
            bad = int(new.isna().sum() - s.isna().sum())
            log.append(f"{c}: converted text to {kind}" + (f"; {bad} unreadable values became missing" if bad else ""))
            df[c] = new
    dup = int(df.duplicated().sum())
    if dup:
        df = df.drop_duplicates().reset_index(drop=True)
        log.append(f"Removed {dup} duplicate rows")
    for c in df.columns:
        miss = df[c].isna()
        n = int(miss.sum())
        if not n:
            continue
        if n == len(df):
            df = df.drop(columns=c)
            log.append(f"{c}: dropped because it is completely empty")
            continue
        if c == "TotalCharges" and "tenure" in df and (df.loc[miss, "tenure"] == 0).all():
            value, why = 0, "new customers (tenure 0) have not been billed"
        elif pd.api.types.is_datetime64_any_dtype(df[c]):
            log.append(f"{c}: left {n} missing dates unfilled")
            continue
        elif pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c]):
            value, why = df[c].median(), "median"
        else:
            value, why = "Unknown", "label for missing text"
        df[c] = df[c].fillna(value)
        log.append(f"{c}: filled {n} missing values with {value} ({why})")
    return df, log

# ---------- churn analysis (demo data only) ----------
def prepare(df):
    d = df.copy()
    d["left"] = d["Churn"].eq("Yes")
    d["Tenure group"] = pd.cut(d["tenure"], [-1, 12, 24, 48, 10**6],
                               labels=["0-12 months", "13-24", "25-48", "49+"]).astype(str)
    return d

def rates(d, col):
    g = d.groupby(col)["left"].agg(rate="mean", customers="size").reset_index()
    return g.sort_values("rate", ascending=False)

def actions(d, close):
    """close = share of the churn-rate gap that the action is assumed to remove."""
    net = d["InternetService"] != "No"
    specs = [
        ("Offer month-to-month customers a reason to sign a 1-year contract",
         d["Contract"] == "Month-to-month", d["Contract"] == "One year",
         "month-to-month", "one-year contract",
         "Offer a discount to a random half; compare churn and net revenue after 3 and 12 months."),
        ("Run a first-year onboarding and check-in programme",
         d["tenure"] <= 12, d["tenure"] > 12, "first-year", "older",
         "Give a random half of new sign-ups the programme; compare churn at 6 and 12 months."),
        ("Trial free tech support for internet customers who lack it",
         net & (d["TechSupport"] == "No"), net & (d["TechSupport"] == "Yes"),
         "no tech support", "with tech support",
         "Give a random half 3 months free; compare churn, including after the trial ends."),
    ]
    out = []
    for title, seg, comp, a, b, test in specs:
        r1, r0, n = d.loc[seg, "left"].mean(), d.loc[comp, "left"].mean(), int(seg.sum())
        saved = n * max(r1 - r0, 0) * close
        fee = d.loc[seg & d["left"], "MonthlyCharges"].mean()
        target = r1 - max(r1 - r0, 0) * close
        # customers per test group: two proportions, 5% significance, 80% power
        size = (1.96 + 0.84) ** 2 * (r1 * (1 - r1) + target * (1 - target)) / (r1 - target) ** 2 if r1 > target else None
        out.append(dict(title=title, a=a, b=b, r1=r1, r0=r0, n=n, saved=saved, fee=fee,
                        money=saved * fee * 12, test=test, size=size))
    return sorted(out, key=lambda x: -x["money"])

def at_risk(d):
    """Current customers who are month-to-month and in their first year."""
    seg = (d["Contract"] == "Month-to-month") & (d["tenure"] <= 12)
    return d[seg & ~d["left"]], d.loc[seg, "left"].mean()

if __name__ == "__main__":
    print(f"Demo data ready: {len(load_demo())} rows at {DEMO}")
