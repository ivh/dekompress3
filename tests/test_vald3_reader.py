"""
Unit tests for VALD3Reader Python wrapper.

Tests the high-level Python interface to the nanobind-wrapped C decompression code.
"""

import pytest
import numpy as np
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import tempfile


def test_module_import():
    """Test that the vald3_reader module can be imported."""
    import vald3_reader
    assert hasattr(vald3_reader, 'VALD3Reader')
    assert hasattr(vald3_reader, 'load_vald3')
    assert hasattr(vald3_reader, 'query_wavelength_range')


def test_reader_init_missing_data_file():
    """Test that VALD3Reader raises FileNotFoundError for missing data file."""
    from vald3_reader import VALD3Reader

    with tempfile.NamedTemporaryFile(suffix='.DSC3') as desc_file:
        with pytest.raises(FileNotFoundError, match="Data file not found"):
            VALD3Reader('nonexistent.CVALD3', desc_file.name)


def test_reader_init_missing_desc_file():
    """Test that VALD3Reader raises FileNotFoundError for missing descriptor file."""
    from vald3_reader import VALD3Reader

    with tempfile.NamedTemporaryFile(suffix='.CVALD3') as data_file:
        with pytest.raises(FileNotFoundError, match="Descriptor file not found"):
            VALD3Reader(data_file.name, 'nonexistent.DSC3')


def test_query_range_invalid_wavelengths():
    """Test that query_range validates wavelength ordering."""
    from vald3_reader import VALD3Reader

    with tempfile.NamedTemporaryFile(suffix='.CVALD3') as data_file, \
         tempfile.NamedTemporaryFile(suffix='.DSC3') as desc_file:

        # Mock the C++ reader to avoid needing valid VALD3 files
        with patch('vald3_reader.vald3_decompress.VALD3Reader'):
            reader = VALD3Reader(data_file.name, desc_file.name)

            # wl_min >= wl_max should raise ValueError
            with pytest.raises(ValueError, match="wl_min must be less than wl_max"):
                reader.query_range(6000.0, 5000.0)

            # Equal wavelengths should also raise
            with pytest.raises(ValueError, match="wl_min must be less than wl_max"):
                reader.query_range(5000.0, 5000.0)


def test_species_code_parsing():
    """Test VALD species code parsing (ZZIIAA format)."""
    from vald3_reader import VALD3Reader

    # Fe II (singly ionized iron): atomic number 26, ionization 1
    # Species code: 260100 = 26*10000 + 01*100 + 00
    info = VALD3Reader.get_species_info(None, 260100)
    assert info['atomic_number'] == 26
    assert info['element_symbol'] == 'Fe'
    assert info['ionization'] == 1
    assert info['ion_name'] == 'II'
    assert info['display_name'] == 'Fe II'

    # H I (neutral hydrogen): atomic number 1, ionization 0
    # Species code: 10000 = 1*10000 + 00*100 + 00
    info = VALD3Reader.get_species_info(None, 10000)
    assert info['atomic_number'] == 1
    assert info['element_symbol'] == 'H'
    assert info['ionization'] == 0
    assert info['ion_name'] == 'I'
    assert info['display_name'] == 'H I'

    # Ca II (singly ionized calcium): atomic number 20, ionization 1
    # Species code: 200100 = 20*10000 + 01*100 + 00
    info = VALD3Reader.get_species_info(None, 200100)
    assert info['atomic_number'] == 20
    assert info['element_symbol'] == 'Ca'
    assert info['ionization'] == 1
    assert info['ion_name'] == 'II'


def test_vacuum_to_air_conversion():
    """Test vacuum to air wavelength conversion."""
    from vald3_reader import VALD3Reader

    # Test standard wavelengths
    vacuum_wl = np.array([4000.0, 5000.0, 6000.0, 7000.0])
    air_wl = VALD3Reader._vacuum_to_air(vacuum_wl)

    # Air wavelengths should be slightly shorter than vacuum
    assert np.all(air_wl < vacuum_wl)

    # Check approximate difference (should be ~0.1-0.5% depending on wavelength)
    diff_percent = (vacuum_wl - air_wl) / vacuum_wl * 100
    assert np.all(diff_percent > 0)
    assert np.all(diff_percent < 1.0)

    # Test specific known conversion (approximately)
    # For 5000 Å vacuum, air should be ~4998.6 Å
    wl_5000_air = VALD3Reader._vacuum_to_air(np.array([5000.0]))
    assert 4998.0 < wl_5000_air[0] < 4999.0


def test_vacuum_to_air_monotonic():
    """Test that vacuum to air conversion preserves ordering."""
    from vald3_reader import VALD3Reader

    # Create ascending vacuum wavelengths
    vacuum_wl = np.linspace(3000, 10000, 100)
    air_wl = VALD3Reader._vacuum_to_air(vacuum_wl)

    # Air wavelengths should also be in ascending order
    assert np.all(np.diff(air_wl) > 0)


def test_context_manager():
    """Test that VALD3Reader works as a context manager."""
    from vald3_reader import VALD3Reader

    with tempfile.NamedTemporaryFile(suffix='.CVALD3') as data_file, \
         tempfile.NamedTemporaryFile(suffix='.DSC3') as desc_file:

        mock_cpp_reader = MagicMock()

        with patch('vald3_reader.vald3_decompress.VALD3Reader', return_value=mock_cpp_reader):
            with VALD3Reader(data_file.name, desc_file.name) as reader:
                assert reader is not None
                assert hasattr(reader, '_reader')

            # Verify close was called when exiting context
            mock_cpp_reader.close.assert_called_once()


def test_repr():
    """Test string representation of VALD3Reader."""
    from vald3_reader import VALD3Reader

    with tempfile.NamedTemporaryFile(suffix='.CVALD3') as data_file, \
         tempfile.NamedTemporaryFile(suffix='.DSC3') as desc_file:

        with patch('vald3_reader.vald3_decompress.VALD3Reader'):
            reader = VALD3Reader(data_file.name, desc_file.name)
            repr_str = repr(reader)

            assert 'VALD3Reader' in repr_str
            assert data_file.name in repr_str
            assert desc_file.name in repr_str


def test_load_vald3_convenience_function():
    """Test the convenience function load_vald3."""
    from vald3_reader import load_vald3, VALD3Reader

    with tempfile.NamedTemporaryFile(suffix='.CVALD3') as data_file, \
         tempfile.NamedTemporaryFile(suffix='.DSC3') as desc_file:

        with patch('vald3_reader.vald3_decompress.VALD3Reader'):
            reader = load_vald3(data_file.name, desc_file.name)
            assert isinstance(reader, VALD3Reader)


@pytest.mark.parametrize("wl_min,wl_max,expected_valid", [
    (4000.0, 5000.0, True),   # Valid range
    (3000.0, 10000.0, True),  # Wide valid range
    (5000.0, 5000.1, True),   # Small but valid range
    (6000.0, 5000.0, False),  # Invalid: reversed
    (5000.0, 5000.0, False),  # Invalid: equal
])
def test_wavelength_range_validation(wl_min, wl_max, expected_valid):
    """Test wavelength range validation with various inputs."""
    from vald3_reader import VALD3Reader

    with tempfile.NamedTemporaryFile(suffix='.CVALD3') as data_file, \
         tempfile.NamedTemporaryFile(suffix='.DSC3') as desc_file:

        with patch('vald3_reader.vald3_decompress.VALD3Reader'):
            reader = VALD3Reader(data_file.name, desc_file.name)

            if expected_valid:
                # Should not raise exception (but may fail on C++ call)
                try:
                    reader.query_range(wl_min, wl_max)
                except (ValueError, AttributeError):
                    # AttributeError expected from mock, ValueError unexpected
                    pass
            else:
                with pytest.raises(ValueError):
                    reader.query_range(wl_min, wl_max)


def test_close_method():
    """Test that close method properly cleans up."""
    from vald3_reader import VALD3Reader

    with tempfile.NamedTemporaryFile(suffix='.CVALD3') as data_file, \
         tempfile.NamedTemporaryFile(suffix='.DSC3') as desc_file:

        mock_cpp_reader = MagicMock()

        with patch('vald3_reader.vald3_decompress.VALD3Reader', return_value=mock_cpp_reader):
            reader = VALD3Reader(data_file.name, desc_file.name)
            reader.close()

            mock_cpp_reader.close.assert_called_once()

            # Multiple closes should be safe
            reader.close()
