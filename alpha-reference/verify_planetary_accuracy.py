#!/usr/bin/env python3
"""
Comprehensive Astrological Accuracy Verification Script
Tests planetary positions, transits, and calculations against Swiss Ephemeris reference data
"""

import sys
import os
import datetime
import swisseph as swe
import math

# Add project root to path
sys.path.append(os.getcwd())

from sandhi_cli import chart

# Setup ephemeris
swe.set_ephe_path(os.path.abspath("./ephe"))
swe.set_sid_mode(swe.SIDM_LAHIRI)
flags = swe.FLG_SWIEPH | swe.FLG_SPEED | swe.FLG_SIDEREAL

def dms_to_decimal(deg, min, sec):
    """Convert DMS to decimal degrees"""
    return deg + min/60.0 + sec/3600.0

def decimal_to_dms(decimal):
    """Convert decimal degrees to DMS"""
    d = int(decimal)
    m = int((decimal - d) * 60)
    s = ((decimal - d) * 60 - m) * 60
    return d, m, s

def calculate_angular_distance(lon1, lon2):
    """Calculate shortest angular distance between two longitudes"""
    diff = abs(lon1 - lon2)
    if diff > 180:
        diff = 360 - diff
    return diff

class AstroVerifier:
    def __init__(self):
        self.test_results = []
        self.total_tests = 0
        self.passed_tests = 0
        self.failed_tests = 0

    def log_test(self, test_name, passed, expected, actual, tolerance, details=""):
        """Log a test result"""
        self.total_tests += 1
        if passed:
            self.passed_tests += 1
            status = "✓ PASS"
        else:
            self.failed_tests += 1
            status = "✗ FAIL"

        result = {
            "name": test_name,
            "status": status,
            "passed": passed,
            "expected": expected,
            "actual": actual,
            "tolerance": tolerance,
            "details": details
        }
        self.test_results.append(result)
        print(f"{status}: {test_name}")
        if not passed:
            print(f"  Expected: {expected}")
            print(f"  Actual: {actual}")
            print(f"  Tolerance: {tolerance}")
            if details:
                print(f"  Details: {details}")

    def test_planetary_positions(self):
        """Test planetary position calculations for specific dates"""
        print("\n=== Testing Planetary Position Accuracy ===\n")

        # Test Case 1: New Year 2026 (midnight UTC)
        test_date = datetime.datetime(2026, 1, 1, 0, 0, 0)
        jd = swe.julday(test_date.year, test_date.month, test_date.day, 0.0)

        # Test each planet
        planets_to_test = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn"]

        for planet_name in planets_to_test:
            planet_code = chart.PLANETS[planet_name]
            res, _ = swe.calc_ut(jd, planet_code, flags)
            longitude = res[0]
            speed = res[3]

            # Get sign
            sign = chart.get_sign_name(longitude)
            sign_degree = longitude % 30

            # Verify longitude is in valid range
            self.log_test(
                f"{planet_name} longitude range (2026-01-01)",
                0 <= longitude < 360,
                "0-360°",
                f"{longitude:.4f}°",
                "Range check",
                f"Sign: {sign} {sign_degree:.2f}°"
            )

            # Verify DMS formatting
            dms_str = chart.dms(longitude)
            d, m, s = decimal_to_dms(longitude)
            expected_dms = f"{d}°{m}'{int(s)}\""

            self.log_test(
                f"{planet_name} DMS formatting",
                dms_str == expected_dms,
                expected_dms,
                dms_str,
                "Exact match"
            )

    def test_retrograde_detection(self):
        """Test retrograde motion detection"""
        print("\n=== Testing Retrograde Detection ===\n")

        # Mercury retrograde station dates from CONFIRMATION.md
        # 2026-02-26 07:00 UTC - Mercury should be retrograde
        retro_date = datetime.datetime(2026, 2, 26, 7, 0, 0)
        jd = swe.julday(retro_date.year, retro_date.month, retro_date.day, 7.0)

        res, _ = swe.calc_ut(jd, chart.PLANETS["Mercury"], flags)
        speed = res[3]
        is_retro = speed < 0

        self.log_test(
            "Mercury retrograde detection (2026-02-26)",
            is_retro,
            "Retrograde (speed < 0)",
            f"Speed: {speed:.6f}°/day, Retrograde: {is_retro}",
            "Binary check",
            "Station retrograde point - speed should be near zero"
        )

        # Test direct motion - one month before
        direct_date = datetime.datetime(2026, 1, 26, 12, 0, 0)
        jd = swe.julday(direct_date.year, direct_date.month, direct_date.day, 12.0)

        res, _ = swe.calc_ut(jd, chart.PLANETS["Mercury"], flags)
        speed = res[3]
        is_direct = speed > 0

        self.log_test(
            "Mercury direct motion (2026-01-26)",
            is_direct,
            "Direct (speed > 0)",
            f"Speed: {speed:.6f}°/day, Direct: {is_direct}",
            "Binary check"
        )

    def test_sign_boundaries(self):
        """Test sign assignment at boundaries"""
        print("\n=== Testing Sign Boundary Calculations ===\n")

        # Test exact boundary cases
        test_cases = [
            (0.0, "Aries", "0° Aries cusp"),
            (29.99999, "Aries", "Last moment of Aries"),
            (30.0, "Taurus", "0° Taurus cusp"),
            (59.99999, "Taurus", "Last moment of Taurus"),
            (60.0, "Gemini", "0° Gemini cusp"),
            (180.0, "Libra", "0° Libra cusp (equinox point)"),
            (270.0, "Capricorn", "0° Capricorn cusp (solstice point)"),
            (359.99999, "Pisces", "Last moment of zodiac")
        ]

        for longitude, expected_sign, description in test_cases:
            actual_sign = chart.get_sign_name(longitude)

            self.log_test(
                f"Sign boundary: {description}",
                actual_sign == expected_sign,
                expected_sign,
                f"{actual_sign} (longitude: {longitude}°)",
                "Exact match"
            )

    def test_conjunction_calculation(self):
        """Test planet-to-planet conjunction calculations"""
        print("\n=== Testing Conjunction Calculations ===\n")

        # From CONFIRMATION.md: 2026-01-03 Jupiter-Moon conjunction
        conj_date = datetime.datetime(2026, 1, 3, 18, 30, 0)
        jd = swe.julday(conj_date.year, conj_date.month, conj_date.day, 18.5)

        # Get Jupiter position
        res_j, _ = swe.calc_ut(jd, chart.PLANETS["Jupiter"], flags)
        jupiter_long = res_j[0]

        # Get Moon position
        res_m, _ = swe.calc_ut(jd, chart.PLANETS["Moon"], flags)
        moon_long = res_m[0]

        # Calculate difference
        diff = calculate_angular_distance(jupiter_long, moon_long)

        # Should be within 3° orb
        within_orb = diff < 3.0

        self.log_test(
            "Jupiter-Moon conjunction orb (2026-01-03)",
            within_orb,
            "< 3.0°",
            f"{diff:.2f}°",
            "3° orb",
            f"Jupiter: {jupiter_long:.2f}°, Moon: {moon_long:.2f}°"
        )

        # Verify both planets are in same sign
        jupiter_sign = chart.get_sign_name(jupiter_long)
        moon_sign = chart.get_sign_name(moon_long)

        self.log_test(
            "Jupiter-Moon same sign (2026-01-03)",
            jupiter_sign == moon_sign,
            "Same sign",
            f"Jupiter: {jupiter_sign}, Moon: {moon_sign}",
            "Sign match"
        )

    def test_house_calculations(self):
        """Test Vedic whole sign house system"""
        print("\n=== Testing House System Calculations ===\n")

        # If Ascendant is in Aries (sign_id = 0)
        # Then planet in Aries is in House 1, Taurus is House 2, etc.
        asc_sign_index = 0  # Aries

        test_cases = [
            (0, 1, "Planet in same sign as Ascendant = House 1"),
            (1, 2, "Planet in next sign = House 2"),
            (6, 7, "Planet 6 signs away = House 7 (opposition)"),
            (11, 12, "Planet 11 signs away = House 12"),
        ]

        for planet_sign_index, expected_house, description in test_cases:
            actual_house = chart.get_house_number(asc_sign_index, planet_sign_index)

            self.log_test(
                f"House calculation: {description}",
                actual_house == expected_house,
                f"House {expected_house}",
                f"House {actual_house}",
                "Exact match"
            )

    def test_ayanamsa_calculation(self):
        """Test Lahiri ayanamsa value"""
        print("\n=== Testing Ayanamsa Calculation ===\n")

        # Test for Jan 1, 2026
        test_date = datetime.datetime(2026, 1, 1, 0, 0, 0)
        jd = swe.julday(test_date.year, test_date.month, test_date.day, 0.0)

        ayanamsa = swe.get_ayanamsa_ut(jd)

        # Lahiri ayanamsa for 2026 should be approximately 24.14° (increases ~50.3" per year)
        # Reference: ~24.14° for 2026
        expected_range_min = 24.10
        expected_range_max = 24.20

        within_range = expected_range_min <= ayanamsa <= expected_range_max

        self.log_test(
            "Lahiri ayanamsa value (2026-01-01)",
            within_range,
            f"{expected_range_min}° to {expected_range_max}°",
            f"{ayanamsa:.4f}°",
            "±0.05°",
            "Lahiri ayanamsa for Sidereal zodiac"
        )

    def test_natal_chart_sample(self):
        """Test natal chart calculation with known birth data"""
        print("\n=== Testing Natal Chart Calculation ===\n")

        # Test with sample birth data
        # Using a known date/time/location to verify full chart calculation
        try:
            chart_data = chart.calculate_chart_data(
                name="Test Person",
                dob_str="01/01/1990",
                time_str="12:00",
                city="London",
                country="UK"
            )

            # Verify structure
            has_metadata = "metadata" in chart_data
            has_ascendant = "ascendant" in chart_data
            has_planets = "planetary_positions" in chart_data

            self.log_test(
                "Natal chart structure - metadata",
                has_metadata,
                "Present",
                "Present" if has_metadata else "Missing",
                "Structural check"
            )

            self.log_test(
                "Natal chart structure - ascendant",
                has_ascendant,
                "Present",
                "Present" if has_ascendant else "Missing",
                "Structural check"
            )

            self.log_test(
                "Natal chart structure - planetary positions",
                has_planets,
                "Present",
                "Present" if has_planets else "Missing",
                "Structural check"
            )

            # Verify all planets are calculated
            expected_planets = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Rahu", "Ketu"]
            planets_present = all(p in chart_data["planetary_positions"] for p in expected_planets)

            self.log_test(
                "All Vedic planets calculated",
                planets_present,
                f"{len(expected_planets)} planets",
                f"{len([p for p in expected_planets if p in chart_data['planetary_positions']])} planets",
                "Count match",
                f"Expected: {', '.join(expected_planets)}"
            )

            # Verify Ketu is 180° opposite Rahu
            if planets_present:
                rahu_long = chart_data["planetary_positions"]["Rahu"]["longitude"]
                ketu_long = chart_data["planetary_positions"]["Ketu"]["longitude"]
                expected_ketu = (rahu_long + 180.0) % 360.0

                ketu_diff = abs(ketu_long - expected_ketu)

                self.log_test(
                    "Ketu opposite Rahu (180° axis)",
                    ketu_diff < 0.01,
                    f"{expected_ketu:.2f}°",
                    f"{ketu_long:.2f}°",
                    "< 0.01°",
                    "Ketu should be geometrically opposite Rahu"
                )

        except Exception as e:
            self.log_test(
                "Natal chart calculation (geocoding and calculation)",
                False,
                "Success",
                f"Error: {str(e)}",
                "No error",
                "Full chart calculation including geocoding"
            )

    def test_mercury_retrograde_dates(self):
        """Test Mercury retrograde station dates for 2026"""
        print("\n=== Testing Mercury Retrograde Station Dates ===\n")

        # Expected from CONFIRMATION.md
        expected_retro_dates = [
            datetime.datetime(2026, 2, 26, 7, 0),
            datetime.datetime(2026, 6, 29, 18, 0),
            datetime.datetime(2026, 10, 24, 7, 30)
        ]

        for i, retro_date in enumerate(expected_retro_dates, 1):
            jd = swe.julday(retro_date.year, retro_date.month, retro_date.day,
                           retro_date.hour + retro_date.minute/60.0)

            res, _ = swe.calc_ut(jd, chart.PLANETS["Mercury"], flags)
            speed = res[3]
            longitude = res[0]

            # At station point, speed should be very close to zero
            is_station = abs(speed) < 0.1  # Within 0.1°/day is considered station

            self.log_test(
                f"Mercury retrograde station #{i} ({retro_date.strftime('%Y-%m-%d')})",
                is_station,
                "Speed ≈ 0°/day (station point)",
                f"Speed: {speed:.4f}°/day, Position: {longitude:.2f}°",
                "< 0.1°/day",
                f"Station retrograde point - planet appears stationary before reversing"
            )

    def test_timing_precision(self):
        """Test event timing precision (target: ±30 minutes)"""
        print("\n=== Testing Event Timing Precision ===\n")

        # Test Moon's position changes over 30-minute intervals
        # Moon moves ~0.5° per hour, so 30 min = ~0.25°

        test_date = datetime.datetime(2026, 3, 1, 12, 0, 0)

        # Position at T+0
        jd1 = swe.julday(test_date.year, test_date.month, test_date.day, 12.0)
        res1, _ = swe.calc_ut(jd1, chart.PLANETS["Moon"], flags)
        moon_pos_1 = res1[0]

        # Position at T+30min
        jd2 = swe.julday(test_date.year, test_date.month, test_date.day, 12.5)
        res2, _ = swe.calc_ut(jd2, chart.PLANETS["Moon"], flags)
        moon_pos_2 = res2[0]

        # Calculate movement
        moon_movement = abs(moon_pos_2 - moon_pos_1)

        # Expected: approximately 0.25° in 30 minutes
        expected_movement = 0.25
        tolerance = 0.05

        within_tolerance = abs(moon_movement - expected_movement) < tolerance

        self.log_test(
            "Moon movement in 30 minutes",
            within_tolerance,
            f"~{expected_movement}° ± {tolerance}°",
            f"{moon_movement:.4f}°",
            f"±{tolerance}°",
            "Validates 30-minute precision is meaningful for Moon transits"
        )

    def generate_report(self):
        """Generate comprehensive verification report"""
        print("\n" + "="*70)
        print("ASTROLOGICAL ACCURACY VERIFICATION REPORT")
        print("="*70)
        print(f"\nTotal Tests: {self.total_tests}")
        print(f"Passed: {self.passed_tests} (✓)")
        print(f"Failed: {self.failed_tests} (✗)")

        if self.total_tests > 0:
            pass_rate = (self.passed_tests / self.total_tests) * 100
            print(f"Pass Rate: {pass_rate:.1f}%\n")

        if self.failed_tests > 0:
            print("\n" + "="*70)
            print("FAILED TESTS SUMMARY")
            print("="*70)
            for result in self.test_results:
                if not result["passed"]:
                    print(f"\n✗ {result['name']}")
                    print(f"  Expected: {result['expected']}")
                    print(f"  Actual: {result['actual']}")
                    print(f"  Tolerance: {result['tolerance']}")
                    if result["details"]:
                        print(f"  Details: {result['details']}")

        print("\n" + "="*70)
        print("VERIFICATION COMPLETE")
        print("="*70)

        return {
            "total": self.total_tests,
            "passed": self.passed_tests,
            "failed": self.failed_tests,
            "pass_rate": (self.passed_tests / self.total_tests * 100) if self.total_tests > 0 else 0,
            "results": self.test_results
        }

def main():
    print("="*70)
    print("SANDHI ASTROLOGICAL ACCURACY VERIFICATION")
    print("Testing calculations against Swiss Ephemeris (Sidereal/Lahiri)")
    print("="*70)

    verifier = AstroVerifier()

    # Run all test suites
    verifier.test_planetary_positions()
    verifier.test_retrograde_detection()
    verifier.test_sign_boundaries()
    verifier.test_conjunction_calculation()
    verifier.test_house_calculations()
    verifier.test_ayanamsa_calculation()
    verifier.test_natal_chart_sample()
    verifier.test_mercury_retrograde_dates()
    verifier.test_timing_precision()

    # Generate final report
    report = verifier.generate_report()

    # Exit with error code if tests failed
    if report["failed"] > 0:
        sys.exit(1)
    else:
        sys.exit(0)

if __name__ == "__main__":
    main()
