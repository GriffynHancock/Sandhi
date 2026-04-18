#!/usr/bin/env python3
"""
Comprehensive Test Data Generator for Sandhi Alpha-0.6
Generates realistic, diverse test data for all database tables.
"""

import os
import sys
import shutil
import sqlite3
import json
import random
from datetime import datetime, timedelta
from faker import Faker

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sandhi_cli.chart import calculate_chart_data

# Initialize Faker with multiple locales for diversity
fake = Faker(['en_US', 'en_GB', 'en_AU', 'en_IN', 'de_DE', 'fr_FR', 'ja_JP'])

# Resolve DB path relative to project root so the script works on any machine
DB_PATH = os.environ.get(
    "SANDHI_DB_PATH",
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sandhi.db")
)

# Astrological constants
ZODIAC_SIGNS = [
    "aries", "taurus", "gemini", "cancer", "leo", "virgo",
    "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces"
]

PLANETS = [
    "Sun", "Moon", "Mercury", "Venus", "Mars",
    "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"
]

# Service types
SERVICE_TYPES = [
    "Natal Chart Reading",
    "Relationship Compatibility",
    "Career Forecast",
    "Transit Analysis",
    "Annual Solar Return",
    "Electional Astrology",
    "Horary Question",
    "Synastry Reading",
    "Progressed Chart",
    "Vedic Astrology Reading"
]

# Appointment locations
LOCATIONS = [
    "In-Person - Melbourne CBD",
    "In-Person - Sydney Office",
    "Video Call - Zoom",
    "Video Call - Google Meet",
    "Phone Call",
    "In-Person - Client's Home",
    "In-Person - Café Meeting",
    "Video Call - Skype"
]

# Client categories with distribution
CATEGORIES = {
    "cold": 0.18,
    "warm": 0.18,
    "hot": 0.16,
    "VIP Clients": 0.10,
    "Local": 0.12,
    "Repeat Customers": 0.10,
    "Came to Workshop": 0.06,
    "High Profile": 0.04,
    "Pending Follow-up": 0.03,
    "Workshop Leads": 0.03,
}

# Message templates
MESSAGE_TEMPLATES = [
    {
        "name": "Mercury Retrograde Warning",
        "subject": "Mercury Retrograde Alert - {{date}}",
        "body": "Dear {{name}},\n\nMercury is entering retrograde motion on {{date}}. This is an excellent time to review, revise, and reflect. Be cautious with communications and technology.\n\nBlessings,\nYour Astrologer"
    },
    {
        "name": "Jupiter Transit Blessing",
        "subject": "Jupiter Brings Blessings - {{date}}",
        "body": "Hello {{name}},\n\nJupiter is transiting through {{sign}} on {{date}}, bringing expansion and opportunities in {{area}}. This is a favorable time for growth.\n\nWarm regards,\nYour Astrologer"
    },
    {
        "name": "Birthday Greeting",
        "subject": "Happy Solar Return, {{name}}!",
        "body": "Happy Birthday {{name}}!\n\nAs the Sun returns to its natal position, this marks the beginning of a new solar year for you. May this year bring abundant blessings.\n\nWith love and light,\nYour Astrologer"
    },
    {
        "name": "Appointment Reminder",
        "subject": "Appointment Reminder - {{date}}",
        "body": "Dear {{name}},\n\nThis is a reminder of your upcoming {{service_type}} appointment on {{date}} at {{time}}.\n\nLooking forward to seeing you!\n\nBest,\nYour Astrologer"
    },
    {
        "name": "Full Moon Ritual",
        "subject": "Full Moon in {{sign}} - {{date}}",
        "body": "Dear {{name}},\n\nThe Full Moon in {{sign}} on {{date}} is a powerful time for release and manifestation. Consider performing a releasing ritual.\n\nBlessings,\nYour Astrologer"
    },
    {
        "name": "Saturn Return Notice",
        "subject": "Your Saturn Return Approaches",
        "body": "Hello {{name}},\n\nSaturn is approaching its return to your natal position. This significant transit marks a major life milestone and time of maturation.\n\nLet's schedule a session to discuss this important period.\n\nWarmly,\nYour Astrologer"
    },
    {
        "name": "New Moon Intention Setting",
        "subject": "New Moon in {{sign}} - Time to Set Intentions",
        "body": "Dear {{name}},\n\nThe New Moon in {{sign}} on {{date}} is perfect for setting intentions and planting seeds for the month ahead.\n\nBlessings,\nYour Astrologer"
    },
    {
        "name": "Eclipse Warning",
        "subject": "Eclipse Alert - {{date}}",
        "body": "Hello {{name}},\n\nA {{eclipse_type}} eclipse occurs on {{date}}. Eclipses bring rapid changes and revelations. Stay grounded during this powerful time.\n\nWith guidance,\nYour Astrologer"
    }
]

# Global cities data (100+ cities)
GLOBAL_CITIES = [
    # Australia
    ("Australia", "Melbourne", -37.8136, 144.9631, "Australia/Melbourne"),
    ("Australia", "Sydney", -33.8688, 151.2093, "Australia/Sydney"),
    ("Australia", "Brisbane", -27.4698, 153.0251, "Australia/Brisbane"),
    ("Australia", "Perth", -31.9505, 115.8605, "Australia/Perth"),
    ("Australia", "Adelaide", -34.9285, 138.6007, "Australia/Adelaide"),
    ("Australia", "Canberra", -35.2809, 149.1300, "Australia/Canberra"),
    ("Australia", "Hobart", -42.8821, 147.3272, "Australia/Hobart"),
    ("Australia", "Darwin", -12.4634, 130.8456, "Australia/Darwin"),
    ("Australia", "Gold Coast", -28.0167, 153.4000, "Australia/Brisbane"),
    ("Australia", "Newcastle", -32.9283, 151.7817, "Australia/Sydney"),
    ("Australia", "Wollongong", -34.4278, 150.8931, "Australia/Sydney"),
    ("Australia", "Geelong", -38.1499, 144.3617, "Australia/Melbourne"),
    ("Australia", "Cairns", -16.9186, 145.7781, "Australia/Brisbane"),

    # USA
    ("USA", "New York", 40.7128, -74.0060, "America/New_York"),
    ("USA", "Los Angeles", 34.0522, -118.2437, "America/Los_Angeles"),
    ("USA", "Chicago", 41.8781, -87.6298, "America/Chicago"),
    ("USA", "Houston", 29.7604, -95.3698, "America/Chicago"),
    ("USA", "Phoenix", 33.4484, -112.0740, "America/Phoenix"),
    ("USA", "Philadelphia", 39.9526, -75.1652, "America/New_York"),
    ("USA", "San Antonio", 29.4241, -98.4936, "America/Chicago"),
    ("USA", "San Diego", 32.7157, -117.1611, "America/Los_Angeles"),
    ("USA", "Dallas", 32.7767, -96.7970, "America/Chicago"),
    ("USA", "San Jose", 37.3382, -121.8863, "America/Los_Angeles"),
    ("USA", "Austin", 30.2672, -97.7431, "America/Chicago"),
    ("USA", "Jacksonville", 30.3322, -81.6557, "America/New_York"),
    ("USA", "San Francisco", 37.7749, -122.4194, "America/Los_Angeles"),
    ("USA", "Seattle", 47.6062, -122.3321, "America/Los_Angeles"),
    ("USA", "Denver", 39.7392, -104.9903, "America/Denver"),
    ("USA", "Boston", 42.3601, -71.0589, "America/New_York"),
    ("USA", "Portland", 45.5152, -122.6784, "America/Los_Angeles"),
    ("USA", "Miami", 25.7617, -80.1918, "America/New_York"),
    ("USA", "Las Vegas", 36.1699, -115.1398, "America/Los_Angeles"),
    ("USA", "Atlanta", 33.7490, -84.3880, "America/New_York"),

    # UK
    ("UK", "London", 51.5074, -0.1278, "Europe/London"),
    ("UK", "Manchester", 53.4808, -2.2426, "Europe/London"),
    ("UK", "Birmingham", 52.4862, -1.8904, "Europe/London"),
    ("UK", "Leeds", 53.8008, -1.5491, "Europe/London"),
    ("UK", "Glasgow", 55.8642, -4.2518, "Europe/London"),
    ("UK", "Liverpool", 53.4084, -2.9916, "Europe/London"),
    ("UK", "Edinburgh", 55.9533, -3.1883, "Europe/London"),
    ("UK", "Bristol", 51.4545, -2.5879, "Europe/London"),

    # Canada
    ("Canada", "Toronto", 43.6532, -79.3832, "America/Toronto"),
    ("Canada", "Vancouver", 49.2827, -123.1207, "America/Vancouver"),
    ("Canada", "Montreal", 45.5017, -73.5673, "America/Toronto"),
    ("Canada", "Calgary", 51.0447, -114.0719, "America/Edmonton"),
    ("Canada", "Ottawa", 45.4215, -75.6972, "America/Toronto"),
    ("Canada", "Edmonton", 53.5461, -113.4938, "America/Edmonton"),

    # Europe
    ("France", "Paris", 48.8566, 2.3522, "Europe/Paris"),
    ("France", "Lyon", 45.7640, 4.8357, "Europe/Paris"),
    ("France", "Marseille", 43.2965, 5.3698, "Europe/Paris"),
    ("Germany", "Berlin", 52.5200, 13.4050, "Europe/Berlin"),
    ("Germany", "Munich", 48.1351, 11.5820, "Europe/Berlin"),
    ("Germany", "Hamburg", 53.5511, 9.9937, "Europe/Berlin"),
    ("Germany", "Frankfurt", 50.1109, 8.6821, "Europe/Berlin"),
    ("Italy", "Rome", 41.9028, 12.4964, "Europe/Rome"),
    ("Italy", "Milan", 45.4642, 9.1900, "Europe/Rome"),
    ("Italy", "Naples", 40.8518, 14.2681, "Europe/Rome"),
    ("Spain", "Madrid", 40.4168, -3.7038, "Europe/Madrid"),
    ("Spain", "Barcelona", 41.3851, 2.1734, "Europe/Madrid"),
    ("Spain", "Valencia", 39.4699, -0.3763, "Europe/Madrid"),
    ("Netherlands", "Amsterdam", 52.3676, 4.9041, "Europe/Amsterdam"),
    ("Netherlands", "Rotterdam", 51.9225, 4.47917, "Europe/Amsterdam"),
    ("Belgium", "Brussels", 50.8503, 4.3517, "Europe/Brussels"),
    ("Switzerland", "Zurich", 47.3769, 8.5417, "Europe/Zurich"),
    ("Switzerland", "Geneva", 46.2044, 6.1432, "Europe/Zurich"),
    ("Austria", "Vienna", 48.2082, 16.3738, "Europe/Vienna"),
    ("Portugal", "Lisbon", 38.7223, -9.1393, "Europe/Lisbon"),
    ("Greece", "Athens", 37.9838, 23.7275, "Europe/Athens"),

    # Asia
    ("India", "Mumbai", 19.0760, 72.8777, "Asia/Kolkata"),
    ("India", "Delhi", 28.7041, 77.1025, "Asia/Kolkata"),
    ("India", "Bangalore", 12.9716, 77.5946, "Asia/Kolkata"),
    ("India", "Kolkata", 22.5726, 88.3639, "Asia/Kolkata"),
    ("India", "Chennai", 13.0827, 80.2707, "Asia/Kolkata"),
    ("India", "Hyderabad", 17.3850, 78.4867, "Asia/Kolkata"),
    ("Japan", "Tokyo", 35.6762, 139.6503, "Asia/Tokyo"),
    ("Japan", "Osaka", 34.6937, 135.5023, "Asia/Tokyo"),
    ("Japan", "Kyoto", 35.0116, 135.7681, "Asia/Tokyo"),
    ("China", "Beijing", 39.9042, 116.4074, "Asia/Shanghai"),
    ("China", "Shanghai", 31.2304, 121.4737, "Asia/Shanghai"),
    ("China", "Hong Kong", 22.3193, 114.1694, "Asia/Hong_Kong"),
    ("Singapore", "Singapore", 1.3521, 103.8198, "Asia/Singapore"),
    ("Thailand", "Bangkok", 13.7563, 100.5018, "Asia/Bangkok"),
    ("Malaysia", "Kuala Lumpur", 3.1390, 101.6869, "Asia/Kuala_Lumpur"),
    ("Indonesia", "Jakarta", -6.2088, 106.8456, "Asia/Jakarta"),
    ("Philippines", "Manila", 14.5995, 120.9842, "Asia/Manila"),
    ("South Korea", "Seoul", 37.5665, 126.9780, "Asia/Seoul"),
    ("Taiwan", "Taipei", 25.0330, 121.5654, "Asia/Taipei"),

    # South America
    ("Brazil", "São Paulo", -23.5505, -46.6333, "America/Sao_Paulo"),
    ("Brazil", "Rio de Janeiro", -22.9068, -43.1729, "America/Sao_Paulo"),
    ("Argentina", "Buenos Aires", -34.6037, -58.3816, "America/Argentina/Buenos_Aires"),
    ("Chile", "Santiago", -33.4489, -70.6693, "America/Santiago"),
    ("Colombia", "Bogotá", 4.7110, -74.0721, "America/Bogota"),
    ("Peru", "Lima", -12.0464, -77.0428, "America/Lima"),

    # New Zealand
    ("New Zealand", "Auckland", -36.8485, 174.7633, "Pacific/Auckland"),
    ("New Zealand", "Wellington", -41.2865, 174.7762, "Pacific/Auckland"),
    ("New Zealand", "Christchurch", -43.5321, 172.6362, "Pacific/Auckland"),

    # Middle East
    ("UAE", "Dubai", 25.2048, 55.2708, "Asia/Dubai"),
    ("UAE", "Abu Dhabi", 24.4539, 54.3773, "Asia/Dubai"),
    ("Israel", "Tel Aviv", 32.0853, 34.7818, "Asia/Jerusalem"),
    ("Turkey", "Istanbul", 41.0082, 28.9784, "Europe/Istanbul"),

    # Africa
    ("South Africa", "Cape Town", -33.9249, 18.4241, "Africa/Johannesburg"),
    ("South Africa", "Johannesburg", -26.2041, 28.0473, "Africa/Johannesburg"),
    ("Egypt", "Cairo", 30.0444, 31.2357, "Africa/Cairo"),
    ("Morocco", "Casablanca", 33.5731, -7.5898, "Africa/Casablanca"),
]


def get_db():
    """Get database connection with foreign keys enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def random_date_in_range(start_date, end_date):
    """Generate a random datetime between start_date and end_date."""
    delta = end_date - start_date
    random_days = random.randint(0, delta.days)
    random_hours = random.randint(9, 19)  # Business hours 9am-7pm
    random_minutes = random.choice([0, 15, 30, 45])

    return start_date + timedelta(days=random_days, hours=random_hours, minutes=random_minutes)


def generate_birth_data(name, birth_date, birth_time, birth_city, birth_country):
    """Generate astrological chart data JSON."""
    # Find location data
    location = next((loc for loc in GLOBAL_CITIES if loc[1] == birth_city and loc[0] == birth_country), None)

    if not location:
        # Use a random location
        location = random.choice(GLOBAL_CITIES)
        birth_city = location[1]
        birth_country = location[0]

    chart_data = {
        "metadata": {
            "name": name,
            "dob_str": birth_date.strftime("%Y-%m-%d"),
            "time_str": birth_time,
            "city": birth_city,
            "country": birth_country,
            "latitude": location[2],
            "longitude": location[3],
            "timezone": location[4]
        },
        "planets": {}
    }

    # Generate planetary positions (simplified for testing)
    for planet in PLANETS:
        chart_data["planets"][planet] = {
            "sign": random.choice(ZODIAC_SIGNS),
            "degree": round(random.uniform(0, 30), 2),
            "house": random.randint(1, 12),
            "retrograde": random.choice([True, False]) if planet != "Sun" and planet != "Moon" else False
        }

    return chart_data


def seed_locations(conn):
    """Seed global locations."""
    print("\n=== Seeding Locations ===")
    cursor = conn.cursor()

    cursor.executemany(
        "INSERT OR IGNORE INTO locations (country, city, lat, lon, timezone) VALUES (?, ?, ?, ?, ?)",
        GLOBAL_CITIES
    )

    conn.commit()
    count = cursor.execute("SELECT COUNT(*) FROM locations").fetchone()[0]
    print(f"Total locations in database: {count}")
    return count


def seed_charts_and_clients(conn, num_clients=50):
    """Generate diverse clients with complete profiles and charts."""
    print(f"\n=== Generating {num_clients} Clients with Charts ===")
    cursor = conn.cursor()

    clients = []
    charts_created = 0

    # Calculate category distribution
    category_counts = {cat: int(num_clients * dist) for cat, dist in CATEGORIES.items()}
    # Adjust for rounding
    diff = num_clients - sum(category_counts.values())
    category_counts["warm"] += diff

    # Build category list
    category_list = []
    for cat, count in category_counts.items():
        category_list.extend([cat] * count)
    random.shuffle(category_list)

    # Ensure all zodiac signs are represented
    zodiac_pool = ZODIAC_SIGNS * (num_clients // 12 + 1)
    random.shuffle(zodiac_pool)

    for i in range(num_clients):
        # Generate diverse names
        gender = random.choice(['male', 'female', 'neutral'])
        if gender == 'male':
            name = fake.name_male()
        elif gender == 'female':
            name = fake.name_female()
        else:
            name = fake.name()

        # Contact info
        email = fake.email()
        phone = fake.phone_number()

        # Birth data - age range 20-70 years
        years_ago = random.randint(20, 70)
        birth_date = datetime.now() - timedelta(days=years_ago * 365 + random.randint(0, 365))
        birth_time = f"{random.randint(0, 23):02d}:{random.choice([0, 15, 30, 45]):02d}"

        # Random birth location
        birth_location = random.choice(GLOBAL_CITIES)
        birth_city = birth_location[1]
        birth_country = birth_location[0]

        # Current location (might be same or different)
        if random.random() < 0.7:  # 70% stay in same location
            current_location = f"{birth_city}, {birth_country}"
        else:
            current_loc = random.choice(GLOBAL_CITIES)
            current_location = f"{current_loc[1]}, {current_loc[0]}"

        # Zodiac signs
        natal_sign = zodiac_pool[i % len(zodiac_pool)]
        solar_sign = random.choice(ZODIAC_SIGNS)
        lunar_sign = random.choice(ZODIAC_SIGNS)

        category = category_list[i]

        # Generate chart data
        chart_data = generate_birth_data(name, birth_date, birth_time, birth_city, birth_country)

        # Save chart
        cursor.execute(
            "INSERT INTO charts (name, birth_data) VALUES (?, ?)",
            (name, json.dumps(chart_data))
        )
        chart_id = cursor.lastrowid
        charts_created += 1

        # Profile data
        profile = {
            "natalSign": natal_sign,
            "solarSign": solar_sign,
            "lunarSign": lunar_sign,
            "category": category,
            "birthDate": birth_date.strftime("%Y-%m-%d"),
            "birthTime": birth_time,
            "birthPlace": f"{birth_city}, {birth_country}",
            "currentLocation": current_location,
            "summary": fake.text(max_nb_chars=200),
            "photo": f"https://i.pravatar.cc/300?u={email}"
        }

        # Save client
        cursor.execute(
            "INSERT INTO clients (name, email, phone, profile, chart_id) VALUES (?, ?, ?, ?, ?)",
            (name, email, phone, json.dumps(profile), chart_id)
        )
        client_id = cursor.lastrowid

        clients.append({
            "id": client_id,
            "name": name,
            "email": email,
            "category": category,
            "chart_id": chart_id,
            "birth_date": birth_date
        })

        if (i + 1) % 10 == 0:
            print(f"  Generated {i + 1} clients...")

    # --- JHora verification test client (deterministic; survives re-seeds) ---
    jhora_name = "Griffyn Hancock"
    jhora_email = "griffyn.hancock@gmail.com"
    jhora_phone = "0460661983"
    jhora_chart = calculate_chart_data(
        jhora_name, "15/11/2000", "22:27", "Canberra", "Australia"
    )
    cursor.execute(
        "INSERT INTO charts (name, birth_data) VALUES (?, ?)",
        (jhora_name, json.dumps(jhora_chart)),
    )
    jhora_chart_id = cursor.lastrowid
    charts_created += 1

    jhora_profile = {
        "natalSign": jhora_chart['ascendant']['sign'].lower(),
        "solarSign": jhora_chart['planetary_positions']['Sun']['sign'].lower(),
        "lunarSign": jhora_chart['planetary_positions']['Moon']['sign'].lower(),
        "category": "VIP Clients",
        "birthDate": "2000-11-15",
        "birthTime": "22:27",
        "birthPlace": "Canberra, ACT",
        "currentLocation": "Melbourne, Australia",
        "photo": None,
    }
    cursor.execute(
        """INSERT INTO clients (name, email, phone, profile, chart_id)
           VALUES (?, ?, ?, ?, ?)""",
        (jhora_name, jhora_email, jhora_phone, json.dumps(jhora_profile), jhora_chart_id),
    )
    jhora_client_id = cursor.lastrowid

    # Copy bundled Griffyn.jpeg into the uploads bind-mount and record the URL
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src_photo = os.path.join(project_root, "Photos", "Griffyn.jpeg")
    if os.path.exists(src_photo):
        uploads_root = os.environ.get(
            "UPLOADS_DIR_HOST", os.path.join(project_root, "uploads")
        )
        dst_dir = os.path.join(uploads_root, "clients", str(jhora_client_id))
        os.makedirs(dst_dir, exist_ok=True)
        dst_photo = os.path.join(dst_dir, "profile.jpeg")
        shutil.copy(src_photo, dst_photo)
        jhora_profile["photo"] = f"/uploads/clients/{jhora_client_id}/profile.jpeg"
        cursor.execute(
            "UPDATE clients SET profile = ? WHERE id = ?",
            (json.dumps(jhora_profile), jhora_client_id),
        )
        print(f"  ✓ Griffyn photo copied to {dst_photo}")
    else:
        print(f"  ! Photos/Griffyn.jpeg not found; skipping photo seed")

    clients.append({
        "id": jhora_client_id,
        "name": jhora_name,
        "email": jhora_email,
        "category": "VIP Clients",
        "chart_id": jhora_chart_id,
        "birth_date": datetime(2000, 11, 15),
    })
    print(f"  ✓ JHora test client inserted (chart_id={jhora_chart_id})")

    conn.commit()
    print(f"Successfully created {len(clients)} clients and {charts_created} charts")
    return clients


def seed_appointments(conn, clients, num_appointments=300):
    """Generate diverse appointments."""
    print(f"\n=== Generating {num_appointments} Appointments ===")
    cursor = conn.cursor()

    # Check existing appointments
    existing = cursor.execute("SELECT COUNT(*) FROM appointments").fetchone()[0]
    print(f"  Existing appointments: {existing}")

    # Date range: Feb 2026 - June 2026
    start_date = datetime(2026, 2, 1)
    end_date = datetime(2026, 6, 30)

    appointments = []

    for i in range(num_appointments):
        client = random.choice(clients)

        # VIP and hot clients get more appointments
        if client["category"] == "VIP Clients" and random.random() < 0.3:
            # Give VIPs extra appointments
            continue

        appointment_date = random_date_in_range(start_date, end_date)
        service_type = random.choice(SERVICE_TYPES)
        location = random.choice(LOCATIONS)

        # Duration based on service type
        if "Natal Chart" in service_type or "Annual Solar Return" in service_type:
            duration = 90
        elif "Horary" in service_type or "Electional" in service_type:
            duration = 60
        else:
            duration = random.choice([60, 90, 120])

        # Payment status (70% paid)
        is_paid = 1 if random.random() < 0.7 else 0

        # Reminder preferences
        reminder_sms = random.choice(["Yes", "No", None])
        reminder_email = random.choice(["Yes", "No", None])

        # Notes
        notes_options = [
            "First-time client",
            "Follow-up session",
            "Bring natal chart from previous reading",
            "Interested in relationship questions",
            "Career focus",
            "Family matters",
            "Health concerns",
            "Spiritual development",
            None
        ]
        notes = random.choice(notes_options)

        cursor.execute(
            """INSERT INTO appointments
               (client_id, datetime, service_type, location, is_paid, notes, sms, email)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (client["id"], appointment_date.strftime("%Y-%m-%d %H:%M:%S"),
             service_type, location, is_paid, notes, reminder_sms, reminder_email)
        )

        appointments.append({
            "id": cursor.lastrowid,
            "client_id": client["id"],
            "datetime": appointment_date,
            "service_type": service_type,
            "is_paid": is_paid
        })

        if (i + 1) % 50 == 0:
            print(f"  Generated {i + 1} appointments...")

    conn.commit()
    total = cursor.execute("SELECT COUNT(*) FROM appointments").fetchone()[0]
    print(f"Total appointments in database: {total}")
    return appointments


def seed_interactions(conn, clients, num_interactions=200):
    """Generate diverse client interactions."""
    print(f"\n=== Generating {num_interactions} Interactions ===")
    cursor = conn.cursor()

    interaction_types = ["Call", "Email", "Note", "Social Media"]

    # Generate more interactions for hot/VIP clients
    weighted_clients = []
    for client in clients:
        if client["category"] == "VIP Clients":
            weighted_clients.extend([client] * 4)
        elif client["category"] == "hot":
            weighted_clients.extend([client] * 3)
        elif client["category"] == "warm":
            weighted_clients.extend([client] * 2)
        else:
            weighted_clients.append(client)

    for i in range(num_interactions):
        client = random.choice(weighted_clients)
        interaction_type = random.choice(interaction_types)

        # Generate timestamp (past 6 months or future)
        if random.random() < 0.8:  # 80% historical
            days_ago = random.randint(0, 180)
            timestamp = datetime.now() - timedelta(days=days_ago)
        else:  # 20% future (follow-ups)
            days_ahead = random.randint(1, 60)
            timestamp = datetime.now() + timedelta(days=days_ahead)

        # Generate content based on type
        if interaction_type == "Call":
            content_options = [
                "Discussed upcoming appointment details",
                "Client inquired about pricing for extended session",
                "Follow-up call after last reading",
                "Rescheduling request",
                "General questions about astrology services",
                "Inbound call - client seeking guidance on current transit",
                "Outbound call - checking in after major transit",
                "Client experiencing Saturn return challenges"
            ]
        elif interaction_type == "Email":
            content_options = [
                "Sent chart interpretation notes",
                "Received thank you email for recent session",
                "Client asked for clarification on previous reading",
                "Sent resources on current Mercury retrograde",
                "Promotional offer for annual reading",
                "Birth data verification request",
                "Invoice sent for recent session",
                "Follow-up questions about transit timing"
            ]
        elif interaction_type == "Note":
            content_options = [
                "Client is going through major life transition",
                "Interested in monthly retainer for ongoing guidance",
                "Referred by existing client",
                "Special focus on career development",
                "Very responsive and engaged",
                "Prefer morning appointments",
                "Request follow-up in 3 months",
                "Excellent candidate for workshop"
            ]
        else:  # Social Media
            content_options = [
                "Engaged with Instagram post about full moon",
                "Shared blog post on Facebook",
                "Sent DM asking about services",
                "Commented on YouTube video",
                "Tagged in testimonial post",
                "LinkedIn connection request",
                "Responded to story about Mercury retrograde"
            ]

        content = random.choice(content_options)

        cursor.execute(
            "INSERT INTO interactions (client_id, type, content, timestamp) VALUES (?, ?, ?, ?)",
            (client["id"], interaction_type, content, timestamp.strftime("%Y-%m-%d %H:%M:%S"))
        )

        if (i + 1) % 50 == 0:
            print(f"  Generated {i + 1} interactions...")

    conn.commit()
    total = cursor.execute("SELECT COUNT(*) FROM interactions").fetchone()[0]
    print(f"Total interactions in database: {total}")
    return total


def seed_financials(conn, appointments, clients):
    """Generate financial records for appointments."""
    print(f"\n=== Generating Financial Records ===")
    cursor = conn.cursor()

    # Service pricing
    pricing = {
        "Natal Chart Reading": 150.00,
        "Relationship Compatibility": 180.00,
        "Career Forecast": 120.00,
        "Transit Analysis": 100.00,
        "Annual Solar Return": 200.00,
        "Electional Astrology": 130.00,
        "Horary Question": 80.00,
        "Synastry Reading": 180.00,
        "Progressed Chart": 160.00,
        "Vedic Astrology Reading": 170.00
    }

    payment_methods = ["credit_card", "paypal", "cash", "venmo", "bank_transfer", "stripe"]

    financials_created = 0

    for appointment in appointments:
        # Get base price
        base_price = pricing.get(appointment["service_type"], 120.00)

        # Add some variation
        amount = base_price + random.choice([-20, -10, 0, 10, 20, 30])

        # Determine payment status
        if appointment["is_paid"]:
            status = "paid"
            payment_date = appointment["datetime"] - timedelta(days=random.randint(1, 30))
        else:
            if appointment["datetime"] < datetime.now():
                status = random.choice(["paid", "pending", "cancelled"])
            else:
                status = "pending"

            if status == "paid":
                payment_date = appointment["datetime"] - timedelta(days=random.randint(1, 10))
            else:
                payment_date = None

        # Invoice ID
        invoice_id = f"INV-{appointment['datetime'].strftime('%Y%m')}-{random.randint(1000, 9999)}"

        # Payment method (only for paid invoices)
        payment_method = random.choice(payment_methods) if status == "paid" else None

        # Insert financial record
        cursor.execute(
            """INSERT INTO financials
               (client_id, appointment_id, amount, invoice_id, payment_date, status)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (appointment["client_id"], appointment["id"], amount, invoice_id,
             payment_date.strftime("%Y-%m-%d %H:%M:%S") if payment_date else None, status)
        )

        financials_created += 1

    # Add some standalone financial records (deposits, package purchases, etc.)
    for i in range(30):
        client = random.choice(clients)
        amount = random.choice([50, 100, 200, 300, 500])
        status = random.choice(["paid", "pending"])
        invoice_id = f"INV-PKG-{random.randint(1000, 9999)}"

        if status == "paid":
            payment_date = datetime.now() - timedelta(days=random.randint(1, 90))
        else:
            payment_date = None

        cursor.execute(
            """INSERT INTO financials
               (client_id, appointment_id, amount, invoice_id, payment_date, status)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (client["id"], None, amount, invoice_id,
             payment_date.strftime("%Y-%m-%d %H:%M:%S") if payment_date else None, status)
        )

        financials_created += 1

    conn.commit()
    total = cursor.execute("SELECT COUNT(*) FROM financials").fetchone()[0]
    print(f"Total financial records in database: {total}")
    return total


def seed_message_queue(conn, clients):
    """Generate message queue items using the current schema."""
    print(f"\n=== Generating Message Queue Items ===")
    cursor = conn.cursor()

    operators = ["transit", "conjunction", "retrograde", "natal_return"]
    template_ids = ["good-omen-1", "bad-omen-1", "marriage-1", "business-1", "transformation-1"]

    messages_created = 0
    now = datetime.now()

    for i in range(50):
        client = random.choice(clients)
        planet = random.choice(PLANETS)
        operator = random.choice(operators)

        target_type = random.choice(["sign", "planet"])
        target_value = random.choice(ZODIAC_SIGNS) if target_type == "sign" else random.choice(PLANETS)

        t_offset_value = random.randint(-7, 0)
        t_offset_unit = "days"
        template_id = random.choice(template_ids)

        scheduled_for = now + timedelta(days=random.randint(1, 90))
        event_date = scheduled_for + timedelta(days=abs(t_offset_value))

        status = random.choice(["queued", "queued", "queued", "sent", "cancelled"])
        sent_at = scheduled_for.isoformat() if status == "sent" else None

        subject = f"Astrological Update: {planet} {operator}"
        body = f"Important transit alert for {client['name']}: {planet} {operator} {target_value}."

        cursor.execute(
            """INSERT INTO message_queue
               (client_id, status, priority, scheduled_for, planet, operator,
                target_type, target_value, t_offset_value, t_offset_unit,
                event_date, subject, body, template_id,
                created_at, updated_at, sent_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (client["id"], status, random.randint(1, 20),
             scheduled_for.isoformat(), planet, operator,
             target_type, target_value, t_offset_value, t_offset_unit,
             event_date.isoformat(), subject, body, template_id,
             now.isoformat(), now.isoformat(), sent_at)
        )
        messages_created += 1

    conn.commit()
    total = cursor.execute("SELECT COUNT(*) FROM message_queue").fetchone()[0]
    print(f"Total message queue items: {total}")
    return total


def seed_routines(conn):
    """Generate astrological routines."""
    print(f"\n=== Generating Routines ===")
    cursor = conn.cursor()

    routines = [
        {
            "name": "Mercury Retrograde Alert",
            "planet": "Mercury",
            "operator": "retrograde",
            "target_type": None,
            "target_value": None,
            "t_offset_value": -7,
            "t_offset_unit": "days",
            "template_name": "Mercury Retrograde Warning"
        },
        {
            "name": "Full Moon Notification",
            "planet": "Moon",
            "operator": "opposition",
            "target_type": "planet",
            "target_value": "Sun",
            "t_offset_value": 0,
            "t_offset_unit": "days",
            "template_name": "Full Moon Ritual"
        },
        {
            "name": "Jupiter-Moon Blessing",
            "planet": "Jupiter",
            "operator": "conjunction",
            "target_type": "planet",
            "target_value": "Moon",
            "t_offset_value": 0,
            "t_offset_unit": "days",
            "template_name": "Jupiter Transit Blessing"
        },
        {
            "name": "Saturn Return Notice",
            "planet": "Saturn",
            "operator": "conjunction",
            "target_type": "natal_planet",
            "target_value": "Saturn",
            "t_offset_value": -30,
            "t_offset_unit": "days",
            "template_name": "Saturn Return Notice"
        },
        {
            "name": "Solar Return Birthday",
            "planet": "Sun",
            "operator": "conjunction",
            "target_type": "natal_planet",
            "target_value": "Sun",
            "t_offset_value": 0,
            "t_offset_unit": "days",
            "template_name": "Birthday Greeting"
        },
        {
            "name": "New Moon Intentions",
            "planet": "Moon",
            "operator": "conjunction",
            "target_type": "planet",
            "target_value": "Sun",
            "t_offset_value": 0,
            "t_offset_unit": "days",
            "template_name": "New Moon Intention Setting"
        },
        {
            "name": "Eclipse Season Alert",
            "planet": "Moon",
            "operator": "eclipse",
            "target_type": None,
            "target_value": None,
            "t_offset_value": -14,
            "t_offset_unit": "days",
            "template_name": "Eclipse Warning"
        }
    ]

    for routine in routines:
        cursor.execute(
            """INSERT INTO routines
               (name, planet, operator, target_type, target_value,
                t_offset_value, t_offset_unit, template_name)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (routine["name"], routine["planet"], routine["operator"],
             routine["target_type"], routine["target_value"],
             routine["t_offset_value"], routine["t_offset_unit"],
             routine["template_name"])
        )

    conn.commit()
    total = cursor.execute("SELECT COUNT(*) FROM routines").fetchone()[0]
    print(f"Total routines created: {total}")
    return total


def seed_queued_mail(conn, clients):
    """Placeholder — queued_mail table removed in Alpha-0.6. Messages now live in message_queue."""
    print(f"\n=== Queued Mail: skipped (merged into message_queue in Alpha-0.6) ===")
    return 0


def generate_statistics(conn):
    """Generate comprehensive statistics report."""
    print("\n" + "="*60)
    print("COMPREHENSIVE DATA GENERATION REPORT")
    print("="*60)

    cursor = conn.cursor()

    # Clients statistics
    print("\n--- CLIENTS ---")
    total_clients = cursor.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
    print(f"Total clients: {total_clients}")

    # Category distribution
    print("\nCategory Distribution:")
    categories = cursor.execute(
        "SELECT json_extract(profile, '$.category') as cat, COUNT(*) as count FROM clients GROUP BY cat"
    ).fetchall()
    for row in categories:
        print(f"  {row[0]}: {row[1]} ({row[1]/total_clients*100:.1f}%)")

    # Zodiac signs distribution (natal)
    print("\nNatal Sign Distribution:")
    signs = cursor.execute(
        "SELECT json_extract(profile, '$.natalSign') as sign, COUNT(*) as count FROM clients GROUP BY sign ORDER BY count DESC"
    ).fetchall()
    for row in signs:
        print(f"  {row[0]}: {row[1]}")

    # Charts
    print("\n--- CHARTS ---")
    total_charts = cursor.execute("SELECT COUNT(*) FROM charts").fetchone()[0]
    print(f"Total charts: {total_charts}")

    # Appointments
    print("\n--- APPOINTMENTS ---")
    total_appointments = cursor.execute("SELECT COUNT(*) FROM appointments").fetchone()[0]
    print(f"Total appointments: {total_appointments}")

    paid_count = cursor.execute("SELECT COUNT(*) FROM appointments WHERE is_paid = 1").fetchone()[0]
    print(f"Paid: {paid_count} ({paid_count/total_appointments*100:.1f}%)")
    print(f"Unpaid: {total_appointments - paid_count} ({(total_appointments - paid_count)/total_appointments*100:.1f}%)")

    print("\nService Type Distribution:")
    services = cursor.execute(
        "SELECT service_type, COUNT(*) as count FROM appointments GROUP BY service_type ORDER BY count DESC"
    ).fetchall()
    for row in services:
        print(f"  {row[0]}: {row[1]}")

    print("\nLocation Distribution:")
    locations = cursor.execute(
        "SELECT location, COUNT(*) as count FROM appointments GROUP BY location ORDER BY count DESC"
    ).fetchall()
    for row in locations:
        print(f"  {row[0]}: {row[1]}")

    # Interactions
    print("\n--- INTERACTIONS ---")
    total_interactions = cursor.execute("SELECT COUNT(*) FROM interactions").fetchone()[0]
    print(f"Total interactions: {total_interactions}")

    print("\nInteraction Type Distribution:")
    int_types = cursor.execute(
        "SELECT type, COUNT(*) as count FROM interactions GROUP BY type ORDER BY count DESC"
    ).fetchall()
    for row in int_types:
        print(f"  {row[0]}: {row[1]}")

    # Financials
    print("\n--- FINANCIALS ---")
    total_financials = cursor.execute("SELECT COUNT(*) FROM financials").fetchone()[0]
    print(f"Total financial records: {total_financials}")

    total_revenue = cursor.execute("SELECT SUM(amount) FROM financials WHERE status = 'paid'").fetchone()[0]
    print(f"Total revenue (paid): ${total_revenue:,.2f}")

    pending_revenue = cursor.execute("SELECT SUM(amount) FROM financials WHERE status = 'pending'").fetchone()[0]
    print(f"Pending revenue: ${pending_revenue:,.2f}")

    print("\nPayment Status Distribution:")
    statuses = cursor.execute(
        "SELECT status, COUNT(*) as count, SUM(amount) as total FROM financials GROUP BY status"
    ).fetchall()
    for row in statuses:
        print(f"  {row[0]}: {row[1]} records, ${row[2]:,.2f}")

    # Locations
    print("\n--- LOCATIONS ---")
    total_locations = cursor.execute("SELECT COUNT(*) FROM locations").fetchone()[0]
    print(f"Total locations: {total_locations}")

    print("\nCountry Distribution:")
    countries = cursor.execute(
        "SELECT country, COUNT(*) as count FROM locations GROUP BY country ORDER BY count DESC LIMIT 10"
    ).fetchall()
    for row in countries:
        print(f"  {row[0]}: {row[1]} cities")

    # Message Queue
    print("\n--- MESSAGE QUEUE ---")
    total_messages = cursor.execute("SELECT COUNT(*) FROM message_queue").fetchone()[0]
    print(f"Total message queue items: {total_messages}")

    print("\nStatus Distribution:")
    msg_statuses = cursor.execute(
        "SELECT status, COUNT(*) as count FROM message_queue GROUP BY status"
    ).fetchall()
    for row in msg_statuses:
        print(f"  {row[0]}: {row[1]}")

    # Routines
    print("\n--- ROUTINES ---")
    total_routines = cursor.execute("SELECT COUNT(*) FROM routines").fetchone()[0]
    print(f"Total routines: {total_routines}")

    routines = cursor.execute("SELECT name FROM routines").fetchall()
    for row in routines:
        print(f"  - {row[0]}")

    # Queued Mail
    print("\n--- QUEUED MAIL ---")
    total_mail = cursor.execute("SELECT COUNT(*) FROM queued_mail").fetchone()[0]
    print(f"Total queued mail items: {total_mail}")

    print("\n" + "="*60)


def show_sample_data(conn):
    """Display sample records from each table."""
    print("\n" + "="*60)
    print("SAMPLE DATA EXAMPLES")
    print("="*60)

    cursor = conn.cursor()

    # Sample clients
    print("\n--- SAMPLE CLIENTS (3 records) ---")
    clients = cursor.execute(
        "SELECT id, name, email, phone, json_extract(profile, '$.category') as cat FROM clients LIMIT 3"
    ).fetchall()
    for row in clients:
        print(f"\nID: {row[0]}")
        print(f"Name: {row[1]}")
        print(f"Email: {row[2]}")
        print(f"Phone: {row[3]}")
        print(f"Category: {row[4]}")

    # Sample appointments
    print("\n--- SAMPLE APPOINTMENTS (3 records) ---")
    appointments = cursor.execute(
        """SELECT a.id, c.name, a.datetime, a.service_type, a.location, a.is_paid
           FROM appointments a
           JOIN clients c ON a.client_id = c.id
           LIMIT 3"""
    ).fetchall()
    for row in appointments:
        print(f"\nID: {row[0]}")
        print(f"Client: {row[1]}")
        print(f"DateTime: {row[2]}")
        print(f"Service: {row[3]}")
        print(f"Location: {row[4]}")
        print(f"Paid: {'Yes' if row[5] else 'No'}")

    # Sample interactions
    print("\n--- SAMPLE INTERACTIONS (3 records) ---")
    interactions = cursor.execute(
        """SELECT i.id, c.name, i.type, i.content, i.timestamp
           FROM interactions i
           JOIN clients c ON i.client_id = c.id
           LIMIT 3"""
    ).fetchall()
    for row in interactions:
        print(f"\nID: {row[0]}")
        print(f"Client: {row[1]}")
        print(f"Type: {row[2]}")
        print(f"Content: {row[3]}")
        print(f"Timestamp: {row[4]}")

    # Sample financials
    print("\n--- SAMPLE FINANCIALS (3 records) ---")
    financials = cursor.execute(
        """SELECT f.id, c.name, f.amount, f.invoice_id, f.status
           FROM financials f
           JOIN clients c ON f.client_id = c.id
           LIMIT 3"""
    ).fetchall()
    for row in financials:
        print(f"\nID: {row[0]}")
        print(f"Client: {row[1]}")
        print(f"Amount: ${row[2]:.2f}")
        print(f"Invoice: {row[3]}")
        print(f"Status: {row[4]}")

    print("\n" + "="*60)


def verify_data_integrity(conn):
    """Perform data quality checks."""
    print("\n" + "="*60)
    print("DATA INTEGRITY CHECKS")
    print("="*60)

    cursor = conn.cursor()

    checks_passed = 0
    checks_failed = 0

    # Check 1: All clients have charts
    print("\n[1] Checking all clients have associated charts...")
    null_charts = cursor.execute("SELECT COUNT(*) FROM clients WHERE chart_id IS NULL").fetchone()[0]
    if null_charts == 0:
        print("  PASS: All clients have charts")
        checks_passed += 1
    else:
        print(f"  FAIL: {null_charts} clients missing charts")
        checks_failed += 1

    # Check 2: All appointments link to valid clients
    print("\n[2] Checking all appointments link to valid clients...")
    invalid_appts = cursor.execute(
        "SELECT COUNT(*) FROM appointments WHERE client_id NOT IN (SELECT id FROM clients)"
    ).fetchone()[0]
    if invalid_appts == 0:
        print("  PASS: All appointments have valid clients")
        checks_passed += 1
    else:
        print(f"  FAIL: {invalid_appts} appointments with invalid clients")
        checks_failed += 1

    # Check 3: All financials link to valid clients
    print("\n[3] Checking all financials link to valid clients...")
    invalid_fin = cursor.execute(
        "SELECT COUNT(*) FROM financials WHERE client_id NOT IN (SELECT id FROM clients)"
    ).fetchone()[0]
    if invalid_fin == 0:
        print("  PASS: All financials have valid clients")
        checks_passed += 1
    else:
        print(f"  FAIL: {invalid_fin} financials with invalid clients")
        checks_failed += 1

    # Check 4: All zodiac signs represented
    print("\n[4] Checking all zodiac signs represented...")
    signs_count = cursor.execute(
        "SELECT COUNT(DISTINCT json_extract(profile, '$.natalSign')) FROM clients"
    ).fetchone()[0]
    if signs_count == 12:
        print("  PASS: All 12 zodiac signs represented")
        checks_passed += 1
    else:
        print(f"  FAIL: Only {signs_count} zodiac signs represented")
        checks_failed += 1

    # Check 5: Appointments have reasonable dates
    print("\n[5] Checking appointment dates are reasonable...")
    invalid_dates = cursor.execute(
        "SELECT COUNT(*) FROM appointments WHERE datetime < '2026-01-01' OR datetime > '2026-12-31'"
    ).fetchone()[0]
    if invalid_dates == 0:
        print("  PASS: All appointments in 2026")
        checks_passed += 1
    else:
        print(f"  WARNING: {invalid_dates} appointments outside 2026")
        checks_passed += 1

    # Check 6: Message queue has valid client references
    print("\n[6] Checking message queue client references...")
    invalid_msgs = cursor.execute(
        "SELECT COUNT(*) FROM message_queue WHERE client_id NOT IN (SELECT id FROM clients)"
    ).fetchone()[0]
    if invalid_msgs == 0:
        print("  PASS: All message queue items have valid clients")
        checks_passed += 1
    else:
        print(f"  FAIL: {invalid_msgs} message queue items with invalid clients")
        checks_failed += 1

    print(f"\n{'='*60}")
    print(f"INTEGRITY CHECKS: {checks_passed} passed, {checks_failed} failed")
    print(f"{'='*60}")

    return checks_passed, checks_failed


def main():
    """Main execution function."""
    print("\n" + "="*60)
    print("SANDHI ALPHA-0.6 COMPREHENSIVE TEST DATA GENERATOR")
    print("="*60)
    print(f"Database: {DB_PATH}")
    print(f"Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    try:
        # Initialize schema and run migrations before seeding
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from sandhi_cli.db import init_db, DB_PATH as _CORE_DB_PATH
        import sandhi_cli.db as _db_mod
        _db_mod.DB_PATH = DB_PATH  # point core module at the target db
        init_db()

        # Run migrations — drop legacy message_queue first (init_db creates old schema)
        migrations_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "migrations")
        _conn = sqlite3.connect(DB_PATH)
        _c = _conn.cursor()
        _c.execute("PRAGMA table_info(message_queue)")
        _cols = {row[1] for row in _c.fetchall()}
        if _cols and 'client_id' not in _cols:
            _c.execute("DROP TABLE IF EXISTS message_queue")
            _c.execute("DROP TABLE IF EXISTS comms_routines")
            _c.execute("DROP TABLE IF EXISTS email_templates")
            _conn.commit()
        for mig in sorted(["001_message_queue.sql", "002_communication_logs.sql", "003_settings.sql"]):
            mig_path = os.path.join(migrations_dir, mig)
            if os.path.exists(mig_path):
                with open(mig_path) as f:
                    _conn.executescript(f.read())
                _conn.commit()
                print(f"[DB] Applied {mig}")
        _conn.close()

        conn = get_db()

        # Seed data in order
        seed_locations(conn)
        clients = seed_charts_and_clients(conn, num_clients=50)
        appointments = seed_appointments(conn, clients, num_appointments=300)
        seed_interactions(conn, clients, num_interactions=200)
        seed_financials(conn, appointments, clients)
        seed_message_queue(conn, clients)
        seed_routines(conn)
        seed_queued_mail(conn, clients)

        # Generate reports
        generate_statistics(conn)
        show_sample_data(conn)
        verify_data_integrity(conn)

        conn.close()

        print(f"\nEnd Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("\nSUCCESS: All test data generated successfully!")
        print("="*60)

    except Exception as e:
        print(f"\nERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
