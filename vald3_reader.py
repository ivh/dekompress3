"""
High-level Python interface for VALD3 compressed data reading.

This module provides an easy-to-use Python interface for reading VALD3 compressed
spectral line data files using the fast nanobind-wrapped C decompression code.
"""

import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union
import pandas as pd

try:
    import vald3_decompress
except ImportError:
    raise ImportError(
        "vald3_decompress module not found. Please build the extension first with: "
        "uv run python -m pip install -e ."
    )


class VALD3Reader:
    """
    High-level interface for reading VALD3 compressed spectral line data.

    This class provides a convenient Python interface to the VALD3 compressed
    binary format, using the fast C decompression code wrapped with nanobind.

    Example:
        >>> reader = VALD3Reader('data.CVALD3', 'data.DSC3')
        >>> lines = reader.query_range(5000, 6000)  # Wavelength range in Angstroms
        >>> print(f"Found {len(lines)} spectral lines")
        >>> df = reader.to_dataframe(5000, 6000)  # Get as pandas DataFrame
    """

    def __init__(self, data_file: Union[str, Path], desc_file: Union[str, Path]):
        """
        Initialize VALD3Reader with compressed data and descriptor files.

        Args:
            data_file: Path to the compressed VALD3 data file (.CVALD3)
            desc_file: Path to the descriptor file (.DSC3)
        """
        self.data_file = Path(data_file)
        self.desc_file = Path(desc_file)

        # Validate files exist
        if not self.data_file.exists():
            raise FileNotFoundError(f"Data file not found: {self.data_file}")
        if not self.desc_file.exists():
            raise FileNotFoundError(f"Descriptor file not found: {self.desc_file}")

        # Initialize the C++ reader
        self._reader = vald3_decompress.VALD3Reader(str(self.data_file), str(self.desc_file))

    def query_range(self, wl_min: float, wl_max: float, max_lines: int = 100000) -> Dict[str, np.ndarray]:
        """
        Query spectral lines in a wavelength range.

        Args:
            wl_min: Minimum wavelength in Angstroms
            wl_max: Maximum wavelength in Angstroms
            max_lines: Maximum number of lines to return (default: 100000)

        Returns:
            Dictionary containing arrays of spectral line data:
            - wavelength_vacuum: Vacuum wavelengths (Angstroms)
            - species_code: VALD species codes
            - loggf: log(gf) oscillator strengths
            - e_lower, e_upper: Lower and upper energy levels (eV)
            - j_lower, j_upper: Lower and upper J quantum numbers
            - lande_lower, lande_upper: Landé g-factors
            - gamma_rad, gamma_stark, gamma_vdw: Damping parameters
            - term_lower, term_upper: Term designations
            - source: Reference sources
            - comments: Additional comments
            - nlines: Number of lines returned
        """
        if wl_min >= wl_max:
            raise ValueError("wl_min must be less than wl_max")

        result = self._reader.query_range(wl_min, wl_max, max_lines)
        return result

    def to_dataframe(self, wl_min: float, wl_max: float, max_lines: int = 100000) -> pd.DataFrame:
        """
        Query spectral lines and return as a pandas DataFrame.

        Args:
            wl_min: Minimum wavelength in Angstroms
            wl_max: Maximum wavelength in Angstroms
            max_lines: Maximum number of lines to return

        Returns:
            pandas.DataFrame with spectral line data
        """
        data = self.query_range(wl_min, wl_max, max_lines)

        # Convert to DataFrame, excluding metadata
        df_data = {k: v for k, v in data.items() if k != 'nlines'}
        df = pd.DataFrame(df_data)

        # Add computed wavelength in air
        df['wavelength_air'] = self._vacuum_to_air(df['wavelength_vacuum'])

        # Clean up string fields (remove null padding)
        string_cols = ['term_lower', 'term_upper', 'source', 'comments']
        for col in string_cols:
            if col in df.columns:
                df[col] = df[col].str.rstrip('\x00 ')

        return df

    def get_species_info(self, species_code: int) -> Dict[str, Union[int, str]]:
        """
        Get information about a species code.

        Args:
            species_code: VALD species code

        Returns:
            Dictionary with species information (element, ionization, etc.)
        """
        # Basic species code parsing (VALD format: ZZIIAA)
        # ZZ = atomic number, II = ionization stage, AA = additional info
        atomic_number = species_code // 10000
        ionization = (species_code // 100) % 100

        # Simple element lookup (first 20 elements)
        elements = {
            1: 'H', 2: 'He', 3: 'Li', 4: 'Be', 5: 'B', 6: 'C', 7: 'N', 8: 'O',
            9: 'F', 10: 'Ne', 11: 'Na', 12: 'Mg', 13: 'Al', 14: 'Si', 15: 'P',
            16: 'S', 17: 'Cl', 18: 'Ar', 19: 'K', 20: 'Ca', 26: 'Fe', 28: 'Ni'
        }

        element_symbol = elements.get(atomic_number, f'Z{atomic_number}')

        # Ionization stage (0=neutral, 1=singly ionized, etc.)
        ion_stage = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X']
        ion_name = ion_stage[ionization] if ionization < len(ion_stage) else f'Ion{ionization+1}'

        return {
            'species_code': species_code,
            'atomic_number': atomic_number,
            'element_symbol': element_symbol,
            'ionization': ionization,
            'ion_name': ion_name,
            'display_name': f'{element_symbol} {ion_name}'
        }

    @staticmethod
    def _vacuum_to_air(wavelength_vacuum: np.ndarray) -> np.ndarray:
        """
        Convert vacuum wavelengths to air wavelengths using the standard formula.

        Args:
            wavelength_vacuum: Vacuum wavelengths in Angstroms

        Returns:
            Air wavelengths in Angstroms
        """
        # Standard conversion formula
        # n_air = 1 + 2.735182e-4 + 131.4182/λ² + 2.76249e8/λ⁴
        wl = wavelength_vacuum
        n_air = 1 + 2.735182e-4 + 131.4182/wl**2 + 2.76249e8/wl**4
        return wl / n_air

    def close(self):
        """Close the VALD3 file."""
        if hasattr(self, '_reader'):
            self._reader.close()

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

    def __repr__(self):
        """String representation."""
        return f"VALD3Reader(data='{self.data_file}', desc='{self.desc_file}')"


def load_vald3(data_file: Union[str, Path], desc_file: Union[str, Path]) -> VALD3Reader:
    """
    Convenience function to load a VALD3 compressed file.

    Args:
        data_file: Path to the compressed VALD3 data file (.CVALD3)
        desc_file: Path to the descriptor file (.DSC3)

    Returns:
        VALD3Reader instance
    """
    return VALD3Reader(data_file, desc_file)


def query_wavelength_range(data_file: Union[str, Path], desc_file: Union[str, Path],
                          wl_min: float, wl_max: float, as_dataframe: bool = True):
    """
    Quick function to query a wavelength range from VALD3 files.

    Args:
        data_file: Path to the compressed VALD3 data file (.CVALD3)
        desc_file: Path to the descriptor file (.DSC3)
        wl_min: Minimum wavelength in Angstroms
        wl_max: Maximum wavelength in Angstroms
        as_dataframe: Return as pandas DataFrame if True, dict if False

    Returns:
        Spectral line data as DataFrame or dict
    """
    with VALD3Reader(data_file, desc_file) as reader:
        if as_dataframe:
            return reader.to_dataframe(wl_min, wl_max)
        else:
            return reader.query_range(wl_min, wl_max)