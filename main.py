#!/usr/bin/env python3
"""Tax automation CLI — fetch payslips from Outlook, parse, store, and calculate tax."""

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")


def cmd_fetch(args):
    """Fetch payslip emails and download PDF attachments."""
    from email_fetcher import fetch_payslip_emails, download_attachments

    client_id = os.environ.get("OUTLOOK_CLIENT_ID")
    sender = os.environ.get("PAYSLIP_SENDER", "noreply@xero.com")

    if not client_id:
        print("Error: Set OUTLOOK_CLIENT_ID in your .env file.")
        print("See .env.example for setup instructions.")
        sys.exit(1)

    print("Searching Outlook for payslip emails...")
    messages = fetch_payslip_emails(client_id, sender)

    if not messages:
        print("No payslip emails found.")
        return

    print("Downloading PDF attachments...")
    downloaded = download_attachments(client_id, messages)
    print(f"Done. {len(downloaded)} PDF(s) in ./payslips/")


def cmd_parse(args):
    """Parse downloaded payslip PDFs and store to CSV."""
    from payslip_parser import parse_payslip
    from csv_storage import append_record, get_existing_source_files

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("Error: Set ANTHROPIC_API_KEY in your .env file.")
        sys.exit(1)

    payslips_dir = Path(__file__).parent / "payslips"
    if not payslips_dir.exists():
        print("No payslips/ directory. Run 'fetch' first.")
        sys.exit(1)

    pdfs = sorted(payslips_dir.glob("*.pdf"))
    if not pdfs:
        print("No PDF files found in payslips/.")
        return

    existing = get_existing_source_files()
    new_pdfs = [p for p in pdfs if p.name not in existing]

    if not new_pdfs:
        print(f"All {len(pdfs)} payslips already parsed. Nothing new to process.")
        return

    print(f"Parsing {len(new_pdfs)} new payslip(s) (skipping {len(pdfs) - len(new_pdfs)} already processed)...")

    for pdf_path in new_pdfs:
        try:
            record = parse_payslip(api_key, pdf_path)
            append_record(record)
            print(f"    Saved: {record.get('pay_period_start', '?')} to {record.get('pay_period_end', '?')}")
        except Exception as e:
            print(f"    Error parsing {pdf_path.name}: {e}")

    print("Done. Data saved to payslip_data.csv")


def cmd_calculate(args):
    """Calculate and display tax summary."""
    from tax_calculator import calculate_tax_summary, print_tax_summary

    summary = calculate_tax_summary()
    print_tax_summary(summary)


def cmd_run(args):
    """Run full pipeline: fetch -> parse -> calculate."""
    cmd_fetch(args)
    cmd_parse(args)
    cmd_calculate(args)


def main():
    parser = argparse.ArgumentParser(description="Australian Tax Automation — FY 2025-26")
    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    subparsers.add_parser("fetch", help="Fetch payslip emails from Outlook")
    subparsers.add_parser("parse", help="Parse downloaded payslip PDFs to CSV")
    subparsers.add_parser("calculate", help="Calculate tax summary from CSV")
    subparsers.add_parser("run", help="Run full pipeline (fetch + parse + calculate)")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    commands = {
        "fetch": cmd_fetch,
        "parse": cmd_parse,
        "calculate": cmd_calculate,
        "run": cmd_run,
    }
    commands[args.command](args)


if __name__ == "__main__":
    main()
