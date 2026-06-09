import streamlit as st

st.set_page_config(
    page_title="Income Tax Calculator",
    page_icon="🧾",
    layout="centered",
)

# ── Custom CSS ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

.stApp { background: #F7F8FA; }

/* Hero banner */
.hero {
    background: linear-gradient(135deg, #1A1F36 0%, #2D3561 100%);
    border-radius: 16px;
    padding: 32px 36px;
    margin-bottom: 28px;
    color: white;
}
.hero h1 { font-size: 2rem; font-weight: 700; margin: 0 0 6px 0; letter-spacing: -0.5px; }
.hero p  { font-size: 0.95rem; opacity: 0.7; margin: 0; }

/* Card */
.card {
    background: white;
    border-radius: 14px;
    padding: 24px 28px;
    margin-bottom: 20px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06);
}
.card-title {
    font-size: 0.75rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 1.2px;
    color: #9096A8;
    margin-bottom: 16px;
}

/* Result pill */
.result-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 0;
    border-bottom: 1px solid #F0F2F5;
    font-size: 0.92rem;
    color: #3A3F52;
}
.result-row:last-child { border-bottom: none; }
.result-row .val { font-weight: 600; color: #1A1F36; }

/* Big tax number */
.tax-big {
    background: linear-gradient(135deg, #1A1F36 0%, #2D3561 100%);
    border-radius: 14px;
    padding: 28px;
    text-align: center;
    color: white;
    margin-bottom: 20px;
}
.tax-big .label { font-size: 0.8rem; opacity: 0.65; text-transform: uppercase; letter-spacing: 1px; }
.tax-big .amount { font-size: 2.6rem; font-weight: 700; letter-spacing: -1px; margin: 6px 0 2px; }
.tax-big .eff  { font-size: 0.9rem; opacity: 0.75; }

/* Slab table */
.slab-table { width: 100%; border-collapse: collapse; font-size: 0.88rem; }
.slab-table th {
    text-align: left;
    color: #9096A8;
    font-weight: 600;
    font-size: 0.75rem;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    padding: 8px 4px;
    border-bottom: 2px solid #F0F2F5;
}
.slab-table td { padding: 9px 4px; border-bottom: 1px solid #F7F8FA; color: #3A3F52; }
.slab-table tr:last-child td { border-bottom: none; }
.slab-table .active-row td { background: #EEF2FF; color: #1A1F36; font-weight: 500; border-radius: 4px; }
.slab-table .tax-col { text-align: right; font-weight: 600; color: #2D3561; }

/* Disclaimer */
.disclaimer {
    font-size: 0.78rem;
    color: #9096A8;
    text-align: center;
    margin-top: 12px;
}
</style>
""", unsafe_allow_html=True)


# ── Tax logic ────────────────────────────────────────────────────────────────

NEW_SLABS = [
    (0,        300_000,  0.00),
    (300_001,  700_000,  0.05),
    (700_001, 1_000_000, 0.10),
    (1_000_001,1_200_000,0.15),
    (1_200_001,1_500_000,0.20),
    (1_500_001, float("inf"), 0.30),
]

OLD_SLABS = [
    (0,       250_000, 0.00),
    (250_001, 500_000, 0.05),
    (500_001,1_000_000,0.20),
    (1_000_001,float("inf"),0.30),
]

SURCHARGE_RATES = [
    (5_000_000,  10_000_000, 0.10),
    (10_000_000, 20_000_000, 0.15),
    (20_000_000, 50_000_000, 0.25),
    (50_000_000, float("inf"), 0.37),
]

def compute_slab_tax(income, slabs):
    tax = 0.0
    breakdown = []
    for lo, hi, rate in slabs:
        if income <= lo - 1:
            breakdown.append((lo, hi, rate, 0.0))
            continue
        taxable = min(income, hi) - (lo - 1)
        if taxable <= 0:
            taxable = 0
        t = taxable * rate
        breakdown.append((lo, hi, rate, t))
        tax += t
    return tax, breakdown


def compute_surcharge(income, base_tax):
    surcharge = 0.0
    for lo, hi, rate in SURCHARGE_RATES:
        if income > lo:
            potential = base_tax * rate
            # marginal relief
            excess = income - lo
            surcharge = min(potential, excess * 0.70)
        else:
            break
    return surcharge


def compute_total_tax(income, regime):
    slabs = NEW_SLABS if regime == "New" else OLD_SLABS
    base_tax, breakdown = compute_slab_tax(income, slabs)

    # Rebate u/s 87A
    if regime == "New" and income <= 700_000:
        base_tax = 0.0
    elif regime == "Old" and income <= 500_000:
        base_tax = 0.0

    surcharge = compute_surcharge(income, base_tax)
    tax_plus_surcharge = base_tax + surcharge
    health_edu_cess = tax_plus_surcharge * 0.04
    total = tax_plus_surcharge + health_edu_cess

    return {
        "base_tax": base_tax,
        "surcharge": surcharge,
        "cess": health_edu_cess,
        "total": total,
        "breakdown": breakdown,
    }


def fmt(n):
    """Format as Indian number system with ₹ prefix."""
    if n == float("inf"):
        return "∞"
    if n >= 1_00_00_000:
        return f"₹{n/1_00_00_000:.2f} Cr"
    if n >= 1_00_000:
        return f"₹{n/1_00_000:.2f} L"
    return f"₹{n:,.0f}"


# ── UI ───────────────────────────────────────────────────────────────────────

st.markdown("""
<div class="hero">
  <h1>🧾 Income Tax Calculator</h1>
  <p>India &nbsp;·&nbsp; FY 2025-26 (AY 2026-27) &nbsp;·&nbsp; For Individual Taxpayers</p>
</div>
""", unsafe_allow_html=True)

# ── Inputs ───────────────────────────────────────────────────────────────────
with st.container():
    st.markdown('<div class="card"><div class="card-title">Your Details</div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        regime = st.radio("Tax Regime", ["New", "Old"], horizontal=True)
    with col2:
        age = st.selectbox("Age Group", ["< 60 yrs", "60–80 yrs (Senior)", "> 80 yrs (Super Senior)"])

    gross_salary = st.number_input(
        "Gross Annual Income (₹)",
        min_value=0, max_value=100_000_000, step=10_000, value=1_200_000,
        help="Include salary, freelance, rental, and other income",
    )

    if regime == "Old":
        st.markdown("**Deductions (Old Regime)**")
        c1, c2, c3 = st.columns(3)
        with c1:
            sec80c = st.number_input("80C (EPF, PPF, LIC…)", 0, 150_000, 0, step=5_000)
        with c2:
            nps    = st.number_input("80CCD(1B) – NPS", 0, 50_000, 0, step=5_000)
        with c3:
            hra    = st.number_input("HRA Exempt", 0, 5_000_000, 0, step=5_000)
        c4, c5 = st.columns(2)
        with c4:
            med80d = st.number_input("80D – Health Insurance", 0, 100_000, 0, step=5_000)
        with c5:
            other  = st.number_input("Other Deductions", 0, 5_000_000, 0, step=5_000)

        std_deduction = 50_000
        total_deductions = std_deduction + sec80c + nps + hra + med80d + other
        taxable_income = max(0, gross_salary - total_deductions)
    else:
        std_deduction = 75_000  # New regime std deduction FY25-26
        taxable_income = max(0, gross_salary - std_deduction)
        total_deductions = std_deduction

    st.markdown('</div>', unsafe_allow_html=True)

# ── Compute ───────────────────────────────────────────────────────────────────
result = compute_total_tax(taxable_income, regime)
total_tax = result["total"]
eff_rate  = (total_tax / gross_salary * 100) if gross_salary > 0 else 0
monthly_takehome = (gross_salary - total_tax) / 12

# ── Results ───────────────────────────────────────────────────────────────────
st.markdown(f"""
<div class="tax-big">
  <div class="label">Total Tax Payable</div>
  <div class="amount">{fmt(total_tax)}</div>
  <div class="eff">Effective rate &nbsp;·&nbsp; {eff_rate:.2f}%</div>
</div>
""", unsafe_allow_html=True)

# Summary row
st.markdown('<div class="card"><div class="card-title">Tax Breakdown</div>', unsafe_allow_html=True)

rows = [
    ("Gross Income",         fmt(gross_salary)),
    ("Standard Deduction",   fmt(std_deduction)),
    ("Other Deductions",     fmt(total_deductions - std_deduction) if regime == "Old" else "—"),
    ("Taxable Income",       fmt(taxable_income)),
    ("Income Tax (slabs)",   fmt(result["base_tax"])),
    ("Surcharge",            fmt(result["surcharge"])),
    ("Health & Education Cess (4%)", fmt(result["cess"])),
    ("Total Tax",            fmt(total_tax)),
    ("Monthly Take-Home",    fmt(monthly_takehome)),
]
html = ""
for label, val in rows:
    bold = "font-weight:700;font-size:1.02rem;" if label in ("Total Tax", "Monthly Take-Home") else ""
    accent = "color:#2D3561;" if label in ("Total Tax", "Monthly Take-Home") else ""
    html += f'<div class="result-row"><span>{label}</span><span class="val" style="{bold}{accent}">{val}</span></div>'

st.markdown(html, unsafe_allow_html=True)
st.markdown('</div>', unsafe_allow_html=True)

# Slab breakdown
st.markdown('<div class="card"><div class="card-title">Slab-wise Calculation</div>', unsafe_allow_html=True)

slabs_html = """
<table class="slab-table">
  <thead><tr>
    <th>Income Range</th><th>Rate</th><th>Taxable in Slab</th><th class="tax-col">Tax</th>
  </tr></thead><tbody>
"""
for lo, hi, rate, t in result["breakdown"]:
    hi_str = "Above " + fmt(lo) if hi == float("inf") else fmt(hi)
    taxable_in_slab = min(taxable_income, hi) - (lo - 1) if taxable_income > lo - 1 else 0
    taxable_in_slab = max(0, taxable_in_slab)
    active = "active-row" if t > 0 else ""
    slabs_html += f"""
    <tr class="{active}">
      <td>{fmt(lo)} – {hi_str}</td>
      <td>{int(rate*100)}%</td>
      <td>{fmt(taxable_in_slab)}</td>
      <td class="tax-col">{fmt(t)}</td>
    </tr>"""

slabs_html += "</tbody></table>"
st.markdown(slabs_html, unsafe_allow_html=True)
st.markdown('</div>', unsafe_allow_html=True)

# Regime comparison toggle
with st.expander("📊 Compare New vs Old Regime"):
    other_regime = "Old" if regime == "New" else "New"
    if other_regime == "Old":
        other_taxable = max(0, gross_salary - 50_000)
    else:
        other_taxable = max(0, gross_salary - 75_000)

    other_result = compute_total_tax(other_taxable, other_regime)
    diff = total_tax - other_result["total"]
    winner = regime if diff < 0 else other_regime

    col_a, col_b = st.columns(2)
    with col_a:
        st.metric(f"{regime} Regime (current)", fmt(total_tax), delta=None)
    with col_b:
        st.metric(f"{other_regime} Regime", fmt(other_result["total"]),
                  delta=f"{'−' if diff > 0 else '+'}{fmt(abs(diff))} vs yours",
                  delta_color="inverse")

    if abs(diff) < 1:
        st.info("Both regimes give identical tax for your inputs.")
    else:
        st.success(f"✅ **{winner} Regime** saves you **{fmt(abs(diff))}** in tax.")

st.markdown("""
<p class="disclaimer">
Calculated per Finance Act 2025 · Includes 4% Health & Education Cess ·
Rebate u/s 87A applied where applicable · For general guidance only — consult a CA for filing.
</p>
""", unsafe_allow_html=True)
