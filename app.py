import pandas as pd
import plotly.express as px
import streamlit as st
import core

st.set_page_config(page_title="DataToDecision", layout="wide")
st.title("DataToDecision")
page = st.sidebar.radio("Screen", ["1. Data", "2. Cleaning", "3. Explore",
                                   "4. Insights", "5. Decisions", "6. What-if"])
s = st.session_state

def use(raw, name, demo):
    s.raw, s.name, s.demo = raw, name, demo
    s.df, s.log = core.clean(raw)
    s.pop("target", None)

def show(fig):
    st.plotly_chart(fig)

if page == "1. Data":
    if st.button("Load demo data (IBM Telco churn)", type="primary"):
        try:
            use(core.load_demo(), "IBM Telco demo", True)
        except Exception as e:
            st.error(f"Download failed: {e}. Save the CSV as data/telco.csv (link in README).")
    file = st.file_uploader("Or upload your own CSV", type="csv")
    if file and s.get("file_id") != file.file_id:
        try:
            use(pd.read_csv(file, sep=None, engine="python", encoding="utf-8-sig"), file.name, False)
            s.file_id = file.file_id
        except Exception as e:
            st.error(f"Could not read this file. Save it as a UTF-8 CSV. Details: {e}")

if "df" not in s:
    st.info("Start on the Data screen: load the demo data or upload a CSV.")
    st.stop()
df, key = s.df, s.name
st.sidebar.caption(f"Data: {key} ({len(df):,} rows)")
if df.empty:
    st.warning("This file has no data rows.")
    st.stop()

if page == "1. Data":
    st.subheader(f"Preview of {key}")
    st.write(f"{len(s.raw):,} rows and {s.raw.shape[1]} columns")
    st.dataframe(s.raw.head(100))
    if not s.demo:
        s.target = st.selectbox("Target column (the outcome you care about)", df.columns,
                                key=f"target{key}",
            index=df.columns.get_loc(s.target) if s.get("target") in df else len(df.columns) - 1)

elif page == "2. Cleaning":
    for col, title, data in zip(st.columns(2), ["Before", "After"], [s.raw, df]):
        col.subheader(title)
        col.metric("Rows", f"{len(data):,}")
        col.metric("Missing cells", int(data.isna().sum().sum()))
        col.metric("Duplicate rows", int(data.duplicated().sum()))
        col.dataframe(pd.DataFrame({"type": data.dtypes.astype(str), "missing": data.isna().sum()}))
    st.subheader("Every change made")
    st.markdown("\n".join(f"- {x}" for x in s.log) or "No changes were needed.")
    st.download_button("Download cleaned CSV", df.to_csv(index=False), "cleaned.csv")

elif page == "3. Explore":
    view = df
    cats = [c for c in df if 1 < df[c].nunique() <= 30]
    with st.expander("Filters"):
        for c in st.multiselect("Filter by columns", cats, key=f"fc{key}"):
            pick = st.multiselect(c, sorted(df[c].unique(), key=str), key=f"f{key}{c}")
            if pick:
                view = view[view[c].isin(pick)]
    if view.empty:
        st.warning("No rows match these filters.")
        st.stop()
    st.metric("Rows shown", f"{len(view):,}")
    st.dataframe(view.describe(include="all").T.astype(str))
    target = "Churn" if s.demo else s.get("target")
    if target not in df or df[target].nunique() > 10:
        target = None
    st.subheader("Distribution")
    good = next((df.columns.get_loc(c) for c in cats if c != target), 0)  # skip ID-like columns
    x = st.selectbox("Column", df.columns, index=good, key=f"x{key}")
    show(px.histogram(view, x=x, color=target, barmode="group"))
    st.subheader("Relationship")
    a, b = st.columns(2)
    default = df.columns.get_loc(s.target) if not s.demo and s.get("target") in df else len(df.columns) - 1
    left = a.selectbox("Horizontal", df.columns, index=good, key=f"a{key}")
    right = b.selectbox("Vertical", df.columns, index=default, key=f"b{key}")
    num = pd.api.types.is_numeric_dtype
    pts = view.sample(min(len(view), 3000), random_state=1)
    if left == right:
        st.info("Pick two different columns.")
    elif num(df[left]) and num(df[right]):
        show(px.scatter(pts, x=left, y=right, opacity=0.4))
    elif num(df[left]) or num(df[right]):
        show(px.box(view, x=left, y=right))
    else:
        show(px.histogram(view, x=left, color=right, barnorm="percent"))
    nums = view.select_dtypes("number")
    if nums.shape[1] > 1:
        st.subheader("Correlation between number columns (not proof of cause)")
        show(px.imshow(nums.corr(), text_auto=".2f", zmin=-1, zmax=1, color_continuous_scale="RdBu_r"))

elif not s.demo:
    st.info("Churn insights, decisions and what-if are built for the demo data only. "
            "Use Cleaning and Explore for your own file.")

else:
    d = core.prepare(df)
    if page == "4. Insights":
        st.write(f"**{d.left.mean():.1%}** of {len(d):,} customers left. These are the factors most "
                 "strongly linked with leaving. A link does not prove cause.")
        cols = ["Contract", "Tenure group", "InternetService", "PaymentMethod", "TechSupport", "OnlineSecurity"]
        tables = {c: core.rates(d, c) for c in cols}
        for c in sorted(cols, key=lambda c: -(tables[c].rate.max() - tables[c].rate.min()))[:4]:
            t = tables[c]
            hi, lo = t.iloc[0], t.iloc[-1]
            st.subheader(c)
            fig = px.bar(t, x=c, y="rate", hover_data=["customers"], labels={"rate": "Share who left"})
            show(fig.update_yaxes(tickformat=".0%"))
            st.write(f"For {c}, {hi.rate:.0%} of the '{hi[c]}' group left, compared with "
                     f"{lo.rate:.0%} of the '{lo[c]}' group.")
    elif page == "5. Decisions":
        close = st.slider("Assumed share of the churn gap each action closes (%)", 5, 100, 25, 5) / 100
        for i, x in enumerate(core.actions(d, close), 1):
            st.subheader(f"{i}. {x['title']}")
            st.metric("Estimated revenue protected per year", f"${x['money']:,.0f}")
            st.markdown(
                f"- **Evidence:** {x['r1']:.1%} of {x['n']:,} {x['a']} customers left, against "
                f"{x['r0']:.1%} of {x['b']} customers.\n"
                f"- **Assumptions:** the action closes {close:.0%} of that gap ({x['saved']:.0f} customers kept), "
                f"each pays ${x['fee']:.2f} a month and stays 12 more months. Cost of the action is not subtracted.\n"
                f"- **How to test:** {x['test']}"
                + (f" To detect the assumed effect you need about {x['size']:,.0f} customers per group." if x["size"] else ""))
        st.warning("The groups overlap, so do not add the three amounts. The gaps may be partly due to "
                   "other differences between customers. Run the test before a full rollout.")
    else:
        now, rate = core.at_risk(d)
        revenue = now.MonthlyCharges.sum() * 12
        st.write(f"**At risk:** {len(now):,} current customers on month-to-month contracts in their first year. "
                 f"Historically {rate:.1%} of this group left.")
        keep = st.slider("Share of expected leavers we keep (%)", 0, 100, 20)
        a, b, c = st.columns(3)
        a.metric("Customers kept", f"{len(now) * rate * keep / 100:,.0f}")
        b.metric("Revenue saved per year", f"${revenue * rate * keep / 100:,.0f}")
        c.metric("Expected yearly revenue at risk", f"${revenue * rate:,.0f}")
        xs = list(range(0, 101, 5))
        show(px.line(x=xs, y=[revenue * rate * v / 100 for v in xs],
                     labels={"x": "% of expected leavers kept", "y": "Revenue saved ($/year)"}))
        st.caption("Assumes this group leaves at its historical rate, a kept customer pays the same fee "
                   "for 12 months, and retention costs are not subtracted. This is a scenario, not a forecast.")
