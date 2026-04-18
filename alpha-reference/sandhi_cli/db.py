import os
import sqlite3
import json
from datetime import datetime
from .config import CONFIG

DB_PATH = os.environ.get("DB_PATH", os.environ.get("SANDHI_DB_PATH", "sandhi.db"))

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    """Initializes the SQLite database with the required schema."""
    conn = get_db()
    c = conn.cursor()
    
    # 1. Charts
    c.execute('''
        CREATE TABLE IF NOT EXISTS charts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            birth_data JSON NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 2. Clients
    c.execute('''
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            profile JSON,
            chart_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(chart_id) REFERENCES charts(id) ON DELETE SET NULL
        )
    ''')

    # 3. Appointments
    c.execute('''
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER NOT NULL,
            datetime TEXT NOT NULL,
            service_type TEXT,
            location TEXT,
            is_paid INTEGER DEFAULT 0,
            notes TEXT,
            sms TEXT,
            email TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(client_id) REFERENCES clients(id) ON DELETE CASCADE
        )
    ''')

    # Migration for existing appointments table
    c.execute("PRAGMA table_info(appointments)")
    cols = [r[1] for r in c.fetchall()]
    if 'sms' not in cols:
        c.execute("ALTER TABLE appointments ADD COLUMN sms TEXT")
    if 'email' not in cols:
        c.execute("ALTER TABLE appointments ADD COLUMN email TEXT")

    # 4. Message Queue / Trigger items
    c.execute('''
        CREATE TABLE IF NOT EXISTS message_queue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chart_id INTEGER NOT NULL,
            planet TEXT NOT NULL,
            operator TEXT NOT NULL,
            target_type TEXT,
            target_value TEXT,
            house_offset INTEGER,
            t_offset_value INTEGER DEFAULT 0,
            t_offset_unit TEXT DEFAULT 'days',
            template_name TEXT,
            message_text TEXT,
            send_date TEXT,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(chart_id) REFERENCES charts(id) ON DELETE CASCADE
        )
    ''')

    # 5. Routines
    c.execute('''
        CREATE TABLE IF NOT EXISTS routines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            planet TEXT NOT NULL,
            operator TEXT NOT NULL,
            target_type TEXT,
            target_value TEXT,
            house_offset INTEGER,
            t_offset_value INTEGER DEFAULT 0,
            t_offset_unit TEXT DEFAULT 'days',
            template_name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 6. Locations
    c.execute('''
        CREATE TABLE IF NOT EXISTS locations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country TEXT NOT NULL,
            city TEXT NOT NULL,
            lat REAL,
            lon REAL,
            timezone TEXT,
            UNIQUE(country, city)
        )
    ''')

    # 7. Queued Mail (Sent system)
    c.execute('''
        CREATE TABLE IF NOT EXISTS queued_mail (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipient TEXT NOT NULL,
            subject TEXT NOT NULL,
            body TEXT NOT NULL,
            status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'sent', 'failed')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 8. Financials
    c.execute('''
        CREATE TABLE IF NOT EXISTS financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER NOT NULL,
            appointment_id INTEGER,
            amount REAL DEFAULT 0.0,
            invoice_id TEXT,
            payment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT CHECK(status IN ('paid', 'pending', 'cancelled')) DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(client_id) REFERENCES clients(id) ON DELETE CASCADE,
            FOREIGN KEY(appointment_id) REFERENCES appointments(id) ON DELETE SET NULL
        )
    ''')

    # 9. Interaction Logs (CRM touchpoints)
    c.execute('''
        CREATE TABLE IF NOT EXISTS interactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER NOT NULL,
            type TEXT CHECK(type IN ('Call', 'Email', 'Note', 'Social Media')) NOT NULL,
            content TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(client_id) REFERENCES clients(id) ON DELETE CASCADE
        )
    ''')

    # Indices
    c.execute('CREATE INDEX IF NOT EXISTS idx_appointments_client_id ON appointments(client_id)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_appointments_datetime ON appointments(datetime)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_queued_mail_status ON queued_mail(status)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_financials_client_id ON financials(client_id)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_interactions_client_id ON interactions(client_id)')
    
    conn.commit()
    conn.close()

def save_chart(chart_data):
    conn = get_db()
    c = conn.cursor()
    name = chart_data['metadata']['name']
    c.execute('INSERT INTO charts (name, birth_data) VALUES (?, ?)', 
              (name, json.dumps(chart_data)))
    chart_id = c.lastrowid
    conn.commit()
    conn.close()
    return chart_id

def list_charts():
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT id, name, created_at FROM charts ORDER BY created_at DESC')
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_chart(chart_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM charts WHERE id = ?', (chart_id,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None

def get_chart_by_birth_data(name, dob_str, time_str, city, country):
    conn = get_db()
    c = conn.cursor()
    # Serialize birth data for comparison to ensure unique chart storage
    birth_data_json = json.dumps({
        "dob_str": dob_str,
        "time_str": time_str,
        "city": city,
        "country": country
    })
    c.execute('SELECT id, birth_data FROM charts WHERE name = ? AND birth_data = ?', (name, birth_data_json))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None

def get_chart_by_name_and_dob(name, dob_str):
    conn = get_db()
    c = conn.cursor()
    # We'll use a simplified lookup for caching demonstration
    # In a real app, this would involve birth_time, city, country for uniqueness
    c.execute("SELECT id, birth_data FROM charts WHERE name = ? AND json_extract(birth_data, '$.metadata.dob_str') = ?", (name, dob_str))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None

def save_queue_item(data):
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        INSERT INTO message_queue (
            chart_id, planet, operator, target_type, target_value, 
            house_offset, t_offset_value, t_offset_unit,
            template_name, message_text, send_date
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        data['chart_id'], data['planet'], data['operator'], 
        data.get('target_type'), data.get('target_value'),
        data.get('house_offset'), data.get('t_offset_value', 0), 
        data.get('t_offset_unit', 'days'),
        data.get('template_name'), data.get('message_text'),
        data.get('send_date')
    ))
    item_id = c.lastrowid
    conn.commit()
    conn.close()
    return item_id

def save_routine(data):
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        INSERT INTO routines (
            name, planet, operator, target_type, target_value, 
            house_offset, t_offset_value, t_offset_unit, template_name
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        data['name'], data['planet'], data['operator'], 
        data.get('target_type'), data.get('target_value'),
        data.get('house_offset'), data.get('t_offset_value', 0), 
        data.get('t_offset_unit', 'days'),
        data.get('template_name')
    ))
    routine_id = c.lastrowid
    conn.commit()
    conn.close()
    return routine_id

def list_routines():
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM routines ORDER BY created_at DESC')
    rows = c.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_routine(routine_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM routines WHERE id = ?', (routine_id,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None

def list_all_queue_items():
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        SELECT q.*, c.name as client_name 
        FROM message_queue q
        JOIN charts c ON q.chart_id = c.id
        ORDER BY q.created_at DESC
    ''')
    rows = c.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# --- Client & Appointment Management ---

def save_client(name, email, phone, profile=None, chart_id=None, client_id=None):
    conn = get_db()
    c = conn.cursor()
    if client_id:
        c.execute('INSERT OR REPLACE INTO clients (id, name, email, phone, profile, chart_id) VALUES (?, ?, ?, ?, ?, ?)',
                  (client_id, name, email, phone, json.dumps(profile) if profile else None, chart_id))
    else:
        c.execute('INSERT INTO clients (name, email, phone, profile, chart_id) VALUES (?, ?, ?, ?, ?)',
                  (name, email, phone, json.dumps(profile) if profile else None, chart_id))
    cid = client_id or c.lastrowid
    conn.commit()
    conn.close()
    return cid

def save_appointment(client_id, dt_str, service_type, location=None, is_paid=0, notes=None, sms=None, email=None):
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        INSERT INTO appointments (client_id, datetime, service_type, location, is_paid, notes, sms, email) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (client_id, dt_str, service_type, location, is_paid, notes, sms, email))
    appointment_id = c.lastrowid
    conn.commit()
    conn.close()
    return appointment_id

def search_locations(query):
    conn = get_db()
    c = conn.cursor()
    search = f"%{query}%"
    c.execute('SELECT * FROM locations WHERE city LIKE ? OR country LIKE ? LIMIT 10', (search, search))
    rows = c.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_client(client_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM clients WHERE id = ?', (client_id,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None

def add_queued_mail(recipient, subject, body):
    conn = get_db()
    c = conn.cursor()
    c.execute('INSERT INTO queued_mail (recipient, subject, body) VALUES (?, ?, ?)',
              (recipient, subject, body))
    mail_id = c.lastrowid
    conn.commit()
    conn.close()
    return mail_id
