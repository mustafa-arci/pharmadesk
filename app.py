import csv
import gzip
import hmac
import io
import json
import os
import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

import accounts
import db as database
import audit
import branding
import branches
import controlled
import finance
import pricing
import product_spreadsheet
import reports
import returns
import saas
import treasury

ROOT = Path(__file__).resolve().parent
PAKISTAN = ZoneInfo("Asia/Karachi")


def today():
    return datetime.now(PAKISTAN).date().isoformat()


def now():
    return datetime.now(PAKISTAN).isoformat(timespec="seconds")


SCHEMA_VERSION = "postgres_schema_11"
PRODUCT_MEDICINE_FIELDS = ("generic_name","strength","dosage_form","shelf_location")


def connect(schema):
    return database.connect(schema)


def records(db, sql, args=()):
    return [dict(row) for row in db.execute(sql, args)]


def initialize(schema):
    """Create or upgrade one pharmacy's tables."""
    with connect(schema) as db:
        db.execute("BEGIN IMMEDIATE")
        build_schema(db)


_ready_schemas = set()


def ensure_schema(schema):
    if schema not in _ready_schemas:
        initialize(schema)
        _ready_schemas.add(schema)


def build_schema(db, *, demo=True):
    """Create or upgrade the pharmacy tables in the connection's current schema (inside its transaction)."""
    ready = db.execute("SELECT to_regclass(current_schema()||'.settings') IS NOT NULL").fetchone()[0]
    if ready and db.execute("SELECT 1 FROM settings WHERE key=?",(SCHEMA_VERSION,)).fetchone():
        return
    if ready and db.execute("SELECT 1 FROM settings WHERE key='postgres_schema_10'").fetchone():
        initialize_workspace_updates(db)
        db.execute("INSERT INTO settings VALUES (?)",(SCHEMA_VERSION,))
        return
    if ready and db.execute("SELECT 1 FROM settings WHERE key='postgres_schema_9'").fetchone():
        branding.migrate_print_defaults(db)
        initialize_workspace_updates(db)
        db.execute("INSERT INTO settings VALUES (?)",(SCHEMA_VERSION,))
        return
    if ready and db.execute("SELECT 1 FROM settings WHERE key='postgres_schema_8'").fetchone():
        migrate_exchange_and_print_defaults(db)
        initialize_workspace_updates(db)
        db.execute("INSERT INTO settings VALUES (?)",(SCHEMA_VERSION,))
        return
    if ready and db.execute("SELECT 1 FROM settings WHERE key='postgres_schema_7'").fetchone():
        controlled.migrate(db)
        migrate_exchange_and_print_defaults(db)
        initialize_workspace_updates(db)
        db.execute("INSERT INTO settings VALUES (?)",(SCHEMA_VERSION,))
        return
    if ready and db.execute("SELECT 1 FROM settings WHERE key='postgres_schema_6'").fetchone():
        migrate_medicine_details(db)
        controlled.migrate(db)
        migrate_exchange_and_print_defaults(db)
        initialize_workspace_updates(db)
        db.execute("INSERT INTO settings VALUES (?)",(SCHEMA_VERSION,))
        return
    if ready and db.execute("SELECT 1 FROM settings WHERE key='postgres_schema_5'").fetchone():
        migrate_order_slips(db)
        migrate_medicine_details(db)
        controlled.migrate(db)
        migrate_exchange_and_print_defaults(db)
        initialize_workspace_updates(db)
        db.execute("INSERT INTO settings VALUES (?)",(SCHEMA_VERSION,))
        return
    if ready and db.execute("SELECT 1 FROM settings WHERE key='postgres_schema_4'").fetchone():
        migrate_cash_routes(db)
        migrate_order_slips(db)
        migrate_medicine_details(db)
        controlled.migrate(db)
        migrate_exchange_and_print_defaults(db)
        initialize_workspace_updates(db)
        db.execute("INSERT INTO settings VALUES (?)",(SCHEMA_VERSION,))
        return
    if ready and db.execute("SELECT 1 FROM settings WHERE key='postgres_schema_3'").fetchone():
        migrate_pricing_and_drawers(db)
        migrate_cash_routes(db)
        migrate_order_slips(db)
        migrate_medicine_details(db)
        controlled.migrate(db)
        migrate_exchange_and_print_defaults(db)
        initialize_workspace_updates(db)
        db.execute("INSERT INTO settings VALUES (?)",(SCHEMA_VERSION,))
        return
    if ready and db.execute("SELECT 1 FROM settings WHERE key IN ('postgres_schema_1','postgres_schema_2')").fetchone():
        create_purchase_drafts(db)
        migrate_purchase_fields(db)
        migrate_pricing_and_drawers(db)
        migrate_cash_routes(db)
        migrate_order_slips(db)
        migrate_medicine_details(db)
        controlled.migrate(db)
        migrate_exchange_and_print_defaults(db)
        initialize_workspace_updates(db)
        db.execute("INSERT INTO settings VALUES (?)",(SCHEMA_VERSION,))
        return
    db.executescript("""
    CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS contacts(
        id INTEGER PRIMARY KEY, kind TEXT NOT NULL, name TEXT NOT NULL,
        phone TEXT NOT NULL DEFAULT '', address TEXT NOT NULL DEFAULT '');
    CREATE TABLE IF NOT EXISTS products(
        id INTEGER PRIMARY KEY, name TEXT NOT NULL, sku TEXT NOT NULL UNIQUE COLLATE NOCASE,
        category TEXT NOT NULL, unit TEXT NOT NULL, price INTEGER NOT NULL, reorder INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS inventory_categories(
        id INTEGER PRIMARY KEY, name TEXT NOT NULL, name_key TEXT NOT NULL UNIQUE);
    CREATE TABLE IF NOT EXISTS batches(
        id INTEGER PRIMARY KEY, product_id INTEGER NOT NULL REFERENCES products(id),
        lot TEXT NOT NULL COLLATE NOCASE, expiry TEXT NOT NULL, cost INTEGER NOT NULL,
        quantity INTEGER NOT NULL CHECK(quantity >= 0), UNIQUE(product_id,lot));
    CREATE TABLE IF NOT EXISTS orders(
        id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES contacts(id), status TEXT NOT NULL,
        created TEXT NOT NULL, paid_at TEXT, payment TEXT, total INTEGER NOT NULL, notes TEXT DEFAULT '');
    CREATE TABLE IF NOT EXISTS order_lines(
        order_id INTEGER NOT NULL REFERENCES orders(id), product_id INTEGER NOT NULL REFERENCES products(id),
        quantity INTEGER NOT NULL, price INTEGER NOT NULL, PRIMARY KEY(order_id,product_id));
    CREATE TABLE IF NOT EXISTS order_batches(
        order_id INTEGER NOT NULL REFERENCES orders(id), batch_id INTEGER NOT NULL REFERENCES batches(id),
        quantity INTEGER NOT NULL CHECK(quantity > 0), PRIMARY KEY(order_id,batch_id));
    CREATE TABLE IF NOT EXISTS purchases(
        id INTEGER PRIMARY KEY, supplier_id INTEGER NOT NULL REFERENCES contacts(id),
        invoice TEXT NOT NULL, created TEXT NOT NULL, total INTEGER NOT NULL, UNIQUE(supplier_id,invoice));
    CREATE TABLE IF NOT EXISTS purchase_lines(
        id INTEGER PRIMARY KEY, purchase_id INTEGER NOT NULL REFERENCES purchases(id), batch_id INTEGER NOT NULL REFERENCES batches(id),
        quantity INTEGER NOT NULL, cost INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS ledger(
        id INTEGER PRIMARY KEY, kind TEXT NOT NULL, category TEXT NOT NULL, description TEXT NOT NULL,
        amount INTEGER NOT NULL, created TEXT NOT NULL, source TEXT, reference INTEGER,
        UNIQUE(source,reference));
    CREATE TABLE IF NOT EXISTS adjustments(
        id INTEGER PRIMARY KEY, batch_id INTEGER NOT NULL REFERENCES batches(id),
        change INTEGER NOT NULL, reason TEXT NOT NULL, created TEXT NOT NULL);
    """)
    create_purchase_drafts(db)
    accounts.initialize(db)
    finance.create_tables(db)
    treasury.create_tables(db)
    audit.create_tables(db)
    db.execute("""CREATE TABLE IF NOT EXISTS order_activity(
               order_id INTEGER NOT NULL REFERENCES orders(id), status TEXT NOT NULL, seq INTEGER PRIMARY KEY,
               staff_id INTEGER NOT NULL REFERENCES staff_users(id), created TEXT NOT NULL,
               UNIQUE(order_id,status))""")
    branding.initialize(db)
    if not db.execute("SELECT 1 FROM settings WHERE key='initialized'").fetchone():
        db.execute("INSERT INTO settings VALUES ('initialized')")
        if demo and os.environ.get("PHARMACY_DEMO", "1") == "1":
            seed(db)
    if not db.execute("SELECT 1 FROM settings WHERE key='batch_allocations'").fetchone():
        active_lines = records(db, """SELECT l.* FROM order_lines l JOIN orders o ON o.id=l.order_id
                                    WHERE o.status IN ('picking','ready') ORDER BY o.id""")
        for line in active_lines:
            reserve_batches(db, line["order_id"], line["product_id"], line["quantity"])
        db.execute("INSERT INTO settings VALUES ('batch_allocations')")
    if not db.execute("SELECT 1 FROM settings WHERE key='purchase_payments'").fetchone():
        db.execute("ALTER TABLE purchases ADD COLUMN paid_at TEXT")
        db.execute("UPDATE purchases SET paid_at=created")
        db.execute("INSERT INTO settings VALUES ('purchase_payments')")
    finance.migrate(db)
    treasury.migrate(db)
    audit.migrate(db)
    audit.create_invoice_origins(db)
    returns.initialize(db)
    migrate_purchase_fields(db)
    migrate_pricing_and_drawers(db)
    migrate_cash_routes(db)
    migrate_order_slips(db)
    migrate_medicine_details(db)
    controlled.migrate(db)
    branding.migrate_print_defaults(db)
    finance.account_id(db,"income","Sales returns")
    finance.account_id(db,"expense","Purchase returns")
    if not db.execute("SELECT 1 FROM settings WHERE key='inventory_categories'").fetchone():
        for product in db.execute("SELECT id,category FROM products ORDER BY id").fetchall():
            category = inventory_category(db,product["category"])
            db.execute("UPDATE products SET category=? WHERE id=?",(category["name"],product["id"]))
        db.execute("INSERT INTO settings VALUES ('inventory_categories')")
    initialize_workspace_updates(db)
    database.reset_identity_sequences(db)
    db.execute("INSERT INTO settings VALUES (?)",(SCHEMA_VERSION,))


def initialize_workspace_updates(db):
    treasury.initialize_closings(db)
    db.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS client_key TEXT")
    db.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS client_staff_id INTEGER REFERENCES staff_users(id)")
    db.execute("CREATE UNIQUE INDEX IF NOT EXISTS orders_client_key ON orders(client_staff_id,client_key) WHERE client_key IS NOT NULL")
    db.execute("CREATE TABLE IF NOT EXISTS workspace_revision(id INTEGER NOT NULL PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL)")
    db.execute("INSERT OR IGNORE INTO workspace_revision VALUES (1,0)")


def workspace_revision(db):
    return db.execute("SELECT revision FROM workspace_revision WHERE id=1").fetchone()[0]


def mark_catalog_changed(db):
    db.execute("UPDATE workspace_revision SET revision=revision+1 WHERE id=1")


def migrate_exchange_and_print_defaults(db):
    branding.migrate_print_defaults(db)
    returns.initialize(db)


def migrate_medicine_details(db):
    db.execute("""ALTER TABLE products
        ADD COLUMN IF NOT EXISTS generic_name TEXT NOT NULL DEFAULT '',
        ADD COLUMN IF NOT EXISTS strength TEXT NOT NULL DEFAULT '',
        ADD COLUMN IF NOT EXISTS dosage_form TEXT NOT NULL DEFAULT '',
        ADD COLUMN IF NOT EXISTS shelf_location TEXT NOT NULL DEFAULT ''""")


def create_purchase_drafts(db):
    db.execute("""CREATE TABLE IF NOT EXISTS purchase_drafts(
        id INTEGER PRIMARY KEY, supplier_id INTEGER NOT NULL REFERENCES contacts(id),
        invoice TEXT NOT NULL, payload TEXT NOT NULL, total INTEGER NOT NULL,
        updated TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 1, UNIQUE(supplier_id,invoice))""")


def migrate_purchase_fields(db):
    db.executescript("""
        ALTER TABLE products ADD COLUMN IF NOT EXISTS pack_size INTEGER NOT NULL DEFAULT 1;
        ALTER TABLE products ADD COLUMN IF NOT EXISTS manufacturer TEXT NOT NULL DEFAULT '';
        ALTER TABLE contacts ADD COLUMN IF NOT EXISTS contact_person TEXT NOT NULL DEFAULT '';
        ALTER TABLE contacts ADD COLUMN IF NOT EXISTS alias TEXT NOT NULL DEFAULT '';
        ALTER TABLE purchase_lines ADD COLUMN IF NOT EXISTS line_total INTEGER;
        ALTER TABLE purchase_lines ADD COLUMN IF NOT EXISTS purchase_terms TEXT;
        ALTER TABLE invoice_return_lines ADD COLUMN IF NOT EXISTS amount INTEGER;
        ALTER TABLE order_batches ADD COLUMN IF NOT EXISTS unit_cost INTEGER;
        ALTER TABLE orders ADD COLUMN IF NOT EXISTS discount_rate INTEGER NOT NULL DEFAULT 0;
        UPDATE order_batches a SET unit_cost=b.cost FROM orders o,batches b
            WHERE a.order_id=o.id AND a.batch_id=b.id AND a.unit_cost IS NULL AND o.status IN ('paid','credit');
        CREATE TABLE IF NOT EXISTS inventory_preferences(id INTEGER PRIMARY KEY, expiry_alert_days INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS staff_groups(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE,
            role TEXT NOT NULL, rights TEXT NOT NULL, discount_limit INTEGER NOT NULL);
        ALTER TABLE staff_users ADD COLUMN IF NOT EXISTS group_id INTEGER REFERENCES staff_groups(id);
        CREATE TABLE IF NOT EXISTS voucher_templates(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE,
            account_id INTEGER NOT NULL REFERENCES finance_accounts(id), direction TEXT NOT NULL,
            group_id INTEGER REFERENCES staff_groups(id));
        ALTER TABLE ledger ADD COLUMN IF NOT EXISTS voucher_key TEXT;
        CREATE UNIQUE INDEX IF NOT EXISTS ledger_voucher_key ON ledger(voucher_key) WHERE voucher_key IS NOT NULL;
        CREATE TABLE IF NOT EXISTS open_sale_returns(id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES contacts(id),
            total INTEGER NOT NULL, reason TEXT NOT NULL, created TEXT NOT NULL, request_key TEXT NOT NULL UNIQUE);
        CREATE TABLE IF NOT EXISTS open_sale_return_lines(id INTEGER PRIMARY KEY,
            return_id INTEGER NOT NULL REFERENCES open_sale_returns(id), product_id INTEGER NOT NULL REFERENCES products(id),
            quantity INTEGER NOT NULL, price INTEGER NOT NULL);
    """)


def migrate_pricing_and_drawers(db):
    db.executescript("""
        ALTER TABLE products ADD COLUMN IF NOT EXISTS price_2 INTEGER;
        ALTER TABLE products ADD COLUMN IF NOT EXISTS price_3 INTEGER;
        ALTER TABLE staff_groups ADD COLUMN IF NOT EXISTS sale_price_bases TEXT NOT NULL DEFAULT '["sale_1"]';
        ALTER TABLE staff_groups ADD COLUMN IF NOT EXISTS cash_routes TEXT NOT NULL DEFAULT '{}';
        ALTER TABLE orders ADD COLUMN IF NOT EXISTS sale_price_basis TEXT NOT NULL DEFAULT 'sale_1';
        DROP INDEX IF EXISTS single_cash_drawer;
    """)


def migrate_cash_routes(db):
    db.executescript("""
        ALTER TABLE orders ADD COLUMN IF NOT EXISTS sale_channel TEXT NOT NULL DEFAULT 'cash_sale';
        ALTER TABLE orders ADD COLUMN IF NOT EXISTS credit_cash_account_id INTEGER REFERENCES cash_accounts(id);
        ALTER TABLE staff_groups ADD COLUMN IF NOT EXISTS cash_route_remarks TEXT NOT NULL DEFAULT '';
    """)


def migrate_order_slips(db):
    db.executescript("""
        ALTER TABLE orders ADD COLUMN IF NOT EXISTS slip_type TEXT NOT NULL DEFAULT 'normal'
            CHECK(slip_type IN ('normal','doctor'));
        ALTER TABLE order_lines ADD COLUMN IF NOT EXISTS directions TEXT;
    """)


def seed(db):
    db.executemany("INSERT INTO contacts(kind,name,phone,address) VALUES (?,?,?,?)", [
        ("customer", "Ayesha Khan", "0300 0000001", ""), ("customer", "Ahmed Raza", "0300 0000002", ""),
        ("customer", "Fatima Ali", "0300 0000003", ""), ("customer", "Bilal Ahmed", "0300 0000004", ""),
        ("supplier", "City Medical Distributors", "0300 0000011", "Lahore"),
        ("supplier", "National Pharma Supply", "0300 0000012", "Karachi")])
    products = [
        ("Panadol 500mg", "MED-001", "Pain relief", "Strip", 9000, 20, 148),
        ("Augmentin 625mg", "MED-002", "Antibiotics", "Box", 68000, 15, 8),
        ("Cetirizine 10mg", "MED-003", "Allergy", "Strip", 12500, 20, 68),
        ("ORS Sachets", "MED-004", "Hydration", "Sachet", 3500, 25, 12),
        ("Vitamin D3 2000 IU", "MED-005", "Vitamins", "Bottle", 125000, 10, 32),
        ("Brufen 400mg", "MED-006", "Pain relief", "Strip", 14500, 20, 75),
        ("Glucose Test Strips", "MED-007", "Diagnostics", "Box", 345000, 10, 27),
        ("Digital Thermometer", "MED-008", "Medical devices", "Unit", 74000, 5, 16),
        ("Saline Nasal Spray", "MED-009", "Cold & flu", "Bottle", 32000, 10, 6),
        ("Hand Sanitizer 100ml", "MED-010", "Personal care", "Bottle", 26000, 15, 49)]
    for index, (name, sku, category, unit, price, reorder, quantity) in enumerate(products, 1):
        db.execute("INSERT INTO products(id,name,sku,category,unit,price,reorder) VALUES (?,?,?,?,?,?,?)", (index, name, sku, category, unit, price, reorder))
        expiry = (date.fromisoformat(today()) + timedelta(days=45 if index == 9 else 250 + index)).isoformat()
        db.execute("INSERT INTO batches(product_id,lot,expiry,cost,quantity) VALUES (?,?,?,?,?)",
                   (index, f"LOT-{2400 + index}", expiry, price * 7 // 10, quantity))
    for offset, quantities in enumerate([[5, 8, 3], [8, 9, 4], [6, 12, 10], [11, 6, 8], [12, 11, 4], [9, 16, 13], [8, 8, 7]]):
        day = (date.fromisoformat(today()) - timedelta(days=6-offset)).isoformat()
        for index, quantity in enumerate(quantities):
            product = 7 if index != 1 else 5
            price = products[product-1][4]
            stamp = f"{day}T{9 + index * 2:02d}:20:00+05:00"
            order = db.execute("INSERT INTO orders(customer_id,status,created,paid_at,payment,total) VALUES (?,?,?,?,?,?)",
                               (index+1, "paid", stamp, stamp, "Cash", price*quantity)).lastrowid
            db.execute("INSERT INTO order_lines(order_id,product_id,quantity,price) VALUES (?,?,?,?)", (order, product, quantity, price))
            db.execute("INSERT INTO ledger(kind,category,description,amount,created,source,reference) VALUES (?,?,?,?,?,?,?)",
                       ("income", "Sales", f"Sale #{order}", price*quantity, stamp, "sale", order))
    for index, (customer, status, lines) in enumerate([
        (1, "picking", [(1,2),(3,2),(5,1)]), (None, "ready", [(2,1),(6,2)]),
        (2, "picking", [(4,3),(1,1)]), (3, "ready", [(8,1),(5,1)])]):
        total = sum(products[item-1][4]*qty for item, qty in lines)
        stamp = f"{today()}T{10 + index // 2}:{15 + index*4:02d}:00+05:00"
        order = db.execute("INSERT INTO orders(customer_id,status,created,total) VALUES (?,?,?,?)",
                           (customer, status, stamp, total)).lastrowid
        db.executemany("INSERT INTO order_lines(order_id,product_id,quantity,price) VALUES (?,?,?,?)",
                       [(order, item, qty, products[item-1][4]) for item, qty in lines])
    stamp = f"{today()}T09:00:00+05:00"
    purchase = db.execute("INSERT INTO purchases(supplier_id,invoice,created,total) VALUES (?,?,?,?)",
                          (5, "INV-1018", stamp, 1645000)).lastrowid
    db.execute("INSERT INTO purchase_lines(purchase_id,batch_id,quantity,cost) VALUES (?,?,?,?)", (purchase, 7, 10, 164500))
    db.execute("INSERT INTO ledger(kind,category,description,amount,created,source,reference) VALUES (?,?,?,?,?,?,?)",
               ("expense","Inventory purchases","Invoice INV-1018",1645000,stamp,"purchase",purchase))
    db.execute("INSERT INTO ledger(kind,category,description,amount,created) VALUES (?,?,?,?,?)",
               ("expense","Utilities","Electricity payment",325000,stamp))


def inventory_products(db, after=None):
    products = records(db, """
        SELECT p.*, COALESCE(b.stock,0) stock, COALESCE(b.sellable,0) sellable, b.expiry,
               COALESCE(r.reserved,0) reserved
        FROM products p LEFT JOIN (
            SELECT product_id,SUM(quantity) stock,SUM(CASE WHEN expiry>=? THEN quantity ELSE 0 END) sellable,
                   MIN(CASE WHEN quantity>0 THEN expiry END) expiry FROM batches GROUP BY product_id
        ) b ON p.id=b.product_id LEFT JOIN (
            SELECT b.product_id,SUM(a.quantity) reserved FROM order_batches a JOIN orders o ON a.order_id=o.id
            JOIN batches b ON b.id=a.batch_id WHERE o.status IN ('picking','ready') AND b.expiry>=? GROUP BY b.product_id
        ) r ON p.id=r.product_id
        """ + (" WHERE p.id>? ORDER BY p.id LIMIT 601" if after is not None else " ORDER BY p.name"),
        (today(),today(),after) if after is not None else (today(),today()))
    for product in products:
        product["available"] = max(0, product["sellable"] - product["reserved"])
    return products


WORKSPACE_PAGE = 30
CATALOG_PAGE = 600


def state(db, order_ids=None, purchase_ids=None, *, catalog=True, ledger_ids=None):
    products = inventory_products(db) if catalog else []
    orders = records(db, """SELECT o.*, COALESCE(c.name,'Walk-in customer') customer,
                        CASE WHEN b.kind='bank' THEN b.name END bank,
                        CASE WHEN b.kind='cash' THEN b.name END cash_drawer,i.entered_by,
                        GREATEST(COALESCE(v.balance,0),0) due,GREATEST(-COALESCE(v.balance,0),0) refund_due,
                        COALESCE(v.returned,0) returned,COALESCE(v.net,o.total) net_total,
                        e.source_order_id exchange_from,e.amount exchange_applied,e.applied_at exchange_settled
                        FROM orders o LEFT JOIN contacts c ON o.customer_id=c.id
                        LEFT JOIN invoice_balances v ON v.kind='sale' AND v.document_id=o.id
                        LEFT JOIN cash_accounts b ON b.id=o.cash_account_id
                        LEFT JOIN invoice_origins i ON i.kind='sale' AND i.invoice_id=o.id
                        LEFT JOIN sale_exchanges e ON e.target_order_id=o.id
                        """ + (" WHERE o.id=ANY(?)" if order_ids is not None else "") + " ORDER BY o.id DESC",
                     () if order_ids is None else (order_ids,))
    lines = defaultdict(list)
    for row in records(db, """SELECT l.*,p.name,p.unit,p.shelf_location,p.generic_name,p.strength,p.dosage_form FROM order_lines l JOIN products p ON p.id=l.product_id
                          """ + (" WHERE l.order_id=ANY(?)" if order_ids is not None else "") + " ORDER BY p.name",
                       () if order_ids is None else (order_ids,)):
        if row["directions"] is not None:
            row["directions"] = json.loads(row["directions"])
        lines[row["order_id"]].append(row)
    allocations = defaultdict(list)
    for row in records(db, """SELECT a.order_id,a.quantity,b.product_id,b.lot,b.expiry FROM order_batches a
                          JOIN batches b ON b.id=a.batch_id""" +
                       (" WHERE a.order_id=ANY(?)" if order_ids is not None else "") + " ORDER BY b.expiry,b.id",
                       () if order_ids is None else (order_ids,)):
        allocations[row["order_id"]].append(row)
    by_id={order["id"]:order for order in orders}
    for order in orders:
        order["lines"] = lines[order["id"]]
        order["batches"] = allocations[order["id"]]
        order.pop("client_key",None)
        order.pop("client_staff_id",None)
        settled=order.pop("exchange_settled")
        if not order["exchange_from"]:
            del order["exchange_from"],order["exchange_applied"]
        elif not settled:
            source=by_id.get(order["exchange_from"])
            order["exchange_available"] = source["refund_due"] if source else max(
                0,-returns.invoice_balance(db,"sale",order["exchange_from"])["balance"])
    purchases = records(db, """SELECT pu.*, c.name supplier,v.paid amount_paid,i.entered_by,
                         GREATEST(v.balance,0) due,GREATEST(-v.balance,0) refund_due,v.returned,v.net net_total FROM purchases pu
                         JOIN contacts c ON pu.supplier_id=c.id JOIN invoice_balances v ON v.kind='purchase' AND v.document_id=pu.id
                         LEFT JOIN invoice_origins i ON i.kind='purchase' AND i.invoice_id=pu.id
                         """ + (" WHERE pu.id=ANY(?)" if purchase_ids is not None else "") + " ORDER BY pu.id DESC",
                        () if purchase_ids is None else (purchase_ids,))
    received = defaultdict(list)
    for row in records(db, """SELECT l.*, p.name, b.lot, b.expiry FROM purchase_lines l
                          JOIN batches b ON b.id=l.batch_id JOIN products p ON p.id=b.product_id""" +
                       (" WHERE l.purchase_id=ANY(?)" if purchase_ids is not None else ""),
                       () if purchase_ids is None else (purchase_ids,)):
        row["purchase_terms"] = json.loads(row["purchase_terms"]) if row["purchase_terms"] else None
        received[row["purchase_id"]].append(row)
    for purchase in purchases:
        purchase["lines"] = received[purchase["id"]]
    return dict(today=today(), products=products, orders=orders, purchases=purchases,
                contacts=records(db,"SELECT * FROM contacts ORDER BY name"),
                batches=workspace_batches(db) if catalog else [],
                ledger=records(db,"""SELECT l.*, a.name account,
                                  CASE WHEN b.kind='bank' THEN b.name END bank,
                                  CASE WHEN b.kind='cash' THEN b.name END cash_drawer,i.entered_by
                                  FROM ledger l JOIN finance_accounts a ON a.id=l.account_id
                                  LEFT JOIN cash_accounts b ON b.id=l.cash_account_id
                                  LEFT JOIN settlements s ON l.source IN ('customer_payment','supplier_payment') AND s.id=l.reference
                                  LEFT JOIN invoice_refunds r ON l.source IN ('sales_return_refund','purchase_return_refund') AND r.id=l.reference
                                  LEFT JOIN invoice_origins i
                                  ON i.kind=CASE WHEN l.source IN ('sale','customer_payment','sales_return_refund') THEN 'sale'
                                                 WHEN l.source IN ('purchase','supplier_payment','purchase_return_refund') THEN 'purchase' END
                                  AND i.invoice_id=COALESCE(s.order_id,s.purchase_id,r.order_id,r.purchase_id,l.reference)
                                  """ + (" WHERE l.id=ANY(?)" if ledger_ids is not None else "") + " ORDER BY l.created DESC,l.id DESC",
                               () if ledger_ids is None else (ledger_ids,)))


def workspace_batches(db,after=None):
    return records(db,"""SELECT b.*, COALESCE(r.quantity,0) reserved FROM batches b
        LEFT JOIN (SELECT a.batch_id,SUM(a.quantity) quantity FROM order_batches a
                   JOIN orders o ON o.id=a.order_id WHERE o.status IN ('picking','ready')
                   GROUP BY a.batch_id) r ON r.batch_id=b.id
        """ + (" WHERE b.id>? ORDER BY b.id LIMIT 601" if after is not None else " ORDER BY b.expiry,b.id"),
        () if after is None else (after,))


def workspace_price_bases(db,user):
    group=accounts.staff_group(db,user["id"],user["role"])
    if user["role"]=="admin" or (user["role"]=="sales" and (not group or "orders" in group["rights"])):
        return pricing.allowed_bases(user["role"],group)
    return []


def workspace_catalog(db,user,kind,after):
    role=user["role"]
    if kind not in ("products","batches") or role=="cashier" or (kind=="batches" and role=="sales"):
        raise accounts.AccountError("This catalogue is unavailable for your role.",403)
    rows=inventory_products(db,after) if kind=="products" else workspace_batches(db,after)
    next_id=rows[CATALOG_PAGE-1]["id"] if len(rows)>CATALOG_PAGE else None
    rows=rows[:CATALOG_PAGE]
    if kind=="products":
        bases=workspace_price_bases(db,user)
        costs=pricing.stock_costs(db,today(),bases) if pricing.COST_BASES.intersection(bases) else {}
        for row in rows:
            if bases:
                row["sale_prices"]=pricing.product_prices(row,bases,costs)
            if role!="admin":
                row.pop("price_2",None)
                row.pop("price_3",None)
            if role=="stockroom":
                row.pop("price",None)
    elif role=="stockroom":
        for row in rows:
            row.pop("cost",None)
    return {"rows":rows,"next":next_id}


def workspace_ids(db,user,kind,before=10_000_001,query="",status=""):
    role=user["role"]
    if kind=="orders":
        allowed=list(accounts.VISIBLE_ORDER_STATUSES[role]) if role!="admin" else ["picking","ready","paid","credit","cancelled"]
        allowed=[value for value in allowed if not status or status==value or
                 (status=="active" and value in ("picking","ready")) or
                 (status=="completed" and value in ("paid","credit"))]
        return [row[0] for row in db.execute("""SELECT o.id FROM orders o LEFT JOIN contacts c ON c.id=o.customer_id
            LEFT JOIN invoice_origins i ON i.kind='sale' AND i.invoice_id=o.id
            WHERE o.id<? AND o.status=ANY(?) AND (?='' OR strpos(lower(concat('SO-',lpad(o.id::text,GREATEST(4,length(o.id::text)),'0'),
                     ' ',COALESCE(c.name,'Walk-in customer'),' ',i.entered_by)),?)>0 OR EXISTS (
                SELECT 1 FROM order_lines l JOIN products p ON p.id=l.product_id
                WHERE l.order_id=o.id AND strpos(lower(p.name),?)>0))
            ORDER BY o.id DESC LIMIT ?""",(before,allowed,query,query,query,WORKSPACE_PAGE+1))]
    if role!="admin":
        raise accounts.AccountError("This history is available to administrators.",403)
    if kind=="purchases":
        return [row[0] for row in db.execute("""SELECT p.id FROM purchases p JOIN contacts c ON c.id=p.supplier_id
            LEFT JOIN invoice_origins i ON i.kind='purchase' AND i.invoice_id=p.id
            WHERE p.id<? AND strpos(lower(concat(p.invoice,' ',c.name,' ',i.entered_by)),?)>0
            ORDER BY p.id DESC LIMIT ?""",(before,query,WORKSPACE_PAGE+1))]
    if kind=="ledger":
        return [row[0] for row in db.execute("""SELECT l.id FROM ledger l JOIN finance_accounts a ON a.id=l.account_id
             WHERE l.id<? AND (?='' OR l.kind=?) AND strpos(lower(concat(l.description,' ',a.name,' ',l.kind)),?)>0
             ORDER BY l.id DESC LIMIT ?""",(before,status,status,query,WORKSPACE_PAGE+1))]
    raise ValueError("Choose a workspace list.")


def staff_state(db, user, modules, *, compact=False, detail=None):
    role = user["role"]
    if compact or detail:
        if detail:
            kind,ids=detail
            result=state(db,ids if kind=="orders" else [],ids if kind=="purchases" else [],catalog=False,
                         ledger_ids=ids if kind=="ledger" else [])
        else:
            states=["picking","ready"] if role!="cashier" else ["ready"]
            # The live queues and a small recent history are sufficient for the dashboards.
            active=[row[0] for row in db.execute("SELECT id FROM orders WHERE status=ANY(?) ORDER BY id DESC LIMIT 40",(states,))]
            recent=workspace_ids(db,user,"orders")[:WORKSPACE_PAGE]
            buying=workspace_ids(db,user,"purchases")[:12] if role=="admin" else []
            cash_log=workspace_ids(db,user,"ledger")[:WORKSPACE_PAGE] if role=="admin" else []
            result=state(db,list(set(active+recent)),buying,catalog=False,ledger_ids=cash_log)
            result["catalog_revision"]=workspace_revision(db)
            counts=db.execute("""SELECT COUNT(*) FILTER(WHERE status='picking') picking,
                COUNT(*) FILTER(WHERE status='ready') ready,
                COUNT(*) FILTER(WHERE paid_at>=?) paid_today,
                COUNT(*) FILTER(WHERE completed_at>=?) completed_today FROM orders""",(today(),today())).fetchone()
            result["queue_counts"]=dict(counts)
            if role=="cashier":
                result["queue_counts"].pop("picking")
                result["queue_counts"].pop("completed_today")
            if role=="stockroom":
                result["queue_counts"].pop("paid_today")
                result["queue_counts"].pop("completed_today")
            result["collections"]=dict(db.execute("""SELECT left(created,10),SUM(amount) FROM ledger
                WHERE created>=? AND source IN ('sale','customer_payment','sales_return_refund','open_sale_return')
                GROUP BY left(created,10)""",((date.fromisoformat(today())-timedelta(days=30)).isoformat(),)).fetchall()) if role=="admin" else {}
            result["finance_today"]={row[0]:row[1] for row in db.execute("SELECT kind,SUM(amount) FROM ledger WHERE created>=? GROUP BY kind",(today(),))} if role=="admin" else {}
    else:
        result = state(db)
    result["user"] = user
    result["roles"] = accounts.ROLES
    result["print_defaults"] = branding.print_defaults(db)
    result["print_designs"] = {size:layout["style"] for size,layout in branding.print_layouts(db).items()}
    result["can_approve_controlled"] = controlled.can_approve(db,user)
    group = accounts.staff_group(db,user["id"],role)
    bases = pricing.allowed_bases(role,group) if role == "admin" or (role == "sales" and (not group or "orders" in group["rights"])) else []
    result["sale_price_bases"] = [{"key":basis,"label":pricing.PRICE_LABELS[basis]} for basis in bases]
    if bases and result["products"]:
        costs = pricing.stock_costs(db,result["today"],bases) if pricing.COST_BASES.intersection(bases) else {}
        for product in result["products"]:
            product["sale_prices"] = pricing.product_prices(product,bases,costs)
    result["staff_rights"] = group["rights"] if group else list(accounts.GROUP_RIGHTS.get(role,{}))
    result["discount_limit"] = (10_000 if role == "admin" else group["discount_limit"] if group else 0)
    if "finance" in modules:
        result["voucher_templates"] = voucher_templates(db,user,group)
    expiry_preference = db.execute("SELECT expiry_alert_days FROM inventory_preferences WHERE id=1").fetchone()
    result["expiry_alert_days"] = expiry_preference[0] if expiry_preference else 60
    result["pages"] = accounts.PAGES[role]
    result["pharmacy_name"] = db.execute("SELECT name FROM pharmacy_profile WHERE id=1").fetchone()["name"]
    result["can_close_cash"] = role=="admin" or (role=="cashier" and "paid" in result["staff_rights"])
    result["banks"] = treasury.choices(db) if role in ("admin","cashier") else []
    result["inventory_categories"] = records(db,"SELECT id,name FROM inventory_categories ORDER BY name_key") if role in ("admin","stockroom") else []
    if role == "admin":
        result["users"] = accounts.users(db)
        download = db.execute("SELECT created FROM activity_log WHERE entity='backup' ORDER BY id DESC LIMIT 1").fetchone()
        result["last_backup"] = download[0] if download else None
        if "returns" in modules:
            result["open_sale_returns"] = records(db,"""SELECT r.*,COALESCE(c.name,'Walk-in customer') customer,a.staff_name
                FROM open_sale_returns r LEFT JOIN contacts c ON c.id=r.customer_id
                LEFT JOIN activity_log a ON a.entity='open sales return' AND a.entity_id=r.id ORDER BY r.id DESC LIMIT 100""")
        result["staff_groups"] = [accounts.group_record(row) for row in records(db,"SELECT * FROM staff_groups ORDER BY name")]
        result["group_rights"] = accounts.GROUP_RIGHTS
        result["price_rule_options"] = pricing.PRICE_LABELS
        result["cash_route_options"] = treasury.CASH_ROUTES
        if "purchases" in modules:
            result["purchase_drafts"] = records(db,"""SELECT d.*,c.name supplier FROM purchase_drafts d
                JOIN contacts c ON c.id=d.supplier_id ORDER BY d.updated DESC,d.id DESC""")
            for draft in result["purchase_drafts"]:
                draft.update(json.loads(draft.pop("payload")))
        result["finance_accounts"] = records(db,"SELECT * FROM finance_accounts ORDER BY name")
        result["cash_accounts"] = treasury.balances(db)
        purchase_activity = defaultdict(list)
        for entry in records(db,"""SELECT entity_id,action,staff_name,created,details FROM activity_log
                                  WHERE entity='purchase' AND entity_id=ANY(?) ORDER BY id""",([p["id"] for p in result["purchases"]],)):
            purchase_activity[entry["entity_id"]].append(entry)
        payment_rows = defaultdict(list)
        for item in records(db,"""SELECT s.*,b.name bank FROM settlements s
                                LEFT JOIN cash_accounts b ON b.id=s.cash_account_id AND b.kind='bank'
                                WHERE s.purchase_id=ANY(?) ORDER BY s.id""",([p["id"] for p in result["purchases"]],)):
            payment_rows[item["purchase_id"]].append(item)
        for purchase in result["purchases"]:
            purchase["activity"] = purchase_activity[purchase["id"]]
            purchase["payments"] = payment_rows[purchase["id"]]
        balances = finance.balances(db)
        for contact in result["contacts"]:
            contact["balance"] = balances.get(contact["id"],0)
    else:
        for product in result["products"]:
            product.pop("price_2",None)
            product.pop("price_3",None)
        visible = accounts.VISIBLE_ORDER_STATUSES[role]
        result["orders"] = [order for order in result["orders"] if order["status"] in visible]
        result["purchases"] = []
        result["ledger"] = []
        result["contacts"] = [contact for contact in result["contacts"] if contact["kind"] == "customer"] if role == "sales" else []
        if role == "cashier":
            result["products"] = []
        if role == "stockroom":
            for product in result["products"]:
                product.pop("price")
            for order in result["orders"]:
                for line in order["lines"]:
                    line.pop("price")
                    line.pop("directions",None)
                order.pop("total")
                order.pop("due")
                order.pop("refund_due")
                order.pop("returned")
                order.pop("net_total")
                order.pop("exchange_applied",None)
                order.pop("exchange_available",None)
        result["batches"] = [
            {key:value for key,value in batch.items() if key != "cost"}
            for batch in result["batches"]
        ] if role == "stockroom" else []
    controlled.order_statuses(db,result["orders"],role=="admin" or result["can_approve_controlled"])
    activity = defaultdict(list)
    for entry in records(db, """SELECT order_id,status,created,staff_name name FROM order_activity WHERE order_id=ANY(?) ORDER BY created,seq""",([o["id"] for o in result["orders"]],)):
        activity[entry["order_id"]].append(entry)
    for entry in records(db, """SELECT entity_id,created,staff_name name,details,'receipt' status
                              FROM activity_log WHERE entity='sale' AND action='Received customer payment' AND entity_id=ANY(?) ORDER BY id""",
                         ([o["id"] for o in result["orders"]],)):
        activity[entry["entity_id"]].append(entry)
    for order in result["orders"]:
        order["activity"] = sorted(activity[order["id"]],key=lambda entry:entry["created"])
    return result


def clean(data, key, required=True):
    value = data.get(key, "")
    if not isinstance(value, str):
        raise ValueError(f"Invalid {key}.")
    value = value.strip()
    if (required and not value) or len(value) > 250:
        raise ValueError(f"Enter a valid {key.replace('_',' ')}.")
    return value


def integer(value, minimum=1):
    if isinstance(value, bool) or not str(value).lstrip("-").isdigit():
        raise ValueError("Enter a whole number.")
    number = int(value)
    if not minimum <= number <= 10_000_000:
        raise ValueError("Quantity is outside the allowed range.")
    return number


def money(value, minimum=0):
    try:
        amount = Decimal(str(value)) * 100
        if not amount.is_finite() or not minimum <= amount <= 10_000_000_000 or amount != amount.to_integral_value():
            raise ValueError
        return int(amount)
    except (InvalidOperation, ValueError):
        raise ValueError("Enter a valid PKR amount with up to two decimal places.") from None


def contact_id(db, value, kind):
    identifier = integer(value)
    if not db.execute("SELECT 1 FROM contacts WHERE id=? AND kind=?", (identifier,kind)).fetchone():
        raise ValueError(f"Choose a valid {kind}.")
    return identifier


def product_row(db, value):
    row = db.execute("SELECT * FROM products WHERE id=?", (integer(value),)).fetchone()
    if row is None:
        raise ValueError("Choose a valid product.")
    return row


def sellable(db, product_id):
    return db.execute("SELECT COALESCE(SUM(quantity),0) FROM batches WHERE product_id=? AND expiry>=?",
                      (product_id,today())).fetchone()[0]


def reserved(db, product_id):
    return db.execute("""SELECT COALESCE(SUM(a.quantity),0) FROM order_batches a JOIN orders o ON o.id=a.order_id
                       JOIN batches b ON b.id=a.batch_id WHERE b.product_id=? AND b.expiry>=?
                       AND o.status IN ('picking','ready')""",(product_id,today())).fetchone()[0]


def reserved_batch(db, batch_id):
    return db.execute("""SELECT COALESCE(SUM(a.quantity),0) FROM order_batches a JOIN orders o ON o.id=a.order_id
                         WHERE a.batch_id=? AND o.status IN ('picking','ready')""", (batch_id,)).fetchone()[0]


def reserve_batches(db, order_id, product_id, quantity):
    batches = records(db, """SELECT id,quantity FROM batches WHERE product_id=? AND expiry>=? AND quantity>0
                          ORDER BY expiry,id""", (product_id,today()))
    for batch in batches:
        free = batch["quantity"] - reserved_batch(db,batch["id"])
        take = min(quantity,free)
        if take > 0:
            db.execute("INSERT INTO order_batches(order_id,batch_id,quantity) VALUES (?,?,?)", (order_id,batch["id"],take))
            quantity -= take
        if not quantity:
            return
    raise ValueError("There is insufficient unexpired stock to reserve this order.")


def line_items(data):
    lines = data.get("lines")
    if not isinstance(lines,list) or not 1 <= len(lines) <= 100 or not all(isinstance(line,dict) for line in lines):
        raise ValueError("Add at least one valid item.")
    return lines


def ledger(db, kind, category, description, amount, source=None, reference=None, *, method=None, cash_account=None):
    account = finance.system_account(db,kind,category)
    return finance.post_entry(db,account,description,amount,now(),source,reference,method=method,cash_account=cash_account)


def cash_destination(db, data, method, route=None, fallback_drawer=None):
    bank = data.get("bank_id")
    drawer = data.get("_cash_routes",{}).get(route,fallback_drawer)
    return treasury.destination(db,method,integer(bank) if bank not in (None,"") else None,drawer)


DOSE_TIMES = ("morning","afternoon","evening")


def medicine_directions(value):
    if value is None:
        return None
    if not isinstance(value,dict):
        raise ValueError("Enter valid medication directions.")
    note = clean(value,"note",False)
    schedule = {time:clean(value,time,False) for time in DOSE_TIMES}
    if any(schedule.values()):
        if not all(re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,2})?",amount) for amount in schedule.values()):
            raise ValueError("Complete Morning, Afternoon, and Evening with a quantity, or leave all three blank. Use 0 for a skipped time.")
        doses = {time:Decimal(amount) for time,amount in schedule.items()}
        if not any(doses.values()):
            raise ValueError("Enter at least one dose or leave the full schedule blank.")
        schedule = {time:format(amount.normalize(),"f") for time,amount in doses.items()}
    else:
        schedule = None
    return {"schedule":schedule,"note":note} if schedule or note else None


def create_order(db, data):
    customer = contact_id(db,data["customer_id"],"customer") if data.get("customer_id") else None
    exchange_from = None
    if data.get("exchange_from") not in (None,""):
        exchange_from=integer(data["exchange_from"])
        source=returns.invoice_balance(db,"sale",exchange_from)
        if not source or source["balance"]>=0:
            raise accounts.AccountError("This invoice has no refund credit available.",409)
        if customer != source["contact_id"]:
            raise ValueError("The replacement must use the customer from the original invoice.")
    channel = data.get("sale_channel","cash_sale")
    if channel not in ("cash_sale","point_of_sale"):
        raise ValueError("Choose Cash Sale or Point of Sale.")
    slip_type = data["slip_type"] if "slip_type" in data else branding.print_defaults(db)["sale_template"]
    if slip_type not in ("normal","doctor"):
        raise ValueError("Choose Normal Slip or Doctor Slip.")
    quantities = defaultdict(int)
    quoted_prices = {}
    directions_by_product = {}
    for line in line_items(data):
        product_id = integer(line.get("product_id"))
        quantities[product_id] += integer(line.get("quantity"))
        if slip_type == "doctor":
            directions = medicine_directions(line.get("directions"))
            if product_id in directions_by_product and directions_by_product[product_id] != directions:
                raise ValueError("Use one set of directions per product on a Doctor Slip.")
            directions_by_product[product_id] = directions
        if "quoted_price" in line:
            quote = line["quoted_price"]
            if type(quote) is not int or quote < 0:
                raise ValueError("Refresh the quoted sale price and try again.")
            if product_id in quoted_prices and quoted_prices[product_id] != quote:
                raise ValueError("Choose the same pricing method for each line of an item.")
            quoted_prices[product_id] = quote
    total = 0
    entries = []
    has_controlled = False
    basis = data.get("_sale_price_basis",pricing.DEFAULT_PRICE)
    costs = pricing.stock_costs(db,today(),[basis]) if basis in pricing.COST_BASES else {}
    for product_id, quantity in quantities.items():
        product = product_row(db,product_id)
        has_controlled = has_controlled or bool(product["controlled"])
        available = sellable(db,product_id)-reserved(db,product_id)
        if quantity > available:
            raise ValueError(f"{product['name']} has {max(0,available)} units available.")
        base = pricing.product_prices(product,[basis],costs).get(basis)
        if base is None:
            raise ValueError(f"{pricing.PRICE_LABELS[basis]} is unavailable for {product['name']}.")
        if product_id in quoted_prices and quoted_prices[product_id] != base:
            raise accounts.AccountError(f"The price for {product['name']} changed. Reopen New sale to see the current price.",409)
        price = base-apply_percentage(base,data.get("_discount_rate",0))
        total += quantity * price
        directions = directions_by_product.get(product_id)
        entries.append((product_id,quantity,price,json.dumps(directions) if directions else None,product["controlled"]))
    prescription = controlled_fields(data) if has_controlled else None
    order_id = db.execute("""INSERT INTO orders(customer_id,status,created,total,notes,discount_rate,sale_price_basis,sale_channel,slip_type)
                          VALUES (?,?,?,?,?,?,?,?,?)""",
                          (customer,"picking",now(),total,clean(data,"notes",False),data.get("_discount_rate",0),basis,channel,slip_type)).lastrowid
    if data.get("_client_staff_id"):
        db.execute("UPDATE orders SET client_key=?,client_staff_id=? WHERE id=?",
                   (data["client_key"].strip(),data["_client_staff_id"],order_id))
    db.executemany("INSERT INTO order_lines(order_id,product_id,quantity,price,directions,controlled) VALUES (?,?,?,?,?,?)",
                   [(order_id,*line) for line in entries])
    if exchange_from:
        db.execute("INSERT INTO sale_exchanges(target_order_id,source_order_id) VALUES (?,?)",(order_id,exchange_from))
    if prescription:
        db.execute("INSERT INTO controlled_prescriptions(order_id,prescription_ref,prescriber) VALUES (?,?,?)",
                   (order_id,prescription["prescription_ref"],prescription["prescriber"]))
    for product_id, quantity, _price, _directions, _controlled in entries:
        reserve_batches(db,order_id,product_id,quantity)
    return order_id


def controlled_fields(data):
    return {key:clean(data,key) for key in ("prescription_ref","prescriber")}


def approve_controlled_order(db, data):
    identifier=integer(data.get("id"))
    controlled.approve(db,identifier,controlled_fields(data),data["_actor"],now())
    return identifier


def change_order(db, data):
    identifier = integer(data.get("id"))
    order = db.execute("SELECT * FROM orders WHERE id=?", (identifier,)).fetchone()
    action = data.get("action")
    allowed = {"ready": ("picking",), "paid": ("ready",), "credit": ("ready",), "cancelled": ("picking","ready")}
    if not order or order["status"] not in allowed.get(action,()):
        raise ValueError("This order has already changed or cannot move to that step.")
    if action in ("ready","paid","credit") and controlled.required(db,identifier) and not controlled.approved(db,identifier):
        raise accounts.AccountError("Awaiting pharmacist approval.",409)
    batches = records(db, """SELECT a.*,b.expiry,b.cost FROM order_batches a JOIN batches b ON b.id=a.batch_id
                          WHERE a.order_id=?""",(identifier,))
    if action in ("ready","paid","credit") and (not batches or any(batch["expiry"] < today() for batch in batches)):
        raise ValueError("A reserved batch has expired. Cancel the order and create a new one with current stock.")
    if action in ("paid","credit"):
        paid = action == "paid"
        exchange=db.execute("SELECT source_order_id FROM sale_exchanges WHERE target_order_id=?",(identifier,)).fetchone()
        stamp = now()
        applied=0
        if exchange:
            if not paid:
                raise ValueError("Settle the replacement at the cash counter.")
            source=returns.invoice_balance(db,"sale",exchange["source_order_id"])
            applied=min(order["total"],max(0,-source["balance"]))
            if integer(data.get("quoted_credit"),0)!=applied:
                raise accounts.AccountError("The available return credit changed. Refresh the order before taking payment.",409)
            db.execute("UPDATE sale_exchanges SET amount=?,applied_at=?,staff_name=? WHERE target_order_id=?",
                       (applied,stamp,data["_payment_actor"],identifier))
        collected=order["total"]-applied
        payment = (data.get("payment") if collected or not exchange else "Return credit") if paid else "On account"
        if paid and (collected or not exchange) and payment not in finance.PAYMENT_METHODS:
            raise ValueError("Choose a payment method.")
        if not paid and (order["customer_id"] is None or order["total"] <= 0):
            raise ValueError("An on-account sale requires a named customer and a positive total.")
        for batch in batches:
            db.execute("UPDATE batches SET quantity=quantity-? WHERE id=?", (batch["quantity"],batch["batch_id"]))
            db.execute("UPDATE order_batches SET unit_cost=? WHERE order_id=? AND batch_id=?",
                       (batch["cost"],identifier,batch["batch_id"]))
        cash_account = cash_destination(db,data,payment,order["sale_channel"]) if paid and (collected or not exchange) else None
        credit_drawer = data.get("_cash_routes",{}).get("credit_sale") if not paid else None
        db.execute("""UPDATE orders SET status=?,payment=?,completed_at=?,paid_at=?,cash_account_id=?,credit_cash_account_id=?
                    WHERE id=?""",(action,payment,stamp,stamp if paid else None,cash_account,credit_drawer,identifier))
        if paid:
            if order["customer_id"] is not None:
                if applied:
                    finance.settlement(db,"customer",identifier,applied,"Return credit",stamp)
                if collected or not exchange:
                    finance.settlement(db,"customer",identifier,collected,payment,stamp,cash_account)
            if collected or not exchange:
                ledger(db,"income","Sales",f"Sale #{identifier}",collected,"sale",identifier,
                       method=payment,cash_account=cash_account)
    else:
        db.execute("UPDATE orders SET status=? WHERE id=?", (action,identifier))
    return identifier


def percentage(value):
    rate = money(value or "0")
    if rate > 10_000:
        raise ValueError("Enter a percentage between 0 and 100.")
    return rate


def apply_percentage(amount, rate):
    return (amount*rate+5_000)//10_000


def purchase_details(db, data):
    supplier = contact_id(db,data.get("supplier_id"),"supplier")
    invoice = clean(data,"invoice")
    lines = []
    for line in line_items(data):
        product = product_row(db,line.get("product_id"))
        lot = clean(line,"lot")
        expiry = date.fromisoformat(clean(line,"expiry")).isoformat()
        if expiry < today():
            raise ValueError("Received batches must have an expiry date of today or later.")
        quantity = integer(line.get("quantity"))
        bonus = integer(line.get("bonus") or 0,0)
        basis = line.get("purchase_unit","unit")
        if basis not in ("unit","pack"):
            raise ValueError("Choose units or packs.")
        pack_size = product["pack_size"] if basis == "pack" else 1
        if basis == "pack" and "pack_size" in line and integer(line["pack_size"]) != pack_size:
            raise accounts.AccountError("This product's pack size changed. Reopen the purchase and review its quantities.",409)
        received = integer((quantity+bonus)*pack_size)
        cost = money(line.get("cost"))
        gross = quantity*cost
        if gross > 10_000_000_000_000:
            raise ValueError("Purchase line amount is too large.")
        kind = line.get("discount_kind","amount")
        if kind not in ("amount","percent"):
            raise ValueError("Choose a flat or percentage discount.")
        discount_input = line.get("discount") or "0"
        discount = apply_percentage(gross,percentage(discount_input)) if kind == "percent" else money(discount_input)
        if discount > gross:
            raise ValueError("The discount exceeds the purchase line amount.")
        discounted = gross-discount
        gst = percentage(line.get("gst"))
        advance = percentage(line.get("advance_tax"))
        gst_amount = apply_percentage(discounted,gst)
        advance_amount = apply_percentage(discounted,advance)
        total = discounted+gst_amount+advance_amount
        terms = dict(quantity=quantity,bonus=bonus,purchase_unit=basis,pack_size=pack_size,
                     cost=str(Decimal(cost)/100),discount_kind=kind,discount=str(discount_input),
                     gst=str(Decimal(gst)/100),advance_tax=str(Decimal(advance)/100),
                     discount_amount=discount,gst_amount=gst_amount,advance_amount=advance_amount)
        lines.append(dict(product_id=product["id"],lot=lot,expiry=expiry,quantity=received,
                          cost=(total+received//2)//received,total=total,terms=terms))
    return supplier,invoice,lines


BULK_RECEIVING_HEADER = ("sku","batch","expiry","quantity","cost","purchase_unit","bonus","discount_kind","discount","gst","advance_tax")


def prepare_bulk_receiving(db,data):
    source=data.get("csv")
    workbook=data.get("xlsx")
    if workbook:
        iterator=product_spreadsheet.read_rows(workbook,100)
    elif isinstance(source,str) and source.strip():
        reader=csv.reader(io.StringIO(source.removeprefix("\ufeff"),newline=""),strict=True)
        iterator=((reader.line_num,row) for row in reader)
    else:
        raise ValueError("Choose an Excel or CSV receiving file.")
    try:
        headers=[str(field).strip().lower() for field in next(iterator,(0,[]))[1]]
        if len(headers)!=len(set(headers)) or set(BULK_RECEIVING_HEADER[:5])-set(headers) or set(headers)-set(BULK_RECEIVING_HEADER):
            raise ValueError("Use the receiving template columns. SKU, batch, expiry, quantity and cost are required.")
        prepared=[]
        expected={}
        issues=[]
        for row_number,row in iterator:
            if not any(str(value).strip() for value in row):
                continue
            if len(prepared)+len(issues)>=100:
                raise ValueError("Upload up to 100 batch rows per supplier invoice.")
            try:
                if len(row)>len(headers):
                    raise ValueError("This row has more values than the header.")
                fields={key:str(value).strip() for key,value in zip(headers,row)}
                sku=clean(fields,"sku")
                item=db.execute("SELECT id,name FROM products WHERE sku=?",(sku,)).fetchone()
                if not item:
                    raise ValueError(f"SKU {sku} does not match an existing product.")
                batch=clean({"batch":fields.get("batch","")},"batch")
                line={key:value for key,value in fields.items() if value and key not in ("sku","batch")}
                line.update(product_id=item["id"],lot=batch)
                _,_,details=purchase_details(db,{**data,"lines":[line]})
                existing=db.execute("SELECT expiry FROM batches WHERE product_id=? AND lot=?",(item["id"],batch)).fetchone()
                batch_key=(item["id"],batch.casefold())
                previous=expected.get(batch_key)
                if (existing and existing["expiry"]!=details[0]["expiry"]) or (previous and previous!=details[0]["expiry"]):
                    raise ValueError(f"Batch {batch} already has a different expiry date.")
                expected[batch_key]=details[0]["expiry"]
                prepared.append((line,dict(sku=sku,name=item["name"],batch=batch,quantity=details[0]["quantity"],total=details[0]["total"])))
            except ValueError as error:
                issues.append({"row":row_number,"message":str(error)})
    except csv.Error as error:
        raise ValueError("This CSV could not be read.") from error
    if not prepared and not issues:
        raise ValueError("Add at least one batch to the receiving file.")
    return prepared,issues


def bulk_receive(db,user,data):
    mode=data.get("mode")
    if mode not in ("preview","post"):
        raise ValueError("Choose preview or post.")
    supplier=contact_id(db,data.get("supplier_id"),"supplier")
    invoice=clean(data,"invoice")
    if db.execute("SELECT 1 FROM purchases WHERE supplier_id=? AND invoice=?",(supplier,invoice)).fetchone():
        raise accounts.AccountError("This supplier invoice has already been posted.",409)
    prepared,issues=prepare_bulk_receiving(db,data)
    # Check settlement details before showing a successful preview.
    if data.get("paid") is True:
        method=data.get("method")
        if method not in finance.PAYMENT_METHODS:
            raise ValueError("Choose a payment method.")
        cash_destination(db,data,method,"payment_transaction")
    result={"count":len(prepared),"issues":issues,"rows":[row for _,row in prepared],"total":sum(row["total"] for _,row in prepared)}
    if mode=="post" and not issues:
        if data.get("reviewed_rows")!=result["rows"]:
            raise accounts.AccountError("The receipt changed since review. Review the file again before posting.",409)
        identifier=receive_purchase(db,{**data,"lines":[line for line,_ in prepared]})
        audit_change(db,user,"/api/purchases",identifier,data)
        mark_catalog_changed(db)
        result["id"]=identifier
    return result


def current_purchase_draft(db, data):
    identifier = integer(data["draft_id"])
    revision = integer(data.get("revision"))
    draft = db.execute("SELECT id,revision FROM purchase_drafts WHERE id=?",(identifier,)).fetchone()
    if not draft or draft["revision"] != revision:
        raise accounts.AccountError("This draft was changed or posted. Reopen Purchases to see the current version.",409)
    return identifier


def save_purchase_draft(db, data):
    identifier = current_purchase_draft(db,data) if data.get("draft_id") is not None else None
    supplier,invoice,lines = purchase_details(db,data)
    if db.execute("SELECT 1 FROM purchases WHERE supplier_id=? AND invoice=?",(supplier,invoice)).fetchone():
        raise accounts.AccountError("That supplier invoice has already been posted.",409)
    total = sum(line["total"] for line in lines)
    saved_lines = [dict(product_id=line["product_id"],lot=line["lot"],expiry=line["expiry"],**line["terms"]) for line in lines]
    payload = json.dumps(dict(lines=saved_lines,paid=data.get("paid") is True,method=data.get("method"),bank_id=data.get("bank_id")))
    if identifier is None:
        return db.execute("""INSERT INTO purchase_drafts(supplier_id,invoice,payload,total,updated)
            VALUES (?,?,?,?,?)""",(supplier,invoice,payload,total,now())).lastrowid
    db.execute("""UPDATE purchase_drafts SET supplier_id=?,invoice=?,payload=?,total=?,updated=?,revision=revision+1
        WHERE id=?""",(supplier,invoice,payload,total,now(),identifier))
    return identifier


def receive_purchase(db, data):
    draft_id = current_purchase_draft(db,data) if data.get("draft_id") is not None else None
    supplier,invoice,lines = purchase_details(db,data)
    existing_draft = db.execute("SELECT id FROM purchase_drafts WHERE supplier_id=? AND invoice=?",(supplier,invoice)).fetchone()
    if existing_draft and existing_draft["id"] != draft_id:
        raise accounts.AccountError("A draft already exists for this supplier invoice. Open that draft to post it.",409)
    identifier = db.execute("INSERT INTO purchases(supplier_id,invoice,created,total) VALUES (?,?,?,0)",
                            (supplier,invoice,now())).lastrowid
    total = 0
    for line in lines:
        product_id,lot,expiry,quantity,cost = (line[key] for key in ("product_id","lot","expiry","quantity","cost"))
        batch = db.execute("SELECT * FROM batches WHERE product_id=? AND lot=?",(product_id,lot)).fetchone()
        if batch and batch["expiry"] != expiry:
            raise ValueError(f"Batch {lot} already has a different expiry date.")
        if batch:
            batch_id = batch["id"]
            combined = quantity+batch["quantity"]
            value = line["total"]+batch["quantity"]*batch["cost"]
            db.execute("UPDATE batches SET quantity=?,cost=? WHERE id=?", (combined,(value+combined//2)//combined,batch_id))
        else:
            batch_id = db.execute("INSERT INTO batches(product_id,lot,expiry,cost,quantity) VALUES (?,?,?,?,?)",
                                  (product_id,lot,expiry,cost,quantity)).lastrowid
        db.execute("""INSERT INTO purchase_lines(purchase_id,batch_id,quantity,cost,line_total,purchase_terms)
                   VALUES (?,?,?,?,?,?)""",(identifier,batch_id,quantity,cost,line["total"],json.dumps(line["terms"])))
        total += line["total"]
    db.execute("UPDATE purchases SET total=? WHERE id=?",(total,identifier))
    if data.get("paid") is True and total:
        pay_purchase(db,{"id":identifier,"method":data.get("method",""),"bank_id":data.get("bank_id"),
                         "_cash_routes":data.get("_cash_routes",{})})
    if draft_id is not None:
        db.execute("DELETE FROM purchase_drafts WHERE id=?",(draft_id,))
    return identifier


def pay_purchase(db, data):
    identifier = integer(data.get("id"))
    purchase = db.execute("SELECT * FROM purchases WHERE id=?", (identifier,)).fetchone()
    if not purchase or purchase["paid_at"]:
        raise ValueError("The invoice is missing or has already been paid.")
    remaining = returns.invoice_balance(db,"purchase",identifier)["balance"]
    if remaining <= 0:
        raise ValueError("This supplier invoice has no outstanding balance.")
    amount = money(data["amount"],1) if "amount" in data else remaining
    if amount > remaining:
        raise ValueError("Payment exceeds the remaining supplier balance.")
    method = data.get("method","")
    if method and method not in finance.PAYMENT_METHODS:
        raise ValueError("Choose a valid payment method.")
    cash_account = cash_destination(db,data,method,"payment_transaction")
    stamp = now()
    payment_id = finance.settlement(db,"supplier",identifier,amount,method,stamp,cash_account)
    if amount == remaining:
        db.execute("UPDATE purchases SET paid_at=? WHERE id=?", (stamp,identifier))
    ledger(db,"expense","Inventory purchases",f"Invoice {purchase['invoice']}",amount,"supplier_payment",payment_id,
           method=method,cash_account=cash_account)
    return identifier


def pay_customer(db, data):
    identifier = integer(data.get("id"))
    order = db.execute("SELECT * FROM orders WHERE id=? AND status='credit'",(identifier,)).fetchone()
    if not order:
        raise ValueError("This sale has no outstanding customer balance.")
    amount = money(data.get("amount"),1)
    remaining = returns.invoice_balance(db,"sale",identifier)["balance"]
    if amount > remaining:
        raise ValueError("Payment exceeds the remaining customer balance.")
    method = data.get("method")
    if method not in finance.PAYMENT_METHODS:
        raise ValueError("Choose a valid payment method.")
    cash_account = cash_destination(db,data,method,"receipt_transaction",order["credit_cash_account_id"])
    stamp = now()
    payment_id = finance.settlement(db,"customer",identifier,amount,method,stamp,cash_account)
    if amount == remaining:
        db.execute("UPDATE orders SET status='paid',paid_at=? WHERE id=?",(stamp,identifier))
    ledger(db,"income","Sales",f"Customer payment · SO-{identifier:04d}",amount,"customer_payment",payment_id,
           method=method,cash_account=cash_account)
    return identifier


def return_request_key(db, table, data):
    key = clean(data,"request_key",False) or None
    if key and db.execute(f"SELECT 1 FROM {table} WHERE request_key=?",(key,)).fetchone():
        raise accounts.AccountError("This request was already recorded. Reopen the invoice to see the result.",409)
    return key


def create_invoice_return(db, data):
    kind = data.get("kind")
    identifier = integer(data.get("invoice_id"))
    reason = clean(data,"reason")
    key = return_request_key(db,"invoice_returns",data)
    lines = [{**line,"quantity":integer(line.get("quantity"))} for line in line_items(data)]
    return returns.create(db,kind,identifier,lines,reason,now(),today(),key)


def create_open_sale_return(db, data):
    key = return_request_key(db,"open_sale_returns",data)
    if not key:
        raise ValueError("Open a new return form before recording this refund.")
    reason = clean(data,"reason")
    customer = contact_id(db,data["customer_id"],"customer") if data.get("customer_id") else None
    lines = []
    seen = set()
    for line in line_items(data):
        product = product_row(db,line.get("product_id"))
        quantity = integer(line.get("quantity"))
        price = money(line.get("price"),1)
        if price > product["price"] or product["id"] in seen:
            raise ValueError("Add each product once and enter a refund rate no higher than its current selling price.")
        seen.add(product["id"])
        lines.append((product["id"],quantity,price))
    total = sum(quantity*price for _,quantity,price in lines)
    if total > 10_000_000_000:
        raise ValueError("The return amount is too large.")
    stamp = now()
    account = cash_destination(db,data,"Cash","cash_return")
    identifier = db.execute("""INSERT INTO open_sale_returns(customer_id,total,reason,created,request_key)
        VALUES (?,?,?,?,?)""",(customer,total,reason,stamp,key)).lastrowid
    db.executemany("INSERT INTO open_sale_return_lines(return_id,product_id,quantity,price) VALUES (?,?,?,?)",
                   [(identifier,*line) for line in lines])
    ledger(db,"income","Sales returns",f"Open cash return · OSR-{identifier:04d}",-total,"open_sale_return",identifier,
           method="Cash",cash_account=account)
    return identifier


def refund_invoice_return(db, data):
    kind = data.get("kind")
    identifier = integer(data.get("invoice_id"))
    amount = money(data.get("amount"),1)
    method = data.get("method")
    if method not in finance.PAYMENT_METHODS:
        raise ValueError("Choose a valid refund payment method.")
    route = "receipt_transaction"
    if kind == "sale":
        order = db.execute("SELECT payment FROM orders WHERE id=?",(identifier,)).fetchone()
        route = "credit_return" if order and order["payment"] == "On account" else "cash_return"
    account = cash_destination(db,data,method,route)
    key = return_request_key(db,"invoice_refunds",data)
    refund_id = returns.refund(db,kind,identifier,amount,method,account,now(),key)
    reference = invoice_reference(db,kind,identifier)
    if kind == "sale":
        ledger(db,"income","Sales returns",f"Customer refund · {reference}",-amount,"sales_return_refund",refund_id,
               method=method,cash_account=account)
    else:
        ledger(db,"expense","Purchase returns",f"Supplier refund · {reference}",-amount,"purchase_return_refund",refund_id,
               method=method,cash_account=account)
    return refund_id


def invoice_reference(db, kind, identifier):
    if kind == "sale":
        return audit.order_reference(identifier)
    return db.execute("SELECT invoice FROM purchases WHERE id=?",(identifier,)).fetchone()[0]


def save_contact(db, data):
    kind = data.get("kind")
    if kind not in ("customer","supplier"):
        raise ValueError("Choose a valid contact type.")
    fields = (clean(data,"name"),clean(data,"phone",False),clean(data,"address",False))
    if data.get("id"):
        identifier = contact_id(db,data["id"],kind)
        db.execute("UPDATE contacts SET name=?,phone=?,address=? WHERE id=?",(*fields,identifier))
    else:
        identifier = db.execute("INSERT INTO contacts(kind,name,phone,address) VALUES (?,?,?,?)",(kind,*fields)).lastrowid
    if kind == "supplier":
        for key in ("contact_person","alias"):
            if key in data:
                db.execute(f"UPDATE contacts SET {key}=? WHERE id=?",(clean(data,key,False),identifier))
    return identifier


def product_fields(data):
    return (clean(data,"name"),clean(data,"sku",False),clean(data,"category"),clean(data,"unit"),
            money(data.get("price")),integer(data.get("reorder"),0))


# Generated barcodes are EAN-13 codes in the GS1 "200" in-store prefix, which is reserved
# for numbers a retailer assigns itself, so they never clash with manufacturer barcodes.
BARCODE_PREFIX = "200"


def ean13_check_digit(digits):
    total = sum(int(digit) * (3 if index % 2 else 1) for index, digit in enumerate(digits))
    return str((10 - total % 10) % 10)


def next_barcode(db):
    latest = db.execute("""SELECT MAX(substr(sku,4,9)) FROM products
                           WHERE sku ~ ?""",(f"^{BARCODE_PREFIX}[0-9]{{10}}$",)).fetchone()[0]
    number = int(latest or 0) + 1
    if number > 999_999_999:
        raise ValueError("No generated barcodes remain. Enter a barcode for this product.")
    body = f"{BARCODE_PREFIX}{number:09d}"
    return body + ean13_check_digit(body)


def with_barcode(db, fields):
    name,sku,category,unit,price,reorder = fields
    return name,sku or next_barcode(db),category,unit,price,reorder


def inventory_category(db, name, create=False):
    existing = db.execute("SELECT id,name FROM inventory_categories WHERE name_key=?",(name.casefold(),)).fetchone()
    if existing is not None:
        if create:
            raise accounts.AccountError("That inventory category already exists.",409)
        return existing
    identifier = db.execute("INSERT INTO inventory_categories(name,name_key) VALUES (?,?)",(name,name.casefold())).lastrowid
    return {"id":identifier,"name":name}


def add_inventory_category(db, data):
    return inventory_category(db,clean(data,"name"),create=True)["id"]


def categorize_product(db, fields):
    name,sku,category,unit,price,reorder = fields
    existing = inventory_category(db,category)
    return name,sku,existing["name"],unit,price,reorder


def insert_product(db, fields):
    return db.execute("INSERT INTO products(name,sku,category,unit,price,reorder) VALUES (?,?,?,?,?,?)",fields).lastrowid


def save_medicine_details(db, identifier, fields):
    if fields:
        assignments = ",".join(f"{column}=?" for column in fields)
        db.execute(f"UPDATE products SET {assignments} WHERE id=?",(*fields.values(),identifier))


def medicine_details(data):
    return {key:clean(data,key,False) for key in PRODUCT_MEDICINE_FIELDS if key in data}


def save_product(db, data):
    fields = with_barcode(db,categorize_product(db,product_fields(data)))
    if data.get("id"):
        identifier = product_row(db,data["id"])["id"]
        db.execute("UPDATE products SET name=?,sku=?,category=?,unit=?,price=?,reorder=? WHERE id=?",(*fields,identifier))
    else:
        identifier = insert_product(db,fields)
    save_medicine_details(db,identifier,medicine_details(data))
    if "controlled" in data:
        controlled.set_product_flag(db,identifier,data["controlled"])
    if "pack_size" in data:
        db.execute("UPDATE products SET pack_size=? WHERE id=?",(integer(data["pack_size"]),identifier))
    if "manufacturer" in data:
        db.execute("UPDATE products SET manufacturer=? WHERE id=?",(clean(data,"manufacturer",False),identifier))
    for column in ("price_2","price_3"):
        if column in data:
            value = data[column]
            db.execute(f"UPDATE products SET {column}=? WHERE id=?",(money(value) if value not in (None,"") else None,identifier))
    return identifier


PRODUCT_IMPORT_LIMIT = 5000
PRODUCT_IMPORT_HEADER = ("name","sku","category","unit","price","reorder","batch","expiry","quantity","cost",*PRODUCT_MEDICINE_FIELDS)
PRODUCT_IMPORT_REQUIRED = set(PRODUCT_IMPORT_HEADER[:5])
PRODUCT_IMPORT_BATCH = ("batch","expiry","quantity","cost")
PRODUCT_IMPORT_COLUMNS = set(PRODUCT_IMPORT_HEADER)


def read_product_import(db, source, workbook=None):
    excel = workbook is not None
    if excel:
        rows = product_spreadsheet.read_rows(workbook,PRODUCT_IMPORT_LIMIT)
    else:
        if not isinstance(source,str) or not source.strip():
            raise ValueError("Choose an Excel or CSV file, or paste CSV text.")
        reader = csv.reader(io.StringIO(source.removeprefix("\ufeff"),newline=""),strict=True)
        rows = ((reader.line_num,row) for row in reader)
    existing = {row["sku"].lower() for row in db.execute("SELECT sku FROM products")}
    seen = set()
    products = []
    issues = []
    count = 0
    columns = [column.strip().lower() for column in next(rows,(0,[]))[1]]
    if len(columns) != len(set(columns)):
        raise ValueError("The upload contains duplicate column names.")
    if missing := PRODUCT_IMPORT_REQUIRED - set(columns):
        raise ValueError("Missing upload columns: " + ", ".join(sorted(missing)) + ".")
    if extra := set(columns) - PRODUCT_IMPORT_COLUMNS:
        raise ValueError("Unsupported upload columns: " + ", ".join(sorted(extra)) + ".")
    for line_number,row in rows:
        if not any(value.strip() for value in row):
            continue
        count += 1
        if count > PRODUCT_IMPORT_LIMIT:
            raise ValueError(f"Import up to {PRODUCT_IMPORT_LIMIT:,} products per file.")
        try:
            if excel:
                row += [""] * (len(columns) - len(row))
            if len(row) != len(columns):
                raise ValueError(f"Expected {len(columns)} fields.")
            entry = dict(zip(columns,(value.strip() for value in row)))
            entry["reorder"] = entry.get("reorder") or "10"
            fields = product_fields(entry)
            sku = fields[1].lower()
            if sku and sku in existing:
                raise ValueError(f"SKU {fields[1]} already exists.")
            if sku in seen:
                raise ValueError(f"SKU {fields[1]} appears more than once in the file.")
            if sku:
                seen.add(sku)
            batch = None
            if any(entry.get(key) for key in PRODUCT_IMPORT_BATCH):
                if not all(entry.get(key) for key in PRODUCT_IMPORT_BATCH):
                    raise ValueError("Opening stock requires batch, expiry, quantity and cost.")
                expiry = entry["expiry"]
                if len(expiry) != 10 or date.fromisoformat(expiry).isoformat() != expiry:
                    raise ValueError("Use YYYY-MM-DD for the expiry date.")
                if expiry < today():
                    raise ValueError("Opening stock must have a current or future expiry date.")
                batch = (clean(entry,"batch"),expiry,money(entry["cost"]),integer(entry["quantity"]))
            products.append((fields,batch,medicine_details(entry)))
        except ValueError as error:
            issues.append({"line":line_number,"message":str(error)})
    if not count:
        raise ValueError("Add at least one product row below the column headers.")
    return products, issues


def import_products(db, data, actor=None, created_ids=None):
    mode = data.get("mode")
    if mode not in ("preview","import"):
        raise ValueError("Choose preview or import.")
    try:
        products, issues = read_product_import(db,data.get("csv"),data.get("xlsx"))
    except csv.Error as error:
        raise ValueError("The CSV could not be read. Check for mismatched quotes or overly long fields.") from error
    result = {
        "count":len(products),
        "issue_count":len(issues),
        "issues":issues[:30],
        "sample":[{"name":fields[0],"sku":fields[1],"price":fields[4],"quantity":batch[3] if batch else 0,**details}
                  for fields,batch,details in products[:8]],
    }
    if mode == "preview" or issues:
        return result, (400 if issues and mode == "import" else 200)
    stamp = now()
    for fields,batch,details in products:
        fields = with_barcode(db,categorize_product(db,fields))
        product_id = insert_product(db,fields)
        if created_ids is not None:
            created_ids.append(product_id)
        save_medicine_details(db,product_id,details)
        if batch:
            batch_id = db.execute("INSERT INTO batches(product_id,lot,expiry,cost,quantity) VALUES (?,?,?,?,?)",
                                  (product_id,*batch)).lastrowid
            db.execute("INSERT INTO adjustments(batch_id,change,reason,created) VALUES (?,?,?,?)",
                       (batch_id,batch[3],"Opening stock import",stamp))
        if actor:
            audit.log(db,actor,stamp,"Imported product","product",product_id,fields[1],f"{fields[0]} · {fields[2]}")
    return result,200


def adjust_stock(db, data):
    batch_id = integer(data.get("batch_id"))
    batch = db.execute("SELECT * FROM batches WHERE id=?",(batch_id,)).fetchone()
    if not batch:
        raise ValueError("Choose a valid batch.")
    quantity = integer(data.get("quantity"),0)
    change = quantity - batch["quantity"]
    if not change:
        raise ValueError("Enter a stock count different from the current count.")
    if quantity < reserved_batch(db,batch_id):
        raise ValueError("This count would remove units from this batch reserved by active orders.")
    db.execute("UPDATE batches SET quantity=? WHERE id=?",(quantity,batch_id))
    return db.execute("INSERT INTO adjustments(batch_id,change,reason,created) VALUES (?,?,?,?)",
                      (batch_id,change,clean(data,"reason"),now())).lastrowid


def add_entry(db, data):
    kind = data.get("kind")
    if kind not in finance.HEADS:
        raise ValueError("Choose Income, Expense, or Equity/Capital.")
    account = db.execute("SELECT * FROM finance_accounts WHERE id=? AND kind=?",
                         (integer(data.get("account_id")),kind)).fetchone()
    if not account:
        raise ValueError("Choose an account under the selected head.")
    amount = money(data.get("amount"),1)
    if kind == "equity":
        direction = data.get("direction")
        if direction not in ("contribution","withdrawal"):
            raise ValueError("Choose a capital contribution or withdrawal.")
        if direction == "withdrawal":
            amount = -amount
    method = data.get("method","Cash")
    if method not in finance.PAYMENT_METHODS:
        raise ValueError("Choose a valid payment method.")
    route = "payment_transaction" if kind == "expense" or amount < 0 else "receipt_transaction"
    cash_account = cash_destination(db,data,method,route)
    return finance.post_entry(db,account,clean(data,"description"),amount,now(),method=method,cash_account=cash_account)


def save_inventory_preferences(db, data):
    days = integer(data.get("expiry_alert_days"))
    if days > 730:
        raise ValueError("Enter an alert period from 1 to 730 days.")
    db.execute("""INSERT INTO inventory_preferences(id,expiry_alert_days) VALUES (1,?)
                   ON CONFLICT(id) DO UPDATE SET expiry_alert_days=excluded.expiry_alert_days""",(days,))
    return 1


def save_staff_group(db, data):
    role = data.get("role")
    rights = data.get("rights")
    if not isinstance(role,str) or role not in accounts.GROUP_RIGHTS:
        raise ValueError("Choose a valid base role.")
    if not isinstance(rights,list) or any(not isinstance(right,str) or right not in accounts.GROUP_RIGHTS[role] for right in rights):
        raise ValueError("Choose permissions available to the base role.")
    limit = percentage(data.get("discount_limit")) if "orders" in rights else 0
    name = clean(data,"name")
    identifier = integer(data["id"]) if data.get("id") is not None else None
    previous = None
    if identifier is not None:
        previous = db.execute("SELECT * FROM staff_groups WHERE id=?",(identifier,)).fetchone()
        if not previous or previous["role"] != role:
            raise ValueError("The base role is set when the staff group is created.")
        previous = accounts.group_record(previous)
    bases = data.get("sale_price_bases",previous["sale_price_bases"] if previous else [pricing.DEFAULT_PRICE])
    if not isinstance(bases,list) or any(not isinstance(basis,str) or basis not in pricing.PRICE_LABELS for basis in bases):
        raise ValueError("Choose valid sale pricing permissions.")
    if not bases and (role == "admin" or "orders" in rights):
        raise ValueError("Allow at least one pricing method for staff who enter sales.")
    routes = data.get("cash_routes",previous["cash_routes"] if previous else {})
    if not isinstance(routes,dict):
        raise ValueError("Choose a valid cash transaction type.")
    routes = treasury.normalize_cash_routes(routes)
    if any(key not in treasury.CASH_ROUTES for key in routes):
        raise ValueError("Choose a valid cash transaction type.")
    validated_routes = {}
    for route,value in routes.items():
        if value in (None,""):
            continue
        account = cash_account_row(db,value)
        if account["kind"] != "cash":
            raise ValueError("Choose a cash drawer for each cash transaction.")
        validated_routes[route] = account["id"]
    if "receipt_transaction" in validated_routes:
        validated_routes["credit_receipt"] = validated_routes["receipt_transaction"]
    remarks = clean(data,"cash_route_remarks",False) if "cash_route_remarks" in data else previous["cash_route_remarks"] if previous else ""
    fields = (name,role,",".join(sorted(set(rights))),limit,json.dumps(list(dict.fromkeys(bases))),json.dumps(validated_routes),remarks)
    if identifier is None:
        return db.execute("""INSERT INTO staff_groups(name,role,rights,discount_limit,sale_price_bases,cash_routes,cash_route_remarks)
                            VALUES (?,?,?,?,?,?,?)""",fields).lastrowid
    db.execute("""UPDATE staff_groups SET name=?,role=?,rights=?,discount_limit=?,sale_price_bases=?,cash_routes=?,cash_route_remarks=? WHERE id=?""",
               (*fields,identifier))
    return identifier


def staff_group_id(db, data, user_id):
    role = data.get("role")
    identifier = data.get("group_id")
    if identifier in (None,""):
        if "group_id" not in data:
            existing = db.execute("SELECT group_id FROM staff_users WHERE id=?",(user_id,)).fetchone()[0]
            if existing and accounts.staff_group(db,user_id,role):
                return existing
        return None
    group = db.execute("SELECT id FROM staff_groups WHERE id=? AND role=?",(integer(identifier),role)).fetchone()
    if group is None:
        raise ValueError("Choose a group with the same base role as the staff member.")
    return group["id"]


def voucher_templates(db, user, group):
    sql = """SELECT v.*,a.kind,a.name account_name FROM voucher_templates v
             JOIN finance_accounts a ON a.id=v.account_id"""
    if user["role"] == "admin":
        return records(db,sql+" ORDER BY v.name")
    return records(db,sql+" WHERE v.group_id=? ORDER BY v.name",(group["id"],)) if group else []


def save_voucher_template(db, data):
    name = clean(data,"name")
    account_id = integer(data.get("account_id"))
    account = db.execute("SELECT kind FROM finance_accounts WHERE id=?",(account_id,)).fetchone()
    if not account:
        raise ValueError("Choose an existing account.")
    direction = data.get("direction", "") if account["kind"] == "equity" else ""
    if account["kind"] == "equity" and direction not in ("contribution","withdrawal"):
        raise ValueError("Choose contribution or withdrawal for this equity account.")
    group = integer(data["group_id"]) if data.get("group_id") else None
    if group and not db.execute("SELECT 1 FROM staff_groups WHERE id=?",(group,)).fetchone():
        raise ValueError("Choose an existing staff group.")
    fields = (name,account_id,direction,group)
    if not data.get("id"):
        return db.execute("INSERT INTO voucher_templates(name,account_id,direction,group_id) VALUES (?,?,?,?)",fields).lastrowid
    identifier = integer(data["id"])
    if not db.execute("SELECT 1 FROM voucher_templates WHERE id=?",(identifier,)).fetchone():
        raise ValueError("Choose an existing voucher template.")
    db.execute("UPDATE voucher_templates SET name=?,account_id=?,direction=?,group_id=? WHERE id=?",(*fields,identifier))
    return identifier


def post_voucher(db, data):
    voucher = data["_voucher"]
    request_key = clean(data,"request_key")
    if db.execute("SELECT 1 FROM ledger WHERE voucher_key=?",(request_key,)).fetchone():
        raise accounts.AccountError("This cash voucher was already posted.",409)
    identifier = add_entry(db,dict(kind=voucher["kind"],account_id=voucher["account_id"],direction=voucher["direction"],
                                amount=data.get("amount"),description=clean(data,"description"),method="Cash",
                                _cash_routes=data.get("_cash_routes",{})))
    db.execute("UPDATE ledger SET voucher_key=? WHERE id=?",(request_key,identifier))
    return identifier


def create_branch(db, tenant, user, data):
    name=clean(data,"name")
    branch=branches.create(db,tenant,name,clean(data,"code").lower(),clean(data,"address",False),clean(data,"phone",False))
    main=tenant["schema_name"]
    profile=branding.get(db)
    schema=branch["schema"]
    db.execute(f'CREATE SCHEMA "{schema}"')
    db.use_schema(schema)
    build_schema(db,demo=False)
    for table,columns in branches.CATALOGUE_COLUMNS.items():
        branches.copy_rows(db,main,schema,table,columns)
    branches.copy_staff(db,tenant,branch)
    db.execute(f"""UPDATE pharmacy_profile SET name=?,address=?,phone=?,logo=(SELECT logo FROM "{main}".pharmacy_profile)
                   WHERE id=1""",(profile["name"]+" · "+name,branch["address"],branch["phone"]))
    branding.save_print_settings(db,profile["print_settings"])
    audit.log(db,user,now(),"Created branch","branch",branch["id"],branch["code"],name)
    db.use_schema(main)
    audit.log(db,user,now(),"Created branch","branch",branch["id"],branch["code"],name)
    return branches.public(branch)


def sync_branch_catalogue(db, tenant, selected, table, identifiers, actor):
    if not identifiers:
        return
    origin=selected["schema"]
    for target in branches.directory(db,tenant):
        schema=target["schema"]
        if schema==origin:
            continue
        db.use_schema(schema)
        if table=="products":
            old={row["id"]:row["controlled"] for row in db.execute(
                "SELECT id,controlled FROM products WHERE id=ANY(?)",(identifiers,))}
            branches.copy_rows(db,origin,schema,"inventory_categories",branches.CATALOGUE_COLUMNS["inventory_categories"])
        branches.copy_rows(db,origin,schema,table,branches.CATALOGUE_COLUMNS[table],identifiers)
        if table=="products":
            for row in db.execute("SELECT id,sku,controlled FROM products WHERE id=ANY(?)",(identifiers,)):
                if row["controlled"] and not old.get(row["id"]):
                    controlled.set_product_flag(db,row["id"],True)
                    controlled.movement(db,controlled.SNAPSHOT,row["id"],"Opening count",row["sku"],actor,now())
        mark_catalog_changed(db)
    db.use_schema(origin)


def branch_overview(db, choices, active):
    result=[]
    for branch in choices:
        db.use_schema(branch["schema"])
        totals=dict(db.execute("""SELECT COUNT(*) FILTER(WHERE status IN ('picking','ready')) pending,
            COUNT(*) FILTER(WHERE status IN ('paid','credit') AND completed_at>=?) completed,
            COALESCE(SUM(total) FILTER(WHERE status IN ('paid','credit') AND completed_at>=?),0) sales
            FROM orders""",(today(),today())).fetchone())
        quantity=db.execute("SELECT COALESCE(SUM(quantity),0) FROM batches").fetchone()[0]
        balances=treasury.balances(db)
        drawers=[item["balance"] for item in balances if item["kind"]=="cash"]
        result.append(dict(branches.public(branch),**totals,stock_units=quantity,
                           cash=sum(drawers) if drawers and None not in drawers else None,
                           bank=sum(item["balance"] or 0 for item in balances if item["kind"]=="bank")))
    db.use_schema(active["schema"])
    return result


def pharmacy_export(db, slug, branch=None):
    archive = {"format":"pharmadesk-pharmacy-data-v1","pharmacy":slug,"created":now(),"tables":{}}
    if branch is not None:
        archive["branch"] = branches.public(branch)
    catalog = records(db,"""SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname=current_schema()
                            ORDER BY tablename""")
    for entry in catalog:
        table = entry["tablename"]
        if table in ("staff_sessions","login_failures") or not re.fullmatch(r"[a-z_][a-z0-9_]*",table):
            continue
        expression = "to_jsonb(t)-'password_hash'" if table == "staff_users" else "to_jsonb(t)"
        archive["tables"][table] = [row[0] for row in db.execute(f'SELECT {expression} FROM "{table}" t')]
    return gzip.compress(json.dumps(archive,ensure_ascii=False,separators=(",",":")).encode())


def cash_closing_drawers(db,user,group):
    if user["role"]=="cashier" and group and "paid" not in group["rights"]:
        raise accounts.AccountError("Your staff group cannot close a cash drawer.",403)
    return treasury.closing_drawers(db,user,group["cash_routes"] if group else {})


def close_cash_drawer(db,data):
    user=data["_actor"]
    account_id=integer(data.get("account_id"))
    key=clean(data,"request_key")
    existing=db.execute("SELECT id,staff_id,account_id FROM cash_closings WHERE request_key=?",(key,)).fetchone()
    if existing:
        if existing["staff_id"]!=user["id"] or existing["account_id"]!=account_id:
            raise accounts.AccountError("This cash close request is already in use.",409)
        raise accounts.AccountError("This cash shift was already recorded.",409)
    drawer=next((row for row in cash_closing_drawers(db,user,data["_group"]) if row["id"]==account_id),None)
    if drawer is None:
        raise accounts.AccountError("Choose a cash drawer assigned to you.",403)
    if drawer["expected"] is None:
        raise ValueError("Set the drawer opening balance before closing a shift.")
    if str(drawer["expected"])!=str(data.get("expected")) or str(drawer["movement_id"])!=str(data.get("movement_id")):
        raise accounts.AccountError("The cash drawer changed. Reopen Cash closing to review the new amount.",409)
    counted=money(data.get("counted"))
    return db.execute("""INSERT INTO cash_closings(account_id,staff_id,staff_name,expected,counted,movement_id,note,created,request_key)
        VALUES (?,?,?,?,?,?,?,?,?)""",(account_id,user["id"],user["name"],drawer["expected"],counted,drawer["movement_id"],
        clean(data,"note",False),now(),key)).lastrowid


def add_finance_account(db, data):
    kind = data.get("kind")
    if kind not in finance.HEADS:
        raise ValueError("Choose Income, Expense, or Equity/Capital.")
    name = clean(data,"name")
    if finance.system_account(db,kind,name):
        raise accounts.AccountError("That account already exists under this head.",409)
    return finance.account_id(db,kind,name)


def add_bank(db, data):
    name = clean(data,"name")
    if db.execute("SELECT 1 FROM cash_accounts WHERE kind='bank' AND name=?",(name,)).fetchone():
        raise accounts.AccountError("A bank with that name already exists.",409)
    opening = money(data.get("opening_balance"),-10_000_000_000)
    return db.execute("INSERT INTO cash_accounts(kind,name,opening_balance) VALUES ('bank',?,?)",(name,opening)).lastrowid


def add_cash_drawer(db, data):
    name = clean(data,"name")
    if db.execute("SELECT 1 FROM cash_accounts WHERE kind='cash' AND name=?",(name,)).fetchone():
        raise accounts.AccountError("A cash drawer with that name already exists.",409)
    opening = money(data.get("opening_balance"))
    return db.execute("INSERT INTO cash_accounts(kind,name,opening_balance) VALUES ('cash',?,?)",(name,opening)).lastrowid


def cash_account_row(db, value):
    row = db.execute("SELECT * FROM cash_accounts WHERE id=?",(integer(value),)).fetchone()
    if row is None:
        raise ValueError("Choose a valid cash or bank account.")
    return row


def set_opening_balance(db, data):
    account = cash_account_row(db,data.get("id"))
    minimum = 0 if account["kind"] == "cash" else -10_000_000_000
    amount = money(data.get("opening_balance"),minimum)
    db.execute("UPDATE cash_accounts SET opening_balance=? WHERE id=?",(amount,account["id"]))
    return account["id"]


def transfer_funds(db, data):
    source = cash_account_row(db,data.get("from_id"))
    target = cash_account_row(db,data.get("to_id"))
    if source["id"] == target["id"]:
        raise ValueError("Choose two different cash or bank accounts.")
    if source["opening_balance"] is None or target["opening_balance"] is None:
        raise ValueError("Set the opening balances before transferring funds.")
    return treasury.transfer(db,source["id"],target["id"],money(data.get("amount"),1),clean(data,"description"),now())


def payment_detail(db, method, account_id=None):
    account = db.execute("SELECT name FROM cash_accounts WHERE id=?",(account_id,)).fetchone() if account_id else None
    return f"{method} · {account['name']}" if account and method else method or ""


def audit_change(db, user, path, identifier, data):
    stamp = now()
    if path == "/api/cash-closing":
        audit.log(db,user,stamp,"Closed cash shift","cash closing",identifier,f"CC-{identifier:04d}")
        return
    if path == "/api/controlled-approval":
        audit.log(db,user,stamp,"Approved controlled-medicine sale","sale",identifier,audit.order_reference(identifier))
        return
    if path == "/api/open-sale-returns":
        controlled.movement(db,controlled.OPEN_RETURN,identifier,"Open sales return",f"OSR-{identifier:04d}",user,stamp)
        audit.log(db,user,stamp,"Recorded open cash return","open sales return",identifier,f"OSR-{identifier:04d}",data["reason"].strip())
        return
    if path in ("/api/orders","/api/order-status"):
        status = "picking" if path == "/api/orders" else data["action"]
        db.execute("""INSERT INTO order_activity(order_id,status,staff_id,created,staff_name)
                   VALUES (?,?,?,?,?)""",(identifier,status,user["id"],stamp,user["name"]))
        if status in ("paid","credit"):
            controlled.movement(db,controlled.DISPENSE,identifier,"Dispensed",audit.order_reference(identifier),user,stamp)
        account_id = db.execute("SELECT cash_account_id FROM orders WHERE id=?",(identifier,)).fetchone()[0] if status == "paid" else None
        detail = payment_detail(db,data.get("payment"),account_id) if status == "paid" else ""
        if status == "paid":
            exchange=db.execute("SELECT source_order_id,amount FROM sale_exchanges WHERE target_order_id=?",(identifier,)).fetchone()
            if exchange and exchange["amount"]:
                origin=audit.order_reference(exchange["source_order_id"])
                credit=f"Return credit from {origin} · Rs {Decimal(exchange['amount'])/100:,.2f}"
                audit.log(db,user,stamp,"Applied return credit","sale",exchange["source_order_id"],origin,
                          f"{credit} · Replacement {audit.order_reference(identifier)}")
                detail=" · ".join(filter(None,(detail,credit)))
        audit.log(db,user,stamp,audit.ORDER_ACTIONS[status],"sale",identifier,audit.order_reference(identifier),detail)
        return
    if path == "/api/purchase-drafts":
        reference = db.execute("SELECT invoice FROM purchase_drafts WHERE id=?",(identifier,)).fetchone()[0]
        audit.log(db,user,stamp,"Saved purchase draft","purchase draft",identifier,reference)
        return
    if path in ("/api/purchases","/api/purchase-payment","/api/customer-payment"):
        customer = path == "/api/customer-payment"
        kind = "sale" if customer else "purchase"
        reference = audit.order_reference(identifier) if customer else db.execute(
            "SELECT invoice FROM purchases WHERE id=?",(identifier,)).fetchone()[0]
        if path == "/api/purchases":
            controlled.movement(db,controlled.RECEIPT,identifier,"Received",reference,user,stamp)
            audit.log(db,user,stamp,"Received purchase invoice",kind,identifier,reference)
            if data.get("paid") is not True:
                return
        column = "order_id" if customer else "purchase_id"
        payment = db.execute(f"SELECT * FROM settlements WHERE {column}=? ORDER BY id DESC LIMIT 1",(identifier,)).fetchone()
        if payment is None:
            return
        amount = f"Rs {Decimal(payment['amount'])/100:,.2f}"
        method = payment_detail(db,payment["method"],payment["cash_account_id"])
        action = "Received customer payment" if customer else "Recorded supplier payment"
        detail = " · ".join(filter(None,(amount,method)))
        audit.log(db,user,stamp,action,kind,identifier,reference,detail)
        return
    if path == "/api/products":
        sku = db.execute("SELECT sku FROM products WHERE id=?",(identifier,)).fetchone()[0]
        detail = f"{data['name']} · {data['category']}"
        if "controlled" in data and bool(data["_previous_controlled"]) != data["controlled"]:
            detail += " · Controlled flag enabled" if data["controlled"] else " · Controlled flag cleared"
            if data["controlled"]:
                controlled.movement(db,controlled.SNAPSHOT,identifier,"Opening count",sku,user,stamp)
        event = ("Updated product" if data.get("id") else "Added product","product",sku,detail)
    elif path == "/api/inventory-categories":
        event = ("Added inventory category","inventory category",data["name"],"")
    elif path == "/api/pharmacy-profile":
        event = ("Updated pharmacy profile","settings",data["name"].strip(),"")
    elif path == "/api/print-settings":
        event = ("Updated print templates","settings","Print settings","")
    elif path in ("/api/invoice-returns","/api/invoice-refunds"):
        kind = data["kind"]
        original = invoice_reference(db,kind,integer(data["invoice_id"]))
        if path == "/api/invoice-returns":
            action = "Recorded sales return" if kind == "sale" else "Recorded purchase return"
            reference=f"{returns.reference(kind,identifier)} · {original}"
            controlled.movement(db,controlled.RETURN,identifier,action,reference,user,stamp)
            event = (action,"invoice return",reference,data["reason"])
        else:
            action = "Refunded customer" if kind == "sale" else "Received supplier refund"
            event = (action,"invoice refund",f"RF-{identifier:04d} · {original}",payment_detail(db,data["method"],data.get("bank_id")))
    elif path == "/api/contacts":
        action = "Updated" if data.get("id") else "Added"
        event = (f"{action} {data['kind']}","contact",data["name"],"")
    elif path == "/api/adjustments":
        controlled.movement(db,controlled.ADJUST,identifier,"Stock adjusted",f"ADJ-{identifier}",user,stamp)
        row = db.execute("""SELECT p.sku,b.lot,a.change,a.reason FROM adjustments a
                          JOIN batches b ON b.id=a.batch_id JOIN products p ON p.id=b.product_id WHERE a.id=?""",
                         (identifier,)).fetchone()
        event = ("Adjusted stock","stock",row["sku"],f"{row['lot']} · {row['change']:+d} units · {row['reason']}")
    elif path == "/api/finance-accounts":
        event = ("Added finance account","finance account",data["name"],data["kind"])
    elif path == "/api/inventory-preferences":
        event = ("Updated inventory preferences","settings","Expiry alerts",f"{data['expiry_alert_days']} days")
    elif path == "/api/staff-groups":
        event = ("Updated staff group","staff group",data["name"],accounts.ROLES[data["role"]])
    elif path in ("/api/ledger","/api/vouchers"):
        row = db.execute("SELECT payment_method,cash_account_id FROM ledger WHERE id=?",(identifier,)).fetchone()
        detail = " · ".join(filter(None,(data["description"],payment_detail(db,row["payment_method"],row["cash_account_id"]))))
        if path == "/api/vouchers":
            detail = f"{data['_voucher']['name']} · {detail}"
        event = ("Posted cash voucher" if path == "/api/vouchers" else "Recorded financial entry","transaction",f"TX-{identifier}",detail)
    elif path == "/api/voucher-templates":
        event = ("Updated voucher template","voucher template",data["name"],"")
    elif path == "/api/banks":
        event = ("Added bank","cash account",data["name"],"")
    elif path == "/api/cash-drawers":
        event = ("Added cash drawer","cash account",data["name"],"")
    elif path == "/api/cash-opening":
        account = cash_account_row(db,identifier)
        event = ("Set opening balance","cash account",account["name"],f"Rs {Decimal(account['opening_balance'])/100:,.2f}")
    elif path == "/api/cash-transfer":
        source = cash_account_row(db,data["from_id"])
        target = cash_account_row(db,data["to_id"])
        detail = f"{source['name']} → {target['name']} · {data['description']}"
        event = ("Transferred funds","transfer",f"TR-{identifier}",detail)
    else:
        raise RuntimeError(f"Missing activity handler for {path}")
    action, entity, reference, detail = event
    audit.log(db,user,stamp,action,entity,identifier,reference,detail)


ACTIONS = {"/api/cash-closing":close_cash_drawer,"/api/controlled-approval":approve_controlled_order,"/api/orders":create_order,"/api/order-status":change_order,"/api/purchases":receive_purchase,
           "/api/purchase-drafts":save_purchase_draft,
           "/api/inventory-preferences":save_inventory_preferences,
           "/api/staff-groups":save_staff_group,
           "/api/open-sale-returns":create_open_sale_return,
           "/api/voucher-templates":save_voucher_template,"/api/vouchers":post_voucher,
           "/api/purchase-payment":pay_purchase,"/api/customer-payment":pay_customer,"/api/finance-accounts":add_finance_account,
           "/api/contacts":save_contact,"/api/products":save_product,"/api/adjustments":adjust_stock,"/api/ledger":add_entry,
           "/api/inventory-categories":add_inventory_category,
           "/api/pharmacy-profile":branding.save,
           "/api/print-settings":branding.save_print_settings,
           "/api/invoice-returns":create_invoice_return,"/api/invoice-refunds":refund_invoice_return,
           "/api/banks":add_bank,"/api/cash-drawers":add_cash_drawer,"/api/cash-opening":set_opening_balance,"/api/cash-transfer":transfer_funds}
ACCOUNT_ROUTES = {"/api/setup","/api/login","/api/logout","/api/password","/api/users"}
# Which plan modules each page, write action and report needs (see saas.MODULES).
PAGE_MODULES = {"purchases":{"purchases"},"suppliers":{"purchases"},"finance":{"finance"},
                "reports":{"reports","profit_loss"},"activity":{"activity"}}  # any one of these
POST_MODULES = {"/api/bulk-receive":"purchases","/api/cash-closing":"finance","/api/purchases":"purchases","/api/purchase-payment":"purchases","/api/ledger":"finance",
                "/api/purchase-drafts":"purchases",
                "/api/open-sale-returns":"returns",
                "/api/voucher-templates":"finance","/api/vouchers":"finance",
                "/api/finance-accounts":"finance","/api/banks":"finance","/api/cash-drawers":"finance","/api/cash-opening":"finance",
                "/api/cash-transfer":"finance","/api/invoice-returns":"returns","/api/invoice-refunds":"returns",
                "/api/product-import":"import"}
REPORT_MODULES = {"sales":("reports",),"inventory":("reports",),"purchases":("reports","purchases"),
                  "sales-returns":("reports","returns"),"purchase-returns":("reports","purchases","returns"),
                  "profit-loss":("profit_loss",)}  # all of these


class ModuleMissing(accounts.AccountError):
    def __init__(self, tenant, module):
        provider = tenant["subscription"]["provider"] or "your Pharmadesk provider"
        super().__init__(f"{saas.module_label(module)} is not included in your plan. Ask {provider} to add it.",403)


def require_modules(tenant, modules):
    for module in modules:
        if module not in tenant["modules"]:
            raise ModuleMissing(tenant,module)


def allowed_pages(tenant, pages):
    return [page for page in pages if page not in PAGE_MODULES or PAGE_MODULES[page] & tenant["modules"]]


def post_modules(path, data):
    modules = [POST_MODULES[path]] if path in POST_MODULES else []
    if path == "/api/contacts" and data.get("kind") == "supplier":
        modules.append("purchases")
    if path == "/api/orders" and data.get("exchange_from") not in (None,""):
        modules.append("returns")
    return modules


LOCKED_MESSAGE = ("Your Pharmadesk subscription has expired. You can still view your records, "
                  "but sales and changes are paused until payment is received.")


def suspended_message(tenant):
    provider = tenant["subscription"]["provider"] or "your Pharmadesk provider"
    return f"This pharmacy account is suspended. Contact {provider} to restore access."


def add_platform_admin(db, admin, data):
    identifier = saas.create_admin(db,data)
    saas.log(db,admin,"Added super admin",None,data["username"].strip().lower())
    return identifier


PLATFORM_POSTS = {
    "/api/platform/setup":None,"/api/platform/login":None,"/api/platform/logout":None,"/api/platform/password":None,
    "/api/platform/tenants":lambda db,admin,data:saas.save_tenant(db,admin,data,build_schema),
    "/api/platform/tenant-status":saas.set_status,
    "/api/platform/tenant-end-date":saas.set_end_date,
    "/api/platform/staff-password":saas.reset_staff_password,
    "/api/platform/plans":saas.save_plan,
    "/api/platform/payments":saas.record_payment,
    "/api/platform/payment-void":saas.void_payment,
    "/api/platform/settings":saas.save_settings,
    "/api/platform/admins":add_platform_admin,
    "/api/platform/invoices":saas.create_invoice,
    "/api/platform/invoice-void":saas.void_invoice,
}
PRODUCT_IMPORT_ROUTE = "/api/product-import"


def can_update(db, path, data, role):
    if role == "admin":
        return True
    if path == "/api/cash-closing":
        return role=="cashier"
    if path in ("/api/orders","/api/controlled-approval"):
        return role == "sales"
    if path == "/api/vouchers":
        return role in accounts.GROUP_RIGHTS
    if path == "/api/contacts":
        return role == "sales" and data.get("kind") == "customer"
    if path == "/api/order-status":
        action = data.get("action")
        if not isinstance(action,str) or action not in accounts.ORDER_ACTIONS[role]:
            return False
        if role == "sales":
            order = db.execute("SELECT status FROM orders WHERE id=?", (integer(data.get("id")),)).fetchone()
            return bool(order and order["status"] == "picking")
        return True
    return False


class Handler(BaseHTTPRequestHandler):
    def send(self, body, mime, status=200, cookie=None, filename=None):
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","same-origin")
        for value in ([] if cookie is None else [cookie] if isinstance(cookie,str) else cookie):
            self.send_header("Set-Cookie",value)
        if filename is not None:
            self.send_header("Content-Disposition",f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def json(self, data, status=200, cookie=None):
        self.send(json.dumps(data).encode(),"application/json; charset=utf-8",status,cookie)

    def cookie_value(self, name):
        try:
            cookie = SimpleCookie(self.headers.get("Cookie","")).get(name)
        except CookieError:
            return ""
        return cookie.value if cookie else ""

    def session_token(self, name="pharmacy_session"):
        value = self.cookie_value(name)
        return value if len(value) == 43 else ""

    def pharmacy_slug(self):
        return self.cookie_value("pharmacy_id")

    def secure_flag(self):
        host = self.headers.get("Host","").split(":",1)[0].lower()
        proto = self.headers.get("X-Forwarded-Proto","").split(",",1)[0].strip()
        return "; Secure" if proto == "https" or host.endswith(".preview.chatgpt.site") else ""

    def session_cookie(self, token):
        expires = accounts.SESSION_SECONDS if token else 0
        return f"pharmacy_session={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age={expires}{self.secure_flag()}"

    def pharmacy_cookie(self, slug):
        return f"pharmacy_id={slug}; Path=/; HttpOnly; SameSite=Lax; Max-Age={365*24*3600}{self.secure_flag()}"

    def admin_cookie(self, token):
        expires = saas.SESSION_SECONDS if token else 0
        return f"{saas.SESSION_COOKIE}={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age={expires}{self.secure_flag()}"

    def open_tenant(self, db, slug):
        """Find the pharmacy for this request and pin the connection to its schema."""
        tenant = saas.tenant_for_request(db,slug)
        if tenant is not None:
            ensure_schema(tenant["schema_name"])
            db.use_schema(tenant["schema_name"])
        return tenant

    def branch_context(self, db, tenant, user, query):
        options=branches.available(db,tenant,user)
        selected=branches.choose(options,parse_qs(query,keep_blank_values=True).get("branch",[None])[0])
        if selected["id"]!=branches.MAIN:
            ensure_schema(selected["schema"])
            db.use_schema(selected["schema"])
        return selected,options

    def client_ip(self):
        forwarded = self.headers.get("X-Forwarded-For","").split(",",1)[0].strip()
        return forwarded or self.headers.get("X-Real-IP","").strip() or self.client_address[0]

    def account_request(self, db, path, data, tenant):
        token = self.session_token()
        if path == "/api/setup":
            raise accounts.AccountError("Pharmacy accounts are created by your Pharmadesk provider.",404)
        if path == "/api/login":
            user_id, status = accounts.sign_in(db,data,self.client_ip())
            if user_id is None:
                message = "Too many sign-in attempts. Try again in a few minutes." if status == 429 else "Invalid username or password."
                return {"error":message},status,None
            accounts.logout(db,token)
            session = accounts.new_session(db,user_id)
            user = accounts.current_user(db,session)
            audit.log(db,user,now(),"Signed in","session",user_id,user["username"])
            return {"id":user_id},200,[self.session_cookie(session),self.pharmacy_cookie(tenant["slug"])]
        if path == "/api/logout":
            user = accounts.current_user(db,token)
            if user:
                audit.log(db,user,now(),"Signed out","session",user["id"],user["username"])
            accounts.logout(db,token)
            return {},200,self.session_cookie("")
        user = accounts.current_user(db,token)
        if not user:
            raise accounts.AccountError("Sign in to continue.",401)
        if path == "/api/password":
            session = accounts.change_password(db,data,user)
            audit.log(db,user,now(),"Changed own password","user",user["id"],user["username"])
            return {},200,self.session_cookie(session)
        if user["role"] != "admin":
            raise accounts.AccountError("Only administrators can manage staff accounts.",403)
        if tenant["subscription"]["locked"]:
            raise accounts.AccountError(LOCKED_MESSAGE,402)
        identifier = accounts.save_user(db,data,user)
        group_id = staff_group_id(db,data,identifier)
        db.execute("UPDATE staff_users SET group_id=? WHERE id=?",(group_id,identifier))
        controlled.set_permission(db,identifier,data["role"],data)
        if "branch_ids" in data and data["role"]!="admin":
            branches.set_memberships(db,tenant,identifier,data["branch_ids"])
        for branch in branches.directory(db,tenant)[1:]:
            branches.copy_staff(db,tenant,branch,identifier)
        limit = tenant.get("max_users")
        if limit and db.execute("SELECT COUNT(*) FROM staff_users WHERE active=1").fetchone()[0] > limit:
            raise accounts.AccountError(f"Your {tenant['plan_name']} plan allows up to {limit} active staff accounts. "
                                        "Deactivate an account or ask your Pharmadesk provider to upgrade your plan.",403)
        target = db.execute("SELECT username,role,active FROM staff_users WHERE id=?",(identifier,)).fetchone()
        action = "Updated user" if data.get("id") else "Added user"
        detail = accounts.ROLES[target["role"]] + (" · Active" if target["active"] else " · Inactive")
        if data.get("id") and data.get("password"):
            detail += " · Password reset"
        if "can_approve_controlled" in data:
            detail += " · Controlled approval " + ("enabled" if data["can_approve_controlled"] else "disabled")
        audit.log(db,user,now(),action,"user",identifier,target["username"],detail)
        return {"id":identifier},200,None

    def get_module_missing(self, db, tenant, path, query):
        """The ModuleMissing error for a read the pharmacy's plan does not cover, or None."""
        params = parse_qs(query)
        try:
            if path == "/api/activity":
                require_modules(tenant,["activity"])
            elif path == "/api/invoice-returns":
                require_modules(tenant,["returns"])
            elif path in ("/api/reports","/api/reports/pdf"):
                require_modules(tenant,REPORT_MODULES.get(params.get("type",["sales"])[0],("reports",)))
            elif path == "/api/contact-ledger":
                contact = db.execute("SELECT kind FROM contacts WHERE id=?",
                                     (integer(params.get("id",["0"])[0] or "0",0),)).fetchone()
                if contact and contact["kind"] == "supplier":
                    require_modules(tenant,["purchases"])
        except ModuleMissing as error:
            return error
        except ValueError:
            return None
        return None

    def platform_admin(self, db):
        admin = saas.current_admin(db,self.session_token(saas.SESSION_COOKIE))
        if admin is None:
            raise saas.PlatformError("Sign in to continue.",401)
        return admin

    def platform_get(self, path, query):
        params = parse_qs(query)
        try:
            with saas.connect() as db:
                if path == "/api/platform/session":
                    self.json({"admin":saas.current_admin(db,self.session_token(saas.SESSION_COOKIE)),
                               "setup_required":saas.setup_needed(db),
                               "setup_code_required":bool(os.environ.get("PHARMACY_SETUP_CODE"))})
                    return
                admin = self.platform_admin(db)
                if path == "/api/platform/overview":
                    self.json(saas.overview(db,admin))
                elif path == "/api/platform/tenant":
                    self.json(saas.tenant_detail(db,params.get("id",[""])[0]))
                elif path == "/api/platform/invoice":
                    self.json(saas.invoice_document(db,params.get("id",[""])[0]))
                elif path == "/api/platform/activity":
                    self.json({"activity":saas.activity(db)})
                else:
                    self.json({"error":"Page not found."},404)
        except saas.PlatformError as error:
            self.json({"error":str(error)},error.status)

    def platform_post(self, path, data):
        with saas.connect() as db:
            db.execute("SELECT pg_advisory_xact_lock(727276)")
            token = self.session_token(saas.SESSION_COOKIE)
            if path == "/api/platform/setup":
                admin_id = saas.setup(db,data)
                self.json({"id":admin_id},200,self.admin_cookie(saas.new_session(db,admin_id)))
                return
            if path == "/api/platform/login":
                self.json({},200,self.admin_cookie(saas.sign_in(db,data,self.client_ip())))
                return
            if path == "/api/platform/logout":
                admin = saas.current_admin(db,token)
                if admin:
                    saas.log(db,admin,"Signed out")
                saas.logout(db,token)
                self.json({},200,self.admin_cookie(""))
                return
            admin = self.platform_admin(db)
            if path == "/api/platform/password":
                self.json({},200,self.admin_cookie(saas.change_password(db,admin,data)))
                return
            identifier = PLATFORM_POSTS[path](db,admin,data)
            self.json({"id":identifier})

    def do_GET(self):
        url = urlsplit(self.path)
        path = url.path
        if path.startswith("/api/platform/"):
            self.platform_get(path,url.query)
            return
        if path in ("/api/session","/api/state","/api/contact-ledger","/api/activity","/api/reports","/api/reports/pdf",
                    "/api/pharmacy-profile","/api/invoice-returns","/api/pharmacy-backup","/api/controlled-register",
                    "/api/workspace-list","/api/workspace-catalog","/api/cash-closing","/api/branches"):
            with database.connect(saas.PLATFORM) as db:
                db.execute("BEGIN")
                tenant = self.open_tenant(db,self.pharmacy_slug())
                if tenant is None:
                    if path == "/api/session":
                        self.json({"user":None,"setup_required":False,"pharmacy":None})
                    else:
                        self.json({"error":"Sign in to continue."},401)
                    return
                subscription = tenant["subscription"]
                pharmacy = {"slug":tenant["slug"],"name":tenant["name"]}
                user = accounts.current_user(db,self.session_token())
                if path == "/api/session":
                    self.json({"user":user,"setup_required":False,"pharmacy":pharmacy,
                               "subscription":subscription if user else None})
                elif not user:
                    self.json({"error":"Sign in to continue."},401)
                elif subscription["state"] == "suspended":
                    self.json({"error":suspended_message(tenant),"subscription":subscription},403)
                else:
                    try:
                        selected,choices=self.branch_context(db,tenant,user,url.query)
                    except accounts.AccountError as error:
                        self.json({"error":str(error),"branch_unavailable":True},error.status)
                        return
                    self.tenant_read(db,path,url.query,tenant,user,selected,choices,pharmacy)
            return
        if path == "/pharmadesk-receiving-template.csv":
            filename="pharmadesk-receiving-template.csv"
            self.send((",".join(BULK_RECEIVING_HEADER)+"\r\n").encode(),"text/csv; charset=utf-8",filename=filename)
            return
        if path == "/pharmadesk-product-template.csv":
            self.send((",".join(PRODUCT_IMPORT_HEADER)+"\r\n").encode(),
                      "text/csv; charset=utf-8",filename="pharmadesk-product-template.csv")
            return
        if path == "/pharmadesk-product-template.xlsx":
            filename = "pharmadesk-product-template.xlsx"
            self.send((ROOT/"static"/filename).read_bytes(),
                      "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",filename=filename)
            return
        assets = {
            "/":("index.html","text/html"),
            "/superadmin":("admin.html","text/html"),
            "/admin.js":("admin.js","text/javascript"),
            "/app.js":("app.js","text/javascript"),
            "/style.css":("style.css","text/css"),
            "/print-templates":("print-templates.html","text/html"),
            "/print-layouts.css":("print-layouts.css","text/css"),
            "/print-layouts.js":("print-layouts.js","text/javascript"),
            "/print-samples.js":("print-samples.js","text/javascript"),
            "/barcode.js":("barcode.js","text/javascript"),
        }
        if path in assets:
            file, mime = assets[path]
            self.send((ROOT/"static"/file).read_bytes(),f"{mime}; charset=utf-8")
        else:
            self.json({"error":"Page not found."},404)

    def tenant_read(self, db, path, query_string, tenant, user, selected, choices, pharmacy):
        if path == "/api/state":
            compact=parse_qs(query_string).get("workspace")==["1"]
            result=staff_state(db,user,tenant["modules"],compact=compact)
            result["pages"]=allowed_pages(tenant,result["pages"])
            if selected["id"]!=branches.MAIN:
                result["pages"]=[page for page in result["pages"] if page!="users"]
            elif user["role"]=="admin":
                assigned={person["id"]:[] for person in result["users"]}
                for row in db.execute("SELECT staff_id,branch_id FROM platform.branch_memberships WHERE tenant_id=?",(tenant["id"],)):
                    if row["staff_id"] in assigned:
                        assigned[row["staff_id"]].append(row["branch_id"])
                for person in result["users"]:
                    person["branch_ids"]=assigned[person["id"]] or [branches.MAIN]
            result["modules"]=sorted(tenant["modules"])
            self.json(dict(result,subscription=tenant["subscription"],pharmacy=pharmacy,branch=branches.public(selected),
                           branches=[branches.public(branch) for branch in choices]))
        elif path == "/api/branches":
            if user["role"]!="admin":
                self.json({"error":"This page is only available to administrators."},403)
            else:
                self.json({"branches":branch_overview(db,choices,selected)})
        elif (missing := self.get_module_missing(db,tenant,path,query_string)):
            self.json({"error":str(missing)},403)
        elif path == "/api/pharmacy-profile":
            self.json(branding.get(db))
        elif path in ("/api/workspace-list","/api/workspace-catalog","/api/cash-closing"):
            params={key:values[0] for key,values in parse_qs(query_string).items()}
            try:
                if path=="/api/workspace-catalog":
                    self.json(workspace_catalog(db,user,params.get("kind"),integer(params.get("after","0"),0)))
                elif path=="/api/cash-closing":
                    require_modules(tenant,("finance",))
                    group=accounts.staff_group(db,user["id"],user["role"])
                    drawers=cash_closing_drawers(db,user,group)
                    if not drawers and user["role"] not in ("cashier","admin"):
                        raise accounts.AccountError("This page is unavailable for your role.",403)
                    self.json({"drawers":drawers,"history":treasury.closing_history(db,drawers)})
                else:
                    kind=params.get("kind")
                    if kind not in ("orders","purchases","ledger"):
                        raise ValueError("Choose a workspace list.")
                    if kind in ("purchases","ledger"):
                        require_modules(tenant,("purchases" if kind=="purchases" else "finance",))
                        if user["role"]!="admin":
                            raise accounts.AccountError("This history is available to administrators.",403)
                    if "id" in params:
                        ids=[integer(params["id"])]
                    else:
                        before=integer(params["before"]) if "before" in params else 10_000_001
                        ids=workspace_ids(db,user,kind,before,params.get("q","").lower().strip()[:250],params.get("status",""))
                    result=staff_state(db,user,tenant["modules"],detail=(kind,ids[:WORKSPACE_PAGE]))
                    self.json({"rows":result[kind],"next":ids[WORKSPACE_PAGE-1] if len(ids)>WORKSPACE_PAGE else None})
            except accounts.AccountError as error:
                self.json({"error":str(error)},error.status)
            except ValueError as error:
                self.json({"error":str(error)},400)
        elif user["role"] != "admin":
            self.json({"error":"This page is only available to administrators."},403)
        elif path == "/api/controlled-register":
            query=parse_qs(query_string)
            try:
                self.json(controlled.register(db,integer(query.get("before",[0])[0],0),integer(query.get("product",[0])[0],0)))
            except ValueError as error:
                self.json({"error":str(error)},400)
        elif path == "/api/pharmacy-backup":
            db.use_schema(tenant["schema_name"])
            db.execute("BEGIN IMMEDIATE")
            db.use_schema(selected["schema"])
            archive = pharmacy_export(db,tenant["slug"],selected)
            audit.log(db,user,now(),"Exported pharmacy backup","backup",1,tenant["slug"],"")
            self.send(archive,"application/gzip",filename=f"pharmadesk-{tenant['slug']}-{selected['code']}-{today()}.json.gz")
        elif path == "/api/activity":
            query = parse_qs(query_string)
            before = query.get("before",[None])[0]
            try:
                marker = integer(before) if before is not None else None
                self.json(audit.list_activity(db,marker,query.get("q",[""])[0][:150]))
            except ValueError as error:
                self.json({"error":str(error)},400)
        elif path in ("/api/reports","/api/reports/pdf"):
            filters = {key:values[0] for key,values in parse_qs(query_string).items()}
            try:
                download = path.endswith("/pdf")
                report = reports.run(db,filters,today(),lambda:inventory_products(db),all_rows=download)
                if download:
                    self.download_report(db,report,filters)
                else:
                    self.json(report)
            except ValueError as error:
                self.json({"error":str(error)},400)
        elif path == "/api/invoice-returns":
            query = parse_qs(query_string)
            try:
                kind = query.get("kind",[""])[0]
                identifier = integer(query.get("id",[""])[0])
                lines = returns.entries(db,kind,identifier,today())
                balance = returns.invoice_balance(db,kind,identifier)
                self.json(dict(returns.history(db,kind,identifier),lines=lines,
                               invoice=invoice_reference(db,kind,identifier),balance=dict(balance)))
            except ValueError as error:
                self.json({"error":str(error)},400)
        else:
            try:
                identifier = integer(parse_qs(query_string).get("id",[""])[0])
                contact = db.execute("SELECT * FROM contacts WHERE id=?",(identifier,)).fetchone()
                if contact:
                    self.json(finance.contact_ledger(db,contact))
                else:
                    self.json({"error":"Contact not found."},404)
            except ValueError as error:
                self.json({"error":str(error)},400)

    def download_report(self, db, report, filters):
        try:
            import report_pdf
        except ModuleNotFoundError:
            self.json({"error":"PDF downloads are unavailable. Install the report dependencies and restart the server."},503)
            return
        tags = report_pdf.source_filters(db,filters,report)
        profile = branding.get(db)
        db.commit()
        generated = datetime.now(PAKISTAN).strftime("%d %b %Y %H:%M")
        pdf = report_pdf.render(report,tags,profile,generated)
        filename = f"pharmadesk-{report['type']}-{report['start']}-to-{report['end']}.pdf"
        self.send(pdf,"application/pdf",filename=filename)

    def do_POST(self):
        url = urlsplit(self.path)
        path = url.path
        action = ACTIONS.get(path)
        if action is None and path not in ACCOUNT_ROUTES and path not in (PRODUCT_IMPORT_ROUTE,"/api/bulk-receive","/api/branches") and path not in PLATFORM_POSTS:
            self.json({"error":"Page not found."},404)
            return
        if self.headers.get("Sec-Fetch-Site") == "cross-site":
            self.json({"error":"Cross-site requests are not permitted."},403)
            return
        if self.headers.get_content_type() != "application/json":
            self.json({"error":"Expected JSON."},415)
            return
        try:
            length = int(self.headers.get("Content-Length","0"))
            limit = {PRODUCT_IMPORT_ROUTE:2*1024*1024,"/api/bulk-receive":2*1024*1024,"/api/pharmacy-profile":610_000}.get(path,131072)
            if not 1 <= length <= limit:
                raise ValueError("Request size is invalid.")
            data = json.loads(self.rfile.read(length))
            if not isinstance(data,dict):
                raise ValueError("Request must contain an object.")
            if path in PLATFORM_POSTS:
                self.platform_post(path,data)
                return
            with database.connect(saas.PLATFORM) as db:
                db.execute("BEGIN")
                tenant = self.open_tenant(db,data.get("pharmacy") if path == "/api/login" else self.pharmacy_slug())
                if tenant is None:
                    if path == "/api/login":
                        raise accounts.AccountError("No pharmacy uses that pharmacy ID. Check it and try again.",404)
                    if path == "/api/logout":
                        self.json({},200,self.session_cookie(""))
                        return
                    raise accounts.AccountError("Sign in to continue.",401)
                if tenant["subscription"]["state"] == "suspended" and path != "/api/logout":
                    raise accounts.AccountError(suspended_message(tenant),403)
                db.execute("BEGIN IMMEDIATE")
                if path in ACCOUNT_ROUTES:
                    result, status, cookie = self.account_request(db,path,data,tenant)
                else:
                    user = accounts.current_user(db,self.session_token())
                    if not user:
                        raise accounts.AccountError("Sign in to continue.",401)
                    if tenant["subscription"]["locked"]:
                        raise accounts.AccountError(LOCKED_MESSAGE,402)
                    selected,_=self.branch_context(db,tenant,user,url.query)
                    if path=="/api/branches":
                        if user["role"]!="admin":
                            raise accounts.AccountError("Only administrators can add branches.",403)
                        db.use_schema(tenant["schema_name"])
                        branch=create_branch(db,tenant,user,data)
                        db.commit()
                        self.json(branch,201)
                        return
                    if path=="/api/staff-groups" and selected["id"]!=branches.MAIN:
                        raise accounts.AccountError("Manage staff groups from Main branch.",403)
                    require_modules(tenant,post_modules(path,data))
                    if not can_update(db,path,data,user["role"]):
                        raise accounts.AccountError("Your role does not have permission for this action.",403)
                    group = accounts.staff_group(db,user["id"],user["role"])
                    data["_cash_routes"] = group["cash_routes"] if group else {}
                    right = {"/api/orders":"orders","/api/contacts":"customers","/api/order-status":data.get("action")}.get(path)
                    if right and group and user["role"] != "admin" and right not in group["rights"]:
                        raise accounts.AccountError("Your staff group does not have permission for this action.",403)
                    if path == "/api/order-status":
                        data["_payment_actor"]=user["name"]
                    if path == "/api/orders":
                        data.pop("_client_staff_id",None)
                        client_key=clean(data,"client_key",False)
                        if client_key:
                            existing=db.execute("SELECT id FROM orders WHERE client_staff_id=? AND client_key=?",(user["id"],client_key)).fetchone()
                            if existing:
                                self.json({"id":existing[0]})
                                return
                            data["_client_staff_id"]=user["id"]
                        if data.get("exchange_from") not in (None,"") and user["role"]!="admin":
                            raise accounts.AccountError("Only an administrator can start a replacement from a sales return.",403)
                        bases = pricing.allowed_bases(user["role"],group)
                        basis = data.get("price_basis") or (bases[0] if bases else None)
                        if not isinstance(basis,str) or basis not in bases:
                            raise accounts.AccountError("Your staff group cannot use that sale pricing method.",403)
                        data["_sale_price_basis"] = basis
                        rate = percentage(data.get("discount"))
                        limit = 10_000 if user["role"] == "admin" else group["discount_limit"] if group else 0
                        if rate > limit:
                            raise ValueError("The discount exceeds your staff group's limit.")
                        data["_discount_rate"] = rate
                    if path == "/api/vouchers":
                        voucher_id = integer(data.get("voucher_id"))
                        voucher = next((item for item in voucher_templates(db,user,group) if item["id"] == voucher_id),None)
                        if voucher is None:
                            raise accounts.AccountError("This voucher is unavailable to your staff group.",403)
                        data["_voucher"] = voucher
                    if path in ("/api/controlled-approval","/api/cash-closing"):
                        data["_actor"] = user
                    if path == "/api/cash-closing":
                        data["_group"] = group
                    if path == "/api/products" and "controlled" in data:
                        data["_previous_controlled"] = product_row(db,data["id"])["controlled"] if data.get("id") else 0
                    if path == "/api/bulk-receive":
                        result,status,cookie=bulk_receive(db,user,data),200,None
                        if data.get("mode")=="post" and result["issues"]:
                            result["error"]="The receipt has row errors. Review the file again before posting."
                            status=400
                    elif path == PRODUCT_IMPORT_ROUTE:
                        created_ids=[]
                        result, status = import_products(db,data,actor=user,created_ids=created_ids)
                        if status == 400:
                            result["error"] = "Fix the rows listed below and try again. No products were added."
                        if status==200 and data.get("mode")=="import":
                            mark_catalog_changed(db)
                            sync_branch_catalogue(db,tenant,selected,"products",created_ids,user)
                        cookie = None
                    else:
                        identifier = action(db,data)
                        audit_change(db,user,path,identifier,data)
                        shared={"/api/products":"products","/api/contacts":"contacts","/api/inventory-categories":"inventory_categories"}.get(path)
                        if shared:
                            sync_branch_catalogue(db,tenant,selected,shared,[identifier],user)
                        if path=="/api/staff-groups":
                            for branch in branches.directory(db,tenant)[1:]:
                                branches.copy_staff(db,tenant,branch)
                        if path in ("/api/orders","/api/products","/api/purchases","/api/adjustments","/api/invoice-returns",
                                    "/api/staff-groups") or (path=="/api/order-status" and data.get("action")!="ready"):
                            mark_catalog_changed(db)
                        result, status, cookie = {"id":identifier},200,None
            self.json(result,status,cookie)
        except (accounts.AccountError, saas.PlatformError) as error:
            self.json({"error":str(error)},error.status)
        except (ValueError, TypeError) as error:
            self.json({"error":str(error)},400)
        except database.IntegrityError:
            self.json({"error":"That SKU or supplier invoice already exists, or the record no longer exists."},409)


if __name__ == "__main__":
    saas.initialize()
    ThreadingHTTPServer((os.environ.get("PHARMACY_BIND","127.0.0.1"),int(os.environ.get("PORT","3000"))),Handler).serve_forever()
