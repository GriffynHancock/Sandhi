import swisseph as swe
from datetime import datetime, timedelta
import os
import sys

# Setup
swe.set_ephe_path(os.path.abspath("./ephe"))
swe.set_sid_mode(swe.SIDM_LAHIRI) # Vedic
flags = swe.FLG_SWIEPH | swe.FLG_SPEED | swe.FLG_SIDEREAL

PLANETS = {
    "Jupiter": swe.JUPITER,
}

def get_planet_pos(planet_id, dt):
    # Use NOON (12.0) explicitly if dt hour is 0
    # But wait, swe.julday uses hour as decimal.
    # If dt is 2026-04-23 00:00, hour is 0.
    # We want to match scheduler which uses 12.0 explicitly.
    hour = dt.hour + dt.minute/60.0
    # Force 12.0 to match scheduler
    hour = 12.0 
    
    jd = swe.julday(dt.year, dt.month, dt.day, hour)
    res, flg = swe.calc_ut(jd, planet_id, flags)
    return res[0], res[3] # longitude, speed

def get_sign_name(long):
    signs = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", 
             "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
    return signs[int(long / 30) % 12]

print("\n--- Jupiter-Moon Diff Apr 20-25, 2026 (NOON) ---")
curr = datetime(2026, 4, 20)
end = datetime(2026, 4, 26)

while curr < end:
    j_long, _ = get_planet_pos(swe.JUPITER, curr)
    m_long, _ = get_planet_pos(swe.MOON, curr)
    
    diff = abs(j_long - m_long)
    if diff > 180: diff = 360 - diff
    
    print(f"[{curr.date()}] J({j_long:.2f}) M({m_long:.2f}) Diff: {diff:.2f}")
    curr += timedelta(days=1)
