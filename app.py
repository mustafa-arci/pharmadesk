import csv
import io
import json
import os
import sqlite3
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

import accounts
import audit
import branding
import finance
import reports
import returns
import treasury

ROOT = Path(__file__).resolve().parent
DB = os.environ.get("PHARMACY_DB", str(ROOT / "pharmacy.sqlite3"))
PAKISTAN = ZoneInfo("Asia/Karachi")


def today():
    return datetime.now(PAKISTAN).date().isoformat()


def now():
    return datetime.now(PAKISTAN).isoformat(timespec="seconds")


def connect():
    db = sqlite3.connect(DB, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def records(db, sql, args=()):
    return [dict(row) for row in db.execute(sql, args)]


def initialize():
    with connect() as db:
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
            purchase_id INTEGER NOT NULL REFERENCES purchases(id), batch_id INTEGER NOT NULL REFERENCES batches(id),
            quantity INTEGER NOT NULL, cost INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS ledger(
            id INTEGER PRIMARY KEY, kind TEXT NOT NULL, category TEXT NOT NULL, description TEXT NOT NULL,
            amount INTEGER NOT NULL, created TEXT NOT NULL, source TEXT, reference INTEGER,
            UNIQUE(source,reference));
        CREATE TABLE IF NOT EXISTS adjustments(
            id INTEGER PRIMARY KEY, batch_id INTEGER NOT NULL REFERENCES batches(id),
            change INTEGER NOT NULL, reason TEXT NOT NULL, created TEXT NOT NULL);
        """)
        accounts.initialize(db)
        finance.create_tables(db)
        treasury.create_tables(db)
        audit.create_tables(db)
        db.execute("""CREATE TABLE IF NOT EXISTS order_activity(
                   order_id INTEGER NOT NULL REFERENCES orders(id), status TEXT NOT NULL,
                   staff_id INTEGER NOT NULL REFERENCES staff_users(id), created TEXT NOT NULL,
                   PRIMARY KEY(order_id,status))""")
        db.execute("BEGIN IMMEDIATE")
        branding.initialize(db)
        if not db.execute("SELECT 1 FROM settings WHERE key='initialized'").fetchone():
            db.execute("INSERT INTO settings VALUES ('initialized')")
            if os.environ.get("PHARMACY_DEMO", "1") == "1":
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
        finance.account_id(db,"income","Sales returns")
        finance.account_id(db,"expense","Purchase returns")
        if not db.execute("SELECT 1 FROM settings WHERE key='inventory_categories'").fetchone():
            for product in db.execute("SELECT id,category FROM products ORDER BY id").fetchall():
                category = inventory_category(db,product["category"])
                db.execute("UPDATE products SET category=? WHERE id=?",(category["name"],product["id"]))
            db.execute("INSERT INTO settings VALUES ('inventory_categories')")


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
        db.execute("INSERT INTO products VALUES (?,?,?,?,?,?,?)", (index, name, sku, category, unit, price, reorder))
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
            db.execute("INSERT INTO order_lines VALUES (?,?,?,?)", (order, product, quantity, price))
            db.execute("INSERT INTO ledger(kind,category,description,amount,created,source,reference) VALUES (?,?,?,?,?,?,?)",
                       ("income", "Sales", f"Sale #{order}", price*quantity, stamp, "sale", order))
    for index, (customer, status, lines) in enumerate([
        (1, "picking", [(1,2),(3,2),(5,1)]), (None, "ready", [(2,1),(6,2)]),
        (2, "picking", [(4,3),(1,1)]), (3, "ready", [(8,1),(5,1)])]):
        total = sum(products[item-1][4]*qty for item, qty in lines)
        stamp = f"{today()}T{10 + index // 2}:{15 + index*4:02d}:00+05:00"
        order = db.execute("INSERT INTO orders(customer_id,status,created,total) VALUES (?,?,?,?)",
                           (customer, status, stamp, total)).lastrowid
        db.executemany("INSERT INTO order_lines VALUES (?,?,?,?)",
                       [(order, item, qty, products[item-1][4]) for item, qty in lines])
    stamp = f"{today()}T09:00:00+05:00"
    purchase = db.execute("INSERT INTO purchases(supplier_id,invoice,created,total) VALUES (?,?,?,?)",
                          (5, "INV-1018", stamp, 1645000)).lastrowid
    db.execute("INSERT INTO purchase_lines(purchase_id,batch_id,quantity,cost) VALUES (?,?,?,?)", (purchase, 7, 10, 164500))
    db.execute("INSERT INTO ledger(kind,category,description,amount,created,source,reference) VALUES (?,?,?,?,?,?,?)",
               ("expense","Inventory purchases","Invoice INV-1018",1645000,stamp,"purchase",purchase))
    db.execute("INSERT INTO ledger(kind,category,description,amount,created) VALUES (?,?,?,?,?)",
               ("expense","Utilities","Electricity payment",325000,stamp))


def inventory_products(db):
    products = records(db, """
        SELECT p.*, COALESCE(b.stock,0) stock, COALESCE(b.sellable,0) sellable, b.expiry,
               COALESCE(r.reserved,0) reserved
        FROM products p LEFT JOIN (
            SELECT product_id,SUM(quantity) stock,SUM(CASE WHEN expiry>=? THEN quantity ELSE 0 END) sellable,
                   MIN(CASE WHEN quantity>0 THEN expiry END) expiry FROM batches GROUP BY product_id
        ) b ON p.id=b.product_id LEFT JOIN (
            SELECT b.product_id,SUM(a.quantity) reserved FROM order_batches a JOIN orders o ON a.order_id=o.id
            JOIN batches b ON b.id=a.batch_id WHERE o.status IN ('picking','ready') AND b.expiry>=? GROUP BY b.product_id
        ) r ON p.id=r.product_id ORDER BY p.name""", (today(),today()))
    for product in products:
        product["available"] = max(0, product["sellable"] - product["reserved"])
    return products


def state(db):
    products = inventory_products(db)
    orders = records(db, """SELECT o.*, COALESCE(c.name,'Walk-in customer') customer,b.name bank,i.entered_by,
                        MAX(COALESCE(v.balance,0),0) due,MAX(-COALESCE(v.balance,0),0) refund_due,
                        COALESCE(v.returned,0) returned,COALESCE(v.net,o.total) net_total
                        FROM orders o LEFT JOIN contacts c ON o.customer_id=c.id
                        LEFT JOIN invoice_balances v ON v.kind='sale' AND v.document_id=o.id
                        LEFT JOIN cash_accounts b ON b.id=o.cash_account_id AND b.kind='bank'
                        LEFT JOIN invoice_origins i ON i.kind='sale' AND i.invoice_id=o.id
                        ORDER BY o.id DESC""")
    lines = defaultdict(list)
    for row in records(db, """SELECT l.*,p.name,p.unit FROM order_lines l JOIN products p ON p.id=l.product_id
                          ORDER BY p.name"""):
        lines[row["order_id"]].append(row)
    allocations = defaultdict(list)
    for row in records(db, """SELECT a.order_id,a.quantity,b.product_id,b.lot,b.expiry FROM order_batches a
                          JOIN batches b ON b.id=a.batch_id ORDER BY b.expiry,b.id"""):
        allocations[row["order_id"]].append(row)
    for order in orders:
        order["lines"] = lines[order["id"]]
        order["batches"] = allocations[order["id"]]
    purchases = records(db, """SELECT pu.*, c.name supplier,v.paid amount_paid,i.entered_by,
                         MAX(v.balance,0) due,MAX(-v.balance,0) refund_due,v.returned,v.net net_total FROM purchases pu
                         JOIN contacts c ON pu.supplier_id=c.id JOIN invoice_balances v ON v.kind='purchase' AND v.document_id=pu.id
                         LEFT JOIN invoice_origins i ON i.kind='purchase' AND i.invoice_id=pu.id
                         ORDER BY pu.id DESC""")
    received = defaultdict(list)
    for row in records(db, """SELECT l.*, p.name, b.lot, b.expiry FROM purchase_lines l
                          JOIN batches b ON b.id=l.batch_id JOIN products p ON p.id=b.product_id"""):
        received[row["purchase_id"]].append(row)
    for purchase in purchases:
        purchase["lines"] = received[purchase["id"]]
    return dict(today=today(), products=products, orders=orders, purchases=purchases,
                contacts=records(db,"SELECT * FROM contacts ORDER BY name"),
                batches=records(db,"SELECT * FROM batches ORDER BY expiry,id"),
                ledger=records(db,"""SELECT l.*, a.name account,b.name bank,i.entered_by
                                  FROM ledger l JOIN finance_accounts a ON a.id=l.account_id
                                  LEFT JOIN cash_accounts b ON b.id=l.cash_account_id AND b.kind='bank'
                                  LEFT JOIN settlements s ON l.source IN ('customer_payment','supplier_payment') AND s.id=l.reference
                                  LEFT JOIN invoice_refunds r ON l.source IN ('sales_return_refund','purchase_return_refund') AND r.id=l.reference
                                  LEFT JOIN invoice_origins i
                                  ON i.kind=CASE WHEN l.source IN ('sale','customer_payment','sales_return_refund') THEN 'sale'
                                                 WHEN l.source IN ('purchase','supplier_payment','purchase_return_refund') THEN 'purchase' END
                                  AND i.invoice_id=COALESCE(s.order_id,s.purchase_id,r.order_id,r.purchase_id,l.reference)
                                  ORDER BY l.created DESC,l.id DESC"""))


def staff_state(db, user):
    role = user["role"]
    result = state(db)
    result["user"] = user
    result["roles"] = accounts.ROLES
    result["pages"] = accounts.PAGES[role]
    result["pharmacy_name"] = db.execute("SELECT name FROM pharmacy_profile WHERE id=1").fetchone()["name"]
    result["banks"] = treasury.choices(db) if role in ("admin","cashier") else []
    result["inventory_categories"] = records(db,"SELECT id,name FROM inventory_categories ORDER BY name_key") if role in ("admin","stockroom") else []
    if role == "admin":
        result["users"] = accounts.users(db)
        result["finance_accounts"] = records(db,"SELECT * FROM finance_accounts ORDER BY name")
        result["cash_accounts"] = treasury.balances(db)
        purchase_activity = defaultdict(list)
        for entry in records(db,"""SELECT entity_id,action,staff_name,created,details FROM activity_log
                                  WHERE entity='purchase' ORDER BY id"""):
            purchase_activity[entry["entity_id"]].append(entry)
        payment_rows = defaultdict(list)
        for item in records(db,"""SELECT s.*,b.name bank FROM settlements s
                                LEFT JOIN cash_accounts b ON b.id=s.cash_account_id AND b.kind='bank'
                                WHERE s.purchase_id IS NOT NULL ORDER BY s.id"""):
            payment_rows[item["purchase_id"]].append(item)
        for purchase in result["purchases"]:
            purchase["activity"] = purchase_activity[purchase["id"]]
            purchase["payments"] = payment_rows[purchase["id"]]
        balances = finance.balances(db)
        for contact in result["contacts"]:
            contact["balance"] = balances.get(contact["id"],0)
    else:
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
                order.pop("total")
                order.pop("due")
                order.pop("refund_due")
                order.pop("returned")
                order.pop("net_total")
        result["batches"] = [
            {key:value for key,value in batch.items() if key != "cost"}
            for batch in result["batches"]
        ] if role == "stockroom" else []
    activity = defaultdict(list)
    for entry in records(db, """SELECT order_id,status,created,staff_name name FROM order_activity ORDER BY created,rowid"""):
        activity[entry["order_id"]].append(entry)
    for entry in records(db, """SELECT entity_id,created,staff_name name,details,'receipt' status
                              FROM activity_log WHERE entity='sale' AND action='Received customer payment' ORDER BY id"""):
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
            db.execute("INSERT INTO order_batches VALUES (?,?,?)", (order_id,batch["id"],take))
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


def cash_destination(db, data, method):
    bank = data.get("bank_id")
    return treasury.destination(db,method,integer(bank) if bank not in (None,"") else None)


def create_order(db, data):
    customer = contact_id(db,data["customer_id"],"customer") if data.get("customer_id") else None
    quantities = defaultdict(int)
    for line in line_items(data):
        quantities[integer(line.get("product_id"))] += integer(line.get("quantity"))
    total = 0
    entries = []
    for product_id, quantity in quantities.items():
        product = product_row(db,product_id)
        available = sellable(db,product_id)-reserved(db,product_id)
        if quantity > available:
            raise ValueError(f"{product['name']} has {max(0,available)} units available.")
        total += quantity * product["price"]
        entries.append((product_id,quantity,product["price"]))
    order_id = db.execute("INSERT INTO orders(customer_id,status,created,total,notes) VALUES (?,?,?,?,?)",
                          (customer,"picking",now(),total,clean(data,"notes",False))).lastrowid
    db.executemany("INSERT INTO order_lines VALUES (?,?,?,?)", [(order_id,*line) for line in entries])
    for product_id, quantity, _price in entries:
        reserve_batches(db,order_id,product_id,quantity)
    return order_id


def change_order(db, data):
    identifier = integer(data.get("id"))
    order = db.execute("SELECT * FROM orders WHERE id=?", (identifier,)).fetchone()
    action = data.get("action")
    allowed = {"ready": ("picking",), "paid": ("ready",), "credit": ("ready",), "cancelled": ("picking","ready")}
    if not order or order["status"] not in allowed.get(action,()):
        raise ValueError("This order has already changed or cannot move to that step.")
    batches = records(db, """SELECT a.*,b.expiry FROM order_batches a JOIN batches b ON b.id=a.batch_id
                          WHERE a.order_id=?""",(identifier,))
    if action in ("ready","paid","credit") and (not batches or any(batch["expiry"] < today() for batch in batches)):
        raise ValueError("A reserved batch has expired. Cancel the order and create a new one with current stock.")
    if action in ("paid","credit"):
        paid = action == "paid"
        payment = data.get("payment") if paid else "On account"
        if paid and payment not in finance.PAYMENT_METHODS:
            raise ValueError("Choose a payment method.")
        if not paid and (order["customer_id"] is None or order["total"] <= 0):
            raise ValueError("An on-account sale requires a named customer and a positive total.")
        for batch in batches:
            db.execute("UPDATE batches SET quantity=quantity-? WHERE id=?", (batch["quantity"],batch["batch_id"]))
        stamp = now()
        cash_account = cash_destination(db,data,payment) if paid else None
        db.execute("UPDATE orders SET status=?,payment=?,completed_at=?,paid_at=?,cash_account_id=? WHERE id=?",
                   (action,payment,stamp,stamp if paid else None,cash_account,identifier))
        if paid:
            if order["customer_id"] is not None:
                finance.settlement(db,"customer",identifier,order["total"],payment,stamp,cash_account)
            ledger(db,"income","Sales",f"Sale #{identifier}",order["total"],"sale",identifier,
                   method=payment,cash_account=cash_account)
    else:
        db.execute("UPDATE orders SET status=? WHERE id=?", (action,identifier))
    return identifier


def receive_purchase(db, data):
    supplier = contact_id(db,data.get("supplier_id"),"supplier")
    invoice = clean(data,"invoice")
    identifier = db.execute("INSERT INTO purchases(supplier_id,invoice,created,total) VALUES (?,?,?,0)",
                            (supplier,invoice,now())).lastrowid
    total = 0
    for line in line_items(data):
        product = product_row(db,line.get("product_id"))
        lot = clean(line,"lot")
        expiry = date.fromisoformat(clean(line,"expiry")).isoformat()
        if expiry < today():
            raise ValueError("Received batches must have an expiry date of today or later.")
        quantity = integer(line.get("quantity"))
        cost = money(line.get("cost"))
        batch = db.execute("SELECT * FROM batches WHERE product_id=? AND lot=?",(product["id"],lot)).fetchone()
        if batch and batch["expiry"] != expiry:
            raise ValueError(f"Batch {lot} already has a different expiry date.")
        if batch:
            batch_id = batch["id"]
            db.execute("UPDATE batches SET quantity=quantity+?,cost=? WHERE id=?", (quantity,cost,batch_id))
        else:
            batch_id = db.execute("INSERT INTO batches(product_id,lot,expiry,cost,quantity) VALUES (?,?,?,?,?)",
                                  (product["id"],lot,expiry,cost,quantity)).lastrowid
        db.execute("INSERT INTO purchase_lines(purchase_id,batch_id,quantity,cost) VALUES (?,?,?,?)",(identifier,batch_id,quantity,cost))
        total += cost * quantity
    db.execute("UPDATE purchases SET total=? WHERE id=?",(total,identifier))
    if data.get("paid") is True and total:
        pay_purchase(db,{"id":identifier,"method":data.get("method",""),"bank_id":data.get("bank_id")})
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
    cash_account = cash_destination(db,data,method)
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
    cash_account = cash_destination(db,data,method)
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


def refund_invoice_return(db, data):
    kind = data.get("kind")
    identifier = integer(data.get("invoice_id"))
    amount = money(data.get("amount"),1)
    method = data.get("method")
    if method not in finance.PAYMENT_METHODS:
        raise ValueError("Choose a valid refund payment method.")
    account = cash_destination(db,data,method)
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
        return identifier
    return db.execute("INSERT INTO contacts(kind,name,phone,address) VALUES (?,?,?,?)",(kind,*fields)).lastrowid


def product_fields(data):
    return (clean(data,"name"),clean(data,"sku"),clean(data,"category"),clean(data,"unit"),
            money(data.get("price")),integer(data.get("reorder"),0))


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


def save_product(db, data):
    fields = categorize_product(db,product_fields(data))
    if data.get("id"):
        identifier = product_row(db,data["id"])["id"]
        db.execute("UPDATE products SET name=?,sku=?,category=?,unit=?,price=?,reorder=? WHERE id=?",(*fields,identifier))
        return identifier
    return insert_product(db,fields)


PRODUCT_IMPORT_LIMIT = 5000
PRODUCT_IMPORT_REQUIRED = {"name","sku","category","unit","price"}
PRODUCT_IMPORT_BATCH = ("batch","expiry","quantity","cost")
PRODUCT_IMPORT_COLUMNS = PRODUCT_IMPORT_REQUIRED | {"reorder",*PRODUCT_IMPORT_BATCH}


def read_product_import(db, source):
    if not isinstance(source,str) or not source.strip():
        raise ValueError("Choose a CSV file or paste CSV text.")
    reader = csv.reader(io.StringIO(source.removeprefix("\ufeff"),newline=""),strict=True)
    existing = {row["sku"].lower() for row in db.execute("SELECT sku FROM products")}
    seen = set()
    products = []
    issues = []
    count = 0
    columns = [column.strip().lower() for column in next(reader,[])]
    if len(columns) != len(set(columns)):
        raise ValueError("The CSV contains duplicate column names.")
    if missing := PRODUCT_IMPORT_REQUIRED - set(columns):
        raise ValueError("Missing CSV columns: " + ", ".join(sorted(missing)) + ".")
    if extra := set(columns) - PRODUCT_IMPORT_COLUMNS:
        raise ValueError("Unsupported CSV columns: " + ", ".join(sorted(extra)) + ".")
    for row in reader:
        if not any(value.strip() for value in row):
            continue
        count += 1
        if count > PRODUCT_IMPORT_LIMIT:
            raise ValueError(f"Import up to {PRODUCT_IMPORT_LIMIT:,} products per file.")
        try:
            if len(row) != len(columns):
                raise ValueError(f"Expected {len(columns)} fields.")
            entry = dict(zip(columns,(value.strip() for value in row)))
            entry["reorder"] = entry.get("reorder") or "10"
            fields = product_fields(entry)
            sku = fields[1].lower()
            if sku in existing:
                raise ValueError(f"SKU {fields[1]} already exists.")
            if sku in seen:
                raise ValueError(f"SKU {fields[1]} appears more than once in the file.")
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
            products.append((fields,batch))
        except ValueError as error:
            issues.append({"line":reader.line_num,"message":str(error)})
    if not count:
        raise ValueError("Add at least one product row below the CSV headers.")
    return products, issues


def import_products(db, data, actor=None):
    mode = data.get("mode")
    if mode not in ("preview","import"):
        raise ValueError("Choose preview or import.")
    try:
        products, issues = read_product_import(db,data.get("csv"))
    except csv.Error as error:
        raise ValueError("The CSV could not be read. Check for mismatched quotes or overly long fields.") from error
    result = {
        "count":len(products),
        "issue_count":len(issues),
        "issues":issues[:30],
        "sample":[{"name":fields[0],"sku":fields[1],"price":fields[4],"quantity":batch[3] if batch else 0}
                  for fields,batch in products[:8]],
    }
    if mode == "preview" or issues:
        return result, (400 if issues and mode == "import" else 200)
    stamp = now()
    for fields, batch in products:
        fields = categorize_product(db,fields)
        product_id = insert_product(db,fields)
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
    cash_account = cash_destination(db,data,method)
    return finance.post_entry(db,account,clean(data,"description"),amount,now(),method=method,cash_account=cash_account)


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


def payment_detail(db, method, bank_id=None):
    bank = db.execute("SELECT name FROM cash_accounts WHERE kind='bank' AND id=?",(bank_id,)).fetchone()
    return f"{method} · {bank['name']}" if bank else method or ""


def audit_change(db, user, path, identifier, data):
    stamp = now()
    if path in ("/api/orders","/api/order-status"):
        status = "picking" if path == "/api/orders" else data["action"]
        db.execute("""INSERT INTO order_activity(order_id,status,staff_id,created,staff_name)
                   VALUES (?,?,?,?,?)""",(identifier,status,user["id"],stamp,user["name"]))
        detail = payment_detail(db,data.get("payment"),data.get("bank_id")) if status == "paid" else ""
        audit.log(db,user,stamp,audit.ORDER_ACTIONS[status],"sale",identifier,audit.order_reference(identifier),detail)
        return
    if path in ("/api/purchases","/api/purchase-payment","/api/customer-payment"):
        customer = path == "/api/customer-payment"
        kind = "sale" if customer else "purchase"
        reference = audit.order_reference(identifier) if customer else db.execute(
            "SELECT invoice FROM purchases WHERE id=?",(identifier,)).fetchone()[0]
        if path == "/api/purchases":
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
        event = ("Updated product" if data.get("id") else "Added product","product",data["sku"],
                 f"{data['name']} · {data['category']}")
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
            event = (action,"invoice return",f"{returns.reference(kind,identifier)} · {original}",data["reason"])
        else:
            action = "Refunded customer" if kind == "sale" else "Received supplier refund"
            event = (action,"invoice refund",f"RF-{identifier:04d} · {original}",payment_detail(db,data["method"],data.get("bank_id")))
    elif path == "/api/contacts":
        action = "Updated" if data.get("id") else "Added"
        event = (f"{action} {data['kind']}","contact",data["name"],"")
    elif path == "/api/adjustments":
        row = db.execute("""SELECT p.sku,b.lot,a.change,a.reason FROM adjustments a
                          JOIN batches b ON b.id=a.batch_id JOIN products p ON p.id=b.product_id WHERE a.id=?""",
                         (identifier,)).fetchone()
        event = ("Adjusted stock","stock",row["sku"],f"{row['lot']} · {row['change']:+d} units · {row['reason']}")
    elif path == "/api/finance-accounts":
        event = ("Added finance account","finance account",data["name"],data["kind"])
    elif path == "/api/ledger":
        row = db.execute("SELECT payment_method,cash_account_id FROM ledger WHERE id=?",(identifier,)).fetchone()
        detail = " · ".join(filter(None,(data["description"],payment_detail(db,row["payment_method"],row["cash_account_id"]))))
        event = ("Recorded financial entry","transaction",f"TX-{identifier}",detail)
    elif path == "/api/banks":
        event = ("Added bank","cash account",data["name"],"")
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


ACTIONS = {"/api/orders":create_order,"/api/order-status":change_order,"/api/purchases":receive_purchase,
           "/api/purchase-payment":pay_purchase,"/api/customer-payment":pay_customer,"/api/finance-accounts":add_finance_account,
           "/api/contacts":save_contact,"/api/products":save_product,"/api/adjustments":adjust_stock,"/api/ledger":add_entry,
           "/api/inventory-categories":add_inventory_category,
           "/api/pharmacy-profile":branding.save,
           "/api/print-settings":branding.save_print_settings,
           "/api/invoice-returns":create_invoice_return,"/api/invoice-refunds":refund_invoice_return,
           "/api/banks":add_bank,"/api/cash-opening":set_opening_balance,"/api/cash-transfer":transfer_funds}
ACCOUNT_ROUTES = {"/api/setup","/api/login","/api/logout","/api/password","/api/users"}
PRODUCT_IMPORT_ROUTE = "/api/product-import"


def can_update(db, path, data, role):
    if role == "admin":
        return True
    if path == "/api/orders":
        return role == "sales"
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
        if cookie is not None:
            self.send_header("Set-Cookie",cookie)
        if filename is not None:
            self.send_header("Content-Disposition",f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def json(self, data, status=200, cookie=None):
        self.send(json.dumps(data).encode(),"application/json; charset=utf-8",status,cookie)

    def session_token(self):
        try:
            cookie = SimpleCookie(self.headers.get("Cookie","")).get("pharmacy_session")
        except CookieError:
            return ""
        return cookie.value if cookie and len(cookie.value) == 43 else ""

    def session_cookie(self, token):
        host = self.headers.get("Host","").split(":",1)[0].lower()
        proto = self.headers.get("X-Forwarded-Proto","").split(",",1)[0].strip()
        secure = "; Secure" if proto == "https" or host.endswith(".preview.chatgpt.site") else ""
        expires = accounts.SESSION_SECONDS if token else 0
        return f"pharmacy_session={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age={expires}{secure}"

    def account_request(self, db, path, data):
        token = self.session_token()
        if path == "/api/setup":
            user_id = accounts.create_administrator(db,data)
            session = accounts.new_session(db,user_id)
            user = accounts.current_user(db,session)
            audit.log(db,user,now(),"Created first administrator","user",user_id,user["username"])
            return {"id":user_id},200,self.session_cookie(session)
        if path == "/api/login":
            user_id, status = accounts.sign_in(db,data,self.client_address[0])
            if user_id is None:
                message = "Too many sign-in attempts. Try again in a few minutes." if status == 429 else "Invalid username or password."
                return {"error":message},status,None
            accounts.logout(db,token)
            session = accounts.new_session(db,user_id)
            user = accounts.current_user(db,session)
            audit.log(db,user,now(),"Signed in","session",user_id,user["username"])
            return {"id":user_id},200,self.session_cookie(session)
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
        identifier = accounts.save_user(db,data,user)
        target = db.execute("SELECT username,role,active FROM staff_users WHERE id=?",(identifier,)).fetchone()
        action = "Updated user" if data.get("id") else "Added user"
        detail = accounts.ROLES[target["role"]] + (" · Active" if target["active"] else " · Inactive")
        if data.get("id") and data.get("password"):
            detail += " · Password reset"
        audit.log(db,user,now(),action,"user",identifier,target["username"],detail)
        return {"id":identifier},200,None

    def do_GET(self):
        url = urlsplit(self.path)
        path = url.path
        if path in ("/api/session","/api/state","/api/contact-ledger","/api/activity","/api/reports","/api/reports/pdf",
                    "/api/pharmacy-profile","/api/invoice-returns"):
            with connect() as db:
                db.execute("BEGIN")
                user = accounts.current_user(db,self.session_token())
                if path == "/api/session":
                    self.json({"user":user,"setup_required":accounts.setup_needed(db)})
                elif not user:
                    self.json({"error":"Sign in to continue."},401)
                elif path == "/api/state":
                    self.json(staff_state(db,user))
                elif path == "/api/pharmacy-profile":
                    self.json(branding.get(db))
                elif user["role"] != "admin":
                    self.json({"error":"This page is only available to administrators."},403)
                elif path == "/api/activity":
                    query = parse_qs(url.query)
                    before = query.get("before",[None])[0]
                    try:
                        marker = integer(before) if before is not None else None
                        self.json(audit.list_activity(db,marker,query.get("q",[""])[0][:150]))
                    except ValueError as error:
                        self.json({"error":str(error)},400)
                elif path in ("/api/reports","/api/reports/pdf"):
                    filters = {key:values[0] for key,values in parse_qs(url.query).items()}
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
                    query = parse_qs(url.query)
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
                        identifier = integer(parse_qs(url.query).get("id",[""])[0])
                        contact = db.execute("SELECT * FROM contacts WHERE id=?",(identifier,)).fetchone()
                        if contact:
                            self.json(finance.contact_ledger(db,contact))
                        else:
                            self.json({"error":"Contact not found."},404)
                    except ValueError as error:
                        self.json({"error":str(error)},400)
            return
        assets = {
            "/":("index.html","text/html"),
            "/app.js":("app.js","text/javascript"),
            "/style.css":("style.css","text/css"),
            "/print-templates":("print-templates.html","text/html"),
            "/print-layouts.css":("print-layouts.css","text/css"),
            "/print-layouts.js":("print-layouts.js","text/javascript"),
            "/print-samples.js":("print-samples.js","text/javascript"),
        }
        if path in assets:
            file, mime = assets[path]
            self.send((ROOT/"static"/file).read_bytes(),f"{mime}; charset=utf-8")
        else:
            self.json({"error":"Page not found."},404)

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
        path = urlsplit(self.path).path
        action = ACTIONS.get(path)
        if action is None and path not in ACCOUNT_ROUTES and path != PRODUCT_IMPORT_ROUTE:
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
            limit = {PRODUCT_IMPORT_ROUTE:2*1024*1024,"/api/pharmacy-profile":610_000}.get(path,131072)
            if not 1 <= length <= limit:
                raise ValueError("Request size is invalid.")
            data = json.loads(self.rfile.read(length))
            if not isinstance(data,dict):
                raise ValueError("Request must contain an object.")
            with connect() as db:
                db.execute("BEGIN IMMEDIATE")
                if path in ACCOUNT_ROUTES:
                    result, status, cookie = self.account_request(db,path,data)
                else:
                    user = accounts.current_user(db,self.session_token())
                    if not user:
                        raise accounts.AccountError("Sign in to continue.",401)
                    if not can_update(db,path,data,user["role"]):
                        raise accounts.AccountError("Your role does not have permission for this action.",403)
                    if path == PRODUCT_IMPORT_ROUTE:
                        result, status = import_products(db,data,actor=user)
                        if status == 400:
                            result["error"] = "Fix the CSV rows listed below and try again. No products were added."
                        cookie = None
                    else:
                        identifier = action(db,data)
                        audit_change(db,user,path,identifier,data)
                        result, status, cookie = {"id":identifier},200,None
            self.json(result,status,cookie)
        except accounts.AccountError as error:
            self.json({"error":str(error)},error.status)
        except (ValueError, TypeError) as error:
            self.json({"error":str(error)},400)
        except sqlite3.IntegrityError:
            self.json({"error":"That SKU or supplier invoice already exists, or the record no longer exists."},409)


if __name__ == "__main__":
    initialize()
    ThreadingHTTPServer((os.environ.get("PHARMACY_BIND","127.0.0.1"),int(os.environ.get("PORT","3000"))),Handler).serve_forever()
