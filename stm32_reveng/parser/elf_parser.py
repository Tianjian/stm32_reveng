"""
ELF firmware parser using pyelftools.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional
from elftools.elf.elffile import ELFFile
from elftools.elf.sections import SymbolTableSection

from ..core.firmware import Firmware


class ELFParser(Firmware):
    """ELF format firmware parser."""

    def __init__(self, filepath: str):
        """Initialize ELF parser.

        Args:
            filepath: Path to ELF file
        """
        super().__init__(filepath)
        self.format = 'elf'

    def load(self) -> None:
        """Load and parse ELF file."""
        with open(self.filepath, 'rb') as f:
            elf = ELFFile(f)
            self._parse_elf(elf)

    def _parse_elf(self, elf: ELFFile) -> None:
        """Parse ELF structure.

        Args:
            elf: ELFFile object
        """
        # Architecture detection
        self.architecture = elf.get_machine()
        if 'ARM' in self.architecture:
            self.architecture = 'ARM'

        # Entry point
        self.entry_point = elf.header['e_entry']

        # Load all section data
        self._load_sections(elf)

        # Parse symbols
        self._parse_symbols(elf)

        # STM32 specific detection
        self._detect_stm32_features(elf)

    def _load_sections(self, elf: ELFFile) -> None:
        """Load all sections from ELF.

        Args:
            elf: ELFFile object
        """
        # Read entire file into memory
        with open(self.filepath, 'rb') as f:
            self.data = f.read()

        # Extract section information
        for section in elf.iter_sections():
            section_info = {
                'name': section.name,
                'type': section.header['sh_type'],
                'addr': section.header['sh_addr'],
                'size': section.header['sh_size'],
                'flags': section.header['sh_flags'],
            }

            # Only keep loadable sections
            if section.header['sh_flags'] & 0x2:  # SHF_ALLOC
                self.sections.append(section_info)

    def _parse_symbols(self, elf: ELFFile) -> None:
        """Parse symbol table.

        Args:
            elf: ELFFile object
        """
        for section in elf.iter_sections():
            if isinstance(section, SymbolTableSection):
                for symbol in section.iter_symbols():
                    self.symbols.append({
                        'name': symbol.name,
                        'addr': symbol['st_value'],
                        'size': symbol['st_size'],
                        'type': symbol['st_info']['type'],
                        'bind': symbol['st_info']['bind'],
                    })

    def _detect_stm32_features(self, elf: ELFFile) -> None:
        """Detect STM32 specific features.

        Args:
            elf: ELFFile object
        """
        # Check for vector table (usually at start of code)
        for section in self.sections:
            if section['addr'] == 0x08000000 or section['name'] == '.isr_vector':
                self.metadata['has_vector_table'] = True
                break

        # Check for STM32 HAL symbols
        hal_symbols = ['HAL_Init', 'SystemClock_Config', 'main']
        found_hal = any(sym['name'] in hal_symbols for sym in self.symbols)
        self.metadata['uses_hal'] = found_hal
