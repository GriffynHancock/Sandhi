import json
import sqlite3
import os
import sys
from datetime import datetime
import sandhi_cli.db as db # Import the db module

# Add current directory to path to allow importing from sandhi_cli
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from sandhi_cli.chart import calculate_chart_data
except ImportError as e:
    print(f"Warning: Could not import chart calculation module: {e}")
    calculate_chart_data = None

# Path configuration
DB_PATH = "sandhi.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def import_data(file_path):
    if not os.path.exists(file_path):
        print(f"Error: File {file_path} not found.")
        return

    with open(file_path, 'r') as f:
        try:
            data = json.loads(f.read())
        except Exception as e:
            print(f"Error parsing JSON: {e}")
            return

    if not isinstance(data, list):
        data = [data]

    conn = get_db()
    c = conn.cursor()

    print(f"Starting import of {len(data)} identities...")

    for entry in data:
        try:
            # Determine if chart needs to be calculated or retrieved from cache
            chart_id = None
            chart = None
            chart_signs = {}

            # Prepare birth data for caching check
            dob_formatted = ""
            city = ""
            country = ""

            # Check if sufficient birth data is present to calculate/cache a chart
            if entry.get("birthDate") and entry.get("birthTime") and entry.get("birthPlace"):
                try:
                    # Parse birth data
                    bd_parts = entry["birthDate"].split("-")
                    dob_formatted = f"{bd_parts[2]}/{bd_parts[1]}/{bd_parts[0]}"
                    
                    place_parts = entry["birthPlace"].split(",")
                    city = place_parts[0].strip()
                    country = place_parts[1].strip() if len(place_parts) > 1 else "Australia"

                    # Check for cached chart first using simplified lookup
                    cached_chart = db.get_chart_by_name_and_dob(entry["name"], dob_formatted)
                    if cached_chart:
                        print(f"  > Using cached chart for {entry['name']} (ID: {cached_chart['id']})...")
                        chart_id = cached_chart['id']
                        chart = json.loads(cached_chart['birth_data'])
                        chart_signs = {
                            "natalSign": chart['ascendant']['sign'].lower(),
                            "solarSign": chart['planetary_positions']['Sun']['sign'].lower(),
                            "lunarSign": chart['planetary_positions']['Moon']['sign'].lower()
                        }
                    elif calculate_chart_data:
                        print(f"  > Calculating chart for {entry['name']}...")
                        chart = calculate_chart_data(
                            entry["name"], 
                            dob_formatted, 
                            entry["birthTime"], 
                            city, 
                            country
                        )
                        chart_id = db.save_chart(chart)
                        chart_signs = {
                            "natalSign": chart['ascendant']['sign'].lower(),
                            "solarSign": chart['planetary_positions']['Sun']['sign'].lower(),
                            "lunarSign": chart['planetary_positions']['Moon']['sign'].lower()
                        }
                        print(f"    -> Asc: {chart_signs['natalSign']}, Sun: {chart_signs['solarSign']}, Moon: {chart_signs['lunarSign']}")
                except Exception as e:
                    print(f"    [!] Chart calculation/caching failed for {entry['name']}: {e}. Using defaults.")

            # Respect signs from JSON if provided, otherwise use calculated/default
            natal_sign = entry.get("natalSign", chart_signs.get("natalSign", "aries")).lower()
            solar_sign = entry.get("solarSign", chart_signs.get("solarSign", "aries")).lower()
            lunar_sign = entry.get("lunarSign", chart_signs.get("lunarSign", "aries")).lower()
            
            # 1. Prepare Profile JSON
            profile = {
                "photo": f"https://api.dicebear.com/9.x/glass/svg?seed={entry['name'].replace(' ', '')}",
                "birthDate": entry.get("birthDate"),
                "birthTime": entry.get("birthTime"),
                "birthPlace": entry.get("birthPlace"),
                "currentLocation": entry.get("currentLocation"),
                "natalSign": natal_sign,
                "solarSign": solar_sign,
                "lunarSign": lunar_sign,
                "category": entry.get("category", "warm"),
                "summary": entry.get("summary", ""),
                "sessions": [] # API will populate this from appointments table
            }

            # 2. Insert Client
            c.execute('''
                INSERT INTO clients (name, email, phone, profile, chart_id)
                VALUES (?, ?, ?, ?, ?)
            ''', (entry["name"], entry.get("email"), entry.get("phone"), json.dumps(profile), chart_id))
            
            client_id = c.lastrowid
            print(f"  [+] Created Identity: {entry['name']} (ID: {client_id})")

            # 3. Handle Appointments (flexible naming)
            all_appointments = entry.get("appointments", [])
            all_appointments.extend(entry.get("pastSessions", []))
            all_appointments.extend(entry.get("futureBookings", []))

            for book in all_appointments:
                dt_str = book.get("datetime") or book.get("date")
                if not dt_str: continue
                if len(dt_str) == 10: dt_str += " 12:00:00" # Default time if only date provided
                if len(dt_str) == 16: dt_str += ":00"

                c.execute('''
                    INSERT INTO appointments (client_id, datetime, service_type, location, is_paid, notes)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    client_id, 
                    dt_str, 
                    book.get("serviceType", "Consultation"), 
                    book.get("location", "Melbourne CBD"), 
                    1 if book.get("isPaid") else 0, 
                    book.get("notes", "")
                ))
                appointment_id = c.lastrowid

                # 4. Create Financial Record
                status = 'paid' if book.get("isPaid") else 'pending'
                inv_id = f"SYN-{datetime.now().strftime('%y%m%d')}-{appointment_id}"
                c.execute('''
                    INSERT INTO financials (client_id, appointment_id, amount, invoice_id, status)
                    VALUES (?, ?, ?, ?, ?)
                ''', (client_id, appointment_id, book.get("amount", 150.0), inv_id, status))

            # 5. Handle Interactions
            for interaction in entry.get("interactions", []):
                # Ensure timestamp is in correct format for SQLite if possible
                ts = interaction.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
                if len(ts) == 16: ts += ":00"
                
                c.execute('''
                    INSERT INTO interactions (client_id, type, content, timestamp)
                    VALUES (?, ?, ?, ?)
                ''', (
                    client_id,
                    interaction["type"],
                    interaction["content"],
                    ts
                ))

            conn.commit()
        except Exception as e:
            print(f"  [!] Failed to import {entry.get('name', 'Unknown')}: {e}")
            conn.rollback()

    conn.close()
    print("Import complete.")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 import_synthetic_data.py <path_to_txt_file>")
    else:
        import_data(sys.argv[1])
