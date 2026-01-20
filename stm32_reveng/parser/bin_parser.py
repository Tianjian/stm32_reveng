"""
Raw binary firmware parser.
"""

from pathlib import Path
from typing import Dict, Any

from ..core.firmware import Firmware
from ..utils.stm32_detect import STM32Detector


class BinParser(Firmware):
    """Raw binary firmware parser."""

    def __init__(self, filepath: str, load_addr: int = 0x08000000):
        """Initialize binary parser.

        Args:
            filepath: Path to binary file
            load_addr: Load address (default: 0x08000000 for STM32)
        """
        super().__init__(filepath)
        self.format = 'bin'
        self.load_addr = load_addr

    def load(self) -> None:
        """Load binary file."""
        with open(self.filepath, 'rb') as f:
            self.data = f.read()

        # Detect architecture from content
        self._detect_architecture()

        # Detect STM32 series
        self._detect_stm32()

        # Create a single section
        self.sections = [{
            'name': '.text',
            'addr': self.load_addr,
            'size': len(self.data),
            'flags': 6,  # ALLOC | EXECINSTR
        }]

    def _detect_architecture(self) -> None:
        """Detect architecture from binary content."""
        # Check for ARM/Thumb instructions
        # ARM instructions: 32-bit, aligned to 4 bytes
        # Thumb instructions: 16/32-bit, aligned to 2 bytes

        if len(self.data) < 4:
            return

        # Check first few bytes for common patterns
        first_word = int.from_bytes(self.data[:4], byteorder='little')

        # Vector table entry 0: initial stack pointer (should be in RAM range)
        # Vector table entry 1: reset handler (should point to Flash)
        stack_ptr = first_word
        reset_handler = int.from_bytes(self.data[4:8], byteorder='little')

        # Check if stack pointer looks valid (STM32 RAM usually starts at 0x20000000)
        if 0x20000000 <= stack_ptr <= 0x30000000:
            self.architecture = 'ARM'
            self.metadata['vector_table_valid'] = True
            self.metadata['initial_sp'] = stack_ptr
            self.metadata['reset_handler'] = reset_handler

            # Set entry point to reset handler
            self.entry_point = reset_handler

    def _detect_stm32(self) -> None:
        """Detect STM32 series from binary."""
        detector = STM32Detector()
        result = detector.detect(self.data)
        self.metadata.update(result)
