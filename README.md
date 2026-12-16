# Pharmadesk

Pharmadesk is a retail pharmacy application for a single location in Pakistan. It uses Python, PostgreSQL, and a browser interface, and deploys to Vercel.

- The Sales dashboard tracks orders from entry through stockroom picking and checkout.
- The Inventory dashboard shows stock by category, reorder alerts, and batch expiry. Administrators can receive stock, manage categories, and import products from CSV.
- Billing includes sales and purchase returns against original invoices, customer and supplier ledgers, and cash and bank accounts.
- Reports can be downloaded as PDFs. Invoices print on 50 mm or 80 mm paper, and ledgers print on A5 or A4. Administrators can customize and preview the print templates.
- Staff accounts use role-based access, and the activity log records who entered invoices and made changes.

## Run locally

Use Python 3.12 and a PostgreSQL database (for example Neon).

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
DATABASE_URL=postgresql://... PHARMACY_DEMO=0 python app.py
```

Open [Pharmadesk on port 3000](http://127.0.0.1:3000) and create the first administrator account. The app creates its tables on first start. `PHARMACY_DEMO=0` starts without sample transactions; omit it to try the app with sample data.

| Environment variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | required | PostgreSQL connection string (`POSTGRES_URL` is also accepted) |
| `PHARMACY_SETUP_CODE` | unset | When set, creating the first administrator requires this code |
| `PHARMACY_BIND` | `127.0.0.1` | Address the local server listens on |
| `PORT` | `3000` | Local HTTP port |
| `PHARMACY_DEMO` | `1` | Seed example data on first initialization |

## Deploy to Vercel

`api/index.py` wraps the app as a Vercel Python Function and `vercel.json` routes every path to it. Connect a Neon Postgres database from the Vercel Marketplace (it sets `DATABASE_URL`), set `PHARMACY_SETUP_CODE` and `PHARMACY_DEMO=0`, then run `vercel deploy --prod`.

## Selling Pharmadesk: super admin panel

One deployment serves many pharmacies. Each pharmacy's data lives in its own PostgreSQL schema
(`t_<id>`); platform records (pharmacies, plans, payments, super admins) live in the `platform` schema.

- **Super admin panel:** `/superadmin`. The first visit creates the super admin account and needs the
  `PHARMACY_SETUP_CODE` environment variable's value.
- **Pharmacies** are added from the panel, which creates their workspace and first administrator.
  Staff sign in on `/` with the pharmacy ID, or through the link `/?pharmacy=<pharmacy-id>`.
- **Payments** are recorded by hand (bank transfer, JazzCash, Easypaisa, cash…). Each payment extends
  the subscription by the months paid for. Only a pharmacy's latest payment can be voided.
- **Expiry:** after the paid-until date a pharmacy gets a payment-due banner for the grace period
  (Settings), then becomes read-only until a payment is recorded. Suspending blocks access at once.
- **Plans** set prices and an optional limit on active staff accounts.
- The original single-pharmacy installation is moved, unchanged, into its own schema on first start
  and appears as pharmacy ID `main`.

### Plans and modules

Every plan includes the core: sales and checkout, inventory, customers, staff accounts and pharmacy settings. When you add or edit a plan you tick which extra modules it includes:

| Module | What it unlocks |
| --- | --- |
| Purchases & suppliers | Receiving stock, supplier payments, supplier ledgers |
| Income, expenses & cash | Expenses, other income, capital, cash drawer and bank accounts |
| Reports & PDF export | Sales, purchases, inventory and returns reports |
| Profit & loss | The profit and loss report |
| Returns & refunds | Sales and purchase returns and refunds |
| Bulk product import | CSV product import |
| Barcode labels | Printing barcode labels |
| Activity log | The staff activity log |

The server refuses anything outside a pharmacy's plan, and the pharmacy app hides those pages and buttons. Changing a plan's modules applies to every pharmacy on it straight away. A pharmacy with no plan gets every module, and plans created before modules existed include them all.

### Invoices

Create an invoice for a pharmacy from the Invoices page or the pharmacy's page. It stays unpaid until you click **Mark paid**, which records the payment and extends the subscription. A payment recorded without an invoice gets a paid invoice automatically, so every payment has a document. Numbers run `INV-2026-0001`, `INV-2026-0002`, and so on. **Print** gives an A4 invoice with your business name, address and payment instructions (set them in Settings). Cancelling an unpaid invoice needs a reason; voiding a payment reopens the invoice it paid.

### Recover a pharmacy from a downloaded backup

Use the current repository revision with a separate PostgreSQL recovery database.
Initialize the Pharmadesk extensions there with `python -c "import saas; saas.initialize()"`.
Download the pharmacy's `.json.gz` backup from **Pharmacy settings**, then have the
database operator run:

```sh
python restore_backup.py pharmacy-backup.json.gz --schema t_900001 --admin owner
```

The target must be a new schema, and the username must be an active administrator in
the backup. The restore is transactional, validates foreign keys, and reports restored
row counts. It prompts for a new administrator password. Other staff need password resets.

Review the recovered catalogue, batch counts, invoices, balances and printed documents
before the operator routes any live tenant to that schema. Keep the previous database
available during the handover.
