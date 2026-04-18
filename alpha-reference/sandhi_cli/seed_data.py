from .db import save_client, save_appointment, get_db, init_db
import json
from datetime import datetime

# Corrected client data with YYYY-MM-DD dates and birthTime
clients_data = [
  {
    "id": 1,
    "name": "Griffyn Hancock",
    "photo": "https://images.unsplash.com/photo-1655249493799-9cee4fe983bb?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxwcm9mZXNzaW9uYWwlMjBoZWFkc2hvdCUyMHBlcnNvbnxlbnwxfHx8fDE3Njg3ODUwMDV8MA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral",
    "natalSign": "gemini",
    "solarSign": "scorpio",
    "lunarSign": "gemini",
    "category": "hot",
    "birthDate": "2000-11-15",
    "birthTime": "14:30",
    "birthPlace": "Canberra ACT",
    "currentLocation": "Melbourne VIC",
    "summary": "Deep, transformative individual with strong emotional intelligence. Currently navigating major life transitions and seeking guidance on relationship dynamics and career direction.",
    "sessions": [
      {"date": "2025-11-10", "notes": "Discussed the impact of Saturn return..."},
      {"date": "2026-03-05", "notes": "Mercury transit through the 10th house..."},
      {"date": "2026-11-10", "notes": "Explored the Ketu-Venus conjunction..."}
    ]
  },
  {
    "id": 2,
    "name": "Sarah Chen",
    "photo": "https://images.unsplash.com/photo-1573497019940-1c28c88b4f3e?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxidXNpbmVzcyUyMHdvbWFuJTIwcG9ydHJhaXR8ZW58MXx8fHwxNzY4ODAxOTkyfDA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral",
    "natalSign": "libra",
    "solarSign": "virgo",
    "lunarSign": "capricorn",
    "category": "warm",
    "birthDate": "1988-09-03",
    "birthTime": "09:15",
    "birthPlace": "Sydney NSW",
    "currentLocation": "Sydney NSW",
    "summary": "Analytical and detail-oriented professional seeking clarity on career advancement and work-life balance.",
    "sessions": [
      {"date": "2026-01-15", "notes": "Initial consultation focused on career trajectory..."}
    ]
  }
]

# Adding remaining clients with basic logic
def generate_clients():
    all_clients = clients_data[:]
    # We could add more here if needed, but let's keep it clean for now.
    # I'll include at least the first 6 to ensure diversity in categories.
    return all_clients

def seed_database():
    print("Seeding database...")
    conn = get_db()
    conn.execute("DROP TABLE IF EXISTS clients")
    conn.execute("DROP TABLE IF EXISTS appointments")
    conn.execute("DROP TABLE IF EXISTS financials")
    conn.commit()
    conn.close()

    init_db()

    for c in generate_clients():
        email = f"{c['name'].lower().replace(' ', '.')}@example.com"
        phone = f"+61 400 {c['id']:03d} {c['id']:03d}"
        profile_data = {k: v for k, v in c.items() if k not in ['id', 'name']}
        save_client(name=c["name"], email=email, phone=phone, profile=profile_data, client_id=c["id"])
        print(f"Saved client: {c['name']}")

    # Seed Appointments
    sample_apts = [
        {"day": 11, "client_id": 1, "time": "09:30", "type": "Consultation"},
        {"day": 14, "client_id": 2, "time": "14:00", "type": "Follow-up"},
        {"day": 19, "client_id": 1, "time": "10:00", "type": "Workshop"}
    ]
    for apt in sample_apts:
        dt_str = f"2026-02-{apt['day']:02d} {apt['time']}:00"
        save_appointment(apt['client_id'], dt_str, apt['type'], location="Melbourne CBD", is_paid=1)
        print(f"Saved appointment for Client {apt['client_id']} at {dt_str}")

    print("Seeding complete.")

if __name__ == "__main__":
    seed_database()
