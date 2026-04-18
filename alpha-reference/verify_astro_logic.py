import sys
import os
import datetime
from unittest.mock import patch

# Mock datetime.now() to control the start date
# Set to Jan 1, 2026 to catch all events in 2026
MOCK_NOW = datetime.datetime(2026, 1, 1, 12, 0, 0)

# Patch datetime.datetime
class MockDatetime(datetime.datetime):
    @classmethod
    def now(cls, tz=None):
        return MOCK_NOW

# Apply patch
original_datetime = datetime.datetime
datetime.datetime = MockDatetime

# Add project root to path
sys.path.append(os.getcwd())

from sandhi_cli import workflow

def verify_astro_logic():
    print(f"--- Running Astro Verification Tool (Start Date: {MOCK_NOW.strftime('%Y-%m-%d')}) ---")
    print("Simulating frontend requests for astrological events...")

    # Define test events
    events = [
        {
            "planet": "Mercury",
            "operator": "retrograde",
            "targetType": None,
            "target": None,
            "houseOffset": None,
            "tOffsetValue": 0,
            "tOffsetUnit": "days",
            "templateId": "test-mercury",
            "priority": 10
        },
        {
            "planet": "Jupiter",
            "operator": "conjunction",
            "targetType": "transit_planet",
            "target": "Moon", 
            "houseOffset": None,
            "tOffsetValue": 0,
            "tOffsetUnit": "days",
            "templateId": "test-jupiter",
            "priority": 10
        }
    ]
    
    # Run preview for client 1
    # Duration 365 days to cover 2026
    try:
        previews = workflow.preview_for_client(
            client_id=1,
            events=events,
            metadata={"source": "test_tool"},
            duration_days=365
        )
    except Exception as e:
        print(f"Error running preview: {e}")
        return

    # Check results
    mercury_dates = []
    jupiter_dates = []

    for p in previews:
        desc = p['eventDescription']
        date_str = p['eventDate']
        dt = datetime.datetime.fromisoformat(date_str)
        
        if "Mercury retrograde" in desc:
            mercury_dates.append(dt)
        elif "Jupiter" in desc and "Moon" in desc:
            jupiter_dates.append(dt)
            
    print(f"\nMercury Retrograde Dates Found:")
    for d in mercury_dates:
        print(f"  - {d.strftime('%Y-%m-%d')}")
        
    print(f"\nJupiter-Moon Conjunction Dates Found:")
    for d in jupiter_dates:
        print(f"  - {d.strftime('%Y-%m-%d')}")

    # Gold Standard (from user request)
    # Mercury: Feb 26 start.
    # Jupiter-Moon: Jan 30-31, Mar 19-20, Apr 16.
    
    expected_mercury_start = datetime.datetime(2026, 2, 26)
    expected_jupiter_dates = [
        datetime.datetime(2026, 1, 30),
        datetime.datetime(2026, 3, 19),
        datetime.datetime(2026, 4, 16)
    ]
    
    print("\n--- Validation vs Gold Standard ---")
    
    # Mercury
    if not mercury_dates:
        print("FAIL: No Mercury retrograde found.")
    else:
        first_mercury = mercury_dates[0]
        # Check against Feb 26
        diff = abs((first_mercury - expected_mercury_start).days)
        if diff <= 1:
            print(f"PASS: Mercury Retrograde starts on {first_mercury.strftime('%Y-%m-%d')} (Expected: {expected_mercury_start.strftime('%Y-%m-%d')})")
        else:
            print(f"FAIL: Mercury Retrograde starts on {first_mercury.strftime('%Y-%m-%d')}, expected ~{expected_mercury_start.strftime('%Y-%m-%d')}")
            
    # Jupiter
    if not jupiter_dates:
        print("FAIL: No Jupiter-Moon conjunctions found.")
    else:
        # Check for matches within +/- 1 day
        for expected in expected_jupiter_dates:
            found = False
            closest_diff = 999
            closest_date = None
            
            for d in jupiter_dates:
                diff = abs((d - expected).days)
                if diff < closest_diff:
                    closest_diff = diff
                    closest_date = d
                if diff <= 1:
                    found = True
                    break
            
            if found:
                print(f"PASS: Found Jupiter-Moon on {closest_date.strftime('%Y-%m-%d')} (Expected: {expected.strftime('%Y-%m-%d')})")
            else:
                print(f"FAIL: Expected Jupiter-Moon on {expected.strftime('%Y-%m-%d')}, closest found was {closest_date.strftime('%Y-%m-%d') if closest_date else 'None'} (Diff: {closest_diff} days)")

    print("\nNOTE: Large discrepancies in Jupiter dates might indicate the user meant a different planet (e.g. Saturn) for those specific dates.")

if __name__ == "__main__":
    verify_astro_logic()
