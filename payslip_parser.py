"""Extract structured data from Xero payslip PDFs using pdfplumber + Claude API."""

import json
from pathlib import Path

import anthropic
import pdfplumber


def extract_text_from_pdf(pdf_path: Path) -> str:
    """Extract all text from a PDF file."""
    with pdfplumber.open(pdf_path) as pdf:
        pages = [page.extract_text() or "" for page in pdf.pages]
    return "\n".join(pages)


def parse_payslip_with_claude(api_key: str, pdf_text: str) -> dict:
    """
    Use Claude API to extract structured payslip data from raw PDF text.
    Returns a dict with standardised fields.
    """
    client = anthropic.Anthropic(api_key=api_key)

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        messages=[
            {
                "role": "user",
                "content": f"""Extract the following fields from this Australian payslip text.
Return ONLY a JSON object with these exact keys (use null if a field is not found):

- pay_period_start: (YYYY-MM-DD)
- pay_period_end: (YYYY-MM-DD)
- payment_date: (YYYY-MM-DD)
- employee_name: (string)
- employer_name: (string)
- gross_earnings: (number, total gross pay before deductions)
- tax_withheld: (number, PAYG tax withheld, always positive)
- superannuation: (number, employer super contribution)
- net_pay: (number, take-home pay)
- hours_worked: (number or null)
- overtime_hours: (number or null)

Payslip text:
{pdf_text}""",
            }
        ],
    )

    text = response.content[0].text
    # Extract JSON from the response (handle markdown code blocks)
    if "```" in text:
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
        text = text.strip()

    return json.loads(text)


def parse_payslip(api_key: str, pdf_path: Path) -> dict:
    """Full pipeline: PDF -> text -> structured data."""
    print(f"  Parsing: {pdf_path.name}")
    text = extract_text_from_pdf(pdf_path)
    if not text.strip():
        raise ValueError(f"No text extracted from {pdf_path.name} — may be a scanned image")
    data = parse_payslip_with_claude(api_key, text)
    data["source_file"] = pdf_path.name
    return data
