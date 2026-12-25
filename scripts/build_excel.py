"""Build the Excel credit risk model with live formulas."""
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.comments import Comment
from openpyxl.formatting.rule import ColorScaleRule
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import credit_model as cm  # noqa: E402

df = pd.read_csv(ROOT / "data" / "loan_portfolio.csv")
N = len(df)
FIRST, LAST = 2, N + 1

F = "Arial"
BLUE = Font(name=F, color="0000FF")
BLACK = Font(name=F)
GREEN = Font(name=F, color="008000")
BOLD = Font(name=F, bold=True)
WHITE_BOLD = Font(name=F, bold=True, color="FFFFFF")
TITLE = Font(name=F, bold=True, size=16, color="1F3864")
SUB = Font(name=F, bold=True, size=12, color="1F3864")
HDR_FILL = PatternFill("solid", fgColor="1F3864")
YELLOW = PatternFill("solid", fgColor="FFFF00")
thin = Side(style="thin", color="BFBFBF")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)

PLN = '#,##0;(#,##0);"-"'
PCT1 = '0.0%;(0.0%);"-"'
PCT2 = '0.00%;(0.00%);"-"'
MULT = '0.00"x"'

wb = Workbook()


def header(ws, row, col, labels):
    for j, lab in enumerate(labels):
        c = ws.cell(row=row, column=col + j, value=lab)
        c.font, c.fill, c.alignment, c.border = WHITE_BOLD, HDR_FILL, CENTER, BOX


def cell(ws, ref, value, font=BLACK, fmt=None, fill=None, bold=False):
    c = ws[ref]
    c.value = value
    c.font = Font(name=F, bold=bold, color=font.color) if bold else font
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    c.border = BOX
    return c


# ============================== README ==============================
rd = wb.active
rd.title = "README"
rd.sheet_view.showGridLines = False
rd.column_dimensions["A"].width = 3
rd.column_dimensions["B"].width = 110
lines = [
    ("Credit Risk Analysis of an SME Loan Portfolio", TITLE),
    ("Expected loss, stress testing, concentration and Basel IRB capital  |  Author: Viacheslav Kosianchuk", SUB),
    ("", None),
    ("PURPOSE", BOLD),
    ("Measure the credit risk of a portfolio of 200 corporate/SME loans of a hypothetical Polish bank (amounts in PLN).", None),
    ("Key question: how much does the bank expect to lose in a year, how much could it lose in a downturn, and how much capital must it hold?", None),
    ("", None),
    ("CORE FORMULA", BOLD),
    ("Expected Loss (EL) = PD x LGD x EAD", None),
    ("   PD  - Probability of Default: chance the borrower defaults within 1 year (from internal rating R1 best ... R7 worst)", None),
    ("   LGD - Loss Given Default: share of exposure lost if default happens (depends on collateral)", None),
    ("   EAD - Exposure at Default: Drawn + CCF x Undrawn (clients tend to draw credit lines before defaulting)", None),
    ("", None),
    ("SHEETS", BOLD),
    ("Assumptions  - rating scale (PD), LGD by collateral, CCF by product, stress scenarios, Basel parameters. Change inputs here.", None),
    ("Loans        - loan-level data (blue = input data) and calculations (black = formulas): EAD, PD, LGD, EL, stressed EL, Basel capital.", None),
    ("Summary      - portfolio KPIs, breakdown by rating and sector, concentration (HHI, top-10 borrowers), charts.", None),
    ("Stress Test  - EL under Base / Adverse / Severe scenarios and by rating grade.", None),
    ("", None),
    ("HOW TO USE", BOLD),
    ("1. Pick a scenario in Assumptions!C33 (yellow cell, dropdown). Loans columns Q-S and Summary 'Stressed EL' update.", None),
    ("2. Change any PD, LGD or CCF assumption (blue cells) and every result recalculates.", None),
    ("", None),
    ("COLOR CODE", BOLD),
    ("Blue text = hardcoded input   |   Black text = formula   |   Green text = link to another sheet   |   Yellow fill = key lever", None),
    ("", None),
    ("KEY FINDINGS (base data)", BOLD),
    ("See Summary sheet. Headline numbers are formulas, so they change if you change the assumptions.", None),
    ("", None),
    ("LIMITATIONS", BOLD),
    ("- Loan data is synthetic (generated in Python, scripts/generate_data.py); borrowers are fictional.", None),
    ("- PD, LGD and CCF values are illustrative assumptions, not calibrated on real default history.", None),
    ("- EL and stress are 1-year horizon; no correlation between borrowers in the EL / stress part (correlation enters only via the Basel formula).", None),
    ("- Basel capital uses the IRB corporate formula without SME size adjustment, for illustration only.", None),
]
for i, (txt, fnt) in enumerate(lines, start=2):
    c = rd.cell(row=i, column=2, value=txt)
    c.font = fnt or BLACK

# ============================== ASSUMPTIONS ==============================
a = wb.create_sheet("Assumptions")
a.sheet_view.showGridLines = False
for col, w in zip("ABCDE", [3, 26, 16, 16, 70]):
    a.column_dimensions[col].width = w
a["B2"] = "Assumptions"; a["B2"].font = TITLE

a["B4"] = "1. Internal rating master scale (1-year PD)"; a["B4"].font = SUB
header(a, 5, 2, ["Rating", "PD (1y)", "Quality"])
quality = ["Prime", "Very strong", "Strong", "Satisfactory", "Moderate", "Weak", "Very weak / watchlist"]
for i, (r, p) in enumerate(cm.PD_BY_RATING.items()):
    row = 6 + i
    cell(a, f"B{row}", r, BLUE)
    cell(a, f"C{row}", p, BLUE, PCT2)
    cell(a, f"D{row}", quality[i], BLUE)
a["E6"] = ("Illustrative scale. PDs roughly double-to-triple per notch, similar in shape to rating-agency "
           "long-run default rates. R1 set at 0.05% = Basel III corporate PD floor.")
a["E6"].alignment = Alignment(wrap_text=True, vertical="top"); a.merge_cells("E6:E9")

a["B14"] = "2. LGD by collateral type"; a["B14"].font = SUB
header(a, 15, 2, ["Collateral", "LGD"])
for i, (k, v) in enumerate(cm.LGD_BY_COLLATERAL.items()):
    row = 16 + i
    cell(a, f"B{row}", k, BLUE); cell(a, f"C{row}", v, BLUE, PCT1)
a["E16"] = ("Unsecured 45% = Basel foundation-IRB supervisory LGD for senior unsecured claims. "
            "Secured values are illustrative haircuts reflecting collateral quality.")
a["E16"].alignment = Alignment(wrap_text=True, vertical="top"); a.merge_cells("E16:E18")

a["B21"] = "3. Credit conversion factor (CCF) by product"; a["B21"].font = SUB
header(a, 22, 2, ["Product", "CCF"])
for i, (k, v) in enumerate(cm.CCF_BY_PRODUCT.items()):
    row = 23 + i
    cell(a, f"B{row}", k, BLUE); cell(a, f"C{row}", v, BLUE, PCT1)
a["E23"] = ("Share of the undrawn limit expected to be drawn before default. "
            "Illustrative: committed revolving lines are drawn heavily by distressed clients.")
a["E23"].alignment = Alignment(wrap_text=True, vertical="top"); a.merge_cells("E23:E25")

a["B27"] = "4. Stress scenarios"; a["B27"].font = SUB
header(a, 28, 2, ["Scenario", "PD multiplier", "LGD add-on"])
for i, (k, (m, l)) in enumerate(cm.SCENARIOS.items()):
    row = 29 + i
    cell(a, f"B{row}", k, BLUE); cell(a, f"C{row}", m, BLUE, MULT); cell(a, f"D{row}", l, BLUE, PCT1)
a["E29"] = ("Adverse ~ mild recession, Severe ~ deep recession (default rates x3, collateral values fall). "
            "Illustrative calibration.")
a["E29"].alignment = Alignment(wrap_text=True, vertical="top"); a.merge_cells("E29:E31")

cell(a, "B33", "Selected scenario", BLACK, bold=True)
cell(a, "C33", "Adverse", BLUE, fill=YELLOW)
dv = DataValidation(type="list", formula1="=$B$29:$B$31", allow_blank=False)
a.add_data_validation(dv); dv.add("C33")
a["C33"].comment = Comment("Choose Base, Adverse or Severe", "Model")
cell(a, "B34", "PD multiplier (selected)")
cell(a, "C34", "=INDEX($C$29:$C$31,MATCH($C$33,$B$29:$B$31,0))", BLACK, MULT)
cell(a, "B35", "LGD add-on (selected)")
cell(a, "C35", "=INDEX($D$29:$D$31,MATCH($C$33,$B$29:$B$31,0))", BLACK, PCT1)

a["B37"] = "5. Basel IRB parameters"; a["B37"].font = SUB
cell(a, "B38", "Confidence level"); cell(a, "C38", cm.CONFIDENCE, BLUE, "0.0%")
cell(a, "B39", "Minimum capital ratio"); cell(a, "C39", cm.CAPITAL_RATIO, BLUE, PCT1)
cell(a, "B40", "Maturity floor (yrs)"); cell(a, "C40", 1, BLUE, "0")
cell(a, "B41", "Maturity cap (yrs)"); cell(a, "C41", 5, BLUE, "0")
a["E38"] = "Basel II/III IRB: 99.9% one-year confidence; 8% of RWA minimum total capital; effective maturity bounded 1-5 years."
a["E38"].alignment = Alignment(wrap_text=True, vertical="top"); a.merge_cells("E38:E41")

PD_TAB = "Assumptions!$B$6:$B$12", "Assumptions!$C$6:$C$12"
LGD_TAB = "Assumptions!$B$16:$B$19", "Assumptions!$C$16:$C$19"
CCF_TAB = "Assumptions!$B$23:$B$25", "Assumptions!$C$23:$C$25"

# ============================== LOANS ==============================
L = wb.create_sheet("Loans")
cols = ["Loan ID", "Borrower", "Sector", "Region", "Product", "Rating", "Collateral",
        "Limit (PLN)", "Drawn (PLN)", "Maturity (yrs)",
        "Undrawn (PLN)", "CCF", "EAD (PLN)", "PD", "LGD", "EL (PLN)",
        "Stressed PD", "Stressed LGD", "Stressed EL (PLN)",
        "Asset correlation R", "Maturity adj. b", "Capital K (% EAD)", "RWA (PLN)", "Capital (PLN)", "Rank key (helper)"]
header(L, 1, 1, cols)
L.row_dimensions[1].height = 32
widths = [9, 14, 20, 14, 14, 8, 13, 14, 14, 10, 14, 8, 14, 8, 8, 12, 10, 10, 13, 11, 11, 11, 14, 13, 16]
for j, w in enumerate(widths, start=1):
    L.column_dimensions[L.cell(row=1, column=j).column_letter].width = w

for i, rec in enumerate(df.itertuples(index=False), start=FIRST):
    vals = list(rec)
    for j, v in enumerate(vals, start=1):
        c = L.cell(row=i, column=j, value=v)
        c.font = BLUE
        if j in (8, 9):
            c.number_format = PLN
    r = i
    f = {
        "K": f"=H{r}-I{r}",
        "L": f"=INDEX({CCF_TAB[1]},MATCH(E{r},{CCF_TAB[0]},0))",
        "M": f"=I{r}+L{r}*K{r}",
        "N": f"=INDEX({PD_TAB[1]},MATCH(F{r},{PD_TAB[0]},0))",
        "O": f"=INDEX({LGD_TAB[1]},MATCH(G{r},{LGD_TAB[0]},0))",
        "P": f"=N{r}*O{r}*M{r}",
        "Q": f"=MIN(N{r}*Assumptions!$C$34,1)",
        "R": f"=MIN(O{r}+Assumptions!$C$35,1)",
        "S": f"=Q{r}*R{r}*M{r}",
        "T": f"=0.12*(1-EXP(-50*N{r}))/(1-EXP(-50))+0.24*(1-(1-EXP(-50*N{r}))/(1-EXP(-50)))",
        "U": f"=(0.11852-0.05478*LN(N{r}))^2",
        "V": (f"=(O{r}*NORMSDIST((NORMSINV(N{r})+SQRT(T{r})*NORMSINV(Assumptions!$C$38))/SQRT(1-T{r}))"
              f"-N{r}*O{r})*(1+(MIN(MAX(J{r},Assumptions!$C$40),Assumptions!$C$41)-2.5)*U{r})/(1-1.5*U{r})"),
        "W": f"=V{r}*12.5*M{r}",
        "X": f"=W{r}*Assumptions!$C$39",
        "Y": f"=M{r}+ROW()/1000000",
    }
    fmts = {"K": PLN, "L": PCT1, "M": PLN, "N": PCT2, "O": PCT1, "P": PLN, "Q": PCT2, "R": PCT1,
            "S": PLN, "T": PCT1, "U": "0.0000", "V": PCT2, "W": PLN, "X": PLN, "Y": "#,##0.000000"}
    for col, formula in f.items():
        c = L[f"{col}{r}"]
        c.value = formula
        c.number_format = fmts[col]
        c.font = GREEN if col in ("L", "N", "O", "Q", "R") else BLACK

# totals row
TR = LAST + 2
L[f"A{TR}"] = "TOTAL"; L[f"A{TR}"].font = BOLD
for col in "HIKMPSWX":
    c = L[f"{col}{TR}"]
    c.value = f"=SUM({col}{FIRST}:{col}{LAST})"
    c.font = BOLD; c.number_format = PLN
L.freeze_panes = "C2"
L.auto_filter.ref = f"A1:Y{LAST}"
L.conditional_formatting.add(f"N{FIRST}:N{LAST}",
                             ColorScaleRule(start_type="min", start_color="C6EFCE",
                                            mid_type="percentile", mid_value=50, mid_color="FFEB9C",
                                            end_type="max", end_color="FFC7CE"))
L["N1"].comment = Comment("Looked up from the rating master scale (Assumptions)", "Model")
L["M1"].comment = Comment("EAD = Drawn + CCF x Undrawn", "Model")
L["P1"].comment = Comment("Expected loss = PD x LGD x EAD", "Model")
L["Y1"].comment = Comment("Helper: EAD plus a tiny row-based tie-breaker so the Top-10 lookup never picks the same loan twice", "Model")
L["V1"].comment = Comment("Basel IRB corporate formula: K = [LGD x N((G(PD)+sqrt(R) G(0.999))/sqrt(1-R)) - PD x LGD] x maturity adjustment", "Model")


def rng_(col):
    return f"Loans!${col}${FIRST}:${col}${LAST}"


# ============================== SUMMARY ==============================
s = wb.create_sheet("Summary")
s.sheet_view.showGridLines = False
for col, w in zip("ABCDEFGHI", [3, 38, 16, 14, 16, 12, 14, 12, 14]):
    s.column_dimensions[col].width = w
s["B2"] = "Portfolio Summary"; s["B2"].font = TITLE
s["B3"] = "All figures in PLN unless stated. Base case unless marked 'stressed'."
s["B3"].font = Font(name=F, italic=True, color="808080")

header(s, 5, 2, ["Key metric", "Value"])
kpis = [
    ("Number of loans", f"=COUNTA({rng_('A')})", "0"),
    ("Total limits", f"=SUM({rng_('H')})", PLN),
    ("Total drawn", f"=SUM({rng_('I')})", PLN),
    ("Exposure at default (EAD)", f"=SUM({rng_('M')})", PLN),
    ("Expected loss (EL), 1 year", f"=SUM({rng_('P')})", PLN),
    ("EL as % of EAD", "=IF(C9=0,0,C10/C9)", PCT2),
    ("EAD-weighted average PD", f"=SUMPRODUCT({rng_('N')},{rng_('M')})/C9", PCT2),
    ("EAD-weighted average LGD", f"=SUMPRODUCT({rng_('O')},{rng_('M')})/C9", PCT1),
    ("Risk-weighted assets (RWA)", f"=SUM({rng_('W')})", PLN),
    ("RWA density (RWA / EAD)", "=IF(C9=0,0,C14/C9)", PCT1),
    ("Minimum capital requirement (8% RWA)", f"=SUM({rng_('X')})", PLN),
    ("Stressed EL (selected scenario)", f"=SUM({rng_('S')})", PLN),
    ("Selected scenario", "=Assumptions!C33", None),
    ("Top-10 borrowers, % of EAD", "=SUM(D52:D61)", PCT1),
    ("Sector concentration (HHI)", "=I47", "0.000"),
]
for i, (lab, frm, fmt) in enumerate(kpis, start=6):
    cell(s, f"B{i}", lab)
    cc = cell(s, f"C{i}", frm, GREEN if "Assumptions" in frm else BLACK, fmt)
    if lab.startswith("Expected loss") or lab.startswith("Minimum capital"):
        s[f"B{i}"].font = BOLD; cc.font = BOLD
s["B21"] = "HHI: sum of squared sector shares. <0.15 diversified, 0.15-0.25 moderate, >0.25 concentrated."
s["B21"].font = Font(name=F, italic=True, size=9, color="808080")

# by rating
s["B23"] = "Breakdown by rating grade"; s["B23"].font = SUB
header(s, 24, 2, ["Rating", "# loans", "PD", "EAD", "% of EAD", "EL", "EL % EAD", "Capital"])
for i, r_ in enumerate(cm.PD_BY_RATING, start=25):
    cell(s, f"B{i}", r_)
    cell(s, f"C{i}", f"=COUNTIF({rng_('F')},B{i})", BLACK, "0")
    cell(s, f"D{i}", f"=INDEX({PD_TAB[1]},MATCH(B{i},{PD_TAB[0]},0))", GREEN, PCT2)
    cell(s, f"E{i}", f"=SUMIFS({rng_('M')},{rng_('F')},B{i})", BLACK, PLN)
    cell(s, f"F{i}", f"=IF($C$9=0,0,E{i}/$C$9)", BLACK, PCT1)
    cell(s, f"G{i}", f"=SUMIFS({rng_('P')},{rng_('F')},B{i})", BLACK, PLN)
    cell(s, f"H{i}", f"=IF(E{i}=0,0,G{i}/E{i})", BLACK, PCT2)
    cell(s, f"I{i}", f"=SUMIFS({rng_('X')},{rng_('F')},B{i})", BLACK, PLN)
cell(s, "B32", "Total", bold=True)
for col, fmt in zip("CEFGI", ["0", PLN, PCT1, PLN, PLN]):
    cell(s, f"{col}32", f"=SUM({col}25:{col}31)", BLACK, fmt, bold=True)
cell(s, "H32", "=IF(E32=0,0,G32/E32)", BLACK, PCT2, bold=True)

# by sector
sectors = sorted(df["Sector"].unique())
s["B36"] = "Breakdown by sector"; s["B36"].font = SUB
header(s, 37, 2, ["Sector", "# loans", "Avg PD", "EAD", "% of EAD", "EL", "EL % EAD", "Share^2 (HHI)"])
for i, sec in enumerate(sectors, start=38):
    cell(s, f"B{i}", sec)
    cell(s, f"C{i}", f"=COUNTIF({rng_('C')},B{i})", BLACK, "0")
    cell(s, f"D{i}", f"=IF(E{i}=0,0,SUMPRODUCT(({rng_('C')}=B{i})*{rng_('N')}*{rng_('M')})/E{i})", BLACK, PCT2)
    cell(s, f"E{i}", f"=SUMIFS({rng_('M')},{rng_('C')},B{i})", BLACK, PLN)
    cell(s, f"F{i}", f"=IF($C$9=0,0,E{i}/$C$9)", BLACK, PCT1)
    cell(s, f"G{i}", f"=SUMIFS({rng_('P')},{rng_('C')},B{i})", BLACK, PLN)
    cell(s, f"H{i}", f"=IF(E{i}=0,0,G{i}/E{i})", BLACK, PCT2)
    cell(s, f"I{i}", f"=F{i}^2", BLACK, "0.000")
last_sec = 37 + len(sectors)
assert last_sec == 46
cell(s, "B47", "Total", bold=True)
for col, fmt in zip("CEFGI", ["0", PLN, PCT1, PLN, "0.000"]):
    cell(s, f"{col}47", f"=SUM({col}38:{col}46)", BLACK, fmt, bold=True)
cell(s, "H47", "=IF(E47=0,0,G47/E47)", BLACK, PCT2, bold=True)

# top 10
s["B50"] = "Top-10 largest exposures (single-name concentration)"; s["B50"].font = SUB
header(s, 51, 2, ["Loan ID", "EAD", "% of EAD", "Borrower", "Sector", "Rating", "EL"])
for k in range(1, 11):
    i = 51 + k
    m = f"MATCH(LARGE({rng_('Y')},{k}),{rng_('Y')},0)"
    cell(s, f"C{i}", f"=INDEX({rng_('M')},{m})", GREEN, PLN)
    cell(s, f"B{i}", f"=INDEX({rng_('A')},{m})", GREEN)
    cell(s, f"D{i}", f"=IF($C$9=0,0,C{i}/$C$9)", BLACK, PCT1)
    cell(s, f"E{i}", f"=INDEX({rng_('B')},{m})", GREEN)
    cell(s, f"F{i}", f"=INDEX({rng_('C')},{m})", GREEN)
    cell(s, f"G{i}", f"=INDEX({rng_('F')},{m})", GREEN)
    cell(s, f"H{i}", f"=INDEX({rng_('P')},{m})", GREEN, PLN)

# charts
ch = BarChart(); ch.type = "col"; ch.title = "EAD and EL by rating (PLN)"
ch.add_data(Reference(s, min_col=5, min_row=24, max_row=31), titles_from_data=True)
ch.set_categories(Reference(s, min_col=2, min_row=25, max_row=31))
ch.y_axis.title = "EAD (PLN)"; ch.y_axis.numFmt = "#,##0"
ch.height, ch.width = 7.5, 15
ln = LineChart(); ln.add_data(Reference(s, min_col=7, min_row=24, max_row=31), titles_from_data=True)
ln.y_axis.axId = 200; ln.y_axis.title = "EL (PLN)"; ln.y_axis.crosses = "max"; ln.y_axis.numFmt = "#,##0"
ln.y_axis.delete = False
ch += ln
ch.roundedCorners = False
ch.legend.position = "b"; ch.legend.overlay = False
ch.x_axis.delete = False; ch.y_axis.delete = False
s.add_chart(ch, "K5")

ch3 = BarChart(); ch3.type = "bar"; ch3.title = "EAD by sector (PLN)"
ch3.add_data(Reference(s, min_col=5, min_row=37, max_row=46), titles_from_data=True)
ch3.set_categories(Reference(s, min_col=2, min_row=38, max_row=46))
ch3.legend = None; ch3.roundedCorners = False
ch3.x_axis.delete = False; ch3.y_axis.delete = False; ch3.y_axis.numFmt = "#,##0"
ch3.height, ch3.width = 9.5, 15
s.add_chart(ch3, "K23")

# ============================== STRESS TEST ==============================
st = wb.create_sheet("Stress Test")
st.sheet_view.showGridLines = False
for col, w in zip("ABCDEFGHI", [3, 18, 14, 14, 16, 12, 16, 16, 14]):
    st.column_dimensions[col].width = w
st["B2"] = "Stress Test"; st["B2"].font = TITLE
st["B3"] = "Expected loss under each scenario: Stressed EL = (PD x multiplier) x (LGD + add-on) x EAD"
st["B3"].font = Font(name=F, italic=True, color="808080")

header(st, 5, 2, ["Scenario", "PD multiplier", "LGD add-on", "Expected loss", "EL % EAD",
                  "Change vs Base", "EL / capital req."])
for i in range(3):
    r = 6 + i
    ar = 29 + i
    cell(st, f"B{r}", f"=Assumptions!B{ar}", GREEN)
    cell(st, f"C{r}", f"=Assumptions!C{ar}", GREEN, MULT)
    cell(st, f"D{r}", f"=Assumptions!D{ar}", GREEN, PCT1)
    cell(st, f"E{r}", f"=SUMPRODUCT({rng_('N')}*C{r}*({rng_('O')}+D{r})*{rng_('M')})", BLACK, PLN)
    cell(st, f"F{r}", f"=IF(Summary!$C$9=0,0,E{r}/Summary!$C$9)", BLACK, PCT2)
    cell(st, f"G{r}", f"=IF($E$6=0,0,E{r}/$E$6-1)", BLACK, PCT1)
    cell(st, f"H{r}", f"=IF(Summary!$C$16=0,0,E{r}/Summary!$C$16)", BLACK, PCT1)
st["B10"] = ("Note: stressed PD and LGD caps of 100% are not binding here (max PD 15% x 3 = 45%), "
             "so the SUMPRODUCT needs no MIN. 'EL / capital req.' shows how much of the regulatory capital "
             "one year of stressed losses would consume.")
st["B10"].font = Font(name=F, italic=True, size=9, color="808080")
st["B10"].alignment = Alignment(wrap_text=True, vertical="top"); st.merge_cells("B10:H11")
st.row_dimensions[10].height = 30

st["B13"] = "Expected loss by rating grade and scenario (PLN)"; st["B13"].font = SUB
header(st, 14, 2, ["Rating", "EAD", "Base", "Adverse", "Severe", "Severe / Base"])
for i, r_ in enumerate(cm.PD_BY_RATING, start=15):
    cell(st, f"B{i}", r_)
    cell(st, f"C{i}", f"=SUMIFS({rng_('M')},{rng_('F')},B{i})", BLACK, PLN)
    for col, sr in zip("DEF", (6, 7, 8)):
        cell(st, f"{col}{i}",
             f"=SUMPRODUCT(({rng_('F')}=$B{i})*{rng_('N')}*$C${sr}*({rng_('O')}+$D${sr})*{rng_('M')})",
             BLACK, PLN)
    cell(st, f"G{i}", f"=IF(D{i}=0,0,F{i}/D{i})", BLACK, MULT)
cell(st, "B22", "Total", bold=True)
for col in "CDEF":
    cell(st, f"{col}22", f"=SUM({col}15:{col}21)", BLACK, PLN, bold=True)
cell(st, "G22", "=IF(D22=0,0,F22/D22)", BLACK, MULT, bold=True)

sc = BarChart(); sc.type = "col"; sc.title = "Expected loss by scenario (PLN)"
sc.add_data(Reference(st, min_col=5, min_row=5, max_row=8), titles_from_data=True)
sc.set_categories(Reference(st, min_col=2, min_row=6, max_row=8))
sc.legend = None; sc.roundedCorners = False
sc.x_axis.delete = False; sc.y_axis.delete = False; sc.y_axis.numFmt = "#,##0"
sc.height, sc.width = 7.5, 13
st.add_chart(sc, "J5")

# global font for any cell left default
for ws in wb.worksheets:
    for row in ws.iter_rows():
        for c in row:
            if c.value is not None and (c.font is None or c.font.name != F):
                c.font = Font(name=F, bold=c.font.bold, color=c.font.color, size=c.font.size,
                              italic=c.font.italic)

wb.active = wb.sheetnames.index("Summary")
out = ROOT / "Credit_Risk_Loan_Portfolio.xlsx"
wb.save(out)
print("saved", out)
