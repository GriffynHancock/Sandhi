from .db import get_db, init_db
import sqlite3

def seed_locations():
    cities = [
        ("Australia", "Melbourne", -37.8136, 144.9631, "Australia/Melbourne"),
        ("Australia", "Sydney", -33.8688, 151.2093, "Australia/Sydney"),
        ("Australia", "Canberra", -35.2809, 149.1300, "Australia/Canberra"),
        ("Australia", "Brisbane", -27.4698, 153.0251, "Australia/Brisbane"),
        ("Australia", "Perth", -31.9505, 115.8605, "Australia/Perth"),
        ("Australia", "Adelaide", -34.9285, 138.6007, "Australia/Adelaide"),
        ("Australia", "Hobart", -42.8821, 147.3272, "Australia/Hobart"),
        ("Australia", "Darwin", -12.4634, 130.8456, "Australia/Darwin"),
        ("Australia", "Gold Coast", -28.0167, 153.4000, "Australia/Brisbane"),
        ("Australia", "Newcastle", -32.9283, 151.7817, "Australia/Sydney"),
        ("Australia", "Wollongong", -34.4278, 150.8931, "Australia/Sydney"),
        ("Australia", "Geelong", -38.1499, 144.3617, "Australia/Melbourne"),
        ("Australia", "Townsville", -19.2590, 146.8169, "Australia/Brisbane"),
        ("Australia", "Cairns", -16.9186, 145.7781, "Australia/Brisbane"),
        ("Australia", "Toowoomba", -27.5598, 151.9507, "Australia/Brisbane"),
        ("Australia", "Ballarat", -37.5622, 143.8503, "Australia/Melbourne"),
        ("Australia", "Bendigo", -36.7570, 144.2794, "Australia/Melbourne"),
        ("Australia", "Albury", -36.0737, 146.9135, "Australia/Sydney"),
        ("Australia", "Launceston", -41.4332, 147.1441, "Australia/Hobart"),
        
        ("UK", "London", 51.5074, -0.1278, "Europe/London"),
        ("UK", "Manchester", 53.4808, -2.2426, "Europe/London"),
        ("USA", "New York", 40.7128, -74.0060, "America/New_York"),
        ("USA", "Los Angeles", 34.0522, -118.2437, "America/Los_Angeles"),
        ("USA", "Chicago", 41.8781, -87.6298, "America/Chicago"),
        ("USA", "San Francisco", 37.7749, -122.4194, "America/Los_Angeles"),
        ("India", "New Delhi", 28.6139, 77.2090, "Asia/Kolkata"),
        ("India", "Mumbai", 19.0760, 72.8777, "Asia/Kolkata"),
        ("Canada", "Toronto", 43.6532, -79.3832, "America/Toronto"),
        ("Canada", "Vancouver", 49.2827, -123.1207, "America/Vancouver"),
        ("France", "Paris", 48.8566, 2.3522, "Europe/Paris"),
        ("Germany", "Berlin", 52.5200, 13.4050, "Europe/Berlin"),
        ("Japan", "Tokyo", 35.6762, 139.6503, "Asia/Tokyo"),
        ("Singapore", "Singapore", 1.3521, 103.8198, "Asia/Singapore"),
        ("New Zealand", "Auckland", -36.8485, 174.7633, "Pacific/Auckland"),
        ("New Zealand", "Wellington", -41.2865, 174.7762, "Pacific/Auckland")
    ]
    
    conn = get_db()
    c = conn.cursor()
    c.executemany("INSERT OR IGNORE INTO locations (country, city, lat, lon, timezone) VALUES (?, ?, ?, ?, ?)", cities)
    conn.commit()
    print(f"Seeded {len(cities)} locations.")
    conn.close()

if __name__ == "__main__":
    seed_locations()
