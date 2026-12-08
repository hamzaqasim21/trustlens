"""Show what is in the TrustLens database, read-only. For the panel.

The panel may type something on the website (sign up, run a scan, report a
score) and ask "show me that it reached the database". Run:

    cd backend
    .\\venv\\Scripts\\python.exe show_db.py            # newest 5 rows of the main tables
    .\\venv\\Scripts\\python.exe show_db.py users 10   # one table, newest 10 rows
    .\\venv\\Scripts\\python.exe show_db.py tables     # every table and its row count

It opens the database READ-ONLY (SQLite "mode=ro"), so it can never change or
delete anything. Password hashes are shown only by their first characters:
enough to prove they are bcrypt hashes ("$2b$12$..."), never the password.
"""
import os
import sqlite3
import sys

from database import DATABASE_URL

MAIN_TABLES = ["users", "scan_history", "appeals", "audit_log"]
COLUMNS = {
    "users": "id, full_name, email, account_type, role, email_verified, is_active, "
             "substr(password_hash, 1, 12) || '...' AS password_hash_start, created_at",
    "scan_history": "id, user_id, username, trust_score, verdict, bot_percentage, "
                    "misinformation_flag, deepfake_band, source, corrected_trust_score, scanned_at",
    "appeals": "id, scan_id, user_id, status, substr(reason, 1, 40) AS reason, "
               "corrected_trust_score, module_at_fault, created_at",
    "audit_log": "id, admin_id, action, target_type, target_id, created_at",
    "verification_codes": "id, user_id, used, expires_at",
    "api_keys": "id, user_id, name, substr(key_hash, 1, 16) || '...' AS key_hash_start, created_at",
}


def connect():
    if not DATABASE_URL.startswith("sqlite:///"):
        sys.exit("show_db.py only reads SQLite databases.")
    path = DATABASE_URL[len("sqlite:///"):]
    if not os.path.exists(path):
        sys.exit(f"No database file at {path}. Start the backend once to create it.")
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True), path


def show(db, table, limit):
    cols = COLUMNS.get(table, "*")
    try:
        cur = db.execute(f"SELECT {cols} FROM {table} ORDER BY id DESC LIMIT ?", (limit,))
    except sqlite3.OperationalError:
        cur = db.execute(f"SELECT * FROM {table} ORDER BY rowid DESC LIMIT ?", (limit,))
    names = [d[0] for d in cur.description]
    rows = [[("" if v is None else str(v)) for v in r] for r in cur.fetchall()]
    total = db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print(f"\n=== {table}  ({total} rows in total, newest {len(rows)} shown) ===")
    if not rows:
        print("(empty)")
        return
    widths = [min(32, max(len(n), *(len(r[i]) for r in rows))) for i, n in enumerate(names)]
    print("  ".join(n.ljust(w)[:w] for n, w in zip(names, widths)))
    for r in rows:
        print("  ".join(v.ljust(w)[:w] for v, w in zip(r, widths)))


def main():
    db, path = connect()
    print(f"Database: {path}  (opened read-only)")
    tables = [r[0] for r in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    args = sys.argv[1:]
    if args and args[0] == "tables":
        for t in tables:
            print(f"{t:22} {db.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]} rows")
        return
    if args:
        if args[0] not in tables:
            sys.exit(f"No table called '{args[0]}'. Tables: {', '.join(tables)}")
        show(db, args[0], int(args[1]) if len(args) > 1 else 5)
        return
    for t in MAIN_TABLES:
        if t in tables:
            show(db, t, 5)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
