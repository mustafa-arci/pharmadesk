import treasury
import returns

HEADS = ("income", "expense", "equity")
PAYMENT_METHODS = ("Cash", "Card", "Bank transfer", "Mobile wallet")


def create_tables(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS finance_accounts(
        id INTEGER PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN ('income','expense','equity')),
        name TEXT NOT NULL COLLATE NOCASE, UNIQUE(kind,name));
    CREATE TABLE IF NOT EXISTS settlements(
        id INTEGER PRIMARY KEY, order_id INTEGER REFERENCES orders(id),
        purchase_id INTEGER REFERENCES purchases(id), amount INTEGER NOT NULL CHECK(amount>=0),
        method TEXT NOT NULL, created TEXT NOT NULL,
        CHECK((order_id IS NOT NULL) <> (purchase_id IS NOT NULL)));
    CREATE INDEX IF NOT EXISTS settlements_order ON settlements(order_id);
    CREATE INDEX IF NOT EXISTS settlements_purchase ON settlements(purchase_id);
    """)


def account_id(db, kind, name):
    db.execute("INSERT INTO finance_accounts(kind,name) VALUES (?,?) ON CONFLICT(kind,name) DO NOTHING",(kind,name))
    return db.execute("SELECT id FROM finance_accounts WHERE kind=? AND name=?",(kind,name)).fetchone()[0]


def migrate(db):
    if db.execute("SELECT 1 FROM settings WHERE key='finance_accounts'").fetchone():
        return
    db.execute("ALTER TABLE ledger ADD COLUMN account_id INTEGER REFERENCES finance_accounts(id)")
    db.execute("ALTER TABLE orders ADD COLUMN completed_at TEXT")
    db.execute("UPDATE orders SET completed_at=paid_at WHERE status='paid'")
    for kind, name in (
        ("income","Sales"),("income","Other income"),("expense","Inventory purchases"),
        ("expense","Other expenses"),("equity","Owner capital")
    ):
        account_id(db,kind,name)
    categories = db.execute("SELECT DISTINCT kind,category FROM ledger").fetchall()
    for entry in categories:
        identifier = account_id(db,entry["kind"],entry["category"])
        db.execute("UPDATE ledger SET account_id=? WHERE kind=? AND category=?",
                   (identifier,entry["kind"],entry["category"]))
    db.execute("""INSERT INTO settlements(order_id,amount,method,created)
                SELECT id,total,COALESCE(payment,''),paid_at FROM orders
                WHERE status='paid' AND customer_id IS NOT NULL AND paid_at IS NOT NULL""")
    db.execute("""INSERT INTO settlements(purchase_id,amount,method,created)
                SELECT id,total,'',paid_at FROM purchases WHERE paid_at IS NOT NULL""")
    db.execute("INSERT INTO settings VALUES ('finance_accounts')")


def post_entry(db, account, description, amount, stamp, source=None, reference=None, *, method=None, cash_account=None):
    identifier = db.execute("""INSERT INTO ledger(kind,category,account_id,description,amount,created,source,reference,
                             payment_method,cash_account_id) VALUES (?,?,?,?,?,?,?,?,?,?)""",
                            (account["kind"],account["name"],account["id"],description,amount,stamp,source,reference,
                             method,cash_account)).lastrowid
    signed = -amount if account["kind"] == "expense" else amount
    treasury.record_entry(db,identifier,cash_account,signed)
    return identifier


def system_account(db, kind, name):
    return db.execute("SELECT * FROM finance_accounts WHERE kind=? AND name=?",(kind,name)).fetchone()


def settlement(db, kind, document_id, amount, method, stamp, cash_account=None):
    if kind == "customer":
        cursor = db.execute("INSERT INTO settlements(order_id,amount,method,created,cash_account_id) VALUES (?,?,?,?,?)",
                            (document_id,amount,method,stamp,cash_account))
    else:
        cursor = db.execute("INSERT INTO settlements(purchase_id,amount,method,created,cash_account_id) VALUES (?,?,?,?,?)",
                            (document_id,amount,method,stamp,cash_account))
    return cursor.lastrowid


def balances(db):
    return {row["contact_id"]:row["balance"] for row in db.execute("""
        SELECT contact_id,SUM(balance) balance FROM invoice_balances
        WHERE contact_id IS NOT NULL GROUP BY contact_id
    """)}


def contact_ledger(db, contact):
    identifier = contact["id"]
    if contact["kind"] == "customer":
        documents = db.execute("""SELECT o.id,NULL invoice,o.completed_at created,o.total,i.entered_by
                                 FROM orders o LEFT JOIN invoice_origins i ON i.kind='sale' AND i.invoice_id=o.id
                                 WHERE o.customer_id=? AND o.status IN ('credit','paid')""",(identifier,)).fetchall()
        payments = db.execute("""SELECT s.*,o.id document_id,CASE WHEN b.kind='bank' THEN b.name END bank,
                                CASE WHEN b.kind='cash' THEN b.name END cash_drawer FROM settlements s JOIN orders o ON o.id=s.order_id
                                LEFT JOIN cash_accounts b ON b.id=s.cash_account_id
                                WHERE o.customer_id=?""",(identifier,))
    else:
        documents = db.execute("""SELECT p.id,p.invoice,p.created,p.total,i.entered_by FROM purchases p
                                 LEFT JOIN invoice_origins i ON i.kind='purchase' AND i.invoice_id=p.id
                                 WHERE p.supplier_id=?""",(identifier,)).fetchall()
        payments = db.execute("""SELECT s.*,p.id document_id,CASE WHEN b.kind='bank' THEN b.name END bank,
                                CASE WHEN b.kind='cash' THEN b.name END cash_drawer FROM settlements s JOIN purchases p ON p.id=s.purchase_id
                                LEFT JOIN cash_accounts b ON b.id=s.cash_account_id
                                WHERE p.supplier_id=?""",(identifier,))
    references = {row["id"]:row["invoice"] if row["invoice"] is not None else f"SO-{row['id']:04d}" for row in documents}
    authors = {row["id"]:row["entered_by"] for row in documents}
    rows = [{"id":row["id"],"reference":references[row["id"]],"created":row["created"],
             "amount":row["total"],"type":"invoice","method":"","entered_by":row["entered_by"]} for row in documents]
    for payment in payments:
        document_id = payment["document_id"]
        rows.append({"id":payment["id"],"reference":references[document_id],"created":payment["created"],
                     "amount":payment["amount"],"type":"payment","method":payment["method"],
                     "bank":payment["bank"],"cash_drawer":payment["cash_drawer"],"entered_by":authors[document_id]})
    kind = "sale" if contact["kind"] == "customer" else "purchase"
    column = returns.invoice_column(kind)
    for table, kind_name, amount_column in (("invoice_returns","return","total"),("invoice_refunds","refund","amount")):
        fields = ("r.method,CASE WHEN b.kind='bank' THEN b.name END bank,CASE WHEN b.kind='cash' THEN b.name END cash_drawer"
                  if kind_name == "refund" else "'' method,NULL bank,NULL cash_drawer")
        bank_join = "LEFT JOIN cash_accounts b ON b.id=r.cash_account_id" if kind_name == "refund" else ""
        for entry in db.execute(f"""SELECT r.id,r.created,r.{amount_column} amount,r.{column} document_id,{fields}
                                 FROM {table} r JOIN invoice_balances v ON v.kind=? AND v.document_id=r.{column}
                                 {bank_join} WHERE v.contact_id=?""",(kind,identifier)):
            document_id = entry["document_id"]
            reference = returns.reference(kind,entry["id"]) if kind_name == "return" else f"RF-{entry['id']:04d}"
            rows.append(dict(entry,type=kind_name,reference=reference,invoice_reference=references[document_id],
                             entered_by=authors[document_id]))
    if kind == "sale":
        for item in db.execute("""SELECT e.target_order_id,e.applied_at,e.amount,e.staff_name,e.source_order_id
            FROM sale_exchanges e JOIN orders o ON o.id=e.source_order_id
            WHERE o.customer_id=? AND e.applied_at IS NOT NULL AND e.amount>0""",(identifier,)):
            rows.append({"id":item["target_order_id"],"reference":references[item["target_order_id"]],"created":item["applied_at"],
                         "amount":item["amount"],"type":"credit_applied","method":"",
                         "entered_by":item["staff_name"],"invoice_reference":references[item["source_order_id"]]})
    order = {"invoice":0,"payment":1,"return":2,"refund":3,"credit_applied":4}
    rows.sort(key=lambda row:(row["created"],order[row["type"]],row["id"]))
    balance = 0
    for row in rows:
        balance += row["amount"] if row["type"] in ("invoice","refund","credit_applied") else -row["amount"]
        row["balance"] = balance
    due = {row["document_id"]:row["balance"] for row in db.execute("""SELECT document_id,balance FROM invoice_balances
                                           WHERE kind=? AND contact_id=? AND balance>0""",(kind,identifier))}
    outstanding = [{"id":doc["id"],"reference":references[doc["id"]],"entered_by":doc["entered_by"],"due":due[doc["id"]]}
                   for doc in sorted(documents,key=lambda row:(row["created"],row["id"])) if doc["id"] in due]
    return {"rows":rows,"balance":balance,"outstanding":outstanding}
