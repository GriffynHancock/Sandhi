import swisseph as swe
from geopy.geocoders import Nominatim
from timezonefinder import TimezoneFinder
from datetime import datetime
import zoneinfo
import pytz
import os
import sys
from .config import CONFIG

# Standard Vedic/Jyotish planet mappings
PLANETS = {
    "Sun": swe.SUN,
    "Moon": swe.MOON,
    "Mercury": swe.MERCURY,
    "Venus": swe.VENUS,
    "Mars": swe.MARS,
    "Jupiter": swe.JUPITER,
    "Saturn": swe.SATURN,
    "Rahu": swe.TRUE_NODE,
    "Ketu": None, 
    "Uranus": swe.URANUS,
    "Neptune": swe.NEPTUNE,
    "Pluto": swe.PLUTO
}

SIGNS = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", 
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
]

def verbose_print(msg):
    if CONFIG.get("verbosity") == "debug":
        print(f"[DEBUG] {msg}")

def get_sign_name(longitude):
    return SIGNS[int(longitude / 30) % 12]

def get_house_number(asc_sign_index, planet_sign_index):
    """
    Implements Vedic Whole Sign house logic.
    House 1 is the sign containing the Ascendant.
    """
    return (planet_sign_index - asc_sign_index) % 12 + 1

def dms(deg):
    """Formats decimal degrees to Degree-Minute-Second string."""
    d = int(deg)
    m = int((deg - d) * 60)
    s = int(((deg - d) * 60 - m) * 60)
    return f"{d}°{m}'{s}\""

def calculate_chart_data(name, dob_str, time_str, city, country):
    """
    Main engine for natal chart calculation. 
    Converts local time to UTC, finds coordinates, and queries Swiss Ephemeris.
    """
    verbose_print(f"--- Calculating Chart for {name} ---")

    # Geocoding via OSM/Nominatim
    geolocator = Nominatim(user_agent="sandhi_cli_v1")
    location = geolocator.geocode(f"{city}, {country}", timeout=10)
    if not location:
        raise ValueError(f"Could not geocode location: {city}, {country}")
    
    lat, lng = location.latitude, location.longitude
    verbose_print(f"Geocoded: Lat={lat}, Lng={lng}")

    # Timezone lookup and UTC conversion
    tf = TimezoneFinder()
    tz_name = tf.timezone_at(lng=lng, lat=lat)
    if not tz_name:
        raise ValueError("Could not determine timezone")

    try:
        local_tz = zoneinfo.ZoneInfo(tz_name)
    except Exception:
        local_tz = pytz.timezone(tz_name)

    local_dt = datetime.strptime(f"{dob_str} {time_str}", "%d/%m/%Y %H:%M")
    local_dt = local_dt.replace(tzinfo=local_tz)
    utc_dt = local_dt.astimezone(zoneinfo.ZoneInfo("UTC"))
    
    jd = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, 
                    utc_dt.hour + utc_dt.minute/60.0 + utc_dt.second/3600.0)

    # Swiss Ephemeris Initialization
    ephe_path = os.path.abspath(CONFIG.get("ephemeris_path", "./ephe"))
    if not os.path.exists(ephe_path):
        os.makedirs(ephe_path, exist_ok=True)
        
    # Ensure binary ephemeris files are present
    files = os.listdir(ephe_path)
    if not (any(f.startswith("sepl") for f in files) and any(f.startswith("semo") for f in files)):
        raise RuntimeError("Missing Swiss Ephemeris (.se1) files in /ephe directory.")

    swe.set_ephe_path(ephe_path)

    # Enforce Sidereal/Lahiri settings for JHora parity
    if CONFIG.get("zodiac") == "sidereal":
        if CONFIG.get("ayanamsa") == "lahiri":
            swe.set_sid_mode(swe.SIDM_LAHIRI)
    
    ayanamsa = swe.get_ayanamsa_ut(jd)
    
    # Calculate Ascendant
    flags = swe.FLG_SWIEPH | swe.FLG_SPEED
    if CONFIG.get("zodiac") == "sidereal":
        flags |= swe.FLG_SIDEREAL

    cusps, ascmc = swe.houses_ex(jd, lat, lng, b'P', flags)
    asc_deg = ascmc[0]
    asc_sign_index = int(asc_deg / 30)
    
    chart_data = {
        "metadata": {
            "name": name,
            "datetime_utc": utc_dt.isoformat(),
            "dob_str": dob_str, # Add for caching lookup
            "time_str": time_str, # Add for caching lookup
            "location": {"city": city, "country": country, "lat": lat, "lng": lng},
            "ayanamsa": ayanamsa,
            "julian_day": jd,
            "config": CONFIG
        },
        "ascendant": {
            "longitude": asc_deg,
            "sign": get_sign_name(asc_deg),
            "sign_id": asc_sign_index
        },
        "planetary_positions": {}
    }

    # Calculate all planets in the frame
    for p_name, p_code in PLANETS.items():
        if p_name == "Ketu":
            # Ketu is geometrically opposite Rahu
            rahu_long = chart_data["planetary_positions"]["Rahu"]["longitude"]
            p_long = (rahu_long + 180.0) % 360.0
            is_retro = chart_data["planetary_positions"]["Rahu"]["retrograde"]
            p_speed = 0
        else:
            res, flg = swe.calc_ut(jd, p_code, flags)
            p_long, p_speed = res[0], res[3]
            is_retro = p_speed < 0
        
        p_sign_index = int(p_long / 30)
        house = get_house_number(asc_sign_index, p_sign_index)
        
        chart_data["planetary_positions"][p_name] = {
            "longitude": p_long,
            "sign": get_sign_name(p_long),
            "sign_id": p_sign_index,
            "house": house,
            "retrograde": is_retro,
            "speed": p_speed
        }
        
    return chart_data