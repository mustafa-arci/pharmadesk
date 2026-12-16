import hashlib
import hmac
import json
import re
import secrets
import time

import treasury

ROLES = {
    "admin": "Administrator",
    "sales": "Sales agent",
    "stockroom": "Stockroom",
    "cashier": "Cashier",
}
PAGES = {
    "admin": ("dashboard", "inventory-dashboard", "sales", "inventory", "purchases", "finance", "reports",
              "customers", "suppliers", "users", "activity", "settings"),
    "sales": ("dashboard", "sales", "customers"),
    "stockroom": ("inventory-dashboard", "dashboard", "sales", "inventory"),
    "cashier": ("dashboard", "sales"),
}
VISIBLE_ORDER_STATUSES = {
    "sales": {"picking", "ready", "credit", "paid", "cancelled"},
    "stockroom": {"picking", "ready"},
    "cashier": {"ready", "paid"},
}
ORDER_ACTIONS = {"sales": {"cancelled"}, "stockroom": {"ready"}, "cashier": {"paid"}}
GROUP_RIGHTS = {
    "admin": {},
    "sales": {"orders":"Create sales", "cancelled":"Cancel orders", "customers":"Manage customers"},
    "stockroom": {"ready":"Mark orders ready"},
    "cashier": {"paid":"Record checkout payments"},
}
SESSION_SECONDS = 12 * 60 * 60
PASSWORD_ITERATIONS = 600_000
USERNAME_PATTERN = re.compile(r"[a-z0-9][a-z0-9_.-]{2,31}")
PERSON_FIELDS = "id,name,username,role,active,created"


class AccountError(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def initialize(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS staff_users(
        id INTEGER PRIMARY KEY, name TEXT NOT NULL,
        username TEXT NOT NULL UNIQUE COLLATE NOCASE,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('admin','sales','stockroom','cashier')),
        active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)),
        created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS staff_sessions(
        token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES staff_users(id),
        expires_at INTEGER NOT NULL);
    CREATE INDEX IF NOT EXISTS staff_sessions_user_idx ON staff_sessions(user_id);
    CREATE TABLE IF NOT EXISTS login_failures(
        username TEXT PRIMARY KEY, failures INTEGER NOT NULL, expires_at INTEGER NOT NULL);
    """)


def setup_needed(db):
    return db.execute("SELECT 1 FROM staff_users LIMIT 1").fetchone() is None


def username_for(value):
    if not isinstance(value,str):
        raise AccountError("Enter a valid username.")
    username = value.strip().lower()
    if not USERNAME_PATTERN.fullmatch(username):
        raise AccountError("Use 3 to 32 letters, numbers, periods, hyphens or underscores for the username.")
    return username


def fields_for(data):
    name = data.get("name")
    if not isinstance(name,str) or not 1 <= len(name.strip()) <= 80:
        raise AccountError("Enter a staff name of up to 80 characters.")
    return name.strip(), username_for(data.get("username"))


def password_digest(password, salt):
    return hashlib.pbkdf2_hmac("sha256",password.encode(),salt,PASSWORD_ITERATIONS).hex()


def hash_password(password):
    if not isinstance(password,str) or not 10 <= len(password) <= 128:
        raise AccountError("Use a password with 10 to 128 characters.")
    salt = secrets.token_bytes(16)
    return salt.hex() + ":" + password_digest(password,salt)


def password_matches(password, stored):
    if not isinstance(password,str) or len(password) > 128:
        return False
    salt, digest = stored.split(":")
    return hmac.compare_digest(password_digest(password,bytes.fromhex(salt)),digest)


def public_user(row):
    user = {key:row[key] for key in PERSON_FIELDS.split(",")}
    user["active"] = bool(user["active"])
    return user


def users(db):
    return [dict(public_user(row),group_id=row["group_id"],can_approve_controlled=bool(row["can_approve_controlled"])) for row in db.execute(
        f"SELECT {PERSON_FIELDS},group_id,can_approve_controlled FROM staff_users ORDER BY name,username")]


def staff_group(db, user, role):
    row = db.execute("""SELECT g.* FROM staff_groups g JOIN staff_users u ON u.group_id=g.id
        WHERE u.id=? AND g.role=?""",(user,role)).fetchone()
    return group_record(row) if row else None


def group_record(row):
    record = dict(row)
    record["rights"] = record["rights"].split(",") if record["rights"] else []
    record["sale_price_bases"] = json.loads(record["sale_price_bases"])
    record["cash_routes"] = treasury.normalize_cash_routes(json.loads(record["cash_routes"]))
    return record


def create_user(db, data, role):
    name, username = fields_for(data)
    if db.execute("SELECT 1 FROM staff_users WHERE username=?", (username,)).fetchone():
        raise AccountError("That username is already taken.",409)
    return db.execute("INSERT INTO staff_users(name,username,password_hash,role) VALUES (?,?,?,?)",
                      (name,username,hash_password(data.get("password")),role)).lastrowid


def create_administrator(db, data):
    if not setup_needed(db):
        raise AccountError("An administrator account already exists.",409)
    return create_user(db,data,"admin")


def save_user(db, data, actor):
    role = data.get("role")
    if not isinstance(role,str) or role not in ROLES:
        raise AccountError("Choose a valid staff role.")
    if data.get("id") is None:
        return create_user(db,data,role)
    identifier = data["id"]
    if type(identifier) is not int or identifier < 1:
        raise AccountError("Choose a valid staff account.")
    previous = db.execute("SELECT * FROM staff_users WHERE id=?", (identifier,)).fetchone()
    if previous is None:
        raise AccountError("This staff account no longer exists.",404)
    active = data.get("active")
    if type(active) is not bool:
        raise AccountError("Choose whether the account is active.")
    if identifier == actor["id"] and (role != "admin" or not active):
        raise AccountError("You cannot deactivate or change the role of your own administrator account.")
    name, username = fields_for(data)
    if db.execute("SELECT 1 FROM staff_users WHERE username=? AND id<>?", (username,identifier)).fetchone():
        raise AccountError("That username is already taken.",409)
    password = data.get("password","")
    if identifier == actor["id"] and password:
        raise AccountError("Use Change password to update your own password.")
    stored = hash_password(password) if password else previous["password_hash"]
    db.execute("UPDATE staff_users SET name=?,username=?,password_hash=?,role=?,active=? WHERE id=?",
               (name,username,stored,role,int(active),identifier))
    if password or role != previous["role"] or active != bool(previous["active"]) or username != previous["username"]:
        db.execute("DELETE FROM staff_sessions WHERE user_id=?", (identifier,))
    return identifier


def sign_in(db, data, client):
    username = username_for(data.get("username"))
    stamp = int(time.time())
    db.execute("DELETE FROM login_failures WHERE expires_at<=?", (stamp,))
    keys = ((f"user:{username}",8),(f"client:{client}",40))
    for key, limit in keys:
        throttle = db.execute("SELECT failures FROM login_failures WHERE username=?", (key,)).fetchone()
        if throttle and throttle["failures"] >= limit:
            return None,429
    user = db.execute("SELECT * FROM staff_users WHERE username=?", (username,)).fetchone()
    dummy = "0" * 32 + ":" + "0" * 64
    if not password_matches(data.get("password"),user["password_hash"] if user else dummy) or not user or not user["active"]:
        for key, _ in keys:
            db.execute("""INSERT INTO login_failures VALUES (?,1,?)
                       ON CONFLICT(username) DO UPDATE SET failures=login_failures.failures+1""", (key,stamp+300))
        return None,401
    db.execute("DELETE FROM login_failures WHERE username=?", (keys[0][0],))
    return user["id"],200


def session_digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def current_user(db, token):
    if not token:
        return None
    row = db.execute(f"""SELECT u.* FROM staff_users u JOIN staff_sessions s ON s.user_id=u.id
                      WHERE s.token_hash=? AND s.expires_at>? AND u.active=1""",
                     (session_digest(token),int(time.time()))).fetchone()
    return public_user(row) if row else None


def new_session(db, user_id):
    token = secrets.token_urlsafe(32)
    stamp = int(time.time())
    db.execute("DELETE FROM staff_sessions WHERE expires_at<=?", (stamp,))
    db.execute("INSERT INTO staff_sessions VALUES (?,?,?)", (session_digest(token),user_id,stamp+SESSION_SECONDS))
    return token


def logout(db, token):
    if token:
        db.execute("DELETE FROM staff_sessions WHERE token_hash=?", (session_digest(token),))


def change_password(db, data, user):
    row = db.execute("SELECT password_hash FROM staff_users WHERE id=?", (user["id"],)).fetchone()
    if not password_matches(data.get("current_password"),row["password_hash"]):
        raise AccountError("The current password is incorrect.")
    stored = hash_password(data.get("password"))
    db.execute("UPDATE staff_users SET password_hash=? WHERE id=?", (stored,user["id"]))
    db.execute("DELETE FROM staff_sessions WHERE user_id=?", (user["id"],))
    return new_session(db,user["id"])
