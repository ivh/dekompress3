# Tests for vald3-decompress

This directory contains the test suite for the VALD3 decompression module.

## Running Tests

### Run all unit tests

```bash
uv run --with pytest python -m pytest tests/
```

### Run with verbose output

```bash
uv run --with pytest python -m pytest -v tests/
```

### Run specific test file

```bash
uv run --with pytest python -m pytest tests/test_vald3_reader.py
```

### Run integration tests

Integration tests require actual VALD3 data files and are skipped by default.

```bash
uv run --with pytest python -m pytest --run-integration tests/
```

## Test Organization

- **test_vald3_reader.py** - Tests for the high-level Python wrapper
  - Module imports
  - Error handling (missing files, invalid inputs)
  - Species code parsing
  - Wavelength conversion utilities
  - Context manager functionality

- **test_nanobind_wrapper.py** - Tests for the low-level nanobind C++ interface
  - Module structure and exports
  - Type checking and validation
  - Integration tests (requires VALD3 data files)

- **conftest.py** - Pytest configuration and fixtures

## Test Markers

- `@pytest.mark.integration` - Tests that require actual VALD3 data files
- `@pytest.mark.slow` - Tests that take significant time to run

## Coverage

To run tests with coverage:

```bash
uv run --with pytest --with pytest-cov python -m pytest --cov=vald3_reader --cov-report=html tests/
```

Then open `htmlcov/index.html` to view the coverage report.
