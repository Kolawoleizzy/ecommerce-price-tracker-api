# E-Commerce Price & Inventory Monitor API

An automated backend service built with **FastAPI**, **BeautifulSoup4**, **SQLAlchemy**, and **pandas** that tracks competitor product prices, logs historical stock changes, exports clean CSV reports, and triggers **n8n / Make** webhooks when prices drop below target thresholds.

## Key Features
- **Asynchronous Scraping:** Non-blocking HTTP requests (`httpx`) and HTML parsing (`BeautifulSoup4`).
- **Database Persistence:** SQLAlchemy ORM supporting SQLite out-of-the-box and PostgreSQL in production.
- **Automated Webhook Alerts:** Fires structured JSON payloads to n8n, Make, or Slack whenever `current_price <= target_price`.
- **One-Click CSV Reporting:** Generates flattened analytical reports using `pandas` via `/reports/export-csv`.

## Quickstart (Local Setup)

1. **Clone & Create Virtual Environment**
   ```bash
   git clone [https://github.com/Kolawoleizzy/ecommerce-price-tracker-api.git](https://github.com/Kolawoleizzy/ecommerce-price-tracker-api.git)
   cd ecommerce-price-tracker-api
   python -m venv venv
   venv\Scripts\activate  # On Windows
