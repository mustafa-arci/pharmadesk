"""Pharmadesk as a hosted service: pharmacies (tenants), plans, subscription payments and super admins.

Every pharmacy keeps its data in its own PostgreSQL schema (t_<id>; the original installation keeps
"public"). Platform records live in the "platform" schema and are always referenced by qualified name.
"""
import calendar
import hashlib
import hmac
import os
import re
import secrets
import time
from datetime import date, timedelta

import accounts
import branches
import db as database

PLATFORM = "platform"
SESSION_COOKIE = "pharmadesk_admin"
SESSION_SECONDS = 8 * 60 * 60
SLUG_PATTERN = re.compile(r"[a-z0-9](?:[a-z0-9-]{1,28}[a-z0-9])")
RESERVED_SLUGS = {"admin", "superadmin", "api", "platform", "www", "public", "static", "pharmadesk", "support"}
METHODS = {"bank": "Bank transfer", "jazzcash": "JazzCash", "easypaisa": "Easypaisa", "cash": "Cash",
           "cheque": "Cheque", "card": "Card", "other": "Other"}
DEFAULT_SETTINGS = {
    "grace_days": "7",
    "business_name": "Pharmadesk",
    "support_contact": "",
    "payment_instructions": "",
    "reminder_days": "7",
    "business_address": "",
    "invoice_footer": "Thank you for choosing Pharmadesk.",
    "invoice_due_days": "7",
}
# Features a plan can include. Sales, inventory, customers, staff accounts and settings are always included.
MODULES = {
    "purchases": ("Purchases & suppliers", "Receive supplier stock, supplier payments and supplier ledgers"),
    "finance": ("Income, expenses & cash", "Expenses, other income, capital, cash drawer and bank accounts"),
    "reports": ("Reports & PDF export", "Sales, purchases, inventory and returns reports"),
    "profit_loss": ("Profit & loss", "Profit and loss statement with margins"),
    "returns": ("Returns & refunds", "Sales and purchase returns, refunds and return notes"),
    "import": ("Bulk product import", "Add products and opening stock from a CSV file"),
    "barcodes": ("Barcode labels", "Print barcode labels on A4 sheets or label rolls"),
    "activity": ("Activity log", "A full record of what every staff member did"),
}
CORE_FEATURES = "Sales and checkout, inventory, customers, staff accounts and pharmacy settings"
STATE_LABELS = {"trial": "Trial", "active": "Active", "grace": "Payment due", "expired": "Expired",
                "suspended": "Suspended"}


class PlatformError(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def connect():
    return database.connect(PLATFORM)


def records(db, sql, args=()):
    return [dict(row) for row in db.execute(sql, args)]


# ---------------------------------------------------------------- setup

def initialize():
    with connect() as db:
        db.execute("SELECT pg_advisory_xact_lock(727275)")
        db.execute("CREATE SCHEMA IF NOT EXISTS platform")
        current = db.execute("""SELECT n.nspname FROM pg_extension e JOIN pg_namespace n ON n.oid=e.extnamespace
                                WHERE e.extname='citext'""").fetchone()
        if current is None:
            db.execute("CREATE SCHEMA IF NOT EXISTS ext")
            db.execute("CREATE EXTENSION citext SCHEMA ext")
            current = ("ext",)
        # Every pharmacy's search path is "<its schema>, <citext schema>", so citext's schema must hold no tables.
        database.EXTENSION_SCHEMA = current[0]
        db.use_schema(PLATFORM)  # re-apply the search path with the detected schema
        db.executescript("""
        CREATE TABLE IF NOT EXISTS platform.settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS platform.plans(
            id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE, price INTEGER NOT NULL CHECK(price >= 0),
            months INTEGER NOT NULL CHECK(months BETWEEN 1 AND 36), max_users INTEGER CHECK(max_users >= 1),
            description TEXT NOT NULL DEFAULT '', active INTEGER NOT NULL DEFAULT 1,
            created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS platform.tenants(
            id INTEGER PRIMARY KEY, slug TEXT NOT NULL UNIQUE COLLATE NOCASE, name TEXT NOT NULL,
            schema_name TEXT NOT NULL UNIQUE, plan_id INTEGER REFERENCES platform.plans(id),
            status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','suspended')),
            paid_until TEXT NOT NULL, contact_name TEXT NOT NULL DEFAULT '', phone TEXT NOT NULL DEFAULT '',
            email TEXT NOT NULL DEFAULT '', city TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
            suspend_reason TEXT NOT NULL DEFAULT '', created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS platform.admins(
            id INTEGER PRIMARY KEY, name TEXT NOT NULL, username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1,
            created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS platform.payments(
            id INTEGER PRIMARY KEY, tenant_id INTEGER NOT NULL REFERENCES platform.tenants(id),
            plan_id INTEGER REFERENCES platform.plans(id), amount INTEGER NOT NULL CHECK(amount >= 0),
            method TEXT NOT NULL, reference TEXT NOT NULL DEFAULT '', paid_on TEXT NOT NULL,
            months INTEGER NOT NULL, period_from TEXT NOT NULL, period_to TEXT NOT NULL,
            previous_paid_until TEXT NOT NULL, notes TEXT NOT NULL DEFAULT '',
            admin_id INTEGER REFERENCES platform.admins(id), created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            voided_at TEXT, void_reason TEXT NOT NULL DEFAULT '');
        CREATE INDEX IF NOT EXISTS payments_tenant_idx ON platform.payments(tenant_id);
        CREATE TABLE IF NOT EXISTS platform.sessions(
            token_hash TEXT PRIMARY KEY, admin_id INTEGER NOT NULL REFERENCES platform.admins(id),
            expires_at INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS platform.login_failures(
            key TEXT PRIMARY KEY, failures INTEGER NOT NULL, expires_at INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS platform.invoices(
            id INTEGER PRIMARY KEY, number TEXT NOT NULL UNIQUE, tenant_id INTEGER NOT NULL REFERENCES platform.tenants(id),
            plan_id INTEGER REFERENCES platform.plans(id), description TEXT NOT NULL, months INTEGER NOT NULL,
            amount INTEGER NOT NULL CHECK(amount >= 0), issue_date TEXT NOT NULL, due_date TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('unpaid','paid','void')),
            payment_id INTEGER UNIQUE REFERENCES platform.payments(id), auto INTEGER NOT NULL DEFAULT 0,
            notes TEXT NOT NULL DEFAULT '', void_reason TEXT NOT NULL DEFAULT '',
            created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE INDEX IF NOT EXISTS invoices_tenant_idx ON platform.invoices(tenant_id);
        CREATE TABLE IF NOT EXISTS platform.activity(
            id INTEGER PRIMARY KEY, admin_id INTEGER REFERENCES platform.admins(id), admin_name TEXT NOT NULL,
            tenant_id INTEGER REFERENCES platform.tenants(id), action TEXT NOT NULL,
            detail TEXT NOT NULL DEFAULT '', created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        """)
        branches.initialize(db)
        for key, value in DEFAULT_SETTINGS.items():
            db.execute("INSERT OR IGNORE INTO platform.settings VALUES (?,?)", (key, value))
        db.execute("ALTER TABLE platform.plans ADD COLUMN IF NOT EXISTS modules TEXT")
        db.execute("UPDATE platform.plans SET modules=? WHERE modules IS NULL", (",".join(MODULES),))
        for payment in records(db, """SELECT x.* FROM platform.payments x WHERE NOT EXISTS
                                      (SELECT 1 FROM platform.invoices i WHERE i.payment_id=x.id) ORDER BY x.paid_on,x.id"""):
            receipt_invoice(db, payment, "void" if payment["voided_at"] else "paid")
        # The original single-pharmacy installation becomes the first customer: its tables move, unchanged,
        # from "public" into a schema of its own.
        if not db.execute("SELECT 1 FROM platform.tenants LIMIT 1").fetchone() and \
                db.execute("SELECT to_regclass('public.pharmacy_profile') IS NOT NULL").fetchone()[0]:
            name = db.execute("SELECT name FROM public.pharmacy_profile WHERE id=1").fetchone()
            first = (date.fromisoformat(today()) + timedelta(days=30)).isoformat()
            identifier = db.execute("""INSERT INTO platform.tenants(slug,name,schema_name,paid_until,notes,created)
                                       VALUES ('main',?,?,?,'Original installation',?)""",
                                    ((name[0] if name else "") or "Main pharmacy", f"pending_{secrets.token_hex(6)}",
                                     first, now())).lastrowid
            schema = f"t_{identifier}"
            db.execute(f'CREATE SCHEMA "{schema}"')
            kinds = {"r": "TABLE", "p": "TABLE", "v": "VIEW", "m": "MATERIALIZED VIEW"}
            for relation, kind in app_relations(db, "public"):
                db.execute(f'ALTER {kinds[kind]} public."{relation}" SET SCHEMA "{schema}"')
            db.execute("UPDATE platform.tenants SET schema_name=? WHERE id=?", (schema, identifier))
        stray = app_relations(db, database.EXTENSION_SCHEMA)
        if stray:
            raise RuntimeError(f"Schema {database.EXTENSION_SCHEMA} must not contain tables "
                               f"(found {', '.join(name for name, _ in stray[:5])}).")


def app_relations(db, schema):
    """Tables and views in a schema that do not belong to an extension."""
    return [(row[0], row[1]) for row in db.execute("""
        SELECT c.relname, c.relkind FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname=? AND c.relkind IN ('r','p','v','m')
          AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.objid=c.oid AND d.deptype='e')
        ORDER BY c.relkind DESC, c.relname""", (schema,))]


def today():
    from app import today as pharmacy_today
    return pharmacy_today()


def now():
    from app import now as pharmacy_now
    return pharmacy_now()


def settings(db):
    values = dict(DEFAULT_SETTINGS)
    values.update({row["key"]: row["value"] for row in db.execute("SELECT key,value FROM platform.settings")})
    return values


# ---------------------------------------------------------------- subscriptions

def add_months(day, months):
    month = day.month - 1 + months
    year = day.year + month // 12
    month = month % 12 + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def subscription(tenant, grace_days, on=None, paid=None):
    """Where a pharmacy stands today: trial, active, grace (payment due), expired or suspended."""
    on = date.fromisoformat(on or today())
    end = date.fromisoformat(tenant["paid_until"])
    grace_end = end + timedelta(days=grace_days)
    days_left = (end - on).days
    if tenant["status"] == "suspended":
        state = "suspended"
    elif on <= end:
        state = "active" if paid else "trial"
    elif on <= grace_end:
        state = "grace"
    else:
        state = "expired"
    return {"state": state, "label": STATE_LABELS[state], "paid_until": end.isoformat(),
            "grace_until": grace_end.isoformat(), "days_left": days_left,
            "locked": state in ("expired", "suspended"), "read_only": state == "expired"}


def plan_modules(stored, plan_id):
    """A pharmacy without a plan gets every module; otherwise exactly its plan's modules."""
    if plan_id is None:
        return set(MODULES)
    return {key for key in (stored or "").split(",") if key in MODULES}


def module_label(key):
    return MODULES[key][0]


def tenant_for_request(db, slug):
    """Look up the pharmacy a request belongs to. Returns None for an unknown or missing pharmacy ID."""
    if not isinstance(slug, str) or not SLUG_PATTERN.fullmatch(slug.strip().lower()):
        return None
    row = db.execute("""SELECT t.*, p.max_users, p.name AS plan_name, p.modules AS plan_modules,
                          EXISTS(SELECT 1 FROM platform.payments x WHERE x.tenant_id=t.id AND x.voided_at IS NULL) AS paid
                        FROM platform.tenants t LEFT JOIN platform.plans p ON p.id=t.plan_id
                        WHERE t.slug=?""", (slug.strip().lower(),)).fetchone()
    if row is None:
        return None
    tenant = dict(row)
    tenant["modules"] = plan_modules(tenant["plan_modules"], tenant["plan_id"])
    config = settings(db)
    tenant["subscription"] = subscription(tenant, int(config["grace_days"]), paid=tenant["paid"])
    tenant["subscription"].update({
        "plan": tenant["plan_name"], "suspend_reason": tenant["suspend_reason"],
        "payment_instructions": config["payment_instructions"], "support_contact": config["support_contact"],
        "provider": config["business_name"], "reminder_days": int(config["reminder_days"])})
    return tenant


# ---------------------------------------------------------------- super admin accounts

def session_digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def current_admin(db, token):
    if not token:
        return None
    row = db.execute("""SELECT a.id,a.name,a.username FROM platform.admins a
                        JOIN platform.sessions s ON s.admin_id=a.id
                        WHERE s.token_hash=? AND s.expires_at>? AND a.active=1""",
                     (session_digest(token), int(time.time()))).fetchone()
    return dict(row) if row else None


def new_session(db, admin_id):
    token = secrets.token_urlsafe(32)
    stamp = int(time.time())
    db.execute("DELETE FROM platform.sessions WHERE expires_at<=?", (stamp,))
    db.execute("INSERT INTO platform.sessions VALUES (?,?,?)", (session_digest(token), admin_id, stamp + SESSION_SECONDS))
    return token


def setup_needed(db):
    return db.execute("SELECT 1 FROM platform.admins LIMIT 1").fetchone() is None


def create_admin(db, data):
    name, username = accounts.fields_for(data)
    if db.execute("SELECT 1 FROM platform.admins WHERE username=?", (username,)).fetchone():
        raise PlatformError("That username is already taken.", 409)
    stored = accounts.hash_password(data.get("password"))
    return db.execute("INSERT INTO platform.admins(name,username,password_hash) VALUES (?,?,?)",
                      (name, username, stored)).lastrowid


def setup(db, data):
    expected = os.environ.get("PHARMACY_SETUP_CODE", "")
    supplied = data.get("setup_code", "")
    if not expected:
        raise PlatformError("Set PHARMACY_SETUP_CODE on the server before creating the super admin account.", 403)
    if not (isinstance(supplied, str) and hmac.compare_digest(supplied.strip().encode(), expected.encode())):
        raise PlatformError("Enter the setup code provided with this installation.", 403)
    if not setup_needed(db):
        raise PlatformError("A super admin account already exists.", 409)
    admin_id = create_admin(db, data)
    log(db, {"id": admin_id, "name": data["name"].strip()}, "Created super admin account")
    return admin_id


def sign_in(db, data, client):
    username = accounts.username_for(data.get("username"))
    stamp = int(time.time())
    db.execute("DELETE FROM platform.login_failures WHERE expires_at<=?", (stamp,))
    keys = ((f"user:{username}", 6), (f"client:{client}", 30))
    for key, limit in keys:
        row = db.execute("SELECT failures FROM platform.login_failures WHERE key=?", (key,)).fetchone()
        if row and row["failures"] >= limit:
            raise PlatformError("Too many sign-in attempts. Try again in a few minutes.", 429)
    admin = db.execute("SELECT * FROM platform.admins WHERE username=?", (username,)).fetchone()
    dummy = "0" * 32 + ":" + "0" * 64
    if not accounts.password_matches(data.get("password"), admin["password_hash"] if admin else dummy) \
            or not admin or not admin["active"]:
        for key, _ in keys:
            db.execute("""INSERT INTO platform.login_failures VALUES (?,1,?)
                          ON CONFLICT(key) DO UPDATE SET failures=platform.login_failures.failures+1""", (key, stamp + 600))
        raise PlatformError("Invalid username or password.", 401)
    db.execute("DELETE FROM platform.login_failures WHERE key=?", (keys[0][0],))
    log(db, dict(admin), "Signed in")
    return new_session(db, admin["id"])


def logout(db, token):
    if token:
        db.execute("DELETE FROM platform.sessions WHERE token_hash=?", (session_digest(token),))


def change_password(db, admin, data):
    row = db.execute("SELECT password_hash FROM platform.admins WHERE id=?", (admin["id"],)).fetchone()
    if not accounts.password_matches(data.get("current_password"), row["password_hash"]):
        raise PlatformError("The current password is incorrect.")
    db.execute("UPDATE platform.admins SET password_hash=? WHERE id=?",
               (accounts.hash_password(data.get("password")), admin["id"]))
    db.execute("DELETE FROM platform.sessions WHERE admin_id=?", (admin["id"],))
    log(db, admin, "Changed own password")
    return new_session(db, admin["id"])


def log(db, admin, action, tenant_id=None, detail=""):
    db.execute("INSERT INTO platform.activity(admin_id,admin_name,tenant_id,action,detail,created) VALUES (?,?,?,?,?,?)",
               (admin["id"], admin["name"], tenant_id, action, detail[:500], now()))


# ---------------------------------------------------------------- validation helpers

def text(data, key, limit, required=False, label=None):
    value = data.get(key, "")
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise PlatformError(f"Enter a valid {label or key.replace('_', ' ')}.")
    value = value.strip()
    if required and not value:
        raise PlatformError(f"Enter the {label or key.replace('_', ' ')}.")
    if len(value) > limit:
        raise PlatformError(f"Keep the {label or key.replace('_', ' ')} under {limit} characters.")
    return value


def whole(value, label, minimum=0, maximum=10**12):
    if isinstance(value, str) and value.strip().lstrip("-").isdigit():
        value = int(value.strip())
    if type(value) is not int or not minimum <= value <= maximum:
        raise PlatformError(f"Enter a valid {label}.")
    return value


def iso_day(value, label):
    try:
        return date.fromisoformat(value).isoformat()
    except (TypeError, ValueError):
        raise PlatformError(f"Enter a valid {label}.") from None


def slug_for(value):
    if not isinstance(value, str):
        raise PlatformError("Enter a pharmacy ID.")
    slug = value.strip().lower()
    if not SLUG_PATTERN.fullmatch(slug):
        raise PlatformError("Use 3 to 30 lowercase letters, numbers or hyphens for the pharmacy ID.")
    if slug in RESERVED_SLUGS:
        raise PlatformError("That pharmacy ID is reserved. Choose another.")
    return slug


def tenant_row(db, identifier):
    row = db.execute("SELECT * FROM platform.tenants WHERE id=?", (whole(identifier, "pharmacy", 1),)).fetchone()
    if row is None:
        raise PlatformError("This pharmacy no longer exists.", 404)
    return dict(row)


def plan_id_for(db, value):
    if value in (None, ""):
        return None
    identifier = whole(value, "plan", 1)
    if not db.execute("SELECT 1 FROM platform.plans WHERE id=?", (identifier,)).fetchone():
        raise PlatformError("Choose an available plan.")
    return identifier


# ---------------------------------------------------------------- pharmacies

def save_tenant(db, admin, data, build_schema):
    fields = {
        "name": text(data, "name", 120, True, "pharmacy name"),
        "slug": slug_for(data.get("slug")),
        "contact_name": text(data, "contact_name", 80),
        "phone": text(data, "phone", 40),
        "email": text(data, "email", 120),
        "city": text(data, "city", 80),
        "notes": text(data, "notes", 1000),
        "plan_id": plan_id_for(db, data.get("plan_id")),
    }
    clash = db.execute("SELECT id FROM platform.tenants WHERE slug=?", (fields["slug"],)).fetchone()
    if data.get("id"):
        tenant = tenant_row(db, data["id"])
        if clash and clash["id"] != tenant["id"]:
            raise PlatformError("Another pharmacy already uses that pharmacy ID.", 409)
        db.execute("""UPDATE platform.tenants SET name=?,slug=?,contact_name=?,phone=?,email=?,city=?,notes=?,plan_id=?
                      WHERE id=?""", (*fields.values(), tenant["id"]))
        changes = [key.replace("_", " ") for key in fields if fields[key] != tenant[key]]
        log(db, admin, "Updated pharmacy", tenant["id"], ", ".join(changes) or "No changes")
        return tenant["id"]
    if clash:
        raise PlatformError("Another pharmacy already uses that pharmacy ID.", 409)
    trial_days = whole(data.get("trial_days", 14), "trial length (0 to 365 days)", 0, 365)
    owner = {"name": data.get("admin_name"), "username": data.get("admin_username"), "password": data.get("admin_password")}
    accounts.fields_for(owner)
    accounts.hash_password(owner["password"])  # validate before anything is created
    paid_until = (date.fromisoformat(today()) + timedelta(days=trial_days)).isoformat()
    identifier = db.execute("""INSERT INTO platform.tenants(name,slug,contact_name,phone,email,city,notes,plan_id,
                                 schema_name,paid_until,created) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                            (*fields.values(), f"pending_{secrets.token_hex(6)}", paid_until, now())).lastrowid
    schema = f"t_{identifier}"
    db.execute("UPDATE platform.tenants SET schema_name=? WHERE id=?", (schema, identifier))
    db.execute(f'CREATE SCHEMA "{schema}"')
    db.use_schema(schema)
    db.execute("BEGIN IMMEDIATE")
    build_schema(db)
    accounts.create_user(db, owner, "admin")
    db.execute("UPDATE pharmacy_profile SET name=?,phone=?,address=? WHERE id=1",
               (fields["name"], fields["phone"], fields["city"] or "Pakistan"))
    db.use_schema(PLATFORM)
    log(db, admin, "Added pharmacy", identifier,
        f"ID {fields['slug']} · trial until {paid_until} · administrator {owner['username'].strip().lower()}")
    return identifier


def set_status(db, admin, data):
    tenant = tenant_row(db, data.get("id"))
    status = data.get("status")
    if status not in ("active", "suspended"):
        raise PlatformError("Choose a valid status.")
    reason = text(data, "reason", 300)
    db.execute("UPDATE platform.tenants SET status=?,suspend_reason=? WHERE id=?",
               (status, reason if status == "suspended" else "", tenant["id"]))
    if status == "suspended":
        db.execute(f'DELETE FROM "{tenant["schema_name"]}".staff_sessions')
    log(db, admin, "Suspended pharmacy" if status == "suspended" else "Reactivated pharmacy", tenant["id"], reason)
    return tenant["id"]


def set_end_date(db, admin, data):
    tenant = tenant_row(db, data.get("id"))
    paid_until = iso_day(data.get("paid_until"), "subscription end date")
    reason = text(data, "reason", 300, True, "reason for the change")
    db.execute("UPDATE platform.tenants SET paid_until=? WHERE id=?", (paid_until, tenant["id"]))
    log(db, admin, "Changed subscription end date", tenant["id"], f"{tenant['paid_until']} → {paid_until} · {reason}")
    return tenant["id"]


def reset_staff_password(db, admin, data):
    tenant = tenant_row(db, data.get("tenant_id"))
    schema = tenant["schema_name"]
    user_id = whole(data.get("user_id"), "staff account", 1)
    user = db.execute(f'SELECT id,username FROM "{schema}".staff_users WHERE id=?', (user_id,)).fetchone()
    if user is None:
        raise PlatformError("This staff account no longer exists.", 404)
    stored = accounts.hash_password(data.get("password"))
    db.execute(f'UPDATE "{schema}".staff_users SET password_hash=?,active=1 WHERE id=?', (stored, user_id))
    db.execute(f'DELETE FROM "{schema}".staff_sessions WHERE user_id=?', (user_id,))
    db.execute(f'DELETE FROM "{schema}".login_failures WHERE username=?', (f"user:{user['username']}",))
    log(db, admin, "Reset staff password", tenant["id"], user["username"])
    return tenant["id"]


# ---------------------------------------------------------------- plans and payments

def modules_for(value):
    if value is None:
        return ",".join(MODULES)
    if not isinstance(value, list) or not all(isinstance(key, str) and key in MODULES for key in value):
        raise PlatformError("Choose modules from the list.")
    return ",".join(key for key in MODULES if key in value)


def save_plan(db, admin, data):
    fields = {
        "name": text(data, "name", 60, True, "plan name"),
        "price": whole(data.get("price"), "price", 0),
        "months": whole(data.get("months"), "billing period (1 to 36 months)", 1, 36),
        "max_users": None if data.get("max_users") in (None, "") else whole(data.get("max_users"), "staff limit", 1, 1000),
        "description": text(data, "description", 300),
        "active": 1 if data.get("active", True) else 0,
        "modules": modules_for(data.get("modules")),
    }
    clash = db.execute("SELECT id FROM platform.plans WHERE name=?", (fields["name"],)).fetchone()
    if data.get("id"):
        identifier = whole(data["id"], "plan", 1)
        if not db.execute("SELECT 1 FROM platform.plans WHERE id=?", (identifier,)).fetchone():
            raise PlatformError("This plan no longer exists.", 404)
        if clash and clash["id"] != identifier:
            raise PlatformError("Another plan already has that name.", 409)
        db.execute("UPDATE platform.plans SET name=?,price=?,months=?,max_users=?,description=?,active=?,modules=? WHERE id=?",
                   (*fields.values(), identifier))
        log(db, admin, "Updated plan", None, fields["name"])
        return identifier
    if clash:
        raise PlatformError("Another plan already has that name.", 409)
    identifier = db.execute("""INSERT INTO platform.plans(name,price,months,max_users,description,active,modules)
                               VALUES (?,?,?,?,?,?,?)""", tuple(fields.values())).lastrowid
    log(db, admin, "Added plan", None, fields["name"])
    return identifier


def record_payment(db, admin, data):
    tenant = tenant_row(db, data.get("tenant_id"))
    invoice = None
    if data.get("invoice_id"):
        invoice = db.execute("SELECT * FROM platform.invoices WHERE id=?",
                             (whole(data["invoice_id"], "invoice", 1),)).fetchone()
        if invoice is None or invoice["tenant_id"] != tenant["id"]:
            raise PlatformError("This invoice does not belong to the pharmacy.", 404)
        if invoice["status"] != "unpaid":
            raise PlatformError("This invoice is already paid or void.", 409)
    plan_id = plan_id_for(db, data.get("plan_id")) or tenant["plan_id"]
    months = whole(data.get("months"), "number of months (1 to 36)", 1, 36)
    amount = whole(data.get("amount"), "amount", 0)
    method = data.get("method")
    if method not in METHODS:
        raise PlatformError("Choose how the payment was made.")
    paid_on = iso_day(data.get("paid_on") or today(), "payment date")
    if paid_on > today():
        raise PlatformError("The payment date cannot be in the future.")
    grace = int(settings(db)["grace_days"])
    current = date.fromisoformat(tenant["paid_until"])
    # A pharmacy that pays before it is locked keeps its renewal date; a lapsed one restarts on the payment date.
    start = current + timedelta(days=1) if current + timedelta(days=grace) >= date.fromisoformat(paid_on) \
        else date.fromisoformat(paid_on)
    end = add_months(start, months) - timedelta(days=1)
    identifier = db.execute("""INSERT INTO platform.payments(tenant_id,plan_id,amount,method,reference,paid_on,months,
                                 period_from,period_to,previous_paid_until,notes,admin_id,created)
                               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                            (tenant["id"], plan_id, amount, method, text(data, "reference", 120), paid_on, months,
                             start.isoformat(), end.isoformat(), tenant["paid_until"], text(data, "notes", 500),
                             admin["id"], now())).lastrowid
    db.execute("UPDATE platform.tenants SET paid_until=?,plan_id=COALESCE(plan_id,?) WHERE id=?",
               (end.isoformat(), plan_id, tenant["id"]))
    payment = dict(db.execute("SELECT * FROM platform.payments WHERE id=?", (identifier,)).fetchone())
    if invoice:
        db.execute("UPDATE platform.invoices SET status='paid',payment_id=? WHERE id=?", (identifier, invoice["id"]))
    else:
        receipt_invoice(db, payment, "paid")
    log(db, admin, "Recorded payment", tenant["id"],
        f"Rs {amount / 100:,.2f} · {METHODS[method]} · {months} month(s) · paid until {end.isoformat()}")
    return identifier


def void_payment(db, admin, data):
    payment = db.execute("SELECT * FROM platform.payments WHERE id=?", (whole(data.get("id"), "payment", 1),)).fetchone()
    if payment is None:
        raise PlatformError("This payment no longer exists.", 404)
    if payment["voided_at"]:
        raise PlatformError("This payment is already voided.", 409)
    reason = text(data, "reason", 300, True, "reason")
    latest = db.execute("""SELECT id FROM platform.payments WHERE tenant_id=? AND voided_at IS NULL
                           ORDER BY id DESC LIMIT 1""", (payment["tenant_id"],)).fetchone()
    if latest["id"] != payment["id"]:
        raise PlatformError("Only the most recent payment can be voided. Void later payments first.", 409)
    db.execute("UPDATE platform.payments SET voided_at=?,void_reason=? WHERE id=?", (now(), reason, payment["id"]))
    db.execute("""UPDATE platform.invoices SET status=CASE WHEN auto=1 THEN 'void' ELSE 'unpaid' END,
                  payment_id=CASE WHEN auto=1 THEN payment_id ELSE NULL END,
                  void_reason=CASE WHEN auto=1 THEN ? ELSE void_reason END WHERE payment_id=?""",
               ("Payment voided: " + reason, payment["id"]))
    db.execute("UPDATE platform.tenants SET paid_until=? WHERE id=?", (payment["previous_paid_until"], payment["tenant_id"]))
    log(db, admin, "Voided payment", payment["tenant_id"],
        f"Rs {payment['amount'] / 100:,.2f} · end date back to {payment['previous_paid_until']} · {reason}")
    return payment["id"]


def save_settings(db, admin, data):
    values = {
        "grace_days": str(whole(data.get("grace_days"), "grace period (0 to 60 days)", 0, 60)),
        "reminder_days": str(whole(data.get("reminder_days"), "reminder period (0 to 60 days)", 0, 60)),
        "business_name": text(data, "business_name", 80, True, "business name"),
        "support_contact": text(data, "support_contact", 200),
        "payment_instructions": text(data, "payment_instructions", 1000),
        "business_address": text(data, "business_address", 300),
        "invoice_footer": text(data, "invoice_footer", 300),
        "invoice_due_days": str(whole(data.get("invoice_due_days", 7), "invoice due period (0 to 90 days)", 0, 90)),
    }
    for key, value in values.items():
        db.execute("INSERT INTO platform.settings VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                   (key, value))
    log(db, admin, "Updated platform settings")
    return 1


# ---------------------------------------------------------------- invoices

def next_invoice_number(db, issue_date):
    prefix = f"INV-{issue_date[:4]}-"
    last = db.execute("SELECT MAX(number) FROM platform.invoices WHERE number LIKE ?", (prefix + "%",)).fetchone()[0]
    return f"{prefix}{(int(last[len(prefix):]) + 1 if last else 1):04d}"


def plan_description(db, plan_id, months, start=None, end=None):
    plan = db.execute("SELECT name FROM platform.plans WHERE id=?", (plan_id,)).fetchone() if plan_id else None
    period = f"{months} month{'s' if months != 1 else ''}"
    text_value = f"Pharmadesk {plan['name']} plan subscription · {period}" if plan else f"Pharmadesk subscription · {period}"
    if start and end:
        text_value += f" ({start} to {end})"
    return text_value


def receipt_invoice(db, payment, status):
    """Every payment recorded without an invoice gets one automatically, so each payment has a document."""
    number = next_invoice_number(db, payment["paid_on"])
    return db.execute("""INSERT INTO platform.invoices(number,tenant_id,plan_id,description,months,amount,issue_date,due_date,
                           status,payment_id,auto,notes,created) VALUES (?,?,?,?,?,?,?,?,?,?,1,?,?)""",
                      (number, payment["tenant_id"], payment["plan_id"],
                       plan_description(db, payment["plan_id"], payment["months"], payment["period_from"], payment["period_to"]),
                       payment["months"], payment["amount"], payment["paid_on"], payment["paid_on"], status, payment["id"],
                       payment["notes"], now())).lastrowid


def create_invoice(db, admin, data):
    tenant = tenant_row(db, data.get("tenant_id"))
    plan_id = plan_id_for(db, data.get("plan_id")) or tenant["plan_id"]
    months = whole(data.get("months"), "number of months (1 to 36)", 1, 36)
    amount = whole(data.get("amount"), "amount", 0)
    issue_date = iso_day(data.get("issue_date") or today(), "invoice date")
    due_days = int(settings(db)["invoice_due_days"])
    due_date = iso_day(data.get("due_date") or (date.fromisoformat(issue_date) + timedelta(days=due_days)).isoformat(),
                       "due date")
    if due_date < issue_date:
        raise PlatformError("The due date cannot be before the invoice date.")
    description = text(data, "description", 200) or plan_description(db, plan_id, months)
    number = next_invoice_number(db, issue_date)
    identifier = db.execute("""INSERT INTO platform.invoices(number,tenant_id,plan_id,description,months,amount,issue_date,
                                 due_date,status,notes,created) VALUES (?,?,?,?,?,?,?,?,'unpaid',?,?)""",
                            (number, tenant["id"], plan_id, description, months, amount, issue_date, due_date,
                             text(data, "notes", 500), now())).lastrowid
    log(db, admin, "Created invoice", tenant["id"], f"{number} · Rs {amount / 100:,.2f} · due {due_date}")
    return identifier


def void_invoice(db, admin, data):
    invoice = db.execute("SELECT * FROM platform.invoices WHERE id=?", (whole(data.get("id"), "invoice", 1),)).fetchone()
    if invoice is None:
        raise PlatformError("This invoice no longer exists.", 404)
    if invoice["status"] != "unpaid":
        raise PlatformError("Only unpaid invoices can be cancelled. Void the payment instead.", 409)
    reason = text(data, "reason", 300, True, "reason")
    db.execute("UPDATE platform.invoices SET status='void',void_reason=? WHERE id=?", (reason, invoice["id"]))
    log(db, admin, "Cancelled invoice", invoice["tenant_id"], f"{invoice['number']} · {reason}")
    return invoice["id"]


INVOICE_FIELDS = """i.*,t.name AS tenant_name,t.slug,p.name AS plan_name,x.paid_on,x.method,x.reference,
                    x.period_from,x.period_to"""
INVOICE_JOINS = """FROM platform.invoices i JOIN platform.tenants t ON t.id=i.tenant_id
                   LEFT JOIN platform.plans p ON p.id=i.plan_id LEFT JOIN platform.payments x ON x.id=i.payment_id"""


def invoice_document(db, identifier):
    row = db.execute(f"SELECT {INVOICE_FIELDS} {INVOICE_JOINS} WHERE i.id=?", (whole(identifier, "invoice", 1),)).fetchone()
    if row is None:
        raise PlatformError("This invoice no longer exists.", 404)
    invoice = dict(row)
    tenant = tenant_row(db, invoice["tenant_id"])
    config = settings(db)
    return {"invoice": invoice, "methods": METHODS,
            "customer": {key: tenant[key] for key in ("name", "slug", "contact_name", "phone", "email", "city")},
            "seller": {"name": config["business_name"], "address": config["business_address"],
                       "contact": config["support_contact"], "payment_instructions": config["payment_instructions"],
                       "footer": config["invoice_footer"]}}


# ---------------------------------------------------------------- reports for the panel

def tenant_list(db, config):
    rows = records(db, """SELECT t.id,t.slug,t.name,t.schema_name,t.status,t.paid_until,t.contact_name,t.phone,t.email,
                                 t.city,t.notes,t.plan_id,t.created,t.suspend_reason,p.name AS plan_name,
                                 p.price AS plan_price,p.months AS plan_months,
                                 COALESCE((SELECT SUM(amount) FROM platform.payments x
                                           WHERE x.tenant_id=t.id AND x.voided_at IS NULL),0) AS total_paid,
                                 (SELECT MAX(paid_on) FROM platform.payments x
                                  WHERE x.tenant_id=t.id AND x.voided_at IS NULL) AS last_payment
                          FROM platform.tenants t LEFT JOIN platform.plans p ON p.id=t.plan_id ORDER BY t.name""")
    grace = int(config["grace_days"])
    for row in rows:
        row["subscription"] = subscription(row, grace, paid=row["last_payment"] is not None)
    return rows


def overview(db, admin):
    config = settings(db)
    tenants = tenant_list(db, config)
    on = date.fromisoformat(today())
    month_start = on.replace(day=1).isoformat()
    payments = records(db, """SELECT x.*,t.name AS tenant_name,t.slug,p.name AS plan_name,a.name AS admin_name,
                                     (SELECT number FROM platform.invoices i WHERE i.payment_id=x.id) AS invoice_number,
                                     (SELECT id FROM platform.invoices i WHERE i.payment_id=x.id) AS invoice_id
                              FROM platform.payments x JOIN platform.tenants t ON t.id=x.tenant_id
                              LEFT JOIN platform.plans p ON p.id=x.plan_id
                              LEFT JOIN platform.admins a ON a.id=x.admin_id
                              ORDER BY x.paid_on DESC, x.id DESC LIMIT 500""")
    counted = [x for x in payments if not x["voided_at"]]
    invoices = records(db, f"SELECT {INVOICE_FIELDS} {INVOICE_JOINS} ORDER BY i.issue_date DESC, i.id DESC LIMIT 1000")
    states = {state: 0 for state in STATE_LABELS}
    for tenant in tenants:
        states[tenant["subscription"]["state"]] += 1
    recurring = sum(t["plan_price"] / t["plan_months"] for t in tenants
                    if t["plan_price"] is not None and t["subscription"]["state"] in ("active", "grace"))
    monthly = {}
    for months_back in range(11, -1, -1):
        key = add_months(on.replace(day=1), -months_back).isoformat()[:7]
        monthly[key] = 0
    for payment in counted:
        if payment["paid_on"][:7] in monthly:
            monthly[payment["paid_on"][:7]] += payment["amount"]
    return {
        "admin": admin,
        "today": on.isoformat(),
        "settings": config,
        "methods": METHODS,
        "tenants": tenants,
        "plans": records(db, """SELECT p.*,(SELECT COUNT(*) FROM platform.tenants t WHERE t.plan_id=p.id) AS tenants
                                FROM platform.plans p ORDER BY p.active DESC,p.price,p.name"""),
        "payments": payments,
        "admins": records(db, "SELECT id,name,username,active,created FROM platform.admins ORDER BY name"),
        "invoices": invoices,
        "modules": [{"key": key, "label": label, "description": description} for key, (label, description) in MODULES.items()],
        "core_features": CORE_FEATURES,
        "metrics": {
            "unpaid_invoices": sum(i["amount"] for i in invoices if i["status"] == "unpaid"),
            "overdue_invoices": sum(1 for i in invoices if i["status"] == "unpaid" and i["due_date"] < on.isoformat()),
            "states": states,
            "monthly_recurring": round(recurring),
            "collected_this_month": sum(x["amount"] for x in counted if x["paid_on"] >= month_start),
            "collected_total": sum(x["amount"] for x in counted),
            "monthly": [{"month": key, "amount": value} for key, value in monthly.items()],
        },
    }


def tenant_detail(db, identifier):
    tenant = tenant_row(db, identifier)
    config = settings(db)
    schema = tenant["schema_name"]
    payments = records(db, """SELECT x.*,p.name AS plan_name,a.name AS admin_name,
                                     (SELECT number FROM platform.invoices i WHERE i.payment_id=x.id) AS invoice_number,
                                     (SELECT id FROM platform.invoices i WHERE i.payment_id=x.id) AS invoice_id
                              FROM platform.payments x
                              LEFT JOIN platform.plans p ON p.id=x.plan_id LEFT JOIN platform.admins a ON a.id=x.admin_id
                              WHERE x.tenant_id=? ORDER BY x.id DESC""", (tenant["id"],))
    tenant["subscription"] = subscription(tenant, int(config["grace_days"]),
                                          paid=any(not x["voided_at"] for x in payments))
    usage, staff = {}, []
    if db.execute("SELECT to_regclass(?) IS NOT NULL", (f'"{schema}".staff_users',)).fetchone()[0]:
        since = (date.fromisoformat(today()) - timedelta(days=30)).isoformat()
        usage = dict(db.execute(f"""SELECT
            (SELECT COUNT(*) FROM "{schema}".staff_users WHERE active=1) AS active_staff,
            (SELECT COUNT(*) FROM "{schema}".products) AS products,
            (SELECT COUNT(*) FROM "{schema}".contacts WHERE kind='customer') AS customers,
            (SELECT COUNT(*) FROM "{schema}".orders) AS orders,
            (SELECT COUNT(*) FROM "{schema}".orders WHERE created>=?) AS orders_30_days,
            (SELECT MAX(created) FROM "{schema}".activity_log) AS last_activity""", (since,)).fetchone())
        staff = records(db, f'SELECT id,name,username,role,active,created FROM "{schema}".staff_users ORDER BY id')
    activity = records(db, """SELECT * FROM platform.activity WHERE tenant_id=? ORDER BY id DESC LIMIT 50""",
                       (tenant["id"],))
    invoices = records(db, f"SELECT {INVOICE_FIELDS} {INVOICE_JOINS} WHERE i.tenant_id=? ORDER BY i.id DESC",
                       (tenant["id"],))
    plan = db.execute("SELECT modules FROM platform.plans WHERE id=?", (tenant["plan_id"],)).fetchone() \
        if tenant["plan_id"] else None
    tenant["modules"] = sorted(plan_modules(plan["modules"] if plan else None, tenant["plan_id"]),
                               key=list(MODULES).index)
    return {"tenant": tenant, "payments": payments, "usage": usage, "staff": staff, "activity": activity,
            "invoices": invoices}


def activity(db):
    return records(db, """SELECT a.*,t.name AS tenant_name FROM platform.activity a
                          LEFT JOIN platform.tenants t ON t.id=a.tenant_id ORDER BY a.id DESC LIMIT 300""")
