#!/usr/bin/env python3
"""Debug script to parse the VALD3 descriptor file."""

import struct
from pathlib import Path

def parse_descriptor_file():
    """Parse the binary descriptor file to understand the wavelength records."""
    desc_file = Path("/Users/tom/VALD3/CVALD3/ATOMS/H_lines_NIST+Kurucz.DSC3")

    with open(desc_file, 'rb') as f:
        data = f.read()

    print(f"Descriptor file size: {len(data)} bytes")
    print(f"Hex dump: {data.hex()}")

    # Parse number of records (4 bytes, little-endian word)
    num_records = struct.unpack('<I', data[0:4])[0]
    print(f"\nNumber of records: {num_records}")

    # Each record: wl1 (8), wl2 (8), offset (4), length (4) = 24 bytes
    record_size = 24
    expected_size = 4 + num_records * record_size
    print(f"Expected file size: {expected_size} bytes")

    if len(data) < expected_size:
        print(f"ERROR: File too small! Got {len(data)}, expected {expected_size}")
        return

    print(f"\nRecord structure:")
    print(f"{'#':<3} {'wl1 (Å)':<12} {'wl2 (Å)':<12} {'offset':<8} {'length':<8}")
    print("-" * 50)

    offset = 4
    for i in range(num_records):
        if offset + record_size > len(data):
            print(f"ERROR: Not enough data for record {i}")
            break

        # Parse record (little-endian)
        wl1, wl2, rec_offset, rec_length = struct.unpack('<ddII', data[offset:offset+record_size])
        print(f"{i:<3} {wl1:<12.2f} {wl2:<12.2f} {rec_offset:<8} {rec_length:<8}")
        offset += record_size

if __name__ == "__main__":
    parse_descriptor_file()