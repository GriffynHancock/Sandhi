import sqlite3
import json

DB_PATH = "sandhi.db"

def check_data():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    c.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [r[0] for r in c.fetchall()]
    print(f"Tables: {tables}")
    
    if "clients" in tables:
        c.execute("SELECT * FROM clients")
        rows = c.fetchall()
        print(f"Found {len(rows)} clients.")
        for r in rows:
            print(f"Client: {r['name']} (ID: {r['id']})")
            if r['profile']:
                print(f"  Profile keys: {list(json.loads(r['profile']).keys())}")
    
    if "appointments" in tables:
        c.execute("SELECT * FROM appointments")
        rows = c.fetchall()
        print(f"Found {len(rows)} appointments.")

    conn.close()

if __name__ == "__main__":
    check_data()
