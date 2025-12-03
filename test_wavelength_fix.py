#!/usr/bin/env python3
"""Test the wavelength filtering fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

try:
    from vald3_reader import VALD3Reader
    print("✓ Successfully imported vald3_reader module")
except ImportError as e:
    print(f"✗ Failed to import vald3_reader: {e}")
    sys.exit(1)

def test_wavelength_filtering():
    """Test if wavelength filtering is now working correctly."""
    data_file = Path("/Users/tom/VALD3/CVALD3/ATOMS/H_lines_NIST+Kurucz.CVALD3")
    desc_file = Path("/Users/tom/VALD3/CVALD3/ATOMS/H_lines_NIST+Kurucz.DSC3")

    if not (data_file.exists() and desc_file.exists()):
        print("✗ VALD3 files not found")
        return

    reader = VALD3Reader(data_file, desc_file)

    # Test various wavelength ranges - these should give different results now
    test_ranges = [
        (6562.5, 6563.5, "H-alpha line (6562.5-6563.5 Å)"),
        (4860.0, 4862.0, "H-beta line (4860-4862 Å)"),
        (4340.0, 4342.0, "H-gamma line (4340-4342 Å)"),
        (4101.0, 4102.0, "H-delta line (4101-4102 Å)"),
        (3970.0, 3971.0, "H-epsilon line (3970-3971 Å)"),
        (1000.0, 2000.0, "Far UV (1000-2000 Å)"),
        (4000.0, 5000.0, "Blue-Green (4000-5000 Å)"),
        (6000.0, 7000.0, "Red (6000-7000 Å)"),
        (8000.0, 9000.0, "Near IR (8000-9000 Å)"),
        (10000.0, 20000.0, "Far IR (should be 0 lines)"),
        (1.0, 100.0, "Extreme UV (should be 0 lines)"),
    ]

    print("Testing wavelength range filtering after fix:")
    print("="*70)

    for wl_min, wl_max, description in test_ranges:
        try:
            nlines = reader.query_range(wl_min, wl_max)
            print(f"{description:40} {wl_min:7.1f} - {wl_max:7.1f} Å: {nlines:5d} lines")
        except Exception as e:
            print(f"{description:40} {wl_min:7.1f} - {wl_max:7.1f} Å: ERROR - {e}")

    reader.close()

if __name__ == "__main__":
    test_wavelength_filtering()