"""
Intel HEX format parser.
"""

from typing import Optional
from intelhex import IntelHex

from ..core.firmware import Firmware


class HexParser(Firmware):
    """Intel HEX format firmware parser."""

    def __init__(self, filepath: str):
        """Initialize HEX parser.

        Args:
            filepath: Path to HEX file
        """
        super().__init__(filepath)
        self.format = 'hex'
        self.ih: Optional[IntelHex] = None

    def load(self) -> None:
        """Load and parse HEX file."""
        # IntelHex requires a valid file path
        import os
        if not os.path.exists(self.filepath):
            raise FileNotFoundError(f"HEX file not found: {self.filepath}")
        
        self.ih = IntelHex()
        self.ih.fromfile(self.filepath, format='hex')

        # Get data range
        addresses = list(self.ih.addresses())
        if not addresses:
            raise ValueError("Empty HEX file")

        min_addr = min(addresses)
        max_addr = max(addresses)
        size = max_addr - min_addr + 1

        # Extract binary data
        self.data = self.ih.tobinstr(start=min_addr, size=size)

        # Set architecture (HEX files don't contain arch info, assume ARM for STM32)
        self.architecture = 'ARM'

        # Entry point (use start address if available)
        # start_addr returns {exec: address} dict if set, else {}
        start_addr_dict = self.ih.start_addr
        if start_addr_dict:
            # Extract the execution address from the dict
            self.entry_point = start_addr_dict.get('exec', start_addr_dict.get('EIP', min_addr))
        else:
            self.entry_point = min_addr

        # Create a single section
        self.sections = [{
            'name': '.text',
            'addr': min_addr,
            'size': size,
            'flags': 6,  # ALLOC | EXECINSTR
        }]

        # Store metadata
        self.metadata['start_addr'] = min_addr
        self.metadata['end_addr'] = max_addr
