"""
Test Suite for sandhi_cli/chart.py
Tests astrological chart calculations, planetary positions, and zodiac logic.
"""

import pytest
from datetime import datetime
from sandhi_cli.chart import (
    get_sign_name,
    get_house_number,
    dms,
    calculate_chart_data,
    SIGNS,
    PLANETS
)


class TestSignLogic:
    """Test zodiac sign calculation functions."""

    def test_get_sign_name_aries(self):
        """Test getting Aries from 0-30 degrees."""
        assert get_sign_name(0) == "Aries"
        assert get_sign_name(15) == "Aries"
        assert get_sign_name(29.9) == "Aries"

    def test_get_sign_name_taurus(self):
        """Test getting Taurus from 30-60 degrees."""
        assert get_sign_name(30) == "Taurus"
        assert get_sign_name(45) == "Taurus"
        assert get_sign_name(59.9) == "Taurus"

    def test_get_sign_name_pisces(self):
        """Test getting Pisces from 330-360 degrees."""
        assert get_sign_name(330) == "Pisces"
        assert get_sign_name(345) == "Pisces"
        assert get_sign_name(359.9) == "Pisces"

    def test_get_sign_name_boundary(self):
        """Test sign boundaries at exact 30-degree marks."""
        assert get_sign_name(30) == "Taurus"
        assert get_sign_name(60) == "Gemini"
        assert get_sign_name(90) == "Cancer"
        assert get_sign_name(120) == "Leo"
        assert get_sign_name(150) == "Virgo"
        assert get_sign_name(180) == "Libra"
        assert get_sign_name(210) == "Scorpio"
        assert get_sign_name(240) == "Sagittarius"
        assert get_sign_name(270) == "Capricorn"
        assert get_sign_name(300) == "Aquarius"

    def test_signs_list_has_12_elements(self):
        """Test that SIGNS constant has all 12 zodiac signs."""
        assert len(SIGNS) == 12


class TestHouseCalculation:
    """Test Vedic whole sign house system calculations."""

    def test_house_calculation_same_sign(self):
        """Test planet in same sign as ascendant is in house 1."""
        asc_sign_index = 0  # Aries
        planet_sign_index = 0  # Aries
        assert get_house_number(asc_sign_index, planet_sign_index) == 1

    def test_house_calculation_next_sign(self):
        """Test planet in next sign from ascendant is in house 2."""
        asc_sign_index = 0  # Aries
        planet_sign_index = 1  # Taurus
        assert get_house_number(asc_sign_index, planet_sign_index) == 2

    def test_house_calculation_opposite_sign(self):
        """Test planet in opposite sign is in house 7."""
        asc_sign_index = 0  # Aries
        planet_sign_index = 6  # Libra
        assert get_house_number(asc_sign_index, planet_sign_index) == 7

    def test_house_calculation_wraparound(self):
        """Test house calculation wraps around correctly."""
        asc_sign_index = 11  # Pisces
        planet_sign_index = 0  # Aries
        assert get_house_number(asc_sign_index, planet_sign_index) == 2

    def test_house_calculation_12th_house(self):
        """Test planet in 12th house from ascendant."""
        asc_sign_index = 0  # Aries
        planet_sign_index = 11  # Pisces
        assert get_house_number(asc_sign_index, planet_sign_index) == 12

    def test_all_houses_from_aries_ascendant(self):
        """Test all 12 houses from Aries ascendant."""
        asc_sign_index = 0
        for i in range(12):
            house = get_house_number(asc_sign_index, i)
            assert house == i + 1


class TestDMSFormatting:
    """Test Degree-Minute-Second formatting."""

    def test_dms_zero(self):
        """Test formatting 0 degrees."""
        result = dms(0)
        assert result == "0°0'0\""

    def test_dms_whole_degrees(self):
        """Test formatting whole degrees."""
        result = dms(30)
        assert "30°" in result
        assert "0'" in result

    def test_dms_with_minutes(self):
        """Test formatting degrees with minutes."""
        result = dms(30.5)
        assert "30°" in result
        assert "30'" in result  # 0.5 * 60 = 30 minutes

    def test_dms_with_seconds(self):
        """Test formatting degrees with minutes and seconds."""
        result = dms(15.2583)
        assert "15°" in result
        # Should have minutes and seconds

    def test_dms_large_value(self):
        """Test formatting large degree values."""
        result = dms(359.9999)
        assert "359°" in result


class TestPlanetsConstant:
    """Test PLANETS constant and planet codes."""

    def test_planets_has_all_bodies(self):
        """Test that PLANETS includes all major bodies."""
        required_planets = [
            "Sun", "Moon", "Mercury", "Venus", "Mars",
            "Jupiter", "Saturn", "Rahu", "Ketu"
        ]
        for planet in required_planets:
            assert planet in PLANETS

    def test_planets_includes_outer_planets(self):
        """Test that outer planets are included."""
        assert "Uranus" in PLANETS
        assert "Neptune" in PLANETS
        assert "Pluto" in PLANETS

    def test_ketu_is_none(self):
        """Test that Ketu has None as code (calculated from Rahu)."""
        assert PLANETS["Ketu"] is None


class TestChartCalculation:
    """Test full chart calculation (requires Swiss Ephemeris files)."""

    @pytest.mark.skipif(
        True,
        reason="Requires Swiss Ephemeris files and network for geocoding"
    )
    def test_calculate_chart_data_basic(self):
        """Test basic chart calculation."""
        chart = calculate_chart_data(
            "Test Person",
            "15/01/1990",
            "14:30",
            "Melbourne",
            "Australia"
        )

        assert chart is not None
        assert 'metadata' in chart
        assert 'ascendant' in chart
        assert 'planetary_positions' in chart

    @pytest.mark.skipif(
        True,
        reason="Requires Swiss Ephemeris files and network for geocoding"
    )
    def test_calculate_chart_metadata(self):
        """Test that chart metadata is complete."""
        chart = calculate_chart_data(
            "Test Person",
            "15/01/1990",
            "14:30",
            "Sydney",
            "Australia"
        )

        metadata = chart['metadata']
        assert metadata['name'] == "Test Person"
        assert 'datetime_utc' in metadata
        assert 'location' in metadata
        assert 'ayanamsa' in metadata
        assert 'julian_day' in metadata

    @pytest.mark.skipif(
        True,
        reason="Requires Swiss Ephemeris files and network for geocoding"
    )
    def test_calculate_chart_ascendant(self):
        """Test that ascendant is calculated correctly."""
        chart = calculate_chart_data(
            "Test Person",
            "15/01/1990",
            "14:30",
            "Melbourne",
            "Australia"
        )

        asc = chart['ascendant']
        assert 'longitude' in asc
        assert 'sign' in asc
        assert 'sign_id' in asc
        assert 0 <= asc['longitude'] < 360
        assert 0 <= asc['sign_id'] < 12
        assert asc['sign'] in SIGNS

    @pytest.mark.skipif(
        True,
        reason="Requires Swiss Ephemeris files and network for geocoding"
    )
    def test_calculate_chart_planetary_positions(self):
        """Test that all planets are calculated."""
        chart = calculate_chart_data(
            "Test Person",
            "15/01/1990",
            "14:30",
            "Melbourne",
            "Australia"
        )

        positions = chart['planetary_positions']

        # Check all major planets are present
        for planet in ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn"]:
            assert planet in positions
            p = positions[planet]
            assert 'longitude' in p
            assert 'sign' in p
            assert 'house' in p
            assert 'retrograde' in p
            assert 'speed' in p

    @pytest.mark.skipif(
        True,
        reason="Requires Swiss Ephemeris files and network for geocoding"
    )
    def test_calculate_chart_ketu_opposite_rahu(self):
        """Test that Ketu is 180 degrees opposite to Rahu."""
        chart = calculate_chart_data(
            "Test Person",
            "15/01/1990",
            "14:30",
            "Melbourne",
            "Australia"
        )

        rahu_long = chart['planetary_positions']['Rahu']['longitude']
        ketu_long = chart['planetary_positions']['Ketu']['longitude']

        # Ketu should be 180 degrees from Rahu
        diff = abs(rahu_long - ketu_long)
        if diff > 180:
            diff = 360 - diff
        assert abs(diff - 180) < 1  # Within 1 degree tolerance


class TestChartDataStructure:
    """Test chart data structure validation."""

    def test_chart_has_required_top_level_keys(self, sample_chart_data):
        """Test that chart has all required top-level keys."""
        assert 'metadata' in sample_chart_data
        assert 'ascendant' in sample_chart_data
        assert 'planetary_positions' in sample_chart_data

    def test_metadata_structure(self, sample_chart_data):
        """Test metadata structure."""
        metadata = sample_chart_data['metadata']
        assert 'name' in metadata
        assert 'datetime_utc' in metadata
        assert 'location' in metadata

    def test_location_structure(self, sample_chart_data):
        """Test location structure in metadata."""
        location = sample_chart_data['metadata']['location']
        assert 'city' in location
        assert 'country' in location
        assert 'lat' in location
        assert 'lng' in location

    def test_ascendant_structure(self, sample_chart_data):
        """Test ascendant structure."""
        asc = sample_chart_data['ascendant']
        assert 'longitude' in asc
        assert 'sign' in asc
        assert 'sign_id' in asc
        assert 0 <= asc['sign_id'] < 12

    def test_planetary_position_structure(self, sample_chart_data):
        """Test structure of planetary positions."""
        sun = sample_chart_data['planetary_positions']['Sun']
        assert 'longitude' in sun
        assert 'sign' in sun
        assert 'sign_id' in sun
        assert 'house' in sun
        assert 'retrograde' in sun
        assert 'speed' in sun

    def test_all_planets_have_positions(self, sample_chart_data):
        """Test that all major planets have position data."""
        positions = sample_chart_data['planetary_positions']
        major_planets = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn"]

        for planet in major_planets:
            assert planet in positions
            assert 'longitude' in positions[planet]
            assert 'house' in positions[planet]


class TestRetrogradePlanets:
    """Test retrograde detection."""

    def test_retrograde_detected_from_negative_speed(self, sample_chart_data):
        """Test that retrograde is detected from negative speed."""
        # Jupiter is retrograde in sample data
        jupiter = sample_chart_data['planetary_positions']['Jupiter']
        assert jupiter['retrograde'] is True
        assert jupiter['speed'] < 0

    def test_direct_planet_positive_speed(self, sample_chart_data):
        """Test that direct planets have positive speed."""
        sun = sample_chart_data['planetary_positions']['Sun']
        assert sun['retrograde'] is False
        assert sun['speed'] > 0

    def test_rahu_always_retrograde(self, sample_chart_data):
        """Test that Rahu is always retrograde (by convention)."""
        rahu = sample_chart_data['planetary_positions']['Rahu']
        assert rahu['retrograde'] is True
        assert rahu['speed'] < 0


class TestEdgeCases:
    """Test edge cases in chart calculations."""

    @pytest.mark.skipif(
        True,
        reason="Requires Swiss Ephemeris files and network for geocoding"
    )
    def test_midnight_birth(self):
        """Test chart calculation for midnight birth."""
        chart = calculate_chart_data(
            "Midnight Baby",
            "01/01/2000",
            "00:00",
            "Sydney",
            "Australia"
        )
        assert chart is not None

    @pytest.mark.skipif(
        True,
        reason="Requires Swiss Ephemeris files and network for geocoding"
    )
    def test_noon_birth(self):
        """Test chart calculation for noon birth."""
        chart = calculate_chart_data(
            "Noon Baby",
            "01/01/2000",
            "12:00",
            "Sydney",
            "Australia"
        )
        assert chart is not None

    @pytest.mark.skipif(
        True,
        reason="Requires Swiss Ephemeris files and network for geocoding"
    )
    def test_invalid_location_raises_error(self):
        """Test that invalid location raises ValueError."""
        with pytest.raises(ValueError):
            calculate_chart_data(
                "Test",
                "01/01/2000",
                "12:00",
                "NonExistentCity",
                "NonExistentCountry"
            )

    @pytest.mark.skipif(
        True,
        reason="Requires Swiss Ephemeris files and network for geocoding"
    )
    def test_future_date(self):
        """Test chart calculation for future date."""
        chart = calculate_chart_data(
            "Future Person",
            "01/01/2050",
            "12:00",
            "Melbourne",
            "Australia"
        )
        assert chart is not None

    def test_longitude_within_bounds(self, sample_chart_data):
        """Test that all longitudes are within 0-360 degrees."""
        positions = sample_chart_data['planetary_positions']

        for planet, data in positions.items():
            assert 0 <= data['longitude'] < 360, f"{planet} longitude out of bounds"

    def test_house_within_bounds(self, sample_chart_data):
        """Test that all house numbers are 1-12."""
        positions = sample_chart_data['planetary_positions']

        for planet, data in positions.items():
            assert 1 <= data['house'] <= 12, f"{planet} house number out of bounds"

    def test_sign_id_matches_sign_name(self, sample_chart_data):
        """Test that sign_id corresponds to correct sign name."""
        positions = sample_chart_data['planetary_positions']

        for planet, data in positions.items():
            expected_sign = SIGNS[data['sign_id']]
            assert data['sign'] == expected_sign, f"{planet} sign mismatch"
