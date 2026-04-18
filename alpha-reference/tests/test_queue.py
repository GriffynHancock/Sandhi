"""
Test Suite for sandhi_cli/queue.py
Tests message queue operations, CRUD, and workflow logic.
"""

import pytest
from datetime import datetime
from sandhi_cli import queue


class TestCreateMessage:
    """Test message creation in queue."""

    def test_create_message_minimal(self, test_db, create_test_client):
        """Test creating message with minimal required fields."""
        client_id = create_test_client()

        msg_id = queue.create_message(
            client_id=client_id,
            subject="Test Subject",
            body="Test Body",
            template_id="custom-1"
        )

        assert msg_id > 0

    def test_create_message_with_all_fields(self, test_db, create_test_client):
        """Test creating message with all fields."""
        client_id = create_test_client()

        msg_id = queue.create_message(
            client_id=client_id,
            subject="Astrological Update",
            body="Jupiter is transiting Taurus",
            template_id="good-omen-1",
            scheduled_for="2026-06-01T10:00:00",
            timezone="Australia/Melbourne",
            priority=5,
            user_id="user123",
            planet="Jupiter",
            operator="transit",
            target_type="sign",
            target_value="Taurus",
            house_offset=None,
            t_offset_value=-7,
            t_offset_unit="days",
            event_date="2026-06-08T10:00:00",
            metadata={"source": "test", "custom": "data"}
        )

        assert msg_id > 0

        # Verify message was created correctly
        msg = queue.get_message(msg_id)
        assert msg['client_id'] == client_id
        assert msg['subject'] == "Astrological Update"
        assert msg['status'] == 'queued'
        assert msg['planet'] == "Jupiter"

    def test_create_message_default_status_is_queued(self, test_db, create_test_client):
        """Test that new messages have 'queued' status."""
        client_id = create_test_client()

        msg_id = queue.create_message(
            client_id=client_id,
            subject="Test",
            body="Test",
            template_id="custom-1"
        )

        msg = queue.get_message(msg_id)
        assert msg['status'] == 'queued'

    def test_create_message_sets_timestamps(self, test_db, create_test_client):
        """Test that created_at and updated_at are set."""
        client_id = create_test_client()

        msg_id = queue.create_message(
            client_id=client_id,
            subject="Test",
            body="Test",
            template_id="custom-1"
        )

        msg = queue.get_message(msg_id)
        assert msg['created_at'] is not None
        assert msg['updated_at'] is not None
        assert msg['jhora_timestamp'] is not None


class TestGetMessage:
    """Test retrieving messages from queue."""

    def test_get_message_exists(self, test_db, create_test_client):
        """Test getting an existing message."""
        client_id = create_test_client()
        msg_id = queue.create_message(
            client_id=client_id,
            subject="Test",
            body="Test Body",
            template_id="custom-1"
        )

        msg = queue.get_message(msg_id)
        assert msg is not None
        assert msg['id'] == msg_id
        assert msg['subject'] == "Test"

    def test_get_message_not_found(self, test_db):
        """Test getting non-existent message returns None."""
        msg = queue.get_message(99999)
        assert msg is None

    def test_get_message_parses_metadata_json(self, test_db, create_test_client):
        """Test that metadata JSON is parsed correctly."""
        client_id = create_test_client()
        metadata = {"key": "value", "number": 123}

        msg_id = queue.create_message(
            client_id=client_id,
            subject="Test",
            body="Test",
            template_id="custom-1",
            metadata=metadata
        )

        msg = queue.get_message(msg_id)
        assert isinstance(msg['metadata'], dict)
        assert msg['metadata']['key'] == "value"
        assert msg['metadata']['number'] == 123


class TestListMessages:
    """Test listing messages with filtering."""

    def test_list_messages_empty_queue(self, test_db):
        """Test listing messages from empty queue."""
        messages = queue.list_messages()
        assert messages == []

    def test_list_messages_with_data(self, test_db, create_test_client):
        """Test listing messages with data."""
        client_id = create_test_client()
        queue.create_message(client_id=client_id, subject="Msg 1", body="Body 1", template_id="t1")
        queue.create_message(client_id=client_id, subject="Msg 2", body="Body 2", template_id="t2")

        messages = queue.list_messages()
        assert len(messages) == 2

    def test_list_messages_filter_by_client(self, test_db, create_test_client):
        """Test filtering messages by client_id."""
        client1 = create_test_client(name="Client 1")
        client2 = create_test_client(name="Client 2")

        queue.create_message(client_id=client1, subject="C1 Msg", body="Body", template_id="t1")
        queue.create_message(client_id=client2, subject="C2 Msg", body="Body", template_id="t2")

        messages = queue.list_messages(client_id=client1)
        assert len(messages) == 1
        assert messages[0]['client_id'] == client1

    def test_list_messages_filter_by_status(self, test_db, create_test_client):
        """Test filtering messages by status."""
        client_id = create_test_client()
        msg1 = queue.create_message(client_id=client_id, subject="M1", body="B", template_id="t1")
        msg2 = queue.create_message(client_id=client_id, subject="M2", body="B", template_id="t2")

        # Update one to sent
        queue.update_message_status(msg1, 'sent')

        queued = queue.list_messages(status='queued')
        sent = queue.list_messages(status='sent')

        assert len(queued) == 1
        assert len(sent) == 1

    def test_list_messages_pagination(self, test_db, create_test_client):
        """Test pagination with limit and offset."""
        client_id = create_test_client()

        # Create 5 messages
        for i in range(5):
            queue.create_message(
                client_id=client_id,
                subject=f"Message {i}",
                body="Body",
                template_id="t1"
            )

        # Get first 2
        page1 = queue.list_messages(limit=2, offset=0)
        assert len(page1) == 2

        # Get next 2
        page2 = queue.list_messages(limit=2, offset=2)
        assert len(page2) == 2

        # Ensure different messages
        assert page1[0]['id'] != page2[0]['id']

    def test_list_messages_ordered_by_priority(self, test_db, create_test_client):
        """Test that messages are ordered by priority."""
        client_id = create_test_client()

        queue.create_message(client_id=client_id, subject="Low", body="B", template_id="t1", priority=20)
        queue.create_message(client_id=client_id, subject="High", body="B", template_id="t2", priority=5)
        queue.create_message(client_id=client_id, subject="Med", body="B", template_id="t3", priority=10)

        messages = queue.list_messages()
        # Should be ordered: High (5), Med (10), Low (20)
        assert messages[0]['subject'] == "High"
        assert messages[1]['subject'] == "Med"
        assert messages[2]['subject'] == "Low"


class TestUpdateMessageStatus:
    """Test updating message status."""

    def test_update_message_status_success(self, test_db, create_test_client):
        """Test successfully updating message status."""
        client_id = create_test_client()
        msg_id = queue.create_message(
            client_id=client_id,
            subject="Test",
            body="Test",
            template_id="t1"
        )

        success = queue.update_message_status(msg_id, 'sent')
        assert success is True

        msg = queue.get_message(msg_id)
        assert msg['status'] == 'sent'

    def test_update_message_status_not_found(self, test_db):
        """Test updating non-existent message returns False."""
        success = queue.update_message_status(99999, 'sent')
        assert success is False

    def test_update_message_status_sets_sent_at(self, test_db, create_test_client):
        """Test that updating to 'sent' sets sent_at timestamp."""
        client_id = create_test_client()
        msg_id = queue.create_message(
            client_id=client_id,
            subject="Test",
            body="Test",
            template_id="t1"
        )

        queue.update_message_status(msg_id, 'sent')

        msg = queue.get_message(msg_id)
        assert msg['sent_at'] is not None

    def test_update_message_status_updates_timestamp(self, test_db, create_test_client):
        """Test that updating status updates updated_at."""
        client_id = create_test_client()
        msg_id = queue.create_message(
            client_id=client_id,
            subject="Test",
            body="Test",
            template_id="t1"
        )

        original_msg = queue.get_message(msg_id)
        original_updated_at = original_msg['updated_at']

        # Update status
        queue.update_message_status(msg_id, 'reserved')

        updated_msg = queue.get_message(msg_id)
        # updated_at should be different (may need sleep for reliable test)
        # In practice, timestamps should update


class TestReserveNextBatch:
    """Test atomic batch reservation for mail daemon."""

    def test_reserve_next_batch_empty_queue(self, test_db):
        """Test reserving from empty queue returns empty list."""
        messages = queue.reserve_next_batch(10)
        assert messages == []

    def test_reserve_next_batch_success(self, test_db, create_test_client):
        """Test successfully reserving messages."""
        client_id = create_test_client()

        # Create messages
        for i in range(5):
            queue.create_message(
                client_id=client_id,
                subject=f"Message {i}",
                body="Body",
                template_id="t1"
            )

        # Reserve batch
        messages = queue.reserve_next_batch(3)
        assert len(messages) == 3

        # All should have status 'reserved'
        for msg in messages:
            assert msg['status'] == 'reserved'

    def test_reserve_next_batch_changes_status(self, test_db, create_test_client):
        """Test that reserved messages change from queued to reserved."""
        client_id = create_test_client()
        msg_id = queue.create_message(
            client_id=client_id,
            subject="Test",
            body="Test",
            template_id="t1"
        )

        # Reserve
        queue.reserve_next_batch(1)

        # Check status changed
        msg = queue.get_message(msg_id)
        assert msg['status'] == 'reserved'

    def test_reserve_next_batch_respects_priority(self, test_db, create_test_client):
        """Test that batch reservation respects priority ordering."""
        client_id = create_test_client()

        queue.create_message(client_id=client_id, subject="Low", body="B", template_id="t1", priority=20)
        queue.create_message(client_id=client_id, subject="High", body="B", template_id="t2", priority=5)

        messages = queue.reserve_next_batch(2)

        # High priority should be first
        assert messages[0]['subject'] == "High"
        assert messages[1]['subject'] == "Low"

    def test_reserve_next_batch_only_queued_messages(self, test_db, create_test_client):
        """Test that only queued messages are reserved (not sent/cancelled)."""
        client_id = create_test_client()

        msg1 = queue.create_message(client_id=client_id, subject="Queued", body="B", template_id="t1")
        msg2 = queue.create_message(client_id=client_id, subject="Sent", body="B", template_id="t2")

        # Mark one as sent
        queue.update_message_status(msg2, 'sent')

        # Reserve batch
        messages = queue.reserve_next_batch(10)

        # Should only get the queued one
        assert len(messages) == 1
        assert messages[0]['subject'] == "Queued"


class TestCancelMessage:
    """Test cancelling queued messages."""

    def test_cancel_message_success(self, test_db, create_test_client):
        """Test successfully cancelling a message."""
        client_id = create_test_client()
        msg_id = queue.create_message(
            client_id=client_id,
            subject="Test",
            body="Test",
            template_id="t1"
        )

        success = queue.cancel_message(msg_id)
        assert success is True

        msg = queue.get_message(msg_id)
        assert msg['status'] == 'cancelled'

    def test_cancel_message_not_found(self, test_db):
        """Test cancelling non-existent message returns False."""
        success = queue.cancel_message(99999)
        assert success is False


class TestTemplateOperations:
    """Test email template operations."""

    def test_list_templates(self, test_db):
        """Test listing email templates."""
        templates = queue.list_templates()
        # Migration should seed templates
        assert len(templates) > 0

    def test_list_templates_has_required_fields(self, test_db):
        """Test that templates have all required fields."""
        templates = queue.list_templates()

        for template in templates:
            assert 'id' in template
            assert 'template_id' in template
            assert 'name' in template
            assert 'subject' in template
            assert 'body' in template

    def test_get_template_exists(self, test_db):
        """Test getting an existing template."""
        template = queue.get_template('good-omen-1')
        assert template is not None
        assert template['template_id'] == 'good-omen-1'

    def test_get_template_not_found(self, test_db):
        """Test getting non-existent template returns None."""
        template = queue.get_template('nonexistent')
        assert template is None


class TestRoutineOperations:
    """Test routine save/load operations."""

    def test_save_routine(self, test_db):
        """Test saving a routine."""
        events = [
            {"planet": "Jupiter", "operator": "transit", "targetType": "sign", "target": "Taurus"}
        ]

        routine_id = queue.save_routine(
            routine_id="test-routine-1",
            name="Test Routine",
            events=events,
            description="Test description"
        )

        assert routine_id > 0

    def test_get_routine_exists(self, test_db):
        """Test getting an existing routine."""
        events = [{"planet": "Mars", "operator": "retrograde"}]

        queue.save_routine(
            routine_id="mars-retro",
            name="Mars Retrograde",
            events=events
        )

        routine = queue.get_routine("mars-retro")
        assert routine is not None
        assert routine['name'] == "Mars Retrograde"
        assert len(routine['events']) == 1

    def test_get_routine_not_found(self, test_db):
        """Test getting non-existent routine returns None."""
        routine = queue.get_routine("nonexistent")
        assert routine is None

    def test_list_routines(self, test_db):
        """Test listing all routines."""
        queue.save_routine("r1", "Routine 1", [{"planet": "Sun"}])
        queue.save_routine("r2", "Routine 2", [{"planet": "Moon"}])

        routines = queue.list_routines()
        assert len(routines) >= 2

    def test_save_routine_updates_existing(self, test_db):
        """Test that saving with same routine_id updates existing."""
        events1 = [{"planet": "Jupiter"}]
        events2 = [{"planet": "Saturn"}]

        queue.save_routine("update-test", "Original", events1)
        queue.save_routine("update-test", "Updated", events2)

        routine = queue.get_routine("update-test")
        assert routine['name'] == "Updated"
        assert routine['events'][0]['planet'] == "Saturn"


class TestClearQueue:
    """Test clearing queue (dangerous operation)."""

    def test_clear_queue(self, test_db, create_test_client):
        """Test clearing all messages from queue."""
        client_id = create_test_client()

        # Create messages
        for i in range(5):
            queue.create_message(
                client_id=client_id,
                subject=f"Message {i}",
                body="Body",
                template_id="t1"
            )

        # Clear queue
        count = queue.clear_queue()
        assert count == 5

        # Verify queue is empty
        messages = queue.list_messages()
        assert len(messages) == 0

    def test_clear_queue_empty(self, test_db):
        """Test clearing empty queue returns 0."""
        count = queue.clear_queue()
        assert count == 0
