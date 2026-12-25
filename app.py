"""Credit Risk Monitor - SME loan portfolio (Streamlit dashboard).

Run locally:  streamlit run app.py
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import credit_model as cm

st.set_page_config(page_title="Credit Risk Monitor", page_icon="📉", layout="wide")

DATA = Path(__file__).parent / "data" / "loan_portfolio.csv"
RATING_ORDER = list(cm.PD_BY_RATING)
NAVY = "#1F3864"
RED = "#C0392B"


@st.cache_data
def load_data():
    return cm.load(DATA)


def pln(x):
    if abs(x) >= 1e6:
        return f"{x / 1e6:,.1f}m"
    return f"{x:,.0f}"


MONEY = {"EAD", "EL", "Capital", "Expected loss"}


def r0(frame):
    """Round money columns to whole PLN for display."""
    out = frame.copy()
    for c in out.columns:
        if c in MONEY or "(PLN)" in c:
            out[c] = out[c].round(0)
    return out


raw = load_data()

# ---------------- Sidebar ----------------
st.sidebar.header("Stress scenario")
preset = st.sidebar.selectbox("Preset", list(cm.SCENARIOS) + ["Custom"], index=1)
if preset == "Custom":
    pd_mult = st.sidebar.slider("PD multiplier", 1.0, 5.0, 2.0, 0.25)
    lgd_add = st.sidebar.slider("LGD add-on (pp)", 0, 25, 5, 1) / 100
else:
    pd_mult, lgd_add = cm.SCENARIOS[preset]
    st.sidebar.caption(f"PD x{pd_mult:.2f}, LGD +{lgd_add:.0%}")

ccf_rev = st.sidebar.slider("CCF for credit lines (revolver & overdraft)", 0.0, 1.0, 0.75, 0.05,
                            help="Share of the undrawn limit assumed drawn before default. "
                                 "Base model: 75% revolver, 50% overdraft.")
use_ccf_override = st.sidebar.checkbox("Apply one CCF to all credit lines", value=False)

st.sidebar.header("Filters")
sectors = st.sidebar.multiselect("Sector", sorted(raw["Sector"].unique()))
ratings = st.sidebar.multiselect("Rating", RATING_ORDER)

df = cm.compute(raw, pd_mult, lgd_add, ccf_rev if use_ccf_override else None)
if sectors:
    df = df[df["Sector"].isin(sectors)]
if ratings:
    df = df[df["Rating"].isin(ratings)]
if df.empty:
    st.warning("No loans match the filters.")
    st.stop()

# ---------------- Header & KPIs ----------------
st.title("Credit Risk Monitor: SME Loan Portfolio")
st.caption("Hypothetical Polish bank, 200 corporate/SME loans (synthetic data). "
           "Expected loss = PD x LGD x EAD; capital via Basel IRB corporate formula.")

ead = df["EAD (PLN)"].sum()
el = df["EL (PLN)"].sum()
sel = df["Stressed EL (PLN)"].sum()
cap = df["Capital (PLN)"].sum()
rwa = df["RWA (PLN)"].sum()

k = st.columns(5)
k[0].metric("Exposure at default (PLN)", pln(ead), f"{len(df)} loans", delta_color="off")
k[1].metric("Expected loss, 1y (PLN)", pln(el), f"{el / ead:.2%} of EAD", delta_color="off")
k[2].metric(f"Stressed EL, {preset} (PLN)", pln(sel), f"{sel / el - 1:+.0%} vs base", delta_color="inverse")
k[3].metric("Capital requirement (PLN)", pln(cap), f"RWA density {rwa / ead:.0%}", delta_color="off")
k[4].metric("Avg PD / LGD (EAD-wt)",
            f"{(df['PD'] * df['EAD (PLN)']).sum() / ead:.2%}",
            f"LGD {(df['LGD'] * df['EAD (PLN)']).sum() / ead:.0%}", delta_color="off")

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["Portfolio", "Stress test", "Concentration", "Loan data", "Methodology"])

# ---------------- Portfolio ----------------
with tab1:
    by_r = (df.groupby("Rating")
              .agg(Loans=("Loan ID", "count"), EAD=("EAD (PLN)", "sum"), EL=("EL (PLN)", "sum"),
                   Capital=("Capital (PLN)", "sum"))
              .reindex(RATING_ORDER).fillna(0).reset_index())
    c1, c2 = st.columns(2)
    with c1:
        fig = go.Figure()
        fig.add_bar(x=by_r["Rating"], y=by_r["EAD"], name="EAD", marker_color=NAVY)
        fig.add_scatter(x=by_r["Rating"], y=by_r["EL"], name="Expected loss", yaxis="y2",
                        mode="lines+markers", line=dict(color=RED, width=3))
        fig.update_layout(title="EAD vs expected loss by rating",
                          yaxis=dict(title="EAD (PLN)"),
                          yaxis2=dict(title="EL (PLN)", overlaying="y", side="right"),
                          legend=dict(orientation="h", y=-0.2), height=420)
        st.plotly_chart(fig, width="stretch")
        st.caption("Most exposure sits in R3-R5, but most expected loss comes from the weaker grades R5-R7.")
    with c2:
        by_s = (df.groupby("Sector")
                  .agg(EAD=("EAD (PLN)", "sum"), EL=("EL (PLN)", "sum")).reset_index())
        by_s["EL % EAD"] = by_s["EL"] / by_s["EAD"]
        fig = px.scatter(by_s, x="EAD", y="EL % EAD", size="EL", text="Sector",
                         title="Sectors: size of exposure vs riskiness", height=420,
                         color_discrete_sequence=[NAVY])
        fig.update_traces(textposition="top center")
        fig.update_layout(yaxis_tickformat=".2%", xaxis_title="EAD (PLN)")
        st.plotly_chart(fig, width="stretch")
        st.caption("Bubble size = expected loss. Top-right = large and risky sectors.")

    show = by_r.copy()
    show["% of EAD"] = show["EAD"] / show["EAD"].sum()
    show["EL % EAD"] = (show["EL"] / show["EAD"]).fillna(0)
    show["PD"] = show["Rating"].map(cm.PD_BY_RATING)
    st.dataframe(
        r0(show[["Rating", "Loans", "PD", "EAD", "% of EAD", "EL", "EL % EAD", "Capital"]]),
        hide_index=True, width="stretch",
        column_config={
            "PD": st.column_config.NumberColumn(format="percent"),
            "EAD": st.column_config.NumberColumn(format="localized"),
            "EL": st.column_config.NumberColumn(format="localized"),
            "Capital": st.column_config.NumberColumn(format="localized"),
            "% of EAD": st.column_config.ProgressColumn(format="percent", min_value=0, max_value=1),
            "EL % EAD": st.column_config.NumberColumn(format="percent"),
        })

# ---------------- Stress test ----------------
with tab2:
    rows = []
    for name, (m, l) in cm.SCENARIOS.items():
        d = cm.compute(raw, m, l, ccf_rev if use_ccf_override else None)
        d = d[d["Loan ID"].isin(df["Loan ID"])]
        rows.append({"Scenario": name, "PD multiplier": m, "LGD add-on": l,
                     "Expected loss": d["Stressed EL (PLN)"].sum()})
    if preset == "Custom":
        rows.append({"Scenario": "Custom", "PD multiplier": pd_mult, "LGD add-on": lgd_add,
                     "Expected loss": sel})
    sdf = pd.DataFrame(rows)
    base = sdf.loc[sdf["Scenario"] == "Base", "Expected loss"].iloc[0]
    sdf["vs Base"] = sdf["Expected loss"] / base - 1
    sdf["% of capital req."] = sdf["Expected loss"] / cap

    c1, c2 = st.columns([3, 2])
    with c1:
        fig = px.bar(sdf, x="Scenario", y="Expected loss", text_auto=",.0f",
                     color="Scenario", height=400, title="Expected loss by scenario",
                     color_discrete_sequence=[NAVY, "#E67E22", RED, "#7F8C8D"])
        fig.update_layout(showlegend=False, yaxis_title="PLN")
        st.plotly_chart(fig, width="stretch")
    with c2:
        sev = sdf.loc[sdf["Scenario"] == "Severe"].iloc[0]
        st.markdown("#### Reading")
        st.markdown(
            f"In the **Severe** scenario losses rise to **{sev['vs Base'] + 1:.1f}x** the base level "
            f"and would use **{sev['% of capital req.']:.0%}** of the regulatory capital in a single year.")
        st.markdown("Stress hits weak grades hardest in PLN terms, because their PD is already high.")
    st.dataframe(r0(sdf), hide_index=True, width="stretch",
                 column_config={
                     "PD multiplier": st.column_config.NumberColumn(format="%.2fx"),
                     "LGD add-on": st.column_config.NumberColumn(format="percent"),
                     "Expected loss": st.column_config.NumberColumn(format="localized"),
                     "vs Base": st.column_config.NumberColumn(format="percent"),
                     "% of capital req.": st.column_config.NumberColumn(format="percent"),
                 })

    st.subheader("Which loans drive the stressed loss?")
    top_s = df.nlargest(10, "Stressed EL (PLN)")[
        ["Loan ID", "Sector", "Rating", "Collateral", "EAD (PLN)", "Stressed PD", "Stressed LGD",
         "Stressed EL (PLN)"]]
    st.dataframe(r0(top_s), hide_index=True, width="stretch",
                 column_config={"EAD (PLN)": st.column_config.NumberColumn(format="localized"),
                                "Stressed EL (PLN)": st.column_config.NumberColumn(format="localized"),
                                "Stressed PD": st.column_config.NumberColumn(format="percent"),
                                "Stressed LGD": st.column_config.NumberColumn(format="percent")})

# ---------------- Concentration ----------------
with tab3:
    shares = df.groupby("Sector")["EAD (PLN)"].sum() / ead
    hhi = (shares ** 2).sum()
    top10 = df.nlargest(10, "EAD (PLN)")
    top10_share = top10["EAD (PLN)"].sum() / ead
    level = "diversified" if hhi < 0.15 else ("moderately concentrated" if hhi < 0.25 else "concentrated")

    c1, c2, c3 = st.columns(3)
    c1.metric("Sector HHI", f"{hhi:.3f}", level, delta_color="off")
    c2.metric("Top-10 borrowers, % of EAD", f"{top10_share:.1%}")
    c3.metric("Largest single borrower", f"{top10['EAD (PLN)'].iloc[0] / ead:.1%} of EAD",
              top10["Loan ID"].iloc[0], delta_color="off")

    c1, c2 = st.columns(2)
    with c1:
        sh = shares.sort_values().reset_index()
        sh.columns = ["Sector", "Share"]
        fig = px.bar(sh, x="Share", y="Sector", orientation="h", height=420,
                     title="Share of EAD by sector", color_discrete_sequence=[NAVY])
        fig.update_layout(xaxis_tickformat=".0%")
        st.plotly_chart(fig, width="stretch")
    with c2:
        reg = df.groupby("Region")["EAD (PLN)"].sum().sort_values(ascending=False).reset_index()
        fig = px.pie(reg, names="Region", values="EAD (PLN)", hole=0.5, height=420,
                     title="EAD by region")
        st.plotly_chart(fig, width="stretch")

    st.subheader("Top-10 largest exposures")
    st.dataframe(r0(top10)[["Loan ID", "Borrower", "Sector", "Rating", "Collateral", "EAD (PLN)", "EL (PLN)"]],
                 hide_index=True, width="stretch",
                 column_config={"EAD (PLN)": st.column_config.NumberColumn(format="localized"),
                                "EL (PLN)": st.column_config.NumberColumn(format="localized")})
    st.caption("HHI = sum of squared sector shares: below 0.15 diversified, 0.15-0.25 moderate, above 0.25 concentrated.")

# ---------------- Loan data ----------------
with tab4:
    cols = ["Loan ID", "Borrower", "Sector", "Region", "Product", "Rating", "Collateral",
            "Limit (PLN)", "Drawn (PLN)", "CCF", "EAD (PLN)", "PD", "LGD", "EL (PLN)",
            "Stressed EL (PLN)", "Capital (PLN)"]
    st.dataframe(r0(df[cols]), hide_index=True, width="stretch", height=500)
    st.download_button("Download as CSV", df[cols].to_csv(index=False).encode(),
                       "loan_portfolio_results.csv", "text/csv")

# ---------------- Methodology ----------------
with tab5:
    st.markdown("""
### What this dashboard measures
**Expected loss (EL)** is the loss the bank *expects* on average in one year and covers through pricing and provisions:

> **EL = PD x LGD x EAD**

| Component | Meaning | How it is set here |
|---|---|---|
| **PD** | Probability the borrower defaults within 1 year | From the internal rating (R1 best ... R7 worst) |
| **LGD** | Share of exposure lost if default happens | From collateral: real estate 25%, receivables 35%, equipment 40%, unsecured 45% |
| **EAD** | Amount owed at the moment of default | Drawn + CCF x undrawn limit |

**Stress test** multiplies PDs and adds to LGDs to mimic a recession (more defaults, lower collateral values).

**Capital requirement** covers *unexpected* loss. It uses the Basel IRB corporate formula: the loss at the
99.9% confidence level minus EL, adjusted for maturity, x 12.5 = risk-weighted assets; 8% of RWA = minimum capital.

**Concentration**: HHI across sectors and the share of the 10 largest borrowers.

### Limitations
- Loan data is synthetic; PD, LGD and CCF values are illustrative, not calibrated on real defaults.
- EL and stress ignore correlation between borrowers; correlation enters only through the Basel formula.
- No SME firm-size adjustment in the Basel formula.

The same model, with live formulas, is in the Excel file `Credit_Risk_Loan_Portfolio.xlsx`.
""")
    st.markdown("**Assumption tables**")
    a1, a2, a3 = st.columns(3)
    a1.dataframe(pd.DataFrame(cm.PD_BY_RATING.items(), columns=["Rating", "PD"]), hide_index=True)
    a2.dataframe(pd.DataFrame(cm.LGD_BY_COLLATERAL.items(), columns=["Collateral", "LGD"]), hide_index=True)
    a3.dataframe(pd.DataFrame(cm.CCF_BY_PRODUCT.items(), columns=["Product", "CCF"]), hide_index=True)

st.divider()
st.caption("Built by Viacheslav Kosianchuk · Economics, Vistula University · Synthetic data, for portfolio purposes only.")
