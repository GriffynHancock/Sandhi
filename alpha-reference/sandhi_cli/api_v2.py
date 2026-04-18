from fastapi import FastAPI, HTTPException, Query, Body, Request, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from typing import List, Dict, Optional, Any
import json
import sqlite3
import os
import uuid
from datetime import datetime
from pydantic import BaseModel, Field

UPLOADS_DIR = os.environ.get("UPLOADS_DIR", "/app/uploads")
os.makedirs(UPLOADS_DIR, exist_ok=True)

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed; rely on system env vars

# Sandhi modules
from . import queue as queue_module
from . import workflow
from .db import init_db, DB_PATH
app = FastAPI()

# Initialize database and run migrations on startup
def init_database():
    """Initialize database schema and run migrations."""
    try:
        init_db()  # Creates tables if they don't exist

        conn = sqlite3.connect(DB_PATH)
        try:
            c = conn.cursor()

            # Detect old message_queue schema (uses chart_id / message_text instead of client_id / subject/body)
            c.execute("PRAGMA table_info(message_queue)")
            cols = {row[1] for row in c.fetchall()}
            if cols and 'client_id' not in cols:
                print("[DB] Detected legacy message_queue schema — dropping and recreating")
                c.execute("DROP TABLE IF EXISTS message_queue")
                conn.commit()

            # Load and run all migration files in order
            migrations_dir = os.path.join(os.path.dirname(__file__), '..', 'migrations')
            for migration_file in sorted([
                '001_message_queue.sql',
                '002_communication_logs.sql',
            ]):
                migration_path = os.path.join(migrations_dir, migration_file)
                if os.path.exists(migration_path):
                    with open(migration_path, 'r') as f:
                        migration_sql = f.read()
                    conn.executescript(migration_sql)
                    conn.commit()
                    print(f"[DB] Applied {migration_file}")
                else:
                    print(f"[DB] Migration not found: {migration_file}")
        except Exception as e:
            print(f"[DB] Migration warning: {e}")
        finally:
            conn.close()
    except Exception as e:
        print(f"[DB] Initialization warning: {e}")

init_database()

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")

# --- Pydantic Models ---

class ClientBase(BaseModel):
    model_config = {"extra": "allow"}
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    birthDate: Optional[str] = None
    birthTime: Optional[str] = None
    birthPlace: Optional[str] = None
    currentLocation: Optional[str] = None
    natalSign: Optional[str] = None
    solarSign: Optional[str] = None
    lunarSign: Optional[str] = None
    category: Optional[str] = None
    photo: Optional[str] = None
    charts: Optional[List[str]] = None
    summary: Optional[str] = None

class ClientResponse(ClientBase):
    id: str
    chart_id: Optional[int] = None
    created_at: str
    upcomingBookings: List[Dict] = []
    sessions: List[Dict] = []
    interactions: List[Dict] = []
    financialSummary: Dict = {"totalRevenue": 0.0, "pendingInvoices": 0}

class ClientUpdate(BaseModel):
    model_config = {"extra": "allow"}
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    birthDate: Optional[str] = None
    birthTime: Optional[str] = None
    birthPlace: Optional[str] = None
    currentLocation: Optional[str] = None
    photo: Optional[str] = None
    charts: Optional[List[str]] = None
    summary: Optional[str] = None
    category: Optional[str] = None

class BookingCreate(BaseModel):
    clientId: str
    datetime: str
    serviceType: str
    location: str
    isPaid: bool = False
    amount: float = 150.0
    notes: Optional[str] = None
    sms: Optional[str] = None
    email: Optional[str] = None

class InteractionCreate(BaseModel):
    clientId: str
    type: str
    content: str

# --- Queue Models ---

class EventConfig(BaseModel):
    planet: str
    operator: str  # transit, conjunction, retrograde, return
    targetType: Optional[str] = None  # sign, house, planet
    target: Optional[str] = None
    houseOffset: Optional[int] = None
    tOffsetValue: int
    tOffsetUnit: str  # days, months, years
    templateId: str
    timezone: Optional[str] = None
    priority: int = 10
    eventDate: Optional[str] = None
    scheduledFor: Optional[str] = None

class QueueEnqueueRequest(BaseModel):
    clientIds: List[int]
    events: List[EventConfig]
    metadata: Optional[Dict] = None
    durationValue: Optional[int] = 1
    durationUnit: Optional[str] = 'years' # days, months, years

class MessageResponse(BaseModel):
    id: int
    clientId: int
    status: str
    subject: str
    body: str
    scheduledFor: Optional[str] = None
    template: str
    createdAt: str

class ReserveResponse(BaseModel):
    messageId: int
    clientId: int
    subject: str
    body: str
    email: Optional[str] = None
    scheduledFor: Optional[str] = None
    metadata: Optional[Dict] = None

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
            # Add photo field to top-level data if present in profile
            if 'photo' in profile:
                data['photo'] = profile['photo']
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
        "engine": "Sandhi CRM Sync 1.6 Final V2.4",
        "timestamp": datetime.now().isoformat(),
        "pid": os.getpid()
    }

@app.get("/api/now")
def get_current_time():
    now = datetime.now()
    return {
        "iso": now.isoformat(),
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "day": now.day,
        "month": now.month,
        "year": now.year,
        "dayOfWeek": now.strftime("%A")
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
                        "notes": apt['notes'] or "",
                        "service_type": apt['service_type'],
                        "sms": apt['sms'],
                        "email": apt['email']
                    })
                except: continue
            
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

@app.post("/api/clients", response_model=ClientResponse)
def create_client(client: ClientBase):
    conn = get_db()
    try:
        c = conn.cursor()
        
        # 1. Prepare profile JSON
        profile = {
            "birthDate": client.birthDate,
            "birthTime": client.birthTime,
            "birthPlace": client.birthPlace,
            "currentLocation": client.currentLocation,
            "photo": f"https://api.dicebear.com/9.x/glass/svg?seed={client.name.replace(' ', '')}"
        }
        
        # 2. Try to calculate chart if birth data is present
        chart_id = None
        if client.birthDate and client.birthTime and client.birthPlace:
            try:
                # Use workflow helper if available or do it manually
                # For now, we'll try to use workflow._get_chart_for_client with a mock dict
                # but it's easier to just calculate it directly if we import it.
                from .chart import calculate_chart_data
                from .db import save_chart
                
                bd_dt = datetime.strptime(client.birthDate, "%Y-%m-%d")
                dob_formatted = bd_dt.strftime("%d/%m/%Y")
                
                place_parts = client.birthPlace.split(",")
                city = place_parts[0].strip()
                country = place_parts[1].strip() if len(place_parts) > 1 else "Australia"
                
                chart = calculate_chart_data(client.name, dob_formatted, client.birthTime, city, country)
                chart_id = save_chart(chart)
                
                # Update profile with signs
                profile.update({
                    "natalSign": chart['ascendant']['sign'].lower(),
                    "solarSign": chart['planetary_positions']['Sun']['sign'].lower(),
                    "lunarSign": chart['planetary_positions']['Moon']['sign'].lower()
                })
            except Exception as e:
                print(f"[API] Chart calculation failed for new client: {e}")

        # 3. Insert into database
        c.execute('''
            INSERT INTO clients (name, email, phone, profile, chart_id)
            VALUES (?, ?, ?, ?, ?)
        ''', (client.name, client.email, client.phone, json.dumps(profile), chart_id))
        
        client_id = c.lastrowid
        conn.commit()
        
        # 4. Return the created client
        c.execute('SELECT * FROM clients WHERE id = ?', (client_id,))
        row = c.fetchone()
        return format_client_dict(dict(row))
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
        
        # 1. Fetch existing data
        c.execute('SELECT * FROM clients WHERE id = ?', (cid,))
        row = c.fetchone()
        if not row: raise HTTPException(status_code=404, detail="Client not found")
        
        existing_client = dict(row)
        profile = json.loads(existing_client['profile']) if existing_client.get('profile') else {}
        
        # 2. Update basic fields
        if update.name:
            c.execute('UPDATE clients SET name = ? WHERE id = ?', (update.name, cid))
        if update.email:
            c.execute('UPDATE clients SET email = ? WHERE id = ?', (update.email, cid))
        if update.phone:
            c.execute('UPDATE clients SET phone = ? WHERE id = ?', (update.phone, cid))
            
        # 3. Update profile JSON
        up_dict = update.dict(exclude_unset=True)
        # Remove fields already handled in top-level columns
        for k in ['name', 'email', 'phone']: up_dict.pop(k, None)
        profile.update(up_dict)
        
        # 4. Detect birth data changes and recalculate chart
        birth_changed = any(k in up_dict for k in ['birthDate', 'birthTime', 'birthPlace'])
        
        if birth_changed:
            name = update.name or existing_client['name']
            birth_date = profile.get('birthDate')
            birth_time = profile.get('birthTime')
            birth_place = profile.get('birthPlace')
            
            if birth_date and birth_time and birth_place:
                try:
                    from .chart import calculate_chart_data
                    from .db import save_chart
                    
                    bd_dt = datetime.strptime(birth_date, "%Y-%m-%d")
                    dob_formatted = bd_dt.strftime("%d/%m/%Y")
                    
                    place_parts = birth_place.split(",")
                    city = place_parts[0].strip()
                    country = place_parts[1].strip() if len(place_parts) > 1 else "Australia"
                    
                    chart = calculate_chart_data(name, dob_formatted, birth_time, city, country)
                    chart_id = save_chart(chart)
                    
                    # Update profile with new signs
                    profile.update({
                        "natalSign": chart['ascendant']['sign'].lower(),
                        "solarSign": chart['planetary_positions']['Sun']['sign'].lower(),
                        "lunarSign": chart['planetary_positions']['Moon']['sign'].lower()
                    })
                    
                    # Update chart_id in table
                    c.execute('UPDATE clients SET chart_id = ? WHERE id = ?', (chart_id, cid))
                except Exception as e:
                    print(f"[API] Chart recalculation failed during update: {e}")

        # 5. Save updated profile
        c.execute('UPDATE clients SET profile = ? WHERE id = ?', (json.dumps(profile), cid))

        recomputed = 0
        if birth_changed and profile.get('birthDate') and profile.get('birthTime') and profile.get('birthPlace'):
            try:
                from .chart import calculate_chart_data
                from .scheduler import find_event_date, calculate_send_date
                bd_dt = datetime.strptime(profile['birthDate'], "%Y-%m-%d")
                place_parts = (profile.get('birthPlace') or "").split(",")
                city = place_parts[0].strip()
                country = place_parts[1].strip() if len(place_parts) > 1 else "Australia"
                chart = calculate_chart_data(profile.get('name') or existing_client['name'],
                                             bd_dt.strftime("%d/%m/%Y"),
                                             profile['birthTime'], city, country)
                c.execute("SELECT id, planet, operator, target_type, target_value, house_offset, t_offset_value, t_offset_unit FROM message_queue WHERE client_id = ? AND status = 'queued'", (cid,))
                for m in c.fetchall():
                    md = dict(m)
                    if not md.get('planet') or not md.get('operator'):
                        continue
                    try:
                        ev = find_event_date(chart, {
                            'planet': md['planet'], 'operator': md['operator'],
                            'target_type': md['target_type'], 'target_value': md['target_value'],
                            'house_offset': md['house_offset'],
                        })
                        if not ev:
                            continue
                        send = calculate_send_date(ev, md['t_offset_value'] or 0, md['t_offset_unit'] or 'days')
                        c.execute("UPDATE message_queue SET event_date = ?, scheduled_for = ?, updated_at = ? WHERE id = ?",
                                  (ev.isoformat(), send.isoformat() if send else None, datetime.now().isoformat(), md['id']))
                        recomputed += 1
                    except Exception as e:
                        print(f"[API] recompute skipped msg {md['id']}: {e}")
            except Exception as e:
                print(f"[API] queued recompute failed: {e}")

        conn.commit()
        return {"status": "success", "recomputed": recomputed}
    finally:
        conn.close()


@app.get("/api/clients/{client_id}/comms-impact")
def comms_impact(client_id: str):
    """Counts of queued future comms (can recompute) vs past sent comms (can't undo)."""
    conn = get_db()
    try:
        cid = int(client_id)
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM message_queue WHERE client_id = ? AND status = 'queued' AND planet IS NOT NULL", (cid,))
        future = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM message_queue WHERE client_id = ? AND status IN ('sent','failed') AND planet IS NOT NULL", (cid,))
        past = c.fetchone()[0]
        return {"future": future, "past": past}
    finally:
        conn.close()


def _update_profile_field(cid: int, mutate):
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute('SELECT profile FROM clients WHERE id = ?', (cid,))
        row = c.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Client not found")
        profile = json.loads(row['profile']) if row['profile'] else {}
        mutate(profile)
        c.execute('UPDATE clients SET profile = ? WHERE id = ?', (json.dumps(profile), cid))
        conn.commit()
        return profile
    finally:
        conn.close()


@app.post("/api/clients/{client_id}/photo")
async def upload_client_photo(client_id: str, file: UploadFile = File(...)):
    cid = int(client_id)
    ext = os.path.splitext(file.filename or "")[1].lower() or ".jpg"
    if ext not in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
        raise HTTPException(status_code=400, detail=f"Unsupported image type: {ext}")
    client_dir = os.path.join(UPLOADS_DIR, "clients", str(cid))
    os.makedirs(client_dir, exist_ok=True)
    # Remove any prior profile.* to avoid stale extensions lingering
    for existing in os.listdir(client_dir):
        if existing.startswith("profile."):
            try: os.remove(os.path.join(client_dir, existing))
            except OSError: pass
    dest = os.path.join(client_dir, f"profile{ext}")
    with open(dest, "wb") as f:
        f.write(await file.read())
    url = f"/uploads/clients/{cid}/profile{ext}"
    _update_profile_field(cid, lambda p: p.__setitem__("photo", url))
    return {"photo": url}


@app.post("/api/clients/{client_id}/charts")
async def upload_client_chart(client_id: str, file: UploadFile = File(...)):
    cid = int(client_id)
    ext = os.path.splitext(file.filename or "")[1].lower() or ".jpg"
    allowed = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".pdf")
    if ext not in allowed:
        raise HTTPException(status_code=400, detail=f"Unsupported type: {ext}")
    charts_dir = os.path.join(UPLOADS_DIR, "clients", str(cid), "charts")
    os.makedirs(charts_dir, exist_ok=True)
    raw = await file.read()
    if ext == ".pdf":
        try:
            import fitz
            doc = fitz.open(stream=raw, filetype="pdf")
            page = doc.load_page(0)
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
            raw = pix.tobytes("jpeg", jpg_quality=80)
            ext = ".jpg"
            doc.close()
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"PDF rasterize failed: {e}")
    fname = f"{uuid.uuid4().hex}{ext}"
    dest = os.path.join(charts_dir, fname)
    with open(dest, "wb") as f:
        f.write(raw)
    url = f"/uploads/clients/{cid}/charts/{fname}"

    def _append(p):
        charts = list(p.get("charts") or [])
        charts.append(url)
        p["charts"] = charts
    profile = _update_profile_field(cid, _append)
    return {"charts": profile.get("charts", []), "added": url}


@app.delete("/api/clients/{client_id}/charts")
def delete_client_chart(client_id: str, body: Dict[str, str] = Body(...)):
    cid = int(client_id)
    url = body.get("url")
    if not url:
        raise HTTPException(status_code=400, detail="url required")

    def _remove(p):
        p["charts"] = [c for c in (p.get("charts") or []) if c != url]
    profile = _update_profile_field(cid, _remove)

    # Unlink the file (best effort; URL is /uploads/...)
    if url.startswith("/uploads/"):
        rel = url[len("/uploads/"):]
        abs_path = os.path.join(UPLOADS_DIR, rel)
        try: os.remove(abs_path)
        except OSError: pass
    return {"charts": profile.get("charts", [])}


@app.post("/api/bookings")
def create_booking(booking: BookingCreate):
    conn = get_db()
    try:
        c = conn.cursor()
        dt_str = booking.datetime
        try:
            dt = parse_datetime(dt_str)
            dt_sql = dt.strftime("%Y-%m-%d %H:%M:%S")
        except:
            raise HTTPException(status_code=422, detail="Invalid date/time format")

        c.execute('INSERT INTO appointments (client_id, datetime, service_type, location, is_paid, notes, sms, email) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                  (int(booking.clientId), dt_sql, booking.serviceType, booking.location, 1 if booking.isPaid else 0, booking.notes, booking.sms, booking.email))
        apt_id = c.lastrowid
        
        status = 'paid' if booking.isPaid else 'pending'
        inv_id = f"SYN-{datetime.now().strftime('%y%m%d')}-{apt_id}"
        c.execute('INSERT INTO financials (client_id, appointment_id, amount, invoice_id, status) VALUES (?, ?, ?, ?, ?)',
                  (int(booking.clientId), apt_id, booking.amount, inv_id, status))
        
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
                apt = {"clientId": str(row['client_id']), "clientName": row['client_name'], "time": dt.strftime("%-I:%M%p").lower(), "color": colors.get(row['service_type'], "gray"), "serviceType": row['service_type'], "notes": row['notes'] or ""}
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

# --- Message Queue Endpoints ---

@app.post("/api/queue")
def enqueue_messages(request: QueueEnqueueRequest):
    """
    Enqueue messages for clients with astrological event configurations.
    For each (client, event) pair, calculates event date, send date, and creates queue entry.
    """
    try:
        results_by_client = {}
        all_message_ids = []
        
        # Process each client
        for client_id in request.clientIds:
            try:
                # Use workflow integration to enqueue for this client
                result = workflow.enqueue_for_client(
                    client_id=client_id,
                    events=[e.dict() for e in request.events],
                    metadata=request.metadata
                )
                results_by_client[client_id] = result
                all_message_ids.extend(result.get('messageIds', []))
            except Exception as e:
                results_by_client[client_id] = {
                    'status': 'error',
                    'clientId': client_id,
                    'error': str(e)
                }
        
        return {
            'status': 'success',
            'queuedCount': len(all_message_ids),
            'messageIds': all_message_ids,
            'byClient': results_by_client
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/queue/preview")
def preview_messages(request: QueueEnqueueRequest):
    """
    Generate previews of messages for clients without enqueuing them.
    Used for the "Review and Send" carousel in the frontend.
    """
    try:
        previews = []
        
        # Convert duration to days
        duration_days = request.durationValue or 365
        if request.durationUnit == 'months':
            duration_days *= 30
        elif request.durationUnit == 'years':
            duration_days *= 365

        # Process each client
        for client_id in request.clientIds:
            try:
                # Use workflow integration to get previews for this client
                client_previews = workflow.preview_for_client(
                    client_id=client_id,
                    events=[e.dict() for e in request.events],
                    metadata=request.metadata,
                    duration_days=duration_days
                )
                previews.extend(client_previews)
            except Exception as e:
                # Log error and continue with other clients
                print(f"[PREVIEW ERROR] Client {client_id}: {e}")
        
        return {
            'status': 'success',
            'previews': previews
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/queue")
def list_queue_messages(
    clientId: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0)
):
    """
    List queued messages with optional filtering.
    Returns messages ordered by priority, scheduled_for, created_at.
    Includes client name for display purposes.
    """
    try:
        messages = queue_module.list_messages(
            client_id=clientId,
            status=status,
            limit=limit,
            offset=offset
        )

        # Build a client name lookup
        conn = get_db()
        try:
            c = conn.cursor()
            client_ids = list({msg['client_id'] for msg in messages})
            client_names: Dict[int, str] = {}
            if client_ids:
                placeholders = ','.join('?' * len(client_ids))
                c.execute(f'SELECT id, name FROM clients WHERE id IN ({placeholders})', client_ids)
                for row in c.fetchall():
                    client_names[row['id']] = row['name']
        finally:
            conn.close()

        # Format for frontend
        result = []
        for msg in messages:
            result.append({
                'id': msg['id'],
                'clientId': msg['client_id'],
                'clientName': client_names.get(msg['client_id'], f'Client {msg["client_id"]}'),
                'subject': msg['subject'],
                'body': msg['body'],
                'status': msg['status'],
                'scheduledFor': msg['scheduled_for'],
                'template': msg['template_id'],
                'createdAt': msg['created_at'],
                'priority': msg['priority']
            })

        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/queue/{message_id}")
def get_message_detail(message_id: int):
    """
    Get full details of a queued message (for preview popup).
    """
    try:
        message = queue_module.get_message(message_id)
        if not message:
            raise HTTPException(status_code=404, detail="Message not found")
        
        return {
            'id': message['id'],
            'clientId': message['client_id'],
            'subject': message['subject'],
            'body': message['body'],
            'status': message['status'],
            'scheduledFor': message['scheduled_for'],
            'template': message['template_id'],
            'priority': message['priority'],
            'createdAt': message['created_at'],
            'metadata': {
                'planet': message['planet'],
                'operator': message['operator'],
                'targetType': message['target_type'],
                'target': message['target_value'],
                'houseOffset': message['house_offset'],
                'eventDate': message['event_date'],
                'jhoraTimestamp': message['jhora_timestamp']
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.patch("/api/queue/{message_id}")
def update_message(message_id: int, status: str = Body(..., embed=True)):
    """
    Update message status (sent, failed, cancelled, etc.).
    """
    try:
        success = queue_module.update_message_status(message_id, status)
        if not success:
            raise HTTPException(status_code=404, detail="Message not found")
        
        return {'status': 'success', 'messageId': message_id, 'newStatus': status}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/queue/reserve")
def reserve_batch(batch_size: int = Query(10, ge=1, le=100)):
    """
    Reserve next batch of queued messages for mail daemon.
    Atomically marks messages as 'reserved' and returns them.
    Returns: list of reserved messages with client info ready to send.
    """
    try:
        messages = queue_module.reserve_next_batch(batch_size)
        
        # Enhance with client email info
        result = []
        conn = get_db()
        try:
            c = conn.cursor()
            for msg in messages:
                c.execute('SELECT email FROM clients WHERE id = ?', (msg['client_id'],))
                row = c.fetchone()
                client_email = row['email'] if row else None
                
                result.append({
                    'messageId': msg['id'],
                    'clientId': msg['client_id'],
                    'subject': msg['subject'],
                    'body': msg['body'],
                    'clientEmail': client_email,
                    'scheduledFor': msg['scheduled_for'],
                    'priority': msg['priority'],
                    'metadata': msg.get('metadata', {})
                })
        finally:
            conn.close()
        
        return {
            'status': 'success',
            'reserved': len(result),
            'messages': result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.patch("/api/queue/{message_id}/cancel")
def cancel_message(message_id: int):
    """
    Cancel a queued message (set status to cancelled).
    """
    try:
        success = queue_module.cancel_message(message_id)
        if not success:
            raise HTTPException(status_code=404, detail="Message not found")
        
        return {'status': 'success', 'messageId': message_id, 'cancelled': True}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/templates")
def list_templates():
    """
    Fetch all available email templates.
    """
    try:
        templates = queue_module.list_templates()
        return [
            {
                'id': t['template_id'],
                'name': t['name'],
                'subject': t['subject'],
                'preview': t['body'][:100] + '...' if len(t['body']) > 100 else t['body']
            }
            for t in templates
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- Communication Provider Endpoints ---

@app.post("/api/comms/send-now")
def send_now(dry_run: bool = Query(False), batch_size: int = Query(10, ge=1, le=100)):
    """
    Trigger immediate queue processing.

    Args:
        dry_run: If True, simulate sending without real API calls
        batch_size: Number of messages to process

    Returns:
        Processing summary with counts
    """
    try:
        from .comms.processor import process_queue

        result = process_queue(
            db_path=DB_PATH,
            batch_size=batch_size,
            dry_run=dry_run
        )

        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/comms/status")
def get_comms_status():
    """
    Get queue statistics (pending/sent/failed counts).

    Returns:
        Statistics about the message queue
    """
    try:
        conn = get_db()
        try:
            c = conn.cursor()

            # Get counts by status
            c.execute("""
                SELECT status, COUNT(*) as count
                FROM message_queue
                GROUP BY status
            """)

            status_counts = {row['status']: row['count'] for row in c.fetchall()}

            # Get recent activity (last 24 hours)
            c.execute("""
                SELECT COUNT(*) as count
                FROM communication_logs
                WHERE created_at >= datetime('now', '-1 day')
            """)
            row = c.fetchone()
            recent_sends = row['count'] if row else 0

            # Get provider validation status
            from .comms.config import validate_all_providers
            providers = validate_all_providers(dry_run=False)

            return {
                'queue': {
                    'queued': status_counts.get('queued', 0),
                    'reserved': status_counts.get('reserved', 0),
                    'sent': status_counts.get('sent', 0),
                    'failed': status_counts.get('failed', 0),
                    'cancelled': status_counts.get('cancelled', 0),
                    'total': sum(status_counts.values())
                },
                'activity': {
                    'last_24h': recent_sends
                },
                'providers': providers
            }
        finally:
            conn.close()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/comms/test-send")
def test_send(
    channel: str = Body(...),
    recipient: str = Body(...),
    subject: str = Body("Test Message"),
    body: str = Body("This is a test message from Sandhi."),
    dry_run: bool = Body(True)
):
    """
    Send a single test message (email or SMS) without queuing.

    Args:
        channel: 'email' or 'sms'
        recipient: Email address or phone number
        subject: Message subject (email only)
        body: Message body
        dry_run: If True, simulate without real send (default: True)

    Returns:
        Send result
    """
    try:
        from .comms.config import get_email_provider, get_sms_provider
        from .comms.base import EmailMessage, SMSMessage

        if channel == 'email':
            provider = get_email_provider(dry_run=dry_run)
            message = EmailMessage(
                to_email=recipient,
                to_name="Test Recipient",
                subject=subject,
                html_body=body,
                text_body=body
            )
            result = provider.send(message)

        elif channel == 'sms':
            provider = get_sms_provider(dry_run=dry_run)
            message = SMSMessage(
                to_phone=recipient,
                body=body[:160]  # Limit to single SMS
            )
            result = provider.send(message)

        else:
            raise HTTPException(status_code=400, detail=f"Invalid channel: {channel}")

        return {
            'success': result.success,
            'channel': channel,
            'recipient': recipient,
            'provider': provider.__class__.__name__,
            'provider_id': result.provider_id,
            'status': result.status,
            'dry_run': dry_run,
            'metadata': result.metadata
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/comms/logs")
def get_communication_logs(
    message_id: Optional[int] = Query(None),
    channel: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500)
):
    """
    Fetch communication logs with optional filtering.

    Args:
        message_id: Filter by specific message ID
        channel: Filter by channel ('email' or 'sms')
        status: Filter by status ('sent', 'failed', etc.)
        limit: Maximum number of records to return

    Returns:
        List of communication log entries
    """
    try:
        conn = get_db()
        try:
            c = conn.cursor()

            query = "SELECT * FROM communication_logs WHERE 1=1"
            params = []

            if message_id is not None:
                query += " AND message_id = ?"
                params.append(message_id)

            if channel:
                query += " AND channel = ?"
                params.append(channel)

            if status:
                query += " AND status = ?"
                params.append(status)

            query += " ORDER BY created_at DESC LIMIT ?"
            params.append(limit)

            c.execute(query, params)
            rows = c.fetchall()

            logs = []
            for row in rows:
                log = dict(row)
                if log.get('metadata'):
                    try:
                        log['metadata'] = json.loads(log['metadata'])
                    except:
                        log['metadata'] = {}
                logs.append(log)

            return logs
        finally:
            conn.close()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- Settings Endpoints ---

# Keys that can be read/written via the settings API.
# Values are stored in environment variables (runtime) and can be persisted to .env.
# Sensitive values are redacted in GET responses.
_SETTINGS_KEYS = {
    # SMS Gateway for Android
    "SMSGATE_HOST": {"label": "Phone IP / hostname", "sensitive": False},
    "SMSGATE_PORT": {"label": "Gateway port", "sensitive": False},
    "SMSGATE_LOGIN": {"label": "Gateway username", "sensitive": False},
    "SMSGATE_PASSWORD": {"label": "Gateway password", "sensitive": True},
    "SMSGATE_FROM": {"label": "From phone number", "sensitive": False},
    # Provider selection
    "SMS_PROVIDER": {"label": "SMS provider", "sensitive": False},
    "EMAIL_PROVIDER": {"label": "Email provider", "sensitive": False},
    # Resend
    "RESEND_API_KEY":    {"label": "Resend API key", "sensitive": True},
    "RESEND_FROM_EMAIL": {"label": "From email address", "sensitive": False},
    "RESEND_FROM_NAME":  {"label": "From display name", "sensitive": False},
    # Twilio
    "TWILIO_ACCOUNT_SID": {"label": "Twilio Account SID", "sensitive": True},
    "TWILIO_AUTH_TOKEN":  {"label": "Twilio Auth Token", "sensitive": True},
    "TWILIO_FROM_NUMBER": {"label": "Twilio From Number", "sensitive": False},
}


@app.get("/api/settings")
def get_settings():
    """
    Return current settings values (from environment).
    Sensitive values are redacted to a boolean 'set' flag.
    Also includes live SMSGate connectivity status.
    """
    result = {}
    for key, meta in _SETTINGS_KEYS.items():
        val = os.getenv(key, "")
        if meta["sensitive"]:
            result[key] = {"label": meta["label"], "set": bool(val), "sensitive": True}
        else:
            result[key] = {"label": meta["label"], "value": val, "sensitive": False}

    # Live SMSGate ping
    try:
        from .comms.sms.smsgate import SMSGateProvider
        provider = SMSGateProvider()
        ping = provider.ping()
    except Exception as e:
        ping = {"connected": False, "reason": str(e)}

    result["_smsgate_status"] = ping
    return result


@app.patch("/api/settings")
def update_settings(updates: Dict[str, str] = Body(...)):
    """
    Update one or more settings at runtime (sets env vars for current process).
    Also writes the values back to the .env file for persistence across restarts.

    Only keys in _SETTINGS_KEYS are accepted.
    """
    rejected = [k for k in updates if k not in _SETTINGS_KEYS]
    if rejected:
        raise HTTPException(status_code=400, detail=f"Unknown setting keys: {rejected}")

    # Apply to running process
    for key, value in updates.items():
        os.environ[key] = value

    # Persist to .env file (best-effort — don't fail the request if file isn't writable)
    env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
    try:
        if os.path.exists(env_path):
            with open(env_path, 'r') as f:
                lines = f.readlines()

            updated_keys = set()
            new_lines = []
            for line in lines:
                matched = False
                for key, value in updates.items():
                    if line.startswith(f"{key}=") or line.startswith(f"# {key}="):
                        new_lines.append(f"{key}={value}\n")
                        updated_keys.add(key)
                        matched = True
                        break
                if not matched:
                    new_lines.append(line)

            # Append any keys not already in the file
            for key, value in updates.items():
                if key not in updated_keys:
                    new_lines.append(f"{key}={value}\n")

            with open(env_path, 'w') as f:
                f.writelines(new_lines)
    except Exception as e:
        print(f"[Settings] Could not persist to .env: {e}")

    return {"status": "updated", "keys": list(updates.keys())}


@app.get("/api/settings/smsgate/ping")
def smsgate_ping():
    """
    Live connectivity check against the SMS Gateway for Android.
    Used by the Settings UI to show connection status in real time.
    """
    try:
        from .comms.sms.smsgate import SMSGateProvider
        provider = SMSGateProvider()
        return provider.ping()
    except Exception as e:
        return {"connected": False, "reason": str(e)}


@app.get("/api/settings/smsgate/qr")
def smsgate_qr():
    """
    Generate a QR code containing the SMSGate connection info.
    The QR encodes a JSON payload that the Sandhi mobile pairing flow can read
    to auto-configure the gateway URL and credentials.

    The QR is returned as a base64-encoded PNG data URI.
    """
    try:
        import qrcode
        import io
        import base64

        host = os.getenv("SMSGATE_HOST", "")
        port = os.getenv("SMSGATE_PORT", "8080")
        login = os.getenv("SMSGATE_LOGIN", "")
        password = os.getenv("SMSGATE_PASSWORD", "")

        payload = json.dumps({
            "host": host,
            "port": int(port),
            "login": login,
            "password": password,
        })

        qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=2)
        qr.add_data(payload)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        b64 = base64.b64encode(buf.getvalue()).decode()

        return {"data_uri": f"data:image/png;base64,{b64}"}

    except ImportError:
        raise HTTPException(
            status_code=501,
            detail="qrcode library not installed. Run: pip install qrcode[pil]"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)