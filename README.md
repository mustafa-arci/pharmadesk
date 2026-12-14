# Pharmadesk

Pharmadesk is a retail pharmacy application for a single location in Pakistan. It uses Python, SQLite, and a browser interface.

- The Sales dashboard tracks orders from entry through stockroom picking and checkout.
- The Inventory dashboard shows stock by category, reorder alerts, and batch expiry. Administrators can receive stock, manage categories, and import products from CSV.
- Billing includes sales and purchase returns against original invoices, customer and supplier ledgers, and cash and bank accounts.
- Reports can be downloaded as PDFs. Invoices print on 50 mm or 80 mm paper, and ledgers print on A5 or A4. Administrators can customize and preview the print templates.
- Staff accounts use role-based access, and the activity log records who entered invoices and made changes.

## Run locally

Use Python 3.10 or newer with IANA time-zone data available. If your system lacks `Asia/Karachi` time-zone data, install the Python `tzdata` package in the same environment.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
PHARMACY_DEMO=0 python app.py
```

Open [Pharmadesk on port 3000](http://127.0.0.1:3000) and create the first administrator account. The app creates its SQLite database on startup. `PHARMACY_DEMO=0` starts a new database without sample transactions. Omit that setting to try the app with sample data in a new database.

| Environment variable | Default | Purpose |
| --- | --- | --- |
| `PHARMACY_DB` | `pharmacy.sqlite3` in the project directory | Path to the SQLite database |
| `PHARMACY_BIND` | `127.0.0.1` | Address the app listens on |
| `PORT` | `3000` | HTTP port |
| `PHARMACY_DEMO` | `1` | Seed example data on first initialization |

Keep pharmacy data and database backups in private storage outside the repository.
