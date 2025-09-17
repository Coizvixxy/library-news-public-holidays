# Library News — Public Holidays HTML Generator

Generate per-month HTML snippets (Chinese and English) for Library public holiday notices by scraping the Macao SAR Government Public Holidays page. Outputs are ready to copy/paste into CMS pages and are also previewable in the browser.

Data source: [Macao SAR Government — 2025 Public Holidays](https://www.gov.mo/en/public-holidays/year-2025/)

## Features

- Scrapes official public holidays (Chinese `zh-hant` and English) and parses dates with correct year and weekday.
- Groups holidays by month and generates 12 HTML snippets per language.
- Outputs to `static/demos/`:
  - Chinese: `demo_YYYY_MM.html`
  - English: `demo_en_YYYY_MM.html`
  - October aliases for quick demo: `demo.html`, `demo_en.html` (only if October has holidays)
- Home page (`/`) shows all months for the selected year with quick links:
  - View: in-app preview + copyable source
  - Displays `None` when a month has no holidays (no file is written for that month)
- One-click regenerate for any year via `/generate?year=YYYY`.
- Notice placeholders are embedded as HTML comments and footers, e.g. `<!-- Notice: 通告 【待填寫：通告編號】-YYYY -->` and `Notice 【待填寫：通告編號】-YYYY`.

## Screenshots

![Home](./image1.png)

![View page](./image2.png)

## Requirements

- Python 3.9+

Install dependencies:

```bash
pip install flask requests beautifulsoup4
```

## Quick Start

```bash
python3 app.py
```

Then open:

- Home: `http://127.0.0.1:5000/`
  - Switch year (top of page), or click “Regenerate this year” to (re)build files
  - Click “View” to preview an HTML snippet and copy its source
- Regenerate directly: `http://127.0.0.1:5000/generate` (uses current year)
- Regenerate specific year: `http://127.0.0.1:5000/generate?year=2026`

## Output

- All generated files are written to `static/demos/`.
- File naming:
  - Chinese: `demo_YYYY_MM.html`
  - English: `demo_en_YYYY_MM.html`
  - October aliases (if October exists): `demo.html`, `demo_en.html`
- Months without holidays:
  - No file is generated for that month
  - The home page shows `None` for that month/language

## Customization

- Year: defaults to the current year everywhere (home, generate, startup). Use `?year=YYYY` to switch.
- Notice number: placeholders are intentionally left as `【待填寫：通告編號】`. Update rendering in `app.py` if you want an automatic number scheme.
- Source/preview page: `/view/<lang>/<year>/<month>` (e.g., `/view/en/2025/10`) shows an iframe preview and a copyable `<textarea>` with the raw HTML.

## Development Notes

- The scraper targets tables with four columns (Date, Weekday, Event) and normalizes dates to `DD/MM/YYYY (WEEKDAY)` for English and `DD/MM/YYYY (星期X)` for Chinese.
- If the upstream page structure changes, adjust the parsing in `fetch_holidays` and `parse_date` inside `app.py`.

## Project Structure

```
library-news-public-holidays/
├─ app.py                # Flask app, scraper, generators, routes
├─ demo.html             # Example (legacy demo; current outputs go to static/demos/)
└─ static/
   └─ demos/             # Generated HTML files (created on first run/regenerate)
```

## License

This repository mirrors data from the Macao SAR Government site for convenience. Please refer to the original site for authoritative information. Choose and add a license file if you intend to open-source this project.

