"""Branch directory and branch-scoped staff access for a pharmacy account."""

import re

from accounts import AccountError

MAIN = 0
BRANCH_CODE = re.compile(r"[a-z0-9][a-z0-9-]{1,19}")


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS platform.branches(
            id INTEGER PRIMARY KEY, tenant_id INTEGER NOT NULL REFERENCES platform.tenants(id),
            code TEXT NOT NULL, name TEXT NOT NULL, address TEXT NOT NULL, phone TEXT NOT NULL,
            UNIQUE(tenant_id,code));
        CREATE TABLE IF NOT EXISTS platform.branch_memberships(
            tenant_id INTEGER NOT NULL REFERENCES platform.tenants(id), staff_id INTEGER NOT NULL,
            branch_id INTEGER NOT NULL CHECK(branch_id>=0), PRIMARY KEY(tenant_id,staff_id,branch_id));
    """)


def main_branch(tenant):
    return dict(id=MAIN,code="main",name="Main branch",address="",phone="",schema=tenant["schema_name"])


def directory(db, tenant):
    rows=[main_branch(tenant)]
    rows.extend(dict(row,schema=f'b_{row["id"]}') for row in db.execute(
        "SELECT id,code,name,address,phone FROM platform.branches WHERE tenant_id=? ORDER BY name,id",(tenant["id"],)))
    return rows


def memberships(db, tenant, staff_id):
    rows=db.execute("SELECT branch_id FROM platform.branch_memberships WHERE tenant_id=? AND staff_id=?",
                    (tenant["id"],staff_id)).fetchall()
    return {row[0] for row in rows} or {MAIN}


def available(db, tenant, user):
    if not user:
        return []
    choices=directory(db,tenant)
    if user["role"]=="admin":
        return choices
    assigned=memberships(db,tenant,user["id"])
    return [branch for branch in choices if branch["id"] in assigned]


def choose(choices, selection):
    if not choices:
        raise AccountError("No branch is assigned to your account.",403)
    if selection is None:
        return choices[0]
    if not isinstance(selection,str) or not selection.isascii() or not selection.isdecimal() or len(selection)>12:
        raise AccountError("Choose an available branch.")
    value=int(selection)
    branch=next((branch for branch in choices if branch["id"]==value),None)
    if branch is None:
        raise AccountError("You do not have access to this branch.",403)
    return branch


def public(branch):
    return {key:value for key,value in branch.items() if key!="schema"}


def create(db, tenant, name, code, address, phone):
    if not BRANCH_CODE.fullmatch(code) or code=="main":
        raise AccountError("Enter a branch code of 2 to 20 letters, numbers or dashes.")
    if db.execute("SELECT 1 FROM platform.branches WHERE tenant_id=? AND code=?",(tenant["id"],code)).fetchone():
        raise AccountError("That branch code already exists.",409)
    identifier=db.execute("""INSERT INTO platform.branches(tenant_id,code,name,address,phone)
        VALUES (?,?,?,?,?)""",(tenant["id"],code,name,address,phone)).lastrowid
    return dict(id=identifier,code=code,name=name,address=address,phone=phone,schema=f"b_{identifier}")


def set_memberships(db, tenant, staff_id, values):
    valid={branch["id"] for branch in directory(db,tenant)}
    if not isinstance(values,list) or not values or any(type(value) is not int or value not in valid for value in values):
        raise AccountError("Select at least one branch belonging to this pharmacy.")
    db.execute("DELETE FROM platform.branch_memberships WHERE tenant_id=? AND staff_id=?",(tenant["id"],staff_id))
    db.executemany("INSERT INTO platform.branch_memberships(tenant_id,staff_id,branch_id) VALUES (?,?,?)",
                   [(tenant["id"],staff_id,value) for value in set(values)])


CATALOGUE_COLUMNS = {
    "inventory_categories": ("id","name","name_key"),
    "products": ("id","name","sku","category","unit","price","reorder","pack_size","manufacturer",
                 "price_2","price_3","generic_name","strength","dosage_form","controlled"),
    "contacts": ("id","kind","name","phone","address","contact_person","alias"),
}
GROUP_COLUMNS=("id","name","role","rights","discount_limit","sale_price_bases")
STAFF_COLUMNS=("id","name","username","role","active","created","group_id","can_approve_controlled")


def copy_rows(db, source, target, table, columns, ids=None):
    names=",".join(columns)
    updates=",".join(f"{key}=excluded.{key}" for key in columns if key!="id")
    values=names if table!="staff_users" else names+",'00000000000000000000000000000000:"+("0"*64)+"'"
    target_names=names if table!="staff_users" else names+",password_hash"
    where=" WHERE id=ANY(?)" if ids is not None else ""
    db.execute(f'''INSERT INTO "{target}".{table}({target_names})
        SELECT {values} FROM "{source}".{table}{where}
        ON CONFLICT(id) DO UPDATE SET {updates}''',() if ids is None else (ids,))
    db.execute(f'''SELECT setval(pg_get_serial_sequence(?, 'id'),
        GREATEST(COALESCE((SELECT MAX(id) FROM "{target}".{table}),0),1),
        EXISTS(SELECT 1 FROM "{target}".{table}))''',(f"{target}.{table}",))


def copy_staff(db, tenant, branch, staff_id=None):
    source,target=tenant["schema_name"],branch["schema"]
    copy_rows(db,source,target,"staff_groups",GROUP_COLUMNS)
    copy_rows(db,source,target,"staff_users",STAFF_COLUMNS,[staff_id] if staff_id is not None else None)
