# VALD3 Decompression Module

Fast Python wrapper for VALD3 compressed spectral line data using nanobind.

## Overview

This module provides a high-performance Python interface to read VALD3 compressed spectral line databases. It uses nanobind to wrap the original C decompression code, maintaining the efficiency of the 97% compression ratio while enabling modern Python workflows.

## Features

- **Fast decompression**: Direct C code execution via nanobind
- **Memory efficient**: Only decompresses requested wavelength ranges
- **Modern Python API**: Clean, intuitive interface with type hints
- **pandas integration**: Easy conversion to DataFrames for analysis
- **Cross-platform**: Works on Linux, macOS, and Windows

## Performance

- **File sizes**: 67MB compressed → 2.2GB uncompressed (97% compression)
- **Query speed**: ~10,000-100,000 lines/second depending on range
- **Memory usage**: Only loads requested blocks (~276KB per block)

## Installation

### Prerequisites

- Python 3.12+
- uv package manager (recommended) or pip
- C++ compiler (for building the extension)

### Build and Install

Using uv (recommended):

```bash
# Install dependencies and build
uv sync
uv run python -m pip install -e .

# Or build wheel
uv build
```

Using pip:

```bash
pip install -e .
```

## Usage

### Basic Usage

```python
from vald3_reader import VALD3Reader

# Open compressed VALD3 files
reader = VALD3Reader('data.CVALD3', 'data.DSC3')

# Query wavelength range (in Angstroms)
lines = reader.query_range(5000.0, 6000.0)

print(f"Found {lines['nlines']} spectral lines")
print(f"Wavelengths: {lines['wavelength_vacuum']}")
print(f"Species codes: {lines['species_code']}")
print(f"Oscillator strengths: {lines['loggf']}")

reader.close()
```

### pandas Integration

```python
from vald3_reader import query_wavelength_range

# Get data as pandas DataFrame
df = query_wavelength_range('data.CVALD3', 'data.DSC3', 5000, 6000)

print(df.head())
print(f"Shape: {df.shape}")

# Analyze data
strong_lines = df[df['loggf'] > -2.0]
iron_lines = df[df['species_code'] // 10000 == 26]  # Iron lines
```

### Context Manager

```python
from vald3_reader import VALD3Reader

with VALD3Reader('data.CVALD3', 'data.DSC3') as reader:
    lines = reader.query_range(5000, 6000)
    # File automatically closed when exiting context
```

## Data Format

The returned data contains the following fields:

| Field | Type | Description |
|-------|------|-------------|
| `wavelength_vacuum` | float64 | Vacuum wavelength (Angstroms) |
| `species_code` | int32 | VALD species code (ZZIIAA format) |
| `loggf` | float32 | log(gf) oscillator strength |
| `e_lower`, `e_upper` | float64 | Energy levels (eV) |
| `j_lower`, `j_upper` | float32 | J quantum numbers |
| `lande_lower`, `lande_upper` | float32 | Landé g-factors |
| `gamma_rad`, `gamma_stark`, `gamma_vdw` | float32 | Damping parameters |
| `term_lower`, `term_upper` | string | Term designations |
| `source` | string | Reference source |
| `comments` | string | Additional comments |

## Testing

### Unit Tests

Run the pytest-based test suite:

```bash
# Run all unit tests
uv run --with pytest python -m pytest tests/

# Run with verbose output
uv run --with pytest python -m pytest -v tests/

# Run integration tests (requires VALD3 data files)
uv run --with pytest python -m pytest --run-integration tests/
```

### Demo Scripts

The repository includes demo scripts for manual testing:

```bash
uv run python test_vald3_decompress.py
uv run python test_wavelength_fix.py
```

Tests include:
- Module import and nanobind wrapper functionality
- Error handling and input validation
- Species code parsing
- Wavelength conversion utilities
- pandas DataFrame integration
- Performance benchmarks
- Data integrity verification

## File Structure

```
dekompress3.git/
├── pyproject.toml           # Modern Python project config
├── CMakeLists.txt           # C++ build configuration
├── src/
│   ├── vald3_decompress.cpp # Nanobind wrapper
│   └── unkompress3.c        # Original VALD3 C code
├── vald3_reader.py          # High-level Python interface
├── tests/                   # Pytest test suite
│   ├── conftest.py          # Pytest configuration
│   ├── test_vald3_reader.py # Python wrapper tests
│   └── test_nanobind_wrapper.py # C++ interface tests
├── test_vald3_decompress.py # Demo/integration script
├── test_wavelength_fix.py   # Wavelength conversion demo
├── debug_descriptor.py      # Debugging utility
└── README.md                # This file
```

## Technical Details

### Compression Algorithm

VALD3 uses a custom LZW compression optimized for spectroscopic data:

- **Block-based**: 1,024 records per compressed block
- **Wavelength-ordered**: Exploits locality in quantum data
- **String deduplication**: Term designations compressed efficiently
- **Variable-bit encoding**: 9-16 bit codes for optimal compression

### Species Codes

VALD species codes follow the format `ZZIIAA`:
- `ZZ`: Atomic number (01-99)
- `II`: Ionization stage (00=neutral, 01=singly ionized, etc.)
- `AA`: Additional identifier

Example: `260100` = Fe I (neutral iron)

### Memory Efficiency

The reader only decompresses blocks that contain the requested wavelength range:
- Each block: ~276KB uncompressed (1,024 × 270 bytes)
- Compressed blocks: ~3-10KB typical
- Total memory: scales with query range, not file size

## Comparison with Other Formats

| Format | File Size | Query Speed | Memory Usage | Features |
|--------|-----------|-------------|--------------|----------|
| VALD3 Compressed | 67MB | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | Fast range queries |
| SQLite | 650MB | ⭐⭐⭐⭐ | ⭐⭐⭐ | Complex queries, joins |
| Uncompressed | 2.2GB | ⭐⭐⭐ | ⭐⭐ | Simple access |

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes and add tests
4. Run the test suite: `uv run python test_vald3_decompress.py`
5. Submit a pull request

## Acknowledgments

- VALD database team at Uppsala University
- Original compression algorithm by Nikolai Piskunov
- nanobind library by Wenzel Jakob