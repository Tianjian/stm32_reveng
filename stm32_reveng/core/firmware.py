"""
Firmware base class and detection.
"""

from pathlib import Path
from typing import Optional, Dict, Any, List


class Firmware:
    """Base class for STM32 firmware analysis."""

    def __init__(self, filepath: str):
        """Initialize firmware from file.

        Args:
            filepath: Path to firmware file
        """
        self.filepath = Path(filepath)
        self.data: bytes = b""
        self.format: Optional[str] = None
        self.architecture: Optional[str] = None
        self.entry_point: Optional[int] = None
        self.sections: List[Dict[str, Any]] = []
        self.symbols: List[Dict[str, Any]] = []
        self.strings: List[str] = []
        self.metadata: Dict[str, Any] = {}

    def load(self) -> None:
        """Load firmware data (to be implemented by subclass)."""
        raise NotImplementedError

    def analyze(self) -> Dict[str, Any]:
        """Perform basic analysis.

        Returns:
            Dictionary with analysis results
        """
        return {
            "filepath": str(self.filepath),
            "format": self.format,
            "architecture": self.architecture,
            "size": len(self.data),
            "entry_point": self.entry_point,
            "sections": len(self.sections),
            "symbols": len(self.symbols),
            "metadata": self.metadata,
        }

    def get_section_data(self, name: str) -> Optional[bytes]:
        """Get raw data of a section by name.

        Args:
            name: Section name

        Returns:
            Section data or None if not found
        """
        for section in self.sections:
            if section["name"] == name:
                start = section["addr"]
                end = start + section["size"]
                return self.data[start:end]
        return None

    @staticmethod
    def detect_format(filepath: str) -> Optional[str]:
        """Detect firmware format from file.

        Args:
            filepath: Path to firmware file

        Returns:
            Format string: 'elf', 'bin', 'hex', or None
        """
        path = Path(filepath)
        ext = path.suffix.lower()

        # Check extension
        if ext in ['.elf', '.axf', '.o']:
            return 'elf'
        elif ext in ['.bin', '.raw']:
            return 'bin'
        elif ext in ['.hex', '.ihex']:
            return 'hex'

        # Try to detect by magic bytes
        try:
            with open(filepath, 'rb') as f:
                header = f.read(4)

                # ELF magic
                if header[:4] == b'\x7fELF':
                    return 'elf'
        except (IOError, OSError):
            pass

        return None

    @staticmethod
    def create(filepath: str) -> 'Firmware':
        """Factory method to create appropriate Firmware instance.

        Args:
            filepath: Path to firmware file

        Returns:
            Firmware instance of appropriate type
        """
        format_type = Firmware.detect_format(filepath)

        if format_type == 'elf':
            from stm32_reveng.parser.elf_parser import ELFParser
            return ELFParser(filepath)
        elif format_type == 'bin':
            from stm32_reveng.parser.bin_parser import BinParser
            return BinParser(filepath)
        elif format_type == 'hex':
            from stm32_reveng.parser.hex_parser import HexParser
            return HexParser(filepath)
        else:
            raise ValueError(f"Unsupported firmware format: {filepath}")
