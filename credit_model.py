"""Credit risk calculations shared by the Streamlit dashboard and the checks.

Same assumptions and formulas as the Excel model (sheet 'Assumptions').
"""
import numpy as np
import pandas as pd
from scipy.stats import norm

# --- Assumptions (illustrative; see README / Excel 'Assumptions' sheet) ---
PD_BY_RATING = {"R1": 0.0005, "R2": 0.0010, "R3": 0.0030, "R4": 0.0080,
                "R5": 0.0200, "R6": 0.0500, "R7": 0.1500}
LGD_BY_COLLATERAL = {"Real estate": 0.25, "Receivables": 0.35,
                     "Equipment": 0.40, "Unsecured": 0.45}
CCF_BY_PRODUCT = {"Term loan": 1.00, "Revolving line": 0.75, "Overdraft": 0.50}
SCENARIOS = {  # name: (PD multiplier, LGD add-on)
    "Base": (1.00, 0.00),
    "Adverse": (1.75, 0.05),
    "Severe": (3.00, 0.10),
}
CONFIDENCE = 0.999
CAPITAL_RATIO = 0.08


def basel_k(pd_, lgd, maturity):
    """Basel IRB capital requirement K per unit of EAD (corporate formula)."""
    pd_ = np.asarray(pd_, float)
    lgd = np.asarray(lgd, float)
    m = np.clip(np.asarray(maturity, float), 1, 5)
    w = (1 - np.exp(-50 * pd_)) / (1 - np.exp(-50))
    r = 0.12 * w + 0.24 * (1 - w)
    b = (0.11852 - 0.05478 * np.log(pd_)) ** 2
    cond_pd = norm.cdf((norm.ppf(pd_) + np.sqrt(r) * norm.ppf(CONFIDENCE)) / np.sqrt(1 - r))
    return (lgd * cond_pd - pd_ * lgd) * (1 + (m - 2.5) * b) / (1 - 1.5 * b)


def compute(df, pd_mult=1.0, lgd_add=0.0, ccf_override=None):
    """Add EAD, PD, LGD, EL, stressed EL and Basel capital columns."""
    d = df.copy()
    d["Undrawn (PLN)"] = d["Limit (PLN)"] - d["Drawn (PLN)"]
    ccf = d["Product"].map(CCF_BY_PRODUCT)
    if ccf_override is not None:
        ccf = ccf.where(d["Product"] == "Term loan", ccf_override)
    d["CCF"] = ccf
    d["EAD (PLN)"] = d["Drawn (PLN)"] + d["CCF"] * d["Undrawn (PLN)"]
    d["PD"] = d["Rating"].map(PD_BY_RATING)
    d["LGD"] = d["Collateral"].map(LGD_BY_COLLATERAL)
    d["EL (PLN)"] = d["PD"] * d["LGD"] * d["EAD (PLN)"]
    d["Stressed PD"] = np.minimum(d["PD"] * pd_mult, 1.0)
    d["Stressed LGD"] = np.minimum(d["LGD"] + lgd_add, 1.0)
    d["Stressed EL (PLN)"] = d["Stressed PD"] * d["Stressed LGD"] * d["EAD (PLN)"]
    d["K"] = basel_k(d["PD"], d["LGD"], d["Maturity (yrs)"])
    d["RWA (PLN)"] = d["K"] * 12.5 * d["EAD (PLN)"]
    d["Capital (PLN)"] = d["RWA (PLN)"] * CAPITAL_RATIO
    return d


def load(path="data/loan_portfolio.csv"):
    return pd.read_csv(path)
