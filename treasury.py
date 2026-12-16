def create_tables(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS cash_accounts(
        id INTEGER PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN ('cash','bank')),
        name TEXT NOT NULL COLLATE NOCASE, opening_balance INTEGER, UNIQUE(kind,name));
    CREATE UNIQUE INDEX IF NOT EXISTS single_cash_drawer ON cash_accounts(kind) WHERE kind='cash';
    CREATE TABLE IF NOT EXISTS cash_transfers(
        id INTEGER PRIMARY KEY, from_id INTEGER NOT NULL REFERENCES cash_accounts(id),
        to_id INTEGER NOT NULL REFERENCES cash_accounts(id), amount INTEGER NOT NULL CHECK(amount>0),
        description TEXT NOT NULL, created TEXT NOT NULL, CHECK(from_id<>to_id));
    CREATE TABLE IF NOT EXISTS cash_movements(
        id INTEGER PRIMARY KEY, account_id INTEGER NOT NULL REFERENCES cash_accounts(id),
        entry_id INTEGER UNIQUE REFERENCES ledger(id), transfer_id INTEGER REFERENCES cash_transfers(id),
        amount INTEGER NOT NULL, CHECK((entry_id IS NOT NULL) <> (transfer_id IS NOT NULL)));
    CREATE INDEX IF NOT EXISTS cash_movements_account ON cash_movements(account_id);
    """)


def migrate(db):
    if db.execute("SELECT 1 FROM settings WHERE key='cash_tracking'").fetchone():
        return
    for table in ("ledger","orders","settlements"):
        db.execute(f"ALTER TABLE {table} ADD COLUMN cash_account_id INTEGER REFERENCES cash_accounts(id)")
    db.execute("ALTER TABLE ledger ADD COLUMN payment_method TEXT")
    db.execute("INSERT INTO cash_accounts(kind,name) VALUES ('cash','Cash drawer')")
    db.execute("INSERT INTO settings VALUES ('cash_tracking')")


def choices(db):
    return [dict(row) for row in db.execute("SELECT id,name FROM cash_accounts WHERE kind='bank' ORDER BY name")]


def balances(db):
    return [dict(row) for row in db.execute("""
        SELECT a.id,a.kind,a.name,a.opening_balance,COALESCE(SUM(m.amount),0) movement,
               a.opening_balance+COALESCE(SUM(m.amount),0) balance
        FROM cash_accounts a LEFT JOIN cash_movements m ON m.account_id=a.id GROUP BY a.id
        ORDER BY a.kind DESC,a.name
    """)]


CASH_ROUTES = {
    "cash_sale": "Cash Sale",
    "cash_return": "Cash Sale Return",
    "credit_sale": "Credit Sale",
    "receipt_transaction": "Receipt Transaction",
    "payment_transaction": "Payment Transaction",
    "point_of_sale": "Point of Sale",
    "credit_return": "Credit Sale Return",
}


def normalize_cash_routes(routes):
    result = dict(routes)
    if "credit_receipt" in result:
        result.setdefault("receipt_transaction",result.pop("credit_receipt"))
    return result


def destination(db, method, bank_id=None, drawer_id=None):
    if method == "Cash":
        if bank_id is not None:
            raise ValueError("Clear the bank selection for a cash payment.")
        if drawer_id is not None:
            drawer = db.execute("SELECT id FROM cash_accounts WHERE id=? AND kind='cash'",(drawer_id,)).fetchone()
            if drawer is None:
                raise ValueError("The cash drawer assigned to this staff group is unavailable.")
            return drawer[0]
        return db.execute("SELECT id FROM cash_accounts WHERE kind='cash' ORDER BY id LIMIT 1").fetchone()[0]
    if method == "Bank transfer":
        bank = db.execute("SELECT id FROM cash_accounts WHERE kind='bank' AND id=?", (bank_id,)).fetchone()
        if bank is None:
            raise ValueError("Choose the bank used for this transfer.")
        return bank["id"]
    if bank_id is not None:
        raise ValueError("Choose Bank transfer to use a bank account.")
    return None


def record_entry(db, entry_id, account_id, signed_amount):
    if account_id is not None:
        db.execute("INSERT INTO cash_movements(account_id,entry_id,amount) VALUES (?,?,?)",
                   (account_id,entry_id,signed_amount))


def transfer(db, source, destination, amount, description, stamp):
    identifier = db.execute("""INSERT INTO cash_transfers(from_id,to_id,amount,description,created)
                            VALUES (?,?,?,?,?)""", (source,destination,amount,description,stamp)).lastrowid
    db.executemany("INSERT INTO cash_movements(account_id,transfer_id,amount) VALUES (?,?,?)",
                   ((source,identifier,-amount),(destination,identifier,amount)))
    return identifier


def initialize_closings(db):
    db.execute("""CREATE TABLE IF NOT EXISTS cash_closings(
        id INTEGER PRIMARY KEY, account_id INTEGER NOT NULL REFERENCES cash_accounts(id),
        staff_id INTEGER NOT NULL REFERENCES staff_users(id), staff_name TEXT NOT NULL,
        expected INTEGER NOT NULL, counted INTEGER NOT NULL CHECK(counted>=0),
        movement_id INTEGER NOT NULL, note TEXT NOT NULL, created TEXT NOT NULL,
        request_key TEXT NOT NULL UNIQUE)""")
    db.execute("CREATE INDEX IF NOT EXISTS cash_closings_account ON cash_closings(account_id,id DESC)")


def closing_drawers(db, user, routes):
    drawers = [dict(row) for row in db.execute("""SELECT a.id,a.name,
        a.opening_balance+COALESCE(SUM(m.amount),0) expected,COALESCE(MAX(m.id),0) movement_id
        FROM cash_accounts a LEFT JOIN cash_movements m ON m.account_id=a.id
        WHERE a.kind='cash' GROUP BY a.id ORDER BY a.id""")]
    if user["role"]=="admin":
        return drawers
    if user["role"]!="cashier" or not drawers:
        return []
    allowed={routes.get(key,drawers[0]["id"]) for key in ("cash_sale","point_of_sale")}
    return [drawer for drawer in drawers if drawer["id"] in allowed]


def closing_history(db, drawers):
    return [dict(row) for row in db.execute("""SELECT c.*,a.name FROM cash_closings c
        JOIN cash_accounts a ON a.id=c.account_id WHERE c.account_id=ANY(?) ORDER BY c.id DESC LIMIT 50""",
        ([drawer["id"] for drawer in drawers],))]
