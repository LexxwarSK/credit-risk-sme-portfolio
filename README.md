# Credit Risk Analysis of an SME Loan Portfolio

Expected loss, stress testing, concentration and Basel IRB capital for a portfolio of 200 corporate/SME loans of a hypothetical Polish bank.

**Live dashboard: https://credit-risk-sme-portfolio.streamlit.app**

**Deliverables**
- `Credit_Risk_Loan_Portfolio.xlsx`: Excel model with live formulas (change an assumption and everything recalculates)
- `app.py`: interactive Streamlit dashboard built on the same model

> Loan data is synthetic and PD/LGD/CCF values are illustrative. The project shows the methodology, not a real bank.

## Key results (base case)

| Metric | Value |
|---|---|
| Exposure at default (EAD) | PLN 730.1m |
| Expected loss, 1 year | PLN 3.6m (0.49% of EAD) |
| EAD-weighted PD / LGD | 1.44% / 34.6% |
| Basel IRB risk-weighted assets | PLN 504.5m (RWA density 69%) |
| Minimum capital (8% of RWA) | PLN 40.4m |
| Stressed EL: Adverse / Severe | PLN 7.2m / PLN 14.0m (2.0x / 3.9x base) |
| Sector HHI | 0.134 (diversified) |
| Top-10 borrowers | 25.4% of EAD |

**Takeaways**
1. Most exposure sits in mid grades R3-R5, but most expected loss comes from the weakest grades R5-R7.
2. A severe recession roughly quadruples one-year losses; they would consume about 35% of minimum regulatory capital.
3. Sector concentration is low, but single-name concentration matters: the 10 largest borrowers make up a quarter of the book.

## Methodology

**Expected loss: EL = PD x LGD x EAD**

| Component | Meaning | Assumption |
|---|---|---|
| PD | Probability of default within 1 year | Internal scale R1 (0.05%) to R7 (15%) |
| LGD | Share lost if default happens | Real estate 25%, receivables 35%, equipment 40%, unsecured 45% |
| EAD | Exposure at the moment of default | Drawn + CCF x undrawn; CCF: term loan 100%, revolver 75%, overdraft 50% |

**Stress test:** PD x multiplier and LGD + add-on. Adverse: PD x1.75, LGD +5pp. Severe: PD x3, LGD +10pp.

**Capital (Basel IRB corporate formula):**
K = [LGD x N((G(PD) + sqrt(R) x G(0.999)) / sqrt(1 - R)) - PD x LGD] x maturity adjustment,
RWA = K x 12.5 x EAD, capital = 8% x RWA. R (asset correlation) falls from 24% to 12% as PD rises.

**Concentration:** Herfindahl-Hirschman index of sector shares, and share of the 10 largest exposures.

## Repository structure

```
app.py                      Streamlit dashboard
credit_model.py             Calculations (same as the Excel model)
data/loan_portfolio.csv     Synthetic loan data
scripts/generate_data.py    Creates the synthetic portfolio
scripts/build_excel.py      Builds the Excel model
Credit_Risk_Loan_Portfolio.xlsx
requirements.txt
```

## Run or deploy the dashboard

**Locally**
```
pip install -r requirements.txt
streamlit run app.py
```

**Online (free, Streamlit Community Cloud)**
1. Create a new public GitHub repository and upload all files, keeping the folder structure (`data/` and `scripts/`).
2. Go to share.streamlit.io, sign in with GitHub, click **Create app**.
3. Choose the repository, branch `main`, main file `app.py`, and deploy.
4. Put the app link and the GitHub link on your resume.

## Limitations and next steps
- Synthetic data; parameters not calibrated on real defaults.
- EL and stress ignore default correlation between borrowers (correlation enters only via the Basel formula).
- Next steps: Monte Carlo credit loss distribution (credit VaR), IFRS 9 staging and lifetime ECL, PD model from a public dataset (logistic regression).

---
Author: Viacheslav Kosianchuk, Economics, Vistula University (Warsaw)
