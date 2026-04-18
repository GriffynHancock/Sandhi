import swisseph as swe
from datetime import datetime, timedelta
from .chart import PLANETS, SIGNS, get_sign_name, get_house_number
from .config import CONFIG

def _check_condition_at_time(dt, planet_code, planet_name, operator, target_type, target_value, house_offset, natal_positions, asc_sign_index, flags):
    """
    Helper function to check if an event condition is met at a specific datetime.
    """
    hour_decimal = dt.hour + dt.minute / 60.0 + dt.second / 3600.0
    jd = swe.julday(dt.year, dt.month, dt.day, hour_decimal)
    
    res, flg = swe.calc_ut(jd, planet_code, flags)
    p_long, p_speed = res[0], res[3]
    p_sign_index = int(p_long / 30)
    
    if operator == "transit":
        if target_type == "sign":
            if p_sign_index == SIGNS.index(target_value):
                return True
        elif target_type == "house":
            if get_house_number(asc_sign_index, p_sign_index) == int(target_value):
                return True
        elif target_type == "planet":
            natal_p_sign_index = natal_positions[target_value]['sign_id']
            natal_p_house = get_house_number(asc_sign_index, natal_p_sign_index)
            
            if house_offset:
                target_house_num = (natal_p_house + house_offset - 2) % 12 + 1
            else:
                target_house_num = natal_p_house
            
            if get_house_number(asc_sign_index, p_sign_index) == target_house_num:
                return True
                
    elif operator == "conjunction":
        if target_type == "planet":
            if p_sign_index == natal_positions[target_value]['sign_id']:
                return True
        elif target_type == "transit_planet":
             t_code = PLANETS[target_value]
             res_t, _ = swe.calc_ut(jd, t_code, flags)
             t_long = res_t[0]
             
             # Check for longitudinal conjunction (within 3 degree orb)
             diff = abs(p_long - t_long)
             if diff > 180: diff = 360 - diff
             
             if diff < 3.0:
                 return True
            
    elif operator == "retrograde":
        if p_speed < 0:
            return True
            
    elif operator == "natal_return":
        natal_long = natal_positions[planet_name]['longitude']
        diff = abs(p_long - natal_long)
        if diff > 180: diff = 360 - diff
        if diff < 1.0: 
            return True
        
    return False

def _refine_event_time(start_dt, end_dt, check_func):
    """
    Binary search to find the transition time within ~30 minutes.
    Assumes condition is False at start_dt and True at end_dt.
    """
    low = start_dt
    high = end_dt
    
    while (high - low).total_seconds() > 1800: # 30 mins
        mid = low + (high - low) / 2
        if check_func(mid):
            high = mid
        else:
            low = mid
            
    return high

def find_event_dates(chart_data, queue_data, duration_days=365, start_date=None):
    """
    Simulates time day-by-day (with sub-day steps) to find ALL occurrences of an astrological event.
    Returns a list of datetimes where the condition starts (ingress).
    """
    start_dt = start_date if start_date else datetime.now()
    dates_found = []
    
    planet_name = queue_data['planet']
    planet_code = PLANETS[planet_name]
    operator = queue_data['operator']
    target_type = queue_data['target_type']
    target_value = queue_data['target_value']
    house_offset = queue_data['house_offset']
    
    natal_positions = chart_data['planetary_positions']
    asc_sign_index = chart_data['ascendant']['sign_id']
    
    flags = swe.FLG_SWIEPH | swe.FLG_SPEED
    if CONFIG.get("zodiac") == "sidereal":
        flags |= swe.FLG_SIDEREAL

    import os
    swe.set_ephe_path(os.path.abspath(CONFIG.get("ephemeris_path", "./ephe")))
    if CONFIG.get("ayanamsa") == "lahiri":
        swe.set_sid_mode(swe.SIDM_LAHIRI)

    def check_condition(dt):
        return _check_condition_at_time(dt, planet_code, planet_name, operator, target_type, target_value, house_offset, natal_positions, asc_sign_index, flags)

    # Use smaller steps for scanning to avoid missing fast transits (like Moon)
    # 2 hours is small enough to catch a 3-degree Moon orb (lasts ~6 hours)
    step = timedelta(hours=2)
    total_steps = int((duration_days * 24) / 2)
    
    current_dt = start_dt
    was_met = check_condition(current_dt)
    
    for _ in range(total_steps):
        next_dt = current_dt + step
        is_met = check_condition(next_dt)
        
        if is_met and not was_met:
            precise_dt = _refine_event_time(current_dt, next_dt, check_condition)
            # Avoid duplicate dates if multiple steps fall into same event
            # But since we look for False -> True transition, it should be fine.
            # However, for Moon, it might leave and re-enter? No, not within 2 hours.
            if not dates_found or (precise_dt - dates_found[-1]).days > 1:
                dates_found.append(precise_dt)
            elif operator == "conjunction" and target_type == "transit_planet":
                 # For fast Moon conjunctions, they happen once a month, so 1 day gap is safe.
                 if (precise_dt - dates_found[-1]).days > 15:
                     dates_found.append(precise_dt)

        was_met = is_met
        current_dt = next_dt
        
    return dates_found

def find_event_date(chart_data, queue_data):
    """Wrapper for backward compatibility returning first date."""
    dates = find_event_dates(chart_data, queue_data, duration_days=365*10)
    return dates[0] if dates else None

def calculate_send_date(event_date, offset_val, offset_unit):
    """Applies a timing offset (before/after) to the discovered event date."""
    if not event_date:
        return None
    
    days = 0
    if offset_unit == "days": days = offset_val
    elif offset_unit == "months": days = offset_val * 30
    elif offset_unit == "years": days = offset_val * 365
    
    return event_date + timedelta(days=days)