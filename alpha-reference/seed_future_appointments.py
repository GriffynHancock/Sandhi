#!/usr/bin/env python3
"""Seed future appointments for Feb-Mar 2026 testing"""

import sqlite3
from datetime import datetime, timedelta
import random

DB_PATH = "sandhi.db"

def seed_future_appointments():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Get client IDs
    c.execute("SELECT id FROM clients LIMIT 20")
    client_ids = [row[0] for row in c.fetchall()]
    
    if not client_ids:
        print("No clients found!")
        conn.close()
        return
    
    service_types = ["Consultation", "Follow-up", "Intro Session", "Workshop"]
    locations = ["Melbourne CBD", "Brunswick", "Fitzroy", "South Yarra", "Online"]
    
    # Clear existing future appointments
    c.execute("DELETE FROM appointments WHERE datetime >= ?", ("2026-02-01",))
    
    # Create appointments for Feb 10-28 and Mar 1-31
    appointment_count = 0
    for month in [2, 3]:
        # Feb has 28 days, Mar has 31
        max_day = 28 if month == 2 else 31
        # Start from Feb 10 (tomorrow in our test context)
        start_day = 10 if month == 2 else 1
        
        for day in range(start_day, max_day + 1):
            # Add 2-4 appointments per day
            num_apts = random.randint(2, 4)
            for _ in range(num_apts):
                hour = random.randint(9, 17)
                minute = random.choice([0, 15, 30, 45])
                client_id = random.choice(client_ids)
                service_type = random.choice(service_types)
                location = random.choice(locations)
                is_paid = random.choice([0, 1])
                
                datetime_str = f"2026-{month:02d}-{day:02d} {hour:02d}:{minute:02d}:00"
                notes = f"Test appointment - {service_type}"
                
                c.execute("""
                    INSERT INTO appointments (client_id, datetime, service_type, location, is_paid, notes)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (client_id, datetime_str, service_type, location, is_paid, notes))
                
                appointment_count += 1
    
    conn.commit()
    conn.close()
    
    print(f"✓ Seeded {appointment_count} future appointments for Feb-Mar 2026")

if __name__ == "__main__":
    seed_future_appointments()
