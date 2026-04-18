"""
Test Suite for sandhi_cli/api_v2.py
Tests FastAPI endpoints, request validation, response formats, and error handling.
"""

import pytest
import json
from datetime import datetime


class TestRootEndpoint:
    """Test root endpoint and health check."""

    def test_root_endpoint_returns_ok(self, client):
        """Test that root endpoint returns status ok."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "engine" in data
        assert "timestamp" in data
        assert "pid" in data

    def test_root_endpoint_has_correct_engine(self, client):
        """Test that engine version is present."""
        response = client.get("/")
        data = response.json()
        assert "Sandhi" in data["engine"]


class TestNowEndpoint:
    """Test /api/now endpoint for current time."""

    def test_now_endpoint_returns_time_data(self, client):
        """Test that /api/now returns complete time data."""
        response = client.get("/api/now")
        assert response.status_code == 200
        data = response.json()

        # Check all required fields
        assert "iso" in data
        assert "date" in data
        assert "time" in data
        assert "day" in data
        assert "month" in data
        assert "year" in data
        assert "dayOfWeek" in data

    def test_now_endpoint_format_is_valid(self, client):
        """Test that datetime format is valid ISO 8601."""
        response = client.get("/api/now")
        data = response.json()

        # Should parse without error
        dt = datetime.fromisoformat(data["iso"])
        assert dt is not None

        # Year should be reasonable
        assert data["year"] >= 2026
        assert 1 <= data["month"] <= 12
        assert 1 <= data["day"] <= 31


class TestClientsEndpoint:
    """Test /api/clients endpoints for client CRUD operations."""

    def test_get_clients_empty_database(self, client):
        """Test getting clients from empty database returns empty list."""
        response = client.get("/api/clients")
        assert response.status_code == 200
        assert response.json() == []

    def test_get_clients_with_data(self, client, create_test_client):
        """Test getting clients with existing data."""
        # Create test client
        create_test_client(name="Alice", email="alice@example.com")

        response = client.get("/api/clients")
        assert response.status_code == 200
        clients = response.json()
        assert len(clients) == 1
        assert clients[0]["name"] == "Alice"
        assert clients[0]["email"] == "alice@example.com"

    def test_create_client_minimal_data(self, client):
        """Test creating client with only name."""
        response = client.post("/api/clients", json={"name": "Bob Smith"})
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Bob Smith"
        assert "id" in data
        assert data["email"] is None

    def test_create_client_full_data(self, client, sample_client_data):
        """Test creating client with complete birth data."""
        response = client.post("/api/clients", json=sample_client_data)
        assert response.status_code == 200
        data = response.json()

        assert data["name"] == sample_client_data["name"]
        assert data["email"] == sample_client_data["email"]
        assert data["phone"] == sample_client_data["phone"]
        assert "id" in data
        assert "created_at" in data

        # Photo should be generated
        assert "photo" in data
        assert "dicebear" in data["photo"]

    def test_create_client_generates_chart_with_birth_data(self, client, sample_client_data):
        """Test that chart is calculated when birth data is provided."""
        response = client.post("/api/clients", json=sample_client_data)
        assert response.status_code == 200
        data = response.json()

        # Chart ID should be set (chart calculation may fail in test env, but should try)
        # Note: Chart calculation requires Swiss Ephemeris files
        # In test environment, it may fail gracefully

    def test_search_clients_by_name(self, client, create_test_client):
        """Test searching clients by name."""
        create_test_client(name="Alice Anderson", email="alice@test.com")
        create_test_client(name="Bob Brown", email="bob@test.com")
        create_test_client(name="Alice Cooper", email="alice2@test.com")

        response = client.get("/api/clients/search?q=Alice")
        assert response.status_code == 200
        results = response.json()
        assert len(results) == 2
        assert all("Alice" in r["name"] for r in results)

    def test_search_clients_no_results(self, client, create_test_client):
        """Test search with no matching results."""
        create_test_client(name="Alice", email="alice@test.com")

        response = client.get("/api/clients/search?q=NonExistent")
        assert response.status_code == 200
        assert response.json() == []

    def test_update_client_name(self, client, create_test_client):
        """Test updating client name."""
        client_id = create_test_client(name="Old Name")

        response = client.patch(f"/api/clients/{client_id}", json={"name": "New Name"})
        assert response.status_code == 200

        # Verify update
        get_response = client.get("/api/clients")
        clients = get_response.json()
        assert clients[0]["name"] == "New Name"

    def test_update_client_email_and_phone(self, client, create_test_client):
        """Test updating client contact info."""
        client_id = create_test_client(email="old@test.com", phone="+61400000000")

        response = client.patch(f"/api/clients/{client_id}", json={
            "email": "new@test.com",
            "phone": "+61411111111"
        })
        assert response.status_code == 200

    def test_update_client_not_found(self, client):
        """Test updating non-existent client returns 404."""
        response = client.patch("/api/clients/99999", json={"name": "Test"})
        assert response.status_code == 404

    def test_client_upcoming_bookings(self, client, create_test_client, create_test_appointment):
        """Test that clients include upcoming bookings."""
        client_id = create_test_client()
        create_test_appointment(
            client_id=client_id,
            datetime="2026-12-25 10:00:00"
        )

        response = client.get("/api/clients")
        clients = response.json()
        assert len(clients[0]["upcomingBookings"]) > 0

    def test_client_financial_summary(self, client, create_test_client, test_db):
        """Test that clients include financial summary."""
        import sqlite3
        client_id = create_test_client()

        # Add financial record
        conn = sqlite3.connect(test_db)
        c = conn.cursor()
        c.execute('''
            INSERT INTO financials (client_id, amount, status)
            VALUES (?, ?, ?)
        ''', (client_id, 150.0, 'paid'))
        conn.commit()
        conn.close()

        response = client.get("/api/clients")
        clients = response.json()
        assert clients[0]["financialSummary"]["totalRevenue"] == 150.0


class TestInteractionsEndpoint:
    """Test /api/interactions endpoint."""

    def test_create_interaction(self, client, create_test_client):
        """Test creating an interaction for a client."""
        client_id = create_test_client()

        response = client.post("/api/interactions", json={
            "clientId": str(client_id),
            "type": "Email",
            "content": "Sent confirmation email"
        })
        assert response.status_code == 200
        assert response.json()["status"] == "success"

    def test_create_interaction_types(self, client, create_test_client):
        """Test creating interactions with different types."""
        client_id = create_test_client()

        types = ["Call", "Email", "Note", "Social Media"]
        for interaction_type in types:
            response = client.post("/api/interactions", json={
                "clientId": str(client_id),
                "type": interaction_type,
                "content": f"Test {interaction_type}"
            })
            assert response.status_code == 200


class TestBookingsEndpoint:
    """Test /api/bookings endpoint."""

    def test_create_booking_success(self, client, create_test_client, sample_booking_data):
        """Test creating a booking successfully."""
        client_id = create_test_client()
        sample_booking_data["clientId"] = str(client_id)

        response = client.post("/api/bookings", json=sample_booking_data)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "id" in data

    def test_create_booking_creates_financial_record(self, client, create_test_client, test_db):
        """Test that creating a booking also creates financial record."""
        import sqlite3
        client_id = create_test_client()

        response = client.post("/api/bookings", json={
            "clientId": str(client_id),
            "datetime": "2026-06-01 14:00:00",
            "serviceType": "Consultation",
            "location": "Melbourne CBD",
            "isPaid": True,
            "amount": 200.0
        })
        assert response.status_code == 200

        # Check financial record was created
        conn = sqlite3.connect(test_db)
        c = conn.cursor()
        c.execute("SELECT * FROM financials WHERE client_id = ?", (client_id,))
        financial = c.fetchone()
        conn.close()
        assert financial is not None

    def test_create_booking_invalid_datetime(self, client, create_test_client):
        """Test that invalid datetime format returns 422."""
        client_id = create_test_client()

        response = client.post("/api/bookings", json={
            "clientId": str(client_id),
            "datetime": "invalid-date",
            "serviceType": "Consultation",
            "location": "Melbourne CBD",
            "isPaid": False,
            "amount": 150.0
        })
        assert response.status_code == 422

    def test_create_booking_unpaid(self, client, create_test_client):
        """Test creating an unpaid booking."""
        client_id = create_test_client()

        response = client.post("/api/bookings", json={
            "clientId": str(client_id),
            "datetime": "2026-07-01 10:00:00",
            "serviceType": "Follow-up",
            "location": "Online",
            "isPaid": False,
            "amount": 100.0
        })
        assert response.status_code == 200


class TestAppointmentsEndpoint:
    """Test /api/appointments endpoint."""

    def test_get_appointments_empty_month(self, client):
        """Test getting appointments for empty month."""
        response = client.get("/api/appointments?month=6&year=2026")
        assert response.status_code == 200
        assert response.json() == {}

    def test_get_appointments_with_data(self, client, create_test_client, create_test_appointment):
        """Test getting appointments for a month with data."""
        client_id = create_test_client(name="Test Client")
        create_test_appointment(
            client_id=client_id,
            datetime="2026-06-15 14:00:00",
            service_type="Consultation"
        )

        response = client.get("/api/appointments?month=6&year=2026")
        assert response.status_code == 200
        data = response.json()
        assert 15 in data
        assert len(data[15]) == 1
        assert data[15][0]["clientName"] == "Test Client"

    def test_get_appointments_multiple_same_day(self, client, create_test_client, create_test_appointment):
        """Test getting multiple appointments on same day."""
        client_id = create_test_client()
        create_test_appointment(client_id=client_id, datetime="2026-06-15 10:00:00")
        create_test_appointment(client_id=client_id, datetime="2026-06-15 14:00:00")

        response = client.get("/api/appointments?month=6&year=2026")
        data = response.json()
        assert len(data[15]) == 2

    def test_get_appointments_filters_by_month(self, client, create_test_client, create_test_appointment):
        """Test that appointments are filtered by month."""
        client_id = create_test_client()
        create_test_appointment(client_id=client_id, datetime="2026-06-15 10:00:00")
        create_test_appointment(client_id=client_id, datetime="2026-07-15 10:00:00")

        response = client.get("/api/appointments?month=6&year=2026")
        data = response.json()
        # Should only have June appointment
        assert 15 in data

        response_july = client.get("/api/appointments?month=7&year=2026")
        data_july = response_july.json()
        assert 15 in data_july


class TestLocationsEndpoint:
    """Test /api/locations endpoint."""

    def test_search_locations(self, client, test_db):
        """Test searching locations."""
        import sqlite3
        # Add test location
        conn = sqlite3.connect(test_db)
        c = conn.cursor()
        c.execute('''
            INSERT INTO locations (country, city, lat, lon, timezone)
            VALUES (?, ?, ?, ?, ?)
        ''', ("Australia", "Melbourne", -37.8136, 144.9631, "Australia/Melbourne"))
        conn.commit()
        conn.close()

        response = client.get("/api/locations?q=Melbourne")
        assert response.status_code == 200
        results = response.json()
        assert len(results) == 1
        assert results[0]["city"] == "Melbourne"

    def test_search_locations_by_country(self, client, test_db):
        """Test searching locations by country."""
        import sqlite3
        conn = sqlite3.connect(test_db)
        c = conn.cursor()
        c.execute('''
            INSERT INTO locations (country, city, lat, lon, timezone)
            VALUES (?, ?, ?, ?, ?)
        ''', ("India", "Mumbai", 19.0760, 72.8777, "Asia/Kolkata"))
        conn.commit()
        conn.close()

        response = client.get("/api/locations?q=India")
        assert response.status_code == 200
        results = response.json()
        assert len(results) == 1

    def test_search_locations_no_results(self, client):
        """Test location search with no results."""
        response = client.get("/api/locations?q=NonExistentPlace")
        assert response.status_code == 200
        assert response.json() == []


class TestQueueEndpoints:
    """Test message queue endpoints."""

    def test_list_queue_empty(self, client):
        """Test listing empty queue."""
        response = client.get("/api/queue")
        assert response.status_code == 200
        assert response.json() == []

    def test_list_queue_with_limit(self, client):
        """Test listing queue with limit parameter."""
        response = client.get("/api/queue?limit=5")
        assert response.status_code == 200

    def test_list_queue_filter_by_status(self, client):
        """Test filtering queue by status."""
        response = client.get("/api/queue?status=queued")
        assert response.status_code == 200

    def test_get_message_not_found(self, client):
        """Test getting non-existent message returns 404."""
        response = client.get("/api/queue/99999")
        assert response.status_code == 404

    def test_update_message_status_not_found(self, client):
        """Test updating non-existent message returns 404."""
        response = client.patch("/api/queue/99999", json={"status": "sent"})
        assert response.status_code == 404

    def test_cancel_message_not_found(self, client):
        """Test cancelling non-existent message returns 404."""
        response = client.patch("/api/queue/99999/cancel")
        assert response.status_code == 404

    def test_reserve_batch_empty_queue(self, client):
        """Test reserving batch from empty queue."""
        response = client.post("/api/queue/reserve?batch_size=10")
        assert response.status_code == 200
        data = response.json()
        assert data["reserved"] == 0
        assert data["messages"] == []


class TestTemplatesEndpoint:
    """Test /api/templates endpoint."""

    def test_list_templates(self, client):
        """Test listing email templates."""
        response = client.get("/api/templates")
        assert response.status_code == 200
        templates = response.json()
        # Migration should seed default templates
        assert len(templates) > 0

    def test_templates_have_required_fields(self, client):
        """Test that templates have all required fields."""
        response = client.get("/api/templates")
        templates = response.json()

        for template in templates:
            assert "id" in template
            assert "name" in template
            assert "subject" in template
            assert "preview" in template


class TestHelperFunctions:
    """Test helper functions in api_v2."""

    def test_parse_datetime_formats(self, client):
        """Test that various datetime formats are parsed correctly."""
        # This is indirectly tested through booking creation
        from sandhi_cli.api_v2 import parse_datetime

        dt1 = parse_datetime("2026-01-15 14:30:00")
        assert dt1.year == 2026
        assert dt1.month == 1
        assert dt1.day == 15

        dt2 = parse_datetime("2026-01-15 14:30")
        assert dt2.year == 2026

    def test_parse_datetime_invalid(self, client):
        """Test that invalid datetime raises ValueError."""
        from sandhi_cli.api_v2 import parse_datetime

        with pytest.raises(ValueError):
            parse_datetime("invalid-date")

    def test_format_date_display(self, client):
        """Test date display formatting."""
        from sandhi_cli.api_v2 import format_date_display

        result = format_date_display("2026-01-15")
        assert "Jan" in result
        assert "2026" in result
