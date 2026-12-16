"""Restore a Pharmadesk tenant backup into a new, isolated PostgreSQL schema."""

import argparse
import getpass
import gzip
import json
import re
import secrets

import accounts
import app
import audit
import db as database

IDENTIFIER = re.compile(r"[a-z_][a-z0-9_]*")
MAX_ARCHIVE_BYTES = 256 * 1024 * 1024
EXCLUDED = {"settings","staff_sessions","login_failures","workspace_revision"}


def read_archive(path):
    with gzip.open(path,"rb") as compressed:
        source=compressed.read(MAX_ARCHIVE_BYTES+1)
    if len(source)>MAX_ARCHIVE_BYTES:
        raise ValueError("The backup is larger than the restore limit.")
    return json.loads(source)


def quote(name):
    if not isinstance(name,str) or not IDENTIFIER.fullmatch(name):
        raise ValueError("The backup contains an invalid database identifier.")
    return f'"{name}"'


def restore(archive,schema,username,password):
    if not re.fullmatch(r"t_[0-9]+",schema):
        raise ValueError("Use a new recovery schema named t_ followed by digits.")
    if not isinstance(archive,dict) or archive.get("format")!="pharmadesk-pharmacy-data-v1":
        raise ValueError("Choose a Pharmadesk pharmacy data backup.")
    tables=archive.get("tables")
    if not isinstance(tables,dict) or not {"staff_users","products","orders","batches","cash_accounts"}<=tables.keys():
        raise ValueError("The backup is missing required pharmacy tables.")
    username=accounts.username_for(username)
    password_hash=accounts.hash_password(password)
    with database.connect("public") as db:
        if db.execute("SELECT to_regnamespace(?) IS NOT NULL",(schema,)).fetchone()[0]:
            raise ValueError("The target schema already exists. Choose a fresh recovery schema.")
        db.execute(f"CREATE SCHEMA {quote(schema)}")
        db.use_schema(schema)
        app.build_schema(db)
        catalog={}
        for row in db.execute("""SELECT table_name,column_name FROM information_schema.columns
            WHERE table_schema=current_schema() AND table_name IN (SELECT tablename FROM pg_tables WHERE schemaname=current_schema())
            ORDER BY ordinal_position"""):
            if row["table_name"] not in EXCLUDED:
                catalog.setdefault(row["table_name"],set()).add(row["column_name"])
        unknown=set(tables)-catalog.keys()-EXCLUDED
        if unknown:
            raise ValueError("The backup contains tables this version cannot restore: "+", ".join(sorted(unknown)))
        db.execute("TRUNCATE TABLE "+",".join(quote(table) for table in [*catalog,"staff_sessions","login_failures"]))
        constraints=[]
        for table,name,deferrable in db.execute("""SELECT t.relname,c.conname,c.condeferrable FROM pg_constraint c
                 JOIN pg_class t ON t.oid=c.conrelid JOIN pg_namespace n ON n.oid=t.relnamespace
                 WHERE n.nspname=current_schema() AND c.contype='f'"""):
            if not deferrable:
                db.execute(f"ALTER TABLE {quote(table)} ALTER CONSTRAINT {quote(name)} DEFERRABLE")
                constraints.append((table,name))
        db.execute("SET CONSTRAINTS ALL DEFERRED")
        counts={}
        admin_found=False
        for table,columns in catalog.items():
            rows=tables.get(table,[])
            if not isinstance(rows,list):
                raise ValueError(f"Invalid backup rows for {table}.")
            for item in rows:
                if not isinstance(item,dict) or not item or set(item)-columns:
                    raise ValueError(f"Invalid backup columns for {table}.")
                row=dict(item)
                if table=="staff_users":
                    admin=(row.get("username")==username and row.get("role")=="admin" and row.get("active")==1)
                    admin_found=admin_found or admin
                    # Credentials and sessions are never copied out of a backup.
                    row["password_hash"]=password_hash if admin else secrets.token_hex(16)+":"+secrets.token_hex(32)
                names=",".join(quote(column) for column in row)
                db.execute(f"INSERT INTO {quote(table)}({names}) SELECT {names} FROM jsonb_populate_record(NULL::{quote(table)},?::jsonb)",
                           (json.dumps(row,ensure_ascii=False),))
            counts[table]=len(rows)
        if not admin_found:
            raise ValueError("Choose an active administrator username from the backup.")
        db.execute("SET CONSTRAINTS ALL IMMEDIATE")
        for table,name in constraints:
            db.execute(f"ALTER TABLE {quote(table)} ALTER CONSTRAINT {quote(name)} NOT DEFERRABLE")
        database.reset_identity_sequences(db)
        admin=accounts.public_user(db.execute("SELECT * FROM staff_users WHERE username=?",(username,)).fetchone())
        audit.log(db,admin,app.now(),"Restored pharmacy backup","backup",1,str(archive.get("pharmacy",""))[:250],
                  "Restored into an isolated schema")
        actual=db.execute("SELECT COUNT(*) FROM batches").fetchone()[0]
        if actual!=counts["batches"]:
            raise ValueError("The restored batch count does not match the backup.")
    return counts


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup",help="Downloaded .json.gz backup")
    parser.add_argument("--schema",required=True,help="New, unused recovery schema such as t_900001")
    parser.add_argument("--admin",required=True,help="Active administrator username in the backup")
    args=parser.parse_args()
    try:
        archive=read_archive(args.backup)
        password=getpass.getpass("New password for the recovered administrator: ")
        if password!=getpass.getpass("Confirm password: "):
            raise ValueError("The passwords do not match.")
        counts=restore(archive,args.schema,args.admin,password)
    except (ValueError,OSError) as error:
        parser.exit(1,f"Restore stopped. {error}\n")
    print(json.dumps({"schema":args.schema,"restored_rows":counts},indent=2))


if __name__=="__main__":
    main()
