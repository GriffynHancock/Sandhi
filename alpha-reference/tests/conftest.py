"""
Pytest Configuration and Fixtures
Provides test database, FastAPI client, and mock data for all tests.
"""

import pytest
import sqlite3
import os
import json
import tempfile
from datetime import datetime
from fastapi.testclient import TestClient

# Import application modules
from sandhi_cli.api_v2 import app, get_db
from sandhi_cli.db import init_db


@pytest.fixture(scope="session")
def test_config():
    """Test configuration with ephemeris path."""
    return {
        "zodiac": "sidereal",
        "ayanamsa": "lahiri",
        "house_system": "whole_sign",
        "node_type": "true",
        "ephemeris_path": "./ephe",
        "timezone_lib": "zoneinfo",
        "verbosity": "debug"
    }


@pytest.fixture(scope="function")
def test_db_path():
    """Create a temporary database file for testing."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    yield path
    # Cleanup
    if os.path.exists(path):
        os.remove(path)


@pytest.fixture(scope="function")
def test_db(test_db_path, monkeypatch):
    """
    Create an isolated test database with schema initialized.
    Each test gets a fresh database.
    """
    # Patch DB_PATH to use test database
    import sandhi_cli.api_v2 as api_v2_module
    import sandhi_cli.db as db_module
    import sandhi_cli.queue as queue_module
    import sandhi_cli.workflow as workflow_module

    monkeypatch.setattr(api_v2_module, "DB_PATH", test_db_path)
    monkeypatch.setattr(db_module, "DB_PATH", test_db_path)

    # Initialize schema
    init_db()

    # Run migrations - drop old message_queue table first since migration creates new schema
    migration_path = os.path.join(os.path.dirname(__file__), '..', 'migrations', '001_message_queue.sql')
    if os.path.exists(migration_path):
        with open(migration_path, 'r') as f:
            migration_sql = f.read()

        conn = sqlite3.connect(test_db_path)
        try:
            # Drop old message_queue table since migration creates new schema
            conn.execute("DROP TABLE IF EXISTS message_queue")
            conn.execute("DROP TABLE IF EXISTS comms_routines")
            conn.execute("DROP TABLE IF EXISTS email_templates")

            # Run migration
            conn.executescript(migration_sql)
            conn.commit()
        except Exception as e:
            print(f"Migration error: {e}")
            # Try to continue anyway
        finally:
            conn.close()

    yield test_db_path


@pytest.fixture(scope="function")
def client(test_db):
    """FastAPI TestClient with isolated test database."""
    return TestClient(app)


@pytest.fixture
def sample_client_data():
    """Sample client data for testing."""
    return {
        "name": "Test Client",
        "email": "test@example.com",
        "phone": "+61412345678",
        "birthDate": "1990-01-15",
        "birthTime": "14:30",
        "birthPlace": "Melbourne, Australia",
        "currentLocation": "Sydney, Australia"
    }


@pytest.fixture
def sample_client_no_birth_data():
    """Sample client without birth data."""
    return {
        "name": "John Doe",
        "email": "john@example.com",
        "phone": "+61498765432"
    }


@pytest.fixture
def sample_booking_data():
    """Sample booking data for testing."""
    return {
        "clientId": "1",
        "datetime": "2026-05-15 14:00:00",
        "serviceType": "Consultation",
        "location": "Melbourne CBD",
        "isPaid": True,
        "amount": 150.0,
        "notes": "First consultation",
        "sms": "Looking forward to our session!",
        "email": "Confirmed for May 15th"
    }


@pytest.fixture
def sample_chart_data():
    """Sample chart data structure."""
    return {
        "metadata": {
            "name": "Test Person",
            "datetime_utc": "1990-01-15T04:00:00+00:00",
            "dob_str": "15/01/1990",
            "time_str": "14:30",
            "location": {
                "city": "Melbourne",
                "country": "Australia",
                "lat": -37.8136,
                "lng": 144.9631
            },
            "ayanamsa": 23.85,
            "julian_day": 2447893.666667,
            "config": {
                "zodiac": "sidereal",
                "ayanamsa": "lahiri"
            }
        },
        "ascendant": {
            "longitude": 95.5,
            "sign": "Cancer",
            "sign_id": 3
        },
        "planetary_positions": {
            "Sun": {
                "longitude": 271.2,
                "sign": "Capricorn",
                "sign_id": 9,
                "house": 7,
                "retrograde": False,
                "speed": 1.01
            },
            "Moon": {
                "longitude": 125.8,
                "sign": "Leo",
                "sign_id": 4,
                "house": 2,
                "retrograde": False,
                "speed": 13.2
            },
            "Mercury": {
                "longitude": 285.3,
                "sign": "Capricorn",
                "sign_id": 9,
                "house": 7,
                "retrograde": False,
                "speed": 1.5
            },
            "Venus": {
                "longitude": 315.7,
                "sign": "Aquarius",
                "sign_id": 10,
                "house": 8,
                "retrograde": False,
                "speed": 1.2
            },
            "Mars": {
                "longitude": 55.4,
                "sign": "Taurus",
                "sign_id": 1,
                "house": 11,
                "retrograde": False,
                "speed": 0.7
            },
            "Jupiter": {
                "longitude": 95.2,
                "sign": "Cancer",
                "sign_id": 3,
                "house": 1,
                "retrograde": True,
                "speed": -0.1
            },
            "Saturn": {
                "longitude": 270.5,
                "sign": "Capricorn",
                "sign_id": 9,
                "house": 7,
                "retrograde": False,
                "speed": 0.1
            },
            "Rahu": {
                "longitude": 305.8,
                "sign": "Aquarius",
                "sign_id": 10,
                "house": 8,
                "retrograde": True,
                "speed": -0.05
            },
            "Ketu": {
                "longitude": 125.8,
                "sign": "Leo",
                "sign_id": 4,
                "house": 2,
                "retrograde": True,
                "speed": 0
            }
        }
    }


@pytest.fixture
def sample_event_config():
    """Sample event configuration for queue/workflow testing."""
    return {
        "planet": "Jupiter",
        "operator": "transit",
        "targetType": "sign",
        "target": "Taurus",
        "tOffsetValue": -7,
        "tOffsetUnit": "days",
        "templateId": "good-omen-1",
        "priority": 10
    }


@pytest.fixture
def create_test_client(test_db):
    """Factory fixture to create test clients in database."""
    def _create_client(**kwargs):
        conn = sqlite3.connect(test_db)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()

        defaults = {
            "name": "Test Client",
            "email": "test@example.com",
            "phone": "+61400000000",
            "profile": json.dumps({
                "birthDate": "1990-01-15",
                "birthTime": "14:30",
                "birthPlace": "Melbourne, Australia",
                "photo": "https://api.dicebear.com/9.x/glass/svg?seed=Test"
            })
        }
        defaults.update(kwargs)

        c.execute('''
            INSERT INTO clients (name, email, phone, profile, chart_id)
            VALUES (?, ?, ?, ?, ?)
        ''', (defaults['name'], defaults['email'], defaults['phone'],
              defaults['profile'], defaults.get('chart_id')))

        client_id = c.lastrowid
        conn.commit()
        conn.close()
        return client_id

    return _create_client


@pytest.fixture
def create_test_appointment(test_db):
    """Factory fixture to create test appointments in database."""
    def _create_appointment(**kwargs):
        conn = sqlite3.connect(test_db)
        c = conn.cursor()

        defaults = {
            "client_id": 1,
            "datetime": "2026-06-01 10:00:00",
            "service_type": "Consultation",
            "location": "Melbourne CBD",
            "is_paid": 1,
            "notes": "Test appointment",
            "sms": None,
            "email": None
        }
        defaults.update(kwargs)

        c.execute('''
            INSERT INTO appointments (client_id, datetime, service_type, location, is_paid, notes, sms, email)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (defaults['client_id'], defaults['datetime'], defaults['service_type'],
              defaults['location'], defaults['is_paid'], defaults['notes'],
              defaults['sms'], defaults['email']))

        appointment_id = c.lastrowid
        conn.commit()
        conn.close()
        return appointment_id

    return _create_appointment


@pytest.fixture
def create_test_chart(test_db):
    """Factory fixture to create test charts in database."""
    def _create_chart(**kwargs):
        conn = sqlite3.connect(test_db)
        c = conn.cursor()

        defaults = {
            "name": "Test Chart",
            "birth_data": json.dumps({
                "metadata": {"name": "Test", "dob_str": "15/01/1990"},
                "ascendant": {"longitude": 95.5, "sign": "Cancer", "sign_id": 3},
                "planetary_positions": {}
            })
        }
        defaults.update(kwargs)

        c.execute('''
            INSERT INTO charts (name, birth_data)
            VALUES (?, ?)
        ''', (defaults['name'], defaults['birth_data']))

        chart_id = c.lastrowid
        conn.commit()
        conn.close()
        return chart_id

    return _create_chart
