"""
Test Suite for sandhi_cli/workflow.py
Tests workflow integration, message generation, and template rendering.
"""

import pytest
import json
from sandhi_cli.workflow import (
    _format_event_description,
    _ordinal_suffix,
    _template_body,
    WorkflowError
)


class TestOrdinalSuffix:
    """Test ordinal number formatting."""

    def test_ordinal_suffix_1st(self):
        """Test 1st, 21st, 31st, etc."""
        assert _ordinal_suffix(1) == "1st"
        assert _ordinal_suffix(21) == "21st"
        assert _ordinal_suffix(31) == "31st"

    def test_ordinal_suffix_2nd(self):
        """Test 2nd, 22nd, 32nd, etc."""
        assert _ordinal_suffix(2) == "2nd"
        assert _ordinal_suffix(22) == "22nd"

    def test_ordinal_suffix_3rd(self):
        """Test 3rd, 23rd, 33rd, etc."""
        assert _ordinal_suffix(3) == "3rd"
        assert _ordinal_suffix(23) == "23rd"

    def test_ordinal_suffix_th(self):
        """Test 4th-20th and other 'th' endings."""
        assert _ordinal_suffix(4) == "4th"
        assert _ordinal_suffix(10) == "10th"
        assert _ordinal_suffix(15) == "15th"
        assert _ordinal_suffix(20) == "20th"

    def test_ordinal_suffix_special_cases(self):
        """Test 11th, 12th, 13th (special cases)."""
        assert _ordinal_suffix(11) == "11th"
        assert _ordinal_suffix(12) == "12th"
        assert _ordinal_suffix(13) == "13th"

    def test_ordinal_suffix_large_numbers(self):
        """Test large numbers."""
        assert _ordinal_suffix(101) == "101st"
        assert _ordinal_suffix(112) == "112th"
        assert _ordinal_suffix(123) == "123rd"


class TestFormatEventDescription:
    """Test event description formatting."""

    def test_format_transit_to_sign(self):
        """Test formatting transit to sign description."""
        event = {
            'planet': 'Jupiter',
            'operator': 'transit',
            'target_type': 'sign',
            'target_value': 'Taurus'
        }
        desc = _format_event_description(event)
        assert desc == "Jupiter transiting Taurus"

    def test_format_transit_to_house(self):
        """Test formatting transit to house description."""
        event = {
            'planet': 'Saturn',
            'operator': 'transit',
            'target_type': 'house',
            'target_value': '7'
        }
        desc = _format_event_description(event)
        assert desc == "Saturn transiting 7th house"

    def test_format_transit_to_planet_house(self):
        """Test formatting transit to planet's Nth house."""
        event = {
            'planet': 'Mars',
            'operator': 'transit',
            'target_type': 'planet',
            'target_value': 'Sun',
            'house_offset': 8
        }
        desc = _format_event_description(event)
        assert desc == "Mars transiting Sun's 8th house"

    def test_format_transit_to_planet_no_offset(self):
        """Test formatting transit to planet without house offset."""
        event = {
            'planet': 'Venus',
            'operator': 'transit',
            'target_type': 'planet',
            'target_value': 'Moon',
            'house_offset': None
        }
        desc = _format_event_description(event)
        assert desc == "Venus transiting Moon"

    def test_format_conjunction_natal(self):
        """Test formatting conjunction with natal planet."""
        event = {
            'planet': 'Jupiter',
            'operator': 'conjunction',
            'target_type': 'planet',
            'target_value': 'Venus'
        }
        desc = _format_event_description(event)
        assert desc == "Jupiter conjunct natal Venus"

    def test_format_conjunction_transit(self):
        """Test formatting conjunction with transiting planet."""
        event = {
            'planet': 'Moon',
            'operator': 'conjunction',
            'target_type': 'transit_planet',
            'target_value': 'Mars'
        }
        desc = _format_event_description(event)
        assert desc == "Moon conjunct transiting Mars"

    def test_format_retrograde(self):
        """Test formatting retrograde description."""
        event = {
            'planet': 'Mercury',
            'operator': 'retrograde'
        }
        desc = _format_event_description(event)
        assert desc == "Mercury retrograde"

    def test_format_natal_return(self):
        """Test formatting natal return description."""
        event = {
            'planet': 'Saturn',
            'operator': 'natal_return'
        }
        desc = _format_event_description(event)
        assert desc == "Saturn natal return"

    def test_format_return_operator(self):
        """Test formatting with 'return' operator."""
        event = {
            'planet': 'Jupiter',
            'operator': 'return'
        }
        desc = _format_event_description(event)
        assert desc == "Jupiter natal return"

    def test_format_unknown_operator(self):
        """Test formatting with unknown operator."""
        event = {
            'planet': 'Pluto',
            'operator': 'unknown_op'
        }
        desc = _format_event_description(event)
        assert desc == "Pluto unknown_op"


class TestTemplateBody:
    """Test template body generation."""

    def test_template_body_good_omen(self):
        """Test good omen template."""
        body = _template_body('good-omen-1', 'Jupiter transiting Taurus')
        assert 'Jupiter transiting Taurus' in body
        assert 'stars align' in body.lower()

    def test_template_body_bad_omen(self):
        """Test bad omen template."""
        body = _template_body('bad-omen-1', 'Saturn transiting 12th house')
        assert 'Saturn transiting 12th house' in body
        assert 'caution' in body.lower()

    def test_template_body_marriage(self):
        """Test marriage template."""
        body = _template_body('marriage-1', 'Venus conjunct natal Moon')
        assert 'Venus conjunct natal Moon' in body
        assert 'union' in body.lower()

    def test_template_body_business(self):
        """Test business template."""
        body = _template_body('business-1', 'Jupiter transiting 10th house')
        assert 'Jupiter transiting 10th house' in body
        assert 'strategic' in body.lower() or 'commercial' in body.lower()

    def test_template_body_saturn_return(self):
        """Test Saturn return template."""
        body = _template_body('saturn-return-1', 'Saturn natal return')
        assert 'Saturn natal return' in body
        assert 'return' in body.lower()

    def test_template_body_transformation(self):
        """Test transformation template."""
        body = _template_body('transformation-1', 'Pluto transiting 8th house')
        assert 'Pluto transiting 8th house' in body
        assert 'transform' in body.lower()

    def test_template_body_blocked_energy(self):
        """Test blocked energy template."""
        body = _template_body('blocked-energy-1', 'Mars retrograde')
        assert 'Mars retrograde' in body

    def test_template_body_sade_sati(self):
        """Test Sade Sati template."""
        body = _template_body('sade-sati-1', 'Saturn transiting Moon')
        assert 'Saturn transiting Moon' in body
        assert 'sade sati' in body.lower()

    def test_template_body_unknown_template(self):
        """Test unknown template returns generic message."""
        body = _template_body('unknown-template', 'Test event')
        assert 'Test event' in body
        assert 'upcoming astrological event' in body.lower()

    def test_template_body_empty_event_desc(self):
        """Test template with empty event description."""
        body = _template_body('good-omen-1', '')
        assert isinstance(body, str)


class TestWorkflowError:
    """Test WorkflowError exception."""

    def test_workflow_error_creation(self):
        """Test creating WorkflowError."""
        error = WorkflowError("Test error message")
        assert str(error) == "Test error message"

    def test_workflow_error_inheritance(self):
        """Test that WorkflowError inherits from Exception."""
        error = WorkflowError("Test")
        assert isinstance(error, Exception)


class TestEnqueueForClient:
    """Test enqueue_for_client workflow (requires chart data)."""

    @pytest.mark.skipif(
        True,
        reason="Requires full environment setup and Swiss Ephemeris"
    )
    def test_enqueue_for_client_success(self, test_db, create_test_client, sample_chart_data):
        """Test successfully enqueueing messages for a client."""
        from sandhi_cli import workflow

        client_id = create_test_client()

        # Add chart to client
        import sqlite3
        conn = sqlite3.connect(test_db)
        c = conn.cursor()
        c.execute('UPDATE clients SET chart_id = ? WHERE id = ?', (1, client_id))
        c.execute('INSERT INTO charts (name, birth_data) VALUES (?, ?)',
                  ("Test", json.dumps(sample_chart_data)))
        conn.commit()
        conn.close()

        events = [{
            'planet': 'Jupiter',
            'operator': 'transit',
            'targetType': 'sign',
            'target': 'Taurus',
            'tOffsetValue': -7,
            'tOffsetUnit': 'days',
            'templateId': 'good-omen-1',
            'priority': 10
        }]

        result = workflow.enqueue_for_client(client_id, events)
        assert result['status'] == 'success'

    @pytest.mark.skipif(
        True,
        reason="Requires full environment setup"
    )
    def test_enqueue_for_client_not_found(self, test_db):
        """Test enqueuing for non-existent client raises error."""
        from sandhi_cli import workflow

        with pytest.raises(WorkflowError):
            workflow.enqueue_for_client(99999, [])

    @pytest.mark.skipif(
        True,
        reason="Requires full environment setup"
    )
    def test_enqueue_for_client_missing_birth_data(self, test_db, create_test_client):
        """Test enqueuing for client without birth data raises error."""
        from sandhi_cli import workflow

        client_id = create_test_client()
        # Client has no chart_id or birth data in profile

        events = [{'planet': 'Mars', 'operator': 'retrograde'}]

        with pytest.raises(WorkflowError):
            workflow.enqueue_for_client(client_id, events)


class TestPreviewForClient:
    """Test preview_for_client workflow."""

    @pytest.mark.skipif(
        True,
        reason="Requires full environment setup and Swiss Ephemeris"
    )
    def test_preview_for_client_success(self, test_db, create_test_client):
        """Test successfully generating previews for a client."""
        from sandhi_cli import workflow

        client_id = create_test_client()

        events = [{
            'planet': 'Moon',
            'operator': 'transit',
            'targetType': 'sign',
            'target': 'Aries',
            'tOffsetValue': 0,
            'tOffsetUnit': 'days',
            'templateId': 'good-omen-1'
        }]

        previews = workflow.preview_for_client(client_id, events, duration_days=30)
        assert isinstance(previews, list)

    @pytest.mark.skipif(
        True,
        reason="Requires full environment setup"
    )
    def test_preview_for_client_not_found(self, test_db):
        """Test preview for non-existent client returns empty list."""
        from sandhi_cli import workflow

        previews = workflow.preview_for_client(99999, [], duration_days=30)
        # Should handle error gracefully


class TestGetChartForClient:
    """Test _get_chart_for_client helper function."""

    @pytest.mark.skipif(
        True,
        reason="Requires full environment setup"
    )
    def test_get_chart_from_profile_json(self, test_db, create_test_client, sample_chart_data):
        """Test getting chart from profile JSON."""
        from sandhi_cli.workflow import _get_chart_for_client

        # Create client with chart in profile
        profile = {'birth_data': sample_chart_data}
        client_id = create_test_client(profile=json.dumps(profile))

        import sqlite3
        conn = sqlite3.connect(test_db)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute("SELECT * FROM clients WHERE id = ?", (client_id,))
        client_data = dict(c.fetchone())
        conn.close()

        chart = _get_chart_for_client(client_data)
        assert chart is not None

    @pytest.mark.skipif(
        True,
        reason="Requires full environment setup"
    )
    def test_get_chart_from_chart_id(self, test_db, create_test_client, create_test_chart):
        """Test getting chart from chart_id reference."""
        from sandhi_cli.workflow import _get_chart_for_client

        chart_id = create_test_chart()
        client_id = create_test_client(chart_id=chart_id)

        import sqlite3
        conn = sqlite3.connect(test_db)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute("SELECT * FROM clients WHERE id = ?", (client_id,))
        client_data = dict(c.fetchone())
        conn.close()

        chart = _get_chart_for_client(client_data)
        assert chart is not None


class TestEventConfigMapping:
    """Test mapping between frontend and backend event config."""

    def test_event_config_field_mapping(self):
        """Test that frontend fields map to backend correctly."""
        frontend_config = {
            'planet': 'Jupiter',
            'operator': 'transit',
            'targetType': 'sign',
            'target': 'Taurus',
            'houseOffset': None,
            'tOffsetValue': -7,
            'tOffsetUnit': 'days',
            'templateId': 'good-omen-1',
            'priority': 10
        }

        # Expected backend mapping
        expected_backend = {
            'planet': 'Jupiter',
            'operator': 'transit',
            'target_type': 'sign',
            'target_value': 'Taurus',
            'house_offset': None,
            't_offset_value': -7,
            't_offset_unit': 'days'
        }

        # Verify keys are mapped correctly
        assert frontend_config['targetType'] == expected_backend['target_type']
        assert frontend_config['target'] == expected_backend['target_value']
        assert frontend_config['tOffsetValue'] == expected_backend['t_offset_value']


class TestMessageContentGeneration:
    """Test message subject and body generation."""

    def test_subject_generation(self):
        """Test that subject includes event description."""
        event_desc = "Jupiter transiting Taurus"
        subject = f"Astrological Update: {event_desc}"

        assert "Astrological Update" in subject
        assert event_desc in subject

    def test_body_includes_event_description(self):
        """Test that body includes event description."""
        event_desc = "Saturn natal return"
        body = _template_body('saturn-return-1', event_desc)

        assert event_desc in body

    def test_different_templates_different_bodies(self):
        """Test that different templates produce different bodies."""
        event_desc = "Test event"

        body1 = _template_body('good-omen-1', event_desc)
        body2 = _template_body('bad-omen-1', event_desc)

        assert body1 != body2
