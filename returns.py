from collections import Counter


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS invoice_returns(
        id INTEGER PRIMARY KEY, order_id INTEGER REFERENCES orders(id), purchase_id INTEGER REFERENCES purchases(id),
        total INTEGER NOT NULL DEFAULT 0, reason TEXT NOT NULL, created TEXT NOT NULL, request_key TEXT UNIQUE,
        CHECK((order_id IS NOT NULL) <> (purchase_id IS NOT NULL)))""")
    db.execute("""CREATE TABLE IF NOT EXISTS invoice_return_lines(
        id INTEGER PRIMARY KEY, return_id INTEGER NOT NULL REFERENCES invoice_returns(id),
        product_id INTEGER NOT NULL REFERENCES products(id), batch_id INTEGER REFERENCES batches(id),
        purchase_line_id INTEGER REFERENCES purchase_lines(id),
        quantity INTEGER NOT NULL CHECK(quantity>0), price INTEGER NOT NULL CHECK(price>=0),
        stock_change INTEGER NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS invoice_refunds(
        id INTEGER PRIMARY KEY, order_id INTEGER REFERENCES orders(id), purchase_id INTEGER REFERENCES purchases(id),
        amount INTEGER NOT NULL CHECK(amount>0), method TEXT NOT NULL, cash_account_id INTEGER REFERENCES cash_accounts(id),
        created TEXT NOT NULL, request_key TEXT UNIQUE,
        CHECK((order_id IS NOT NULL) <> (purchase_id IS NOT NULL)))""")
    for table in ("invoice_returns","invoice_refunds"):
        for column in ("order_id","purchase_id"):
            db.execute(f"CREATE INDEX IF NOT EXISTS {table}_{column} ON {table}({column})")
    db.execute("""CREATE INDEX IF NOT EXISTS invoice_return_lines_return ON invoice_return_lines(return_id)""")
    db.execute("""CREATE TABLE IF NOT EXISTS sale_exchanges(
        target_order_id INTEGER NOT NULL REFERENCES orders(id) PRIMARY KEY,
        source_order_id INTEGER NOT NULL REFERENCES orders(id),
        amount INTEGER NOT NULL DEFAULT 0 CHECK(amount>=0), applied_at TEXT,
        staff_name TEXT, CHECK(target_order_id<>source_order_id))""")
    db.execute("CREATE INDEX IF NOT EXISTS sale_exchanges_source ON sale_exchanges(source_order_id)")
    db.execute("""CREATE VIEW IF NOT EXISTS invoice_balances AS
        WITH movements AS (
            SELECT order_id,purchase_id,amount paid,0 returned,0 refunded FROM settlements
            UNION ALL SELECT order_id,purchase_id,0,total,0 FROM invoice_returns
            UNION ALL SELECT order_id,purchase_id,0,0,amount FROM invoice_refunds
        ), sales AS (
            SELECT order_id,SUM(paid) paid,SUM(returned) returned,SUM(refunded) refunded
            FROM movements WHERE order_id IS NOT NULL GROUP BY order_id
        ), buying AS (
            SELECT purchase_id,SUM(paid) paid,SUM(returned) returned,SUM(refunded) refunded
            FROM movements WHERE purchase_id IS NOT NULL GROUP BY purchase_id
        ), documents AS (
            SELECT 'sale' kind,o.id document_id,o.customer_id contact_id,o.total,
                   CASE WHEN o.customer_id IS NULL AND o.status='paid' THEN o.total ELSE COALESCE(s.paid,0) END paid,
                   COALESCE(s.returned,0) returned,COALESCE(s.refunded,0) refunded
            FROM orders o LEFT JOIN sales s ON s.order_id=o.id WHERE o.status IN ('paid','credit')
            UNION ALL
            SELECT 'purchase',p.id,p.supplier_id,p.total,COALESCE(b.paid,0),COALESCE(b.returned,0),COALESCE(b.refunded,0)
            FROM purchases p LEFT JOIN buying b ON b.purchase_id=p.id
        )
        SELECT d.*,total-returned net,total-returned-paid+refunded+COALESCE(e.applied,0) balance
        FROM documents d LEFT JOIN (
            SELECT source_order_id,SUM(amount) applied FROM sale_exchanges
            WHERE applied_at IS NOT NULL GROUP BY source_order_id
        ) e ON d.kind='sale' AND d.document_id=e.source_order_id
    """)


def invoice_balance(db, kind, identifier):
    return db.execute("SELECT * FROM invoice_balances WHERE kind=? AND document_id=?",(kind,identifier)).fetchone()


def reference(kind, identifier):
    return f"{'SR' if kind == 'sale' else 'PR'}-{identifier:04d}"


def invoice_column(kind):
    if kind not in ("sale","purchase"):
        raise ValueError("Choose a sales or purchase invoice.")
    return "order_id" if kind == "sale" else "purchase_id"


def entries(db, kind, identifier, today):
    column = invoice_column(kind)
    if invoice_balance(db,kind,identifier) is None:
        raise ValueError("Choose a completed sales or purchase invoice.")
    if kind == "sale":
        source = db.execute("""
            SELECT l.product_id,p.name,l.price,a.batch_id,b.lot,b.expiry,
                   COALESCE(a.quantity,l.quantity) quantity,NULL purchase_line_id
            FROM order_lines l JOIN products p ON p.id=l.product_id
            LEFT JOIN (order_batches a JOIN batches ab ON ab.id=a.batch_id)
                   ON a.order_id=l.order_id AND ab.product_id=l.product_id
            LEFT JOIN batches b ON b.id=a.batch_id
            WHERE l.order_id=? ORDER BY p.name,b.expiry,b.id
        """,(identifier,))
    else:
        source = db.execute("""
            SELECT p.id product_id,p.name,l.cost price,l.batch_id,b.lot,b.expiry,l.quantity,l.id purchase_line_id,
                   COALESCE(l.line_total,l.quantity*l.cost) line_total,
                   b.quantity-COALESCE(r.reserved,0) removable
            FROM purchase_lines l JOIN batches b ON b.id=l.batch_id JOIN products p ON p.id=b.product_id
            LEFT JOIN (
                SELECT a.batch_id,SUM(a.quantity) reserved FROM order_batches a JOIN orders o ON o.id=a.order_id
                WHERE o.status IN ('picking','ready') GROUP BY a.batch_id
            ) r ON r.batch_id=b.id WHERE l.purchase_id=? ORDER BY p.name,b.expiry,b.id,l.id
        """,(identifier,))
    prior = Counter()
    for row in db.execute(f"""SELECT l.* FROM invoice_return_lines l JOIN invoice_returns r ON r.id=l.return_id
                             WHERE r.{column}=?""",(identifier,)):
        prior[line_key(row,kind)] += row["quantity"]
    result = []
    for item in source:
        key = line_key(item,kind)
        remaining = item["quantity"] - prior[key]
        limit = remaining if kind == "sale" else min(remaining,item["removable"])
        result.append(dict(item,key=key,remaining=max(remaining,0),max_quantity=max(limit,0),returned_quantity=prior[key],
                           can_restock=bool(kind=="sale" and item["batch_id"] and item["expiry"]>=today)))
    return result


def line_key(item, kind):
    if kind == "purchase":
        return str(item["purchase_line_id"])
    return f'{item["product_id"]}:{item["batch_id"] or 0}'


def create(db, kind, identifier, lines, reason, stamp, today, request_key):
    eligible = {item["key"]:item for item in entries(db,kind,identifier,today)}
    selected = set()
    removed_by_batch = Counter()
    prepared = []
    total = 0
    for line in lines:
        key = line.get("key")
        item = eligible.get(key) if isinstance(key,str) else None
        quantity = line["quantity"]
        if item is None or key in selected or quantity>item["max_quantity"]:
            raise ValueError("A return quantity exceeds the available amount on the original invoice. Review the remaining quantities.")
        selected.add(key)
        batch = item["batch_id"]
        if kind == "purchase":
            removed_by_batch[batch] += quantity
            if removed_by_batch[batch]>item["removable"]:
                raise ValueError("The combined return exceeds unreserved stock for this batch.")
            change = -quantity
        elif line.get("restock") is True:
            if not item["can_restock"]:
                raise ValueError("Expired or unverified batches cannot be returned to saleable stock.")
            change = quantity
        else:
            change = 0
        amount = quantity*item["price"]
        if kind == "purchase":
            # Prorate by the units received, assigning any remaining cents on the final return.
            prior = item["returned_quantity"]
            amount = ((prior+quantity)*item["line_total"]//item["quantity"]
                      -prior*item["line_total"]//item["quantity"])
        total += amount
        prepared.append((item["product_id"],batch,item["purchase_line_id"],quantity,item["price"],change,amount))
    column = invoice_column(kind)
    return_id = db.execute(f"""INSERT INTO invoice_returns({column},total,reason,created,request_key)
                             VALUES (?,?,?,?,?)""",(identifier,total,reason,stamp,request_key)).lastrowid
    for product_id,batch,purchase_line,quantity,price,change,amount in prepared:
        db.execute("""INSERT INTO invoice_return_lines(return_id,product_id,batch_id,purchase_line_id,quantity,price,stock_change,amount)
                    VALUES (?,?,?,?,?,?,?,?)""",(return_id,product_id,batch,purchase_line,quantity,price,change,amount))
        if change:
            db.execute("UPDATE batches SET quantity=quantity+? WHERE id=?",(change,batch))
    return return_id


def refund(db, kind, identifier, amount, method, cash_account, stamp, request_key):
    balance = invoice_balance(db,kind,identifier)
    if balance is None or amount>max(0,-balance["balance"]):
        raise ValueError("The refund exceeds the refundable credit on this invoice.")
    column = invoice_column(kind)
    return db.execute(f"""INSERT INTO invoice_refunds({column},amount,method,cash_account_id,created,request_key)
                        VALUES (?,?,?,?,?,?)""",(identifier,amount,method,cash_account,stamp,request_key)).lastrowid


def history(db, kind, identifier):
    column = invoice_column(kind)
    notes = [dict(row,reference=reference(kind,row["id"])) for row in db.execute(f"""
        SELECT r.id,r.total,r.reason,r.created,a.staff_name FROM invoice_returns r
        LEFT JOIN activity_log a ON a.entity='invoice return' AND a.entity_id=r.id
        WHERE r.{column}=? ORDER BY r.id DESC
    """,(identifier,))]
    for note in notes:
        note["lines"] = [dict(row) for row in db.execute("""SELECT p.name,b.lot,l.quantity,l.price,l.stock_change,
                   COALESCE(l.amount,l.quantity*l.price) amount
            FROM invoice_return_lines l JOIN products p ON p.id=l.product_id LEFT JOIN batches b ON b.id=l.batch_id
            WHERE l.return_id=? ORDER BY l.id""",(note["id"],))]
    refunds = [dict(row) for row in db.execute(f"""
        SELECT r.id,r.amount,r.method,r.created,CASE WHEN b.kind='bank' THEN b.name END bank,
               CASE WHEN b.kind='cash' THEN b.name END cash_drawer,a.staff_name FROM invoice_refunds r
        LEFT JOIN cash_accounts b ON b.id=r.cash_account_id
        LEFT JOIN activity_log a ON a.entity='invoice refund' AND a.entity_id=r.id
        WHERE r.{column}=? ORDER BY r.id DESC
    """,(identifier,))]
    exchanges = [dict(row) for row in db.execute("""SELECT target_order_id,amount,applied_at,staff_name
        FROM sale_exchanges WHERE source_order_id=? AND applied_at IS NOT NULL AND amount>0 ORDER BY applied_at DESC""",
        (identifier,))] if kind == "sale" else []
    return {"returns":notes,"refunds":refunds,"exchanges":exchanges}
