from fastapi import FastAPI, HTTPException, Query, Body, Request
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Optional, Any
import json
import sqlite3
import os
from datetime import datetime
from pydantic import BaseModel, Field

DB_PATH = "sandhi.db"
app = FastAPI()

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Pydantic Models ---

class ClientBase(BaseModel):
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    birthDate: Optional[str] = None
    birthTime: Optional[str] = None
    birthPlace: Optional[str] = None
    currentLocation: Optional[str] = None

class ClientResponse(ClientBase):
    id: str
    chart_id: Optional[int] = None
    created_at: str
    upcomingBookings: List[Dict] = []
    sessions: List[Dict] = []
    interactions: List[Dict] = []
    financialSummary: Dict = {"totalRevenue": 0.0, "pendingInvoices": 0}

class ClientUpdate(BaseModel):
    name: Optional[str] = None
    birthDate: Optional[str] = None
    birthTime: Optional[str] = None
    birthPlace: Optional[str] = None
    currentLocation: Optional[str] = None

class BookingCreate(BaseModel):
    clientId: str
    datetime: str
    serviceType: str
    location: str
    isPaid: bool = False
    notes: Optional[str] = None

class InteractionCreate(BaseModel):
    clientId: str
    type: str
    content: str

# --- Helpers ---

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def parse_datetime(dt_str: str) -> datetime:
    """Flexible datetime parsing."""
    formats = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"]
    for fmt in formats:
        try:
            return datetime.strptime(dt_str, fmt)
        except:
            continue
    raise ValueError(f"Unknown format: {dt_str}")

def format_date_display(iso_str: str) -> str:
    try:
        dt = datetime.strptime(iso_str[:10], "%Y-%m-%d")
        return dt.strftime("%d %b %Y")
    except:
        return iso_str

def format_client_dict(row_dict: Dict) -> Dict:
    data = row_dict
    if data.get('profile'):
        try:
            profile = json.loads(data['profile'])
            data.update(profile)
        except: pass
    data.pop('profile', None)
    data['id'] = str(data['id'])
    
    if data.get('birthDate'):
        data['birthDateDisplay'] = format_date_display(data['birthDate'])
    
    if 'sessions' in data and isinstance(data['sessions'], list):
        for s in data['sessions']:
            if 'date' in s:
                s['dateDisplay'] = format_date_display(s['date'])
            
    return data

# --- Endpoints ---

@app.get("/")
def read_root():
    return {
        "status": "ok", 
        "engine": "Sandhi CRM Sync 1.6 Final",
        "timestamp": datetime.now().isoformat(),
        "pid": os.getpid()
    }

@app.get("/api/clients", response_model=List[ClientResponse])
def get_clients():
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute('SELECT * FROM clients')
        client_rows = c.fetchall()
        clients = [format_client_dict(dict(r)) for r in client_rows]
        
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        for client in clients:
            cid = int(client['id'])
            c.execute('SELECT * FROM appointments WHERE client_id = ? AND datetime > ? ORDER BY datetime ASC', (cid, now_str))
            apts = c.fetchall()
            client['upcomingBookings'] = []
            for apt in apts:
                try:
                    dt = parse_datetime(apt['datetime'])
                    client['upcomingBookings'].append({
                        "date": dt.strftime("%d %b %Y"),
                        "time": dt.strftime("%-I:%M%p").lower(),
                        "daysAway": (dt - datetime.now()).days,
                        "location": apt['location'] or "Melbourne CBD",
                        "paid": bool(apt['is_paid']),
                        "notes": apt['notes'] or apt['service_type']
                    })
                except Exception as e:
                    print(f"Skipping bad appointment {apt['id']}: {e}")
            
            c.execute('SELECT * FROM interactions WHERE client_id = ? ORDER BY timestamp DESC LIMIT 5', (cid,))
            ints = c.fetchall()
            client['interactions'] = [dict(i) for i in ints]
            
            c.execute('SELECT SUM(amount) as total FROM financials WHERE client_id = ? AND status = "paid"', (cid,))
            rev = c.fetchone()
            c.execute('SELECT COUNT(*) as count FROM financials WHERE client_id = ? AND status = "pending"', (cid,))
            pend = c.fetchone()
            client['financialSummary'] = {
                "totalRevenue": rev['total'] or 0.0,
                "pendingInvoices": pend['count'] or 0
            }
            
        return clients
    finally:
        conn.close()

@app.get("/api/clients/search", response_model=List[ClientResponse])
def search_clients(q: str):
    conn = get_db()
    try:
        c = conn.cursor()
        search = f"%{q}%"
        c.execute('SELECT * FROM clients WHERE name LIKE ? LIMIT 10', (search,))
        rows = c.fetchall()
        return [format_client_dict(dict(r)) for r in rows]
    finally:
        conn.close()

@app.post("/api/interactions")
def create_interaction(interaction: InteractionCreate):
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute('INSERT INTO interactions (client_id, type, content) VALUES (?, ?, ?)',
                  (int(interaction.clientId), interaction.type, interaction.content))
        conn.commit()
        return {"status": "success"}
    finally:
        conn.close()

@app.patch("/api/clients/{client_id}")
def update_client(client_id: str, update: ClientUpdate):
    conn = get_db()
    try:
        cid = int(client_id)
        c = conn.cursor()
        c.execute('SELECT profile FROM clients WHERE id = ?', (cid,))
        row = c.fetchone()
        if not row: raise HTTPException(status_code=404, detail="Client not found")
        
        data = dict(row)
        profile = json.loads(data['profile']) if data.get('profile') else {}
        up_dict = update.dict(exclude_unset=True)
        name = up_dict.pop('name', None)
        profile.update(up_dict)
        
        if name: c.execute('UPDATE clients SET name = ?, profile = ? WHERE id = ?', (name, json.dumps(profile), cid))
        else: c.execute('UPDATE clients SET profile = ? WHERE id = ?', (json.dumps(profile), cid))
        
        conn.commit()
        return {"status": "success"}
    finally:
        conn.close()

@app.post("/api/bookings")
def create_booking(booking: BookingCreate):
    conn = get_db()
    try:
        c = conn.cursor()
        dt_str = booking.datetime
        # Standardize formatting for SQL
        try:
            dt = parse_datetime(dt_str)
            dt_sql = dt.strftime("%Y-%m-%d %H:%M:%S")
        except:
            raise HTTPException(status_code=422, detail="Invalid date/time format")

        c.execute('INSERT INTO appointments (client_id, datetime, service_type, location, is_paid, notes) VALUES (?, ?, ?, ?, ?, ?)',
                  (int(booking.clientId), dt_sql, booking.serviceType, booking.location, 1 if booking.isPaid else 0, booking.notes))
        apt_id = c.lastrowid
        if booking.isPaid:
            inv_id = f"INV-{datetime.now().strftime('%y%m%d')}-{apt_id}"
            c.execute('INSERT INTO financials (client_id, appointment_id, amount, invoice_id, status) VALUES (?, ?, ?, ?, ?)',
                      (int(booking.clientId), apt_id, 150.0, inv_id, 'paid'))
        conn.commit()
        return {"status": "success", "id": apt_id}
    except Exception as e:
        if isinstance(e, HTTPException): raise e
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/appointments")
def get_appointments(month: int, year: int):
    conn = get_db()
    try:
        c = conn.cursor()
        start_date = f"{year}-{month:02d}-01"
        end_date = f"{year}-{month+1:02d}-01" if month < 12 else f"{year+1}-01-01"
        c.execute('SELECT a.*, c.name as client_name FROM appointments a JOIN clients c ON a.client_id = c.id WHERE a.datetime >= ? AND a.datetime < ? ORDER BY a.datetime ASC', (start_date, end_date))
        rows = c.fetchall()
        result = {}
        for row in rows:
            try:
                dt = parse_datetime(row['datetime'])
                day = dt.day
                colors = {"Consultation": "orange", "Follow-up": "blue", "Intro Session": "green", "Workshop": "purple"}
                apt = {"clientId": str(row['client_id']), "clientName": row['client_name'], "time": dt.strftime("%-I:%M%p").lower(), "color": colors.get(row['service_type'], "gray"), "serviceType": row['service_type']}
                if day not in result: result[day] = []
                result[day].append(apt)
            except: continue
        return result
    finally:
        conn.close()

@app.get("/api/locations")
def get_locations(q: str):
    conn = get_db()
    try:
        c = conn.cursor()
        search = f"%{q}%"
        c.execute('SELECT * FROM locations WHERE city LIKE ? OR country LIKE ? LIMIT 10', (search, search))
        rows = c.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
