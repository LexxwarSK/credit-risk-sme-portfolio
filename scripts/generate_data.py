"""Generate a synthetic SME / corporate loan portfolio for a Polish bank.

All data is fictional. Output: data/loan_portfolio.csv
"""
import numpy as np
import pandas as pd
from pathlib import Path

rng = np.random.default_rng(2026)
N = 200

SECTORS = {  # name: (weight, rating tilt: + means worse ratings)
    "Manufacturing": (0.20, 0.0),
    "Retail & Wholesale": (0.15, 0.2),
    "Construction": (0.12, 0.8),
    "Real Estate": (0.12, 0.3),
    "Transport & Logistics": (0.10, 0.4),
    "Agriculture": (0.08, 0.2),
    "IT & Services": (0.10, -0.4),
    "Energy": (0.06, -0.3),
    "Hospitality": (0.07, 0.9),
}
REGIONS = ["Mazowieckie", "Malopolskie", "Slaskie", "Wielkopolskie",
           "Dolnoslaskie", "Pomorskie", "Lodzkie", "Other"]
REGION_W = [0.30, 0.12, 0.13, 0.11, 0.10, 0.08, 0.06, 0.10]
RATINGS = ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]

names = list(SECTORS)
sec_w = np.array([SECTORS[s][0] for s in names]); sec_w /= sec_w.sum()

rows = []
for i in range(1, N + 1):
    sector = rng.choice(names, p=sec_w)
    region = rng.choice(REGIONS, p=REGION_W)

    # rating: centred on R4, shifted by sector tilt
    score = rng.normal(3.6 + SECTORS[sector][1], 1.2)
    rating = RATINGS[int(np.clip(round(score), 1, 7)) - 1]

    product = rng.choice(["Term loan", "Revolving line", "Overdraft"], p=[0.5, 0.35, 0.15])

    # limit: lognormal, median ~2.5m PLN, rounded to 10k
    limit = float(np.clip(rng.lognormal(np.log(2_500_000), 1.0), 100_000, 45_000_000))
    limit = round(limit, -4)

    if product == "Term loan":
        drawn = limit * rng.uniform(0.6, 1.0)   # partly amortised / not fully disbursed
        maturity = int(rng.integers(2, 8))
    elif product == "Revolving line":
        drawn = limit * rng.uniform(0.3, 0.9)
        maturity = int(rng.integers(1, 4))
    else:
        drawn = limit * rng.uniform(0.1, 0.8)
        maturity = 1
    drawn = round(drawn, -3)

    if sector == "Real Estate":
        collateral = "Real estate"
    elif product == "Overdraft":
        collateral = rng.choice(["Receivables", "Unsecured"], p=[0.4, 0.6])
    else:
        collateral = rng.choice(["Real estate", "Equipment", "Receivables", "Unsecured"],
                                p=[0.35, 0.25, 0.2, 0.2])

    rows.append({
        "Loan ID": f"L{i:04d}",
        "Borrower": f"Borrower {i:03d}",
        "Sector": sector,
        "Region": region,
        "Product": product,
        "Rating": rating,
        "Collateral": collateral,
        "Limit (PLN)": limit,
        "Drawn (PLN)": drawn,
        "Maturity (yrs)": maturity,
    })

df = pd.DataFrame(rows)
out = Path(__file__).resolve().parents[1] / "data"
out.mkdir(exist_ok=True)
df.to_csv(out / "loan_portfolio.csv", index=False)
print(df.groupby("Rating").size())
print(df["Limit (PLN)"].describe())
