# Australian Tax Automation — FY 2025-26

Automates the process of fetching payslip PDFs from Outlook, extracting data, and calculating your estimated Australian tax position.

## How It Works

1. **Fetch** — Connects to your personal Outlook account via Microsoft Graph API, searches for emails with payslip PDF attachments from Xero, and downloads them locally.
2. **Parse** — Extracts text from each PDF using `pdfplumber`, then sends it to the Claude API to pull out structured fields (gross pay, tax withheld, super, net pay, etc.). Results are saved to a CSV file.
3. **Calculate** — Reads the CSV, totals your income and tax withheld for the year, applies ATO FY2025-26 tax brackets and Medicare levy, and tells you whether you're expecting a refund or owe money.

## Prerequisites

- Python 3.10+
- A personal Outlook.com / Hotmail account
- An Anthropic API key
- A Microsoft Azure app registration (free)

## Setup

### 1. Clone and install dependencies

```bash
cd ~/projects/tax-automation
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Register a Microsoft Azure app

This is needed so the tool can read your Outlook emails.

1. Go to the [Azure App Registrations](https://portal.azure.com/#blade/Microsoft_AAD_RegisteredApps/ApplicationsListBlade) page and sign in with your Microsoft account.
2. Click **New registration**.
3. Set the name to something like `Tax Automation`.
4. Under **Supported account types**, select **Personal Microsoft accounts only**.
5. Under **Redirect URI**, select **Mobile and desktop applications** from the dropdown, then enter:
   ```
   https://login.microsoftonline.com/common/oauth2/nativeclient
   ```
6. Click **Register**.
7. Copy the **Application (client) ID** from the overview page — you'll need this.
8. Go to **API permissions** in the sidebar, click **Add a permission** > **Microsoft Graph** > **Delegated permissions** > search for `Mail.Read` > **Add permissions**.

### 3. Get an Anthropic API key

1. Go to [console.anthropic.com](https://console.anthropic.com/).
2. Create an API key and copy it.

### 4. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and fill in your values:

```
OUTLOOK_CLIENT_ID=your_azure_app_client_id
ANTHROPIC_API_KEY=your_anthropic_api_key
PAYSLIP_SENDER=noreply@xero.com
```

Change `PAYSLIP_SENDER` if your Xero payslip emails come from a different address. Check a recent payslip email to confirm the sender.

## Usage

Make sure your virtual environment is activated first:

```bash
source venv/bin/activate
```

### Fetch payslip emails from Outlook

```bash
python main.py fetch
```

On first run, you'll be given a URL and a code. Open the URL in your browser and enter the code to sign in. After that, your login is cached and you won't need to do this again.

Downloaded PDFs are saved to the `payslips/` directory.

### Parse payslip PDFs to CSV

```bash
python main.py parse
```

This reads each PDF, extracts the data using Claude, and appends it to `payslip_data.csv`. Already-parsed files are skipped automatically.

### Calculate tax summary

```bash
python main.py calculate
```

Displays a summary including:

- Total gross income
- Total tax withheld by your employer
- Calculated income tax (using ATO brackets)
- Medicare levy (2%)
- Whether you're due a **refund** or **owe** additional tax

### Run everything at once

```bash
python main.py run
```

Runs fetch, parse, and calculate in sequence.

## Tax Rates Used

FY 2025-26 Australian resident individual tax rates:

| Taxable Income       | Rate                              |
|----------------------|-----------------------------------|
| $0 – $18,200        | Nil                               |
| $18,201 – $45,000   | 16c for each $1 over $18,200      |
| $45,001 – $135,000  | 30c for each $1 over $45,000      |
| $135,001 – $190,000 | 37c for each $1 over $135,000     |
| $190,001+           | 45c for each $1 over $190,000     |

Medicare levy: 2% of taxable income (simplified — does not account for low-income reduction or exemptions).

## Limitations

- This tool provides an **estimate only**. Your actual tax return may differ due to deductions, offsets, other income sources, HECS/HELP debt, or private health insurance adjustments.
- The Medicare levy calculation is simplified and does not account for the low-income threshold or surcharge.
- Only processes PDF attachments — if your payslips are links to a Xero portal rather than attached PDFs, this won't work.
- Designed for a single employer. If you have multiple jobs, you may need to adjust the email filter or manually add PDFs to the `payslips/` directory.

## Project Structure

```
tax-automation/
├── .env.example        # Template for environment variables
├── .gitignore
├── requirements.txt    # Python dependencies
├── main.py             # CLI entry point
├── email_fetcher.py    # Outlook email search and PDF download
├── payslip_parser.py   # PDF text extraction and Claude API parsing
├── csv_storage.py      # CSV read/write with deduplication
├── tax_calculator.py   # ATO tax bracket and Medicare levy calculations
├── payslips/           # Downloaded PDFs (created on first fetch)
└── payslip_data.csv    # Parsed payslip data (created on first parse)
```
