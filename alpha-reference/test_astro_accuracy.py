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

def test_astro_accuracy():
    print(f"--- Running Astro Accuracy Test (Start Date: {MOCK_NOW.strftime('%Y-%m-%d')}) ---")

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
            "targetType": "transit_planet", # Use transit_planet to compare with transiting Moon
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
            
    print(f"\nMercury Retrograde Found: {len(mercury_dates)}")
    for d in mercury_dates:
        print(f"  - {d.strftime('%Y-%m-%d')}")
        
    print(f"\nJupiter-Moon Conjunctions Found: {len(jupiter_dates)}")
    for d in jupiter_dates:
        print(f"  - {d.strftime('%Y-%m-%d')}")

    # Validation
    # Mercury: Feb 26 - Mar 20, 2026. (First date should be Feb 26)
    # Jupiter-Moon: Jan 30-31, Mar 19-20, Apr 16, 2026.
    
    expected_mercury_start = datetime.datetime(2026, 2, 26)
    expected_jupiter_dates = [
        datetime.datetime(2026, 1, 30),
        datetime.datetime(2026, 3, 19),
        datetime.datetime(2026, 4, 16)
    ]
    
    print("\n--- Validation ---")
    
    # Mercury
    if not mercury_dates:
        print("FAIL: No Mercury retrograde found.")
    else:
        first_mercury = mercury_dates[0]
        # Check against Feb 26
        diff = abs((first_mercury - expected_mercury_start).days)
        if diff <= 1:
            print(f"PASS: Mercury Retrograde starts around {expected_mercury_start.strftime('%Y-%m-%d')} (Found: {first_mercury.strftime('%Y-%m-%d')})")
        else:
            print(f"FAIL: Mercury Retrograde starts on {first_mercury.strftime('%Y-%m-%d')}, expected ~{expected_mercury_start.strftime('%Y-%m-%d')}")
            
    # Jupiter
    if not jupiter_dates:
        print("FAIL: No Jupiter-Moon conjunctions found.")
    else:
        # Check for matches within +/- 1 day
        matches = 0
        for expected in expected_jupiter_dates:
            found = any(abs((d - expected).days) <= 1 for d in jupiter_dates)
            if found:
                matches += 1
                print(f"PASS: Found Jupiter-Moon around {expected.strftime('%Y-%m-%d')}")
            else:
                print(f"FAIL: Missing Jupiter-Moon around {expected.strftime('%Y-%m-%d')}")
                
if __name__ == "__main__":
    test_astro_accuracy()
