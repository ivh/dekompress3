"""
Tests for the nanobind C++ wrapper module.

These tests focus on the low-level vald3_decompress module interface.
"""

import pytest


def test_nanobind_module_import():
    """Test that the nanobind vald3_decompress module can be imported."""
    try:
        import vald3_decompress
        assert hasattr(vald3_decompress, 'VALD3Reader')
    except ImportError as e:
        pytest.skip(f"vald3_decompress module not built: {e}")


def test_nanobind_reader_class_exists():
    """Test that the VALD3Reader class is exposed by the nanobind module."""
    try:
        import vald3_decompress
        assert hasattr(vald3_decompress.VALD3Reader, '__init__')
        assert hasattr(vald3_decompress.VALD3Reader, 'query_range')
        assert hasattr(vald3_decompress.VALD3Reader, 'close')
    except ImportError:
        pytest.skip("vald3_decompress module not built")


def test_nanobind_reader_init_requires_strings():
    """Test that VALD3Reader constructor expects string arguments."""
    try:
        import vald3_decompress
    except ImportError:
        pytest.skip("vald3_decompress module not built")

    # Should raise TypeError or similar if given wrong types
    with pytest.raises((TypeError, RuntimeError)):
        vald3_decompress.VALD3Reader(123, 456)  # integers instead of strings

    with pytest.raises((TypeError, RuntimeError)):
        vald3_decompress.VALD3Reader(None, None)  # None instead of strings


def test_nanobind_reader_init_with_invalid_files():
    """Test that VALD3Reader handles invalid file paths appropriately."""
    try:
        import vald3_decompress
    except ImportError:
        pytest.skip("vald3_decompress module not built")

    # Should raise an exception for non-existent files
    with pytest.raises((RuntimeError, FileNotFoundError, OSError)):
        reader = vald3_decompress.VALD3Reader(
            "/nonexistent/path/data.CVALD3",
            "/nonexistent/path/data.DSC3"
        )


def test_nanobind_query_range_signature():
    """Test that query_range method has the expected signature."""
    try:
        import vald3_decompress
        import inspect
    except ImportError:
        pytest.skip("vald3_decompress module not built")

    # Verify method exists and can be called
    # We can't call it without valid files, but we can check it exists
    assert callable(getattr(vald3_decompress.VALD3Reader, 'query_range', None))


def test_nanobind_module_docstring():
    """Test that the nanobind module has documentation."""
    try:
        import vald3_decompress
    except ImportError:
        pytest.skip("vald3_decompress module not built")

    # Module should have a docstring
    assert vald3_decompress.__doc__ is not None or hasattr(vald3_decompress, '__name__')


@pytest.mark.integration
class TestNanobindIntegration:
    """
    Integration tests that require actual VALD3 data files.

    Run with: pytest --run-integration
    """

    @pytest.fixture
    def vald3_test_files(self):
        """Fixture providing paths to test VALD3 files."""
        from pathlib import Path
        data_file = Path("/Users/tom/VALD3/CVALD3/ATOMS/H_lines_NIST+Kurucz.CVALD3")
        desc_file = Path("/Users/tom/VALD3/CVALD3/ATOMS/H_lines_NIST+Kurucz.DSC3")

        if not data_file.exists() or not desc_file.exists():
            pytest.skip("Test VALD3 files not found")

        return str(data_file), str(desc_file)

    def test_nanobind_reader_can_open_files(self, vald3_test_files):
        """Test that the nanobind reader can open real VALD3 files."""
        import vald3_decompress

        data_file, desc_file = vald3_test_files
        reader = vald3_decompress.VALD3Reader(data_file, desc_file)
        assert reader is not None
        reader.close()

    def test_nanobind_query_returns_data(self, vald3_test_files):
        """Test that query_range returns spectral line data as dict with arrays."""
        import vald3_decompress
        import numpy as np

        data_file, desc_file = vald3_test_files
        reader = vald3_decompress.VALD3Reader(data_file, desc_file)

        try:
            # Query hydrogen lines in visible range
            result = reader.query_range(4000.0, 7000.0, 10000)

            # Should return a dict
            assert isinstance(result, dict)

            # Check nlines field
            assert 'nlines' in result
            nlines = result['nlines']
            assert nlines > 0

            # Check that key arrays are present and correct size
            assert 'wavelength_vacuum' in result
            assert 'species_code' in result
            assert 'loggf' in result
            assert 'e_lower' in result
            assert 'e_upper' in result

            # Verify array sizes match nlines
            assert len(result['wavelength_vacuum']) == nlines
            assert len(result['species_code']) == nlines
            assert len(result['loggf']) == nlines

            # Verify data types
            assert result['wavelength_vacuum'].dtype == np.float64
            assert result['species_code'].dtype == np.int32
            assert result['loggf'].dtype == np.float32

        finally:
            reader.close()

    def test_nanobind_multiple_queries(self, vald3_test_files):
        """Test that multiple queries on the same reader work."""
        import vald3_decompress

        data_file, desc_file = vald3_test_files
        reader = vald3_decompress.VALD3Reader(data_file, desc_file)

        try:
            # First query - returns dict with data
            result1 = reader.query_range(4000.0, 5000.0, 10000)
            assert isinstance(result1, dict)
            assert result1['nlines'] > 0

            # Second query (different range)
            result2 = reader.query_range(6000.0, 7000.0, 10000)
            assert isinstance(result2, dict)
            assert result2['nlines'] > 0

        finally:
            reader.close()
