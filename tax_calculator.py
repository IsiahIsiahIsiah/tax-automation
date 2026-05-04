"""Australian tax calculations for FY 2025-26."""

from csv_storage import load_existing_records, DEFAULT_CSV_PATH
from pathlib import Path

# ATO individual income tax rates FY 2025-26
# https://www.ato.gov.au/tax-rates-and-codes/tax-rates-australian-residents
TAX_BRACKETS = [
    (18_200, 0.0),       # 0 – $18,200: Nil
    (45_000, 0.16),      # $18,201 – $45,000: 16c per $1 over $18,200
    (135_000, 0.30),     # $45,001 – $135,000: 30c per $1 over $45,000
    (190_000, 0.37),     # $135,001 – $190,000: 37c per $1 over $135,000
    (float("inf"), 0.45) # $190,001+: 45c per $1 over $190,000
]

MEDICARE_LEVY_RATE = 0.02


def calculate_income_tax(taxable_income: float) -> float:
    """Calculate income tax based on ATO FY2025-26 brackets."""
    tax = 0.0
    prev_threshold = 0

    for threshold, rate in TAX_BRACKETS:
        if taxable_income <= prev_threshold:
            break
        taxable_in_bracket = min(taxable_income, threshold) - prev_threshold
        tax += taxable_in_bracket * rate
        prev_threshold = threshold

    return round(tax, 2)


def calculate_medicare_levy(taxable_income: float) -> float:
    """Calculate Medicare levy at 2% of taxable income."""
    # Simplified — doesn't account for low-income thresholds or exemptions
    return round(taxable_income * MEDICARE_LEVY_RATE, 2)


def calculate_tax_summary(csv_path: Path = DEFAULT_CSV_PATH) -> dict:
    """
    Read payslip CSV and calculate full tax summary for the FY.
    Returns a summary dict.
    """
    records = load_existing_records(csv_path)

    if not records:
        return {"error": "No payslip records found."}

    total_gross = 0.0
    total_tax_withheld = 0.0
    total_super = 0.0
    total_net = 0.0
    pay_count = 0

    for r in records:
        total_gross += float(r.get("gross_earnings") or 0)
        total_tax_withheld += float(r.get("tax_withheld") or 0)
        total_super += float(r.get("superannuation") or 0)
        total_net += float(r.get("net_pay") or 0)
        pay_count += 1

    income_tax = calculate_income_tax(total_gross)
    medicare = calculate_medicare_levy(total_gross)
    total_tax_liability = round(income_tax + medicare, 2)
    difference = round(total_tax_withheld - total_tax_liability, 2)

    return {
        "financial_year": "2025-26",
        "pay_periods": pay_count,
        "total_gross_income": round(total_gross, 2),
        "total_tax_withheld": round(total_tax_withheld, 2),
        "total_superannuation": round(total_super, 2),
        "total_net_pay": round(total_net, 2),
        "calculated_income_tax": income_tax,
        "medicare_levy": medicare,
        "total_tax_liability": total_tax_liability,
        "difference": difference,
        "outcome": "REFUND" if difference > 0 else "OWING" if difference < 0 else "EVEN",
    }


def print_tax_summary(summary: dict):
    """Pretty-print the tax summary."""
    if "error" in summary:
        print(f"\n  {summary['error']}")
        return

    print(f"""
  ╔══════════════════════════════════════════════════╗
  ║       Australian Tax Summary FY {summary['financial_year']}        ║
  ╠══════════════════════════════════════════════════╣
  ║  Pay periods processed:  {summary['pay_periods']:>22}  ║
  ║                                                  ║
  ║  Total Gross Income:     ${summary['total_gross_income']:>20,.2f}  ║
  ║  Total Tax Withheld:     ${summary['total_tax_withheld']:>20,.2f}  ║
  ║  Total Superannuation:   ${summary['total_superannuation']:>20,.2f}  ║
  ║  Total Net Pay:          ${summary['total_net_pay']:>20,.2f}  ║
  ║                                                  ║
  ║  ── Tax Calculation ──                           ║
  ║  Income Tax (brackets):  ${summary['calculated_income_tax']:>20,.2f}  ║
  ║  Medicare Levy (2%):     ${summary['medicare_levy']:>20,.2f}  ║
  ║  Total Tax Liability:    ${summary['total_tax_liability']:>20,.2f}  ║
  ║                                                  ║
  ║  Withheld − Liability:   ${summary['difference']:>20,.2f}  ║
  ║  Outcome:                {summary['outcome']:>22}  ║
  ╚══════════════════════════════════════════════════╝
""")
