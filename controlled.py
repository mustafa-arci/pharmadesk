"""Approval and stock register for products the pharmacy marks as controlled."""
from accounts import AccountError


def migrate(db):
    db.executescript("""
        ALTER TABLE products ADD COLUMN IF NOT EXISTS controlled INTEGER NOT NULL DEFAULT 0 CHECK(controlled IN (0,1));
        ALTER TABLE order_lines ADD COLUMN IF NOT EXISTS controlled INTEGER NOT NULL DEFAULT 0 CHECK(controlled IN (0,1));
        ALTER TABLE staff_users ADD COLUMN IF NOT EXISTS can_approve_controlled INTEGER NOT NULL DEFAULT 0
            CHECK(can_approve_controlled IN (0,1));
        CREATE TABLE IF NOT EXISTS controlled_prescriptions(
            order_id INTEGER REFERENCES orders(id) PRIMARY KEY,
            prescription_ref TEXT NOT NULL, prescriber TEXT NOT NULL,
            approved_by INTEGER REFERENCES staff_users(id), approver_name TEXT, approved_at TEXT);
        CREATE TABLE IF NOT EXISTS controlled_movements(
            id INTEGER PRIMARY KEY, product_id INTEGER NOT NULL REFERENCES products(id),
            product_name TEXT NOT NULL, batch TEXT NOT NULL, operation TEXT NOT NULL,
            reference TEXT NOT NULL, quantity INTEGER NOT NULL, stock_change INTEGER NOT NULL,
            stock_after INTEGER, staff_id INTEGER NOT NULL REFERENCES staff_users(id),
            staff_name TEXT NOT NULL, created TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS controlled_movements_product_idx ON controlled_movements(product_id,id);
    """)


def can_approve(db, user):
    return user["role"] in ("admin","sales") and bool(db.execute(
        "SELECT can_approve_controlled FROM staff_users WHERE id=?",(user["id"],)).fetchone()[0])


def set_permission(db, identifier, role, data):
    if "can_approve_controlled" in data:
        enabled=data["can_approve_controlled"]
        if type(enabled) is not bool or (enabled and role not in ("admin","sales")):
            raise AccountError("Assign approval to an administrator or sales account used by the pharmacist.")
        db.execute("UPDATE staff_users SET can_approve_controlled=? WHERE id=?",(int(enabled),identifier))
    elif role not in ("admin","sales"):
        db.execute("UPDATE staff_users SET can_approve_controlled=0 WHERE id=?",(identifier,))


def required(db, order_id):
    return db.execute("SELECT 1 FROM order_lines WHERE order_id=? AND controlled=1 LIMIT 1",(order_id,)).fetchone() is not None


def approved(db, order_id):
    return db.execute("SELECT 1 FROM controlled_prescriptions WHERE order_id=? AND approved_at IS NOT NULL",(order_id,)).fetchone() is not None


def set_product_flag(db, identifier, value):
    if type(value) is not bool:
        raise AccountError("Choose whether the medicine is controlled.")
    db.execute("UPDATE products SET controlled=? WHERE id=?",(int(value),identifier))
    if value:
        db.execute("""UPDATE controlled_prescriptions SET approved_by=NULL,approver_name=NULL,approved_at=NULL
            WHERE order_id IN (SELECT l.order_id FROM order_lines l JOIN orders o ON o.id=l.order_id
                WHERE l.product_id=? AND l.controlled=0 AND o.status IN ('picking','ready'))""",(identifier,))
        db.execute("""UPDATE order_lines SET controlled=1 WHERE product_id=?
            AND order_id IN (SELECT id FROM orders WHERE status IN ('picking','ready'))""",(identifier,))


def approve(db, identifier, data, actor, stamp):
    if not can_approve(db,actor):
        raise AccountError("Only an authorized pharmacist account can approve this order.",403)
    order=db.execute("SELECT status FROM orders WHERE id=?",(identifier,)).fetchone()
    if not order or order["status"] not in ("picking","ready") or not required(db,identifier):
        raise AccountError("This order is no longer awaiting pharmacist approval.",409)
    if approved(db,identifier):
        raise AccountError("This order already has pharmacist approval.",409)
    db.execute("""INSERT INTO controlled_prescriptions
        (order_id,prescription_ref,prescriber,approved_by,approver_name,approved_at) VALUES (?,?,?,?,?,?)
        ON CONFLICT(order_id) DO UPDATE SET prescription_ref=excluded.prescription_ref,prescriber=excluded.prescriber,
        approved_by=excluded.approved_by,approver_name=excluded.approver_name,approved_at=excluded.approved_at""",
        (identifier,data["prescription_ref"],data["prescriber"],actor["id"],actor["name"],stamp))


def order_statuses(db, orders, include_details):
    approval={row["order_id"]:dict(row) for row in db.execute(
        "SELECT order_id,prescription_ref,prescriber,approver_name,approved_at FROM controlled_prescriptions")}
    for order in orders:
        if not any(line["controlled"] for line in order["lines"]):
            continue
        item=approval.get(order["id"],{})
        order["controlled_review"]={key:item.get(key) for key in ("approver_name","approved_at")}
        if include_details:
            order["controlled_review"].update({key:item.get(key) for key in ("prescription_ref","prescriber")})


def movement(db, sql, source, operation, reference, actor, stamp):
    rows=db.execute(sql,(source,)).fetchall()
    db.executemany("""INSERT INTO controlled_movements
        (product_id,product_name,batch,quantity,stock_change,stock_after,operation,reference,staff_id,staff_name,created)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        [(row[0],row[1],row[2],row[3],row[4],row[5],operation,reference,actor["id"],actor["name"],stamp)
         for row in rows])


SNAPSHOT = """SELECT p.id,p.name,b.lot,b.quantity,0,b.quantity
    FROM batches b JOIN products p ON p.id=b.product_id WHERE p.id=? AND b.quantity>0"""
RECEIPT = """SELECT p.id,p.name,b.lot,SUM(l.quantity),SUM(l.quantity),b.quantity
    FROM purchase_lines l JOIN batches b ON b.id=l.batch_id JOIN products p ON p.id=b.product_id
    WHERE l.purchase_id=? AND p.controlled=1 GROUP BY p.id,b.id"""
DISPENSE = """SELECT p.id,p.name,b.lot,a.quantity,-a.quantity,b.quantity
    FROM order_batches a JOIN batches b ON b.id=a.batch_id JOIN products p ON p.id=b.product_id
    JOIN order_lines l ON l.order_id=a.order_id AND l.product_id=p.id
    WHERE a.order_id=? AND l.controlled=1"""
ADJUST = """SELECT p.id,p.name,b.lot,ABS(a.change),a.change,b.quantity
    FROM adjustments a JOIN batches b ON b.id=a.batch_id JOIN products p ON p.id=b.product_id
    WHERE a.id=? AND p.controlled=1"""
RETURN = """SELECT p.id,p.name,COALESCE(b.lot,''),SUM(l.quantity),SUM(l.stock_change),b.quantity
    FROM invoice_return_lines l JOIN invoice_returns r ON r.id=l.return_id
    JOIN products p ON p.id=l.product_id LEFT JOIN batches b ON b.id=l.batch_id
    WHERE l.return_id=? AND (p.controlled=1 OR EXISTS (
        SELECT 1 FROM order_lines o WHERE o.order_id=r.order_id AND o.product_id=p.id AND o.controlled=1)
        OR EXISTS (SELECT 1 FROM controlled_movements m WHERE m.product_id=p.id AND m.batch=b.lot))
    GROUP BY p.id,b.id"""
OPEN_RETURN = """SELECT p.id,p.name,'',l.quantity,0,NULL
    FROM open_sale_return_lines l JOIN products p ON p.id=l.product_id WHERE l.return_id=? AND p.controlled=1"""


def register(db, before, product):
    rows=[dict(row) for row in db.execute("""SELECT * FROM controlled_movements
        WHERE (?=0 OR id<?) AND (?=0 OR product_id=?) ORDER BY id DESC LIMIT 51""",(before,before,product,product))]
    balances=[dict(row) for row in db.execute("""SELECT p.id,p.name,b.lot,b.quantity
        FROM products p JOIN batches b ON b.product_id=p.id
        WHERE p.controlled=1 AND b.quantity>0 AND (?=0 OR p.id=?)
        ORDER BY p.name,b.lot""",(product,product))]
    return {"entries":rows[:50],"next":rows[49]["id"] if len(rows)>50 else None,"balances":balances}
