# Cultural Infusion Performance Dashboard

A Streamlit dashboard that reads the existing calculated sections of `Dashboard_Calc` through a Google Apps Script JSON endpoint. It does not recalculate the spreadsheet's KPIs and does not expose applicant-level rows.

## Dashboard_Calc ranges used

| JSON section | Sheet range | Purpose |
|---|---|---|
| `funnelSummary` | `A1:C9` | Overall milestones and conversion rates |
| `executiveKpis` | `A11:D18` | Current values, targets and achievement |
| `funnelChart` | `A20:B25` | Application funnel chart |
| `teamPerformance` | `A27:D36` | Lead manager performance |
| `sourceAnalysis` | `A39:D50` | Applicant source attribution |

If you move these sections in Google Sheets, update `CONFIG.RANGES` in `Code.gs`.

## 1. Add Apps Script to the Google Sheet

1. Open the Google Sheet version of the tracker (not the downloaded Excel file).
2. Go to **Extensions → Apps Script**.
3. Replace the editor contents with `Code.gs` from this project and save.
4. In the Apps Script editor, open **Project Settings → Script Properties** and add:
   - Property: `DASHBOARD_API_KEY`
   - Value: a long random secret you generate and keep private.
5. Do not use the placeholder secret in `setDashboardApiKey()`. You can delete that helper function after setting the property manually.
6. Click **Deploy → New deployment → Web app**.
7. Set **Execute as** to your account. Set access to the narrowest option that works for your intended viewers. If the dashboard is for your organisation, avoid public access unless your organisation has explicitly approved it.
8. Deploy, complete Google's authorisation steps, and copy the Web app URL ending in `/exec`.

The API expects the secret as a `key` query parameter. Treat the URL and key as credentials. Anyone who has both can read the calculated dashboard ranges.

## 2. Run Streamlit locally

Create a file named `.streamlit/secrets.toml` (copy `.streamlit/secrets.toml.example`) and enter the deployed URL and the same secret:

```toml
APPS_SCRIPT_URL = "https://script.google.com/macros/s/YOUR_DEPLOYMENT_ID/exec"
DASHBOARD_API_KEY = "your-long-random-secret"
```

Then run:

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## 3. Publish with GitHub + Streamlit Community Cloud

1. Create a private GitHub repository for this project unless your organisation approves a public one.
2. Upload `app.py`, `Code.gs`, `requirements.txt`, `README.md`, and `.gitignore`. Do **not** upload `.streamlit/secrets.toml` or the Excel tracker.
3. In Streamlit Community Cloud, create an app from the repository and select `app.py` as the entry point.
4. In the app's **Settings → Secrets**, add the same two values from your local `secrets.toml`.
5. Deploy and test with an authorised account.

## Important notes

- The Apps Script reads only `Dashboard_Calc`; it does not send names, emails, phone numbers, CVs, or applicant-level records to Streamlit.
- The figures are displayed as calculated in the sheet. For example, the executive application count, team application total and source-attributed applicant total are not forced to reconcile. Confirm their definitions before combining them in reports.
- The current calculated sheet contains funnel, executive KPI, team and source summaries, but no reliable month-by-month revenue table in the extracted ranges. This first version therefore avoids inventing monthly trends.
- The dashboard refreshes cached data every five minutes, with a manual **Refresh data** button.
- Apps Script web apps and Streamlit Cloud are external services. Confirm your organisation's data-sharing and access requirements before deployment.
