ORDER_ACTIONS = {
    "picking": "Entered sale",
    "ready": "Prepared order",
    "paid": "Recorded sale payment",
    "credit": "Completed sale on account",
    "cancelled": "Cancelled order",
}


def create_tables(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS activity_log(
        id INTEGER PRIMARY KEY, created TEXT NOT NULL, staff_id INTEGER NOT NULL REFERENCES staff_users(id),
        staff_name TEXT NOT NULL, username TEXT NOT NULL, action TEXT NOT NULL,
        entity TEXT NOT NULL, entity_id INTEGER NOT NULL, reference TEXT NOT NULL, details TEXT NOT NULL);
    CREATE INDEX IF NOT EXISTS activity_entity ON activity_log(entity,entity_id,id);
    """)


def log(db, actor, stamp, action, entity, identifier, reference, detail=""):
    db.execute("""INSERT INTO activity_log(created,staff_id,staff_name,username,action,entity,entity_id,reference,details)
                VALUES (?,?,?,?,?,?,?,?,?)""",
               (stamp,actor["id"],actor["name"],actor["username"],action,entity,identifier,reference,detail))


def order_reference(identifier):
    return f"SO-{identifier:04d}"


def migrate(db):
    if db.execute("SELECT 1 FROM settings WHERE key='activity_log'").fetchone():
        return
    db.execute("ALTER TABLE order_activity ADD COLUMN staff_name TEXT")
    db.execute("""UPDATE order_activity SET staff_name=(SELECT name FROM staff_users WHERE id=order_activity.staff_id)""")
    for entry in db.execute("""SELECT a.order_id,a.status,a.created,u.id,u.name,u.username FROM order_activity a
                              JOIN staff_users u ON a.staff_id=u.id ORDER BY a.created,a.seq"""):
        identifier = entry["order_id"]
        log(db,entry,entry["created"],ORDER_ACTIONS.get(entry["status"],"Changed order"),
            "sale",identifier,order_reference(identifier))
    db.execute("INSERT INTO settings VALUES ('activity_log')")


def create_invoice_origins(db):
    db.execute("""CREATE VIEW IF NOT EXISTS invoice_origins AS
        SELECT 'sale' AS kind,order_id AS invoice_id,staff_name AS entered_by
        FROM order_activity WHERE status='picking'
        UNION ALL
        SELECT 'purchase',entity_id,staff_name
        FROM activity_log
        WHERE entity='purchase' AND action='Received purchase invoice'
    """)


def list_activity(db, before, query):
    pattern = "%" + query.replace("\\","\\\\").replace("%","\\%").replace("_","\\_") + "%"
    filters = """
        WHERE (?::BIGINT IS NULL OR a.id<?) AND (
            a.staff_name ILIKE ? ESCAPE '\\' OR a.username ILIKE ? ESCAPE '\\' OR a.action ILIKE ? ESCAPE '\\'
            OR a.reference ILIKE ? ESCAPE '\\' OR a.details ILIKE ? ESCAPE '\\' OR i.entered_by ILIKE ? ESCAPE '\\')
    """
    rows = [dict(row) for row in db.execute(
        f"""SELECT a.*,i.entered_by FROM activity_log a LEFT JOIN invoice_origins i
            ON i.kind=a.entity AND i.invoice_id=a.entity_id {filters} ORDER BY a.id DESC LIMIT 101""",
        (before,before,pattern,pattern,pattern,pattern,pattern,pattern))]
    return {"entries":rows[:100],"next":rows[99]["id"] if len(rows)>100 else None}
