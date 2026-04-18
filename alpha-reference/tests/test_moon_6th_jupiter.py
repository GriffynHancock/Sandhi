"""
End-to-end test: Moon transiting 6th from natal Jupiter
Birth data: 15/11/2000 22:27 Canberra ACT
JHora baseline: Moon enters 6th from natal Jupiter on April 30, 2026
Expected queue: message scheduled_for = 2026-04-29 (1 day before)
"""
import json
import pytest
from datetime import datetime, date
from sandhi_cli.chart import calculate_chart_data, SIGNS

# Birth data constants
DOB = "15/11/2000"
TOB = "22:27"
CITY = "Canberra"
COUNTRY = "Australia"

# JHora baseline
TRANSIT_DATE = date(2026, 4, 30)
EXPECTED_SEND_DATE = date(2026, 4, 29)


@pytest.fixture(scope="module")
def natal_chart():
    """Calculate natal chart for user's birth data. Module-scoped to avoid repeated geocoding."""
    return calculate_chart_data("TestUser", DOB, TOB, CITY, COUNTRY)


# ---------------------------------------------------------------------------
# Task 1: Natal chart accuracy
# ---------------------------------------------------------------------------

def test_natal_chart_calculates_successfully(natal_chart):
    """Chart calculation returns required keys."""
    assert "planetary_positions" in natal_chart
    assert "ascendant" in natal_chart
    assert "Jupiter" in natal_chart["planetary_positions"]
    assert "Moon" in natal_chart["planetary_positions"]


def test_natal_jupiter_has_valid_sign(natal_chart):
    """Jupiter has a valid sidereal sign in the chart."""
    jupiter = natal_chart["planetary_positions"]["Jupiter"]
    assert jupiter["sign"] in SIGNS
    assert 0 <= jupiter["sign_id"] <= 11
    print(f"\n[INFO] Natal Jupiter: {jupiter['sign']} (sign_id={jupiter['sign_id']}, house={jupiter['house']})")


def test_sixth_from_jupiter_sign_identified(natal_chart):
    """The 6th sign from natal Jupiter can be calculated and is valid."""
    jupiter_sign_id = natal_chart["planetary_positions"]["Jupiter"]["sign_id"]
    sixth_from_sign_id = (jupiter_sign_id + 5) % 12
    sixth_from_sign = SIGNS[sixth_from_sign_id]
    print(f"\n[INFO] Jupiter in {SIGNS[jupiter_sign_id]}, 6th from Jupiter = {sixth_from_sign}")
    assert sixth_from_sign in SIGNS


# ---------------------------------------------------------------------------
# Task 2: Scheduler transit detection
# ---------------------------------------------------------------------------

def test_scheduler_finds_moon_transit_near_april_30(natal_chart):
    """
    Scheduler finds Moon entering 6th from natal Jupiter within 2 days of April 30, 2026.
    Uses JHora-verified date as the acceptance window.
    2-day tolerance covers ~30-minute binary-search precision and sub-day timezone offset.
    """
    from sandhi_cli.scheduler import find_event_dates

    event_config = {
        'planet': 'Moon',
        'operator': 'transit',
        'target_type': 'planet',
        'target_value': 'Jupiter',
        'house_offset': 6,
    }

    start = datetime(2026, 4, 15)
    dates = find_event_dates(natal_chart, event_config, duration_days=30, start_date=start)

    assert len(dates) > 0, "No transit dates found in April-May 2026 window"

    near = [d for d in dates if abs((d.date() - TRANSIT_DATE).days) <= 2]
    assert len(near) > 0, (
        f"No date within 2 days of {TRANSIT_DATE}. Found: {[d.date() for d in dates]}"
    )
    print(f"\n[INFO] Moon 6th-from-Jupiter transit dates: {[d.date() for d in dates]}")
    print(f"[INFO] Closest to April 30: {min(dates, key=lambda d: abs((d.date() - TRANSIT_DATE).days)).date()}")


def test_scheduler_event_date_is_april_30(natal_chart):
    """
    The FIRST transit date found from April 15 onwards is April 29-May 1, 2026.
    Strict test against JHora baseline.
    """
    from sandhi_cli.scheduler import find_event_dates

    event_config = {
        'planet': 'Moon',
        'operator': 'transit',
        'target_type': 'planet',
        'target_value': 'Jupiter',
        'house_offset': 6,
    }

    start = datetime(2026, 4, 15)
    dates = find_event_dates(natal_chart, event_config, duration_days=30, start_date=start)

    assert len(dates) > 0, "No transit dates found"
    first = dates[0].date()
    assert first in (date(2026, 4, 29), date(2026, 4, 30), date(2026, 5, 1)), (
        f"First transit date {first} not within expected window (Apr 29 – May 1). "
        f"Check JHora baseline or sidereal/Lahiri settings."
    )


# ---------------------------------------------------------------------------
# Task 4: End-to-end enqueue
# ---------------------------------------------------------------------------

def test_enqueue_moon_6th_jupiter_schedules_april_29(test_db, create_test_client, natal_chart):
    """
    End-to-end: Create a client with user birth data, call enqueue_for_client with
    'Moon 6th from natal Jupiter, 1 day before' config, and verify the queued message
    has scheduled_for = 2026-04-29.

    This is the JHora-verified acceptance test.
    """
    from sandhi_cli.workflow import enqueue_for_client
    from sandhi_cli import queue

    client_id = create_test_client(
        name="JHora Test User",
        profile=json.dumps({
            "birthDate": "2000-11-15",
            "birthTime": "22:27",
            "birthPlace": "Canberra ACT",
        })
    )

    event_config = {
        'planet': 'Moon',
        'operator': 'transit',
        'targetType': 'planet',
        'target': 'Jupiter',
        'houseOffset': 6,
        'tOffsetValue': -1,
        'tOffsetUnit': 'days',
        'templateId': 'good-omen-1',
        'priority': 10,
    }

    result = enqueue_for_client(
        client_id=client_id,
        events=[event_config],
    )

    assert result['status'] == 'success', f"Workflow error: {result}"
    assert result['messageCount'] == 1, f"Expected 1 message, got: {result}"

    msg_id = result['messageIds'][0]
    msg = queue.get_message(msg_id)

    assert msg is not None
    assert msg['status'] == 'queued'
    assert msg['planet'] == 'Moon'
    assert msg['operator'] == 'transit'
    assert msg['target_value'] == 'Jupiter'
    assert msg['house_offset'] == 6

    assert msg['scheduled_for'] is not None, "scheduled_for is None — event date not found"
    scheduled_date = datetime.fromisoformat(msg['scheduled_for']).date()
    assert scheduled_date == EXPECTED_SEND_DATE, (
        f"Message scheduled for {scheduled_date}, expected {EXPECTED_SEND_DATE}.\n"
        f"event_date in msg: {msg.get('event_date')}\n"
        f"Full message: {msg}"
    )
    print(f"\n[PASS] Message queued for {scheduled_date} (event_date={msg.get('event_date')})")
