"""
Capstone disassembly engine wrapper.
"""

from typing import List, Dict, Any, Optional
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_ARM

from ..core.firmware import Firmware


class CapstoneEngine:
    """Capstone-based disassembler."""

    def __init__(self, firmware: Firmware, mode: str = 'thumb'):
        """Initialize disassembler.

        Args:
            firmware: Firmware object
            mode: Mode: 'arm' or 'thumb' (default: thumb for Cortex-M)
        """
        self.firmware = firmware
        self.mode = mode

        # Setup Capstone
        arch_mode = CS_MODE_THUMB if mode == 'thumb' else CS_MODE_ARM
        self.cs = Cs(CS_ARCH_ARM, arch_mode)
        self.cs.detail = True  # Enable detailed information

    def disasm_range(self, start_addr: int, size: int) -> List[Dict[str, Any]]:
        """Disassemble a range of addresses.

        Args:
            start_addr: Start address
            size: Number of bytes to disassemble

        Returns:
            List of instruction dictionaries
        """
        # Get data range
        offset = self._addr_to_offset(start_addr)
        if offset is None:
            raise ValueError(f"Address {hex(start_addr)} not in firmware")

        data = self.firmware.data[offset:offset + size]
        instructions = []

        for insn in self.cs.disasm(data, start_addr):
            instructions.append({
                'address': insn.address,
                'size': insn.size,
                'bytes': insn.bytes,
                'mnemonic': insn.mnemonic,
                'op_str': insn.op_str,
                'regs_read': insn.regs_read,
                'regs_write': insn.regs_write,
                'groups': insn.groups,
            })

        return instructions

    def disasm_section(self, section_name: str) -> List[Dict[str, Any]]:
        """Disassemble an entire section.

        Args:
            section_name: Name of section

        Returns:
            List of instruction dictionaries
        """
        for section in self.firmware.sections:
            if section['name'] == section_name:
                return self.disasm_range(section['addr'], section['size'])

        raise ValueError(f"Section '{section_name}' not found")

    def disasm_function(self, start_addr: int, max_size: int = 4096) -> List[Dict[str, Any]]:
        """Disassemble a function starting from address.

        Args:
            start_addr: Function start address
            max_size: Maximum function size (default: 4KB)

        Returns:
            List of instruction dictionaries
        """
        offset = self._addr_to_offset(start_addr)
        if offset is None:
            raise ValueError(f"Address {hex(start_addr)} not in firmware")

        # Disassemble until we hit an unconditional branch or max size
        data = self.firmware.data[offset:offset + max_size]
        instructions = []

        for insn in self.cs.disasm(data, start_addr):
            instructions.append({
                'address': insn.address,
                'size': insn.size,
                'bytes': insn.bytes,
                'mnemonic': insn.mnemonic,
                'op_str': insn.op_str,
                'regs_read': insn.regs_read,
                'regs_write': insn.regs_write,
                'groups': insn.groups,
            })

            # Stop on unconditional branch
            if insn.mnemonic in ['b', 'bx', 'blx', 'pop', 'bx lr']:
                break

        return instructions

    def find_strings(self, min_len: int = 4) -> Dict[str, int]:
        """Find printable strings in firmware.

        Args:
            min_len: Minimum string length

        Returns:
            Dictionary mapping string to address
        """
        strings = {}
        current_string = ""
        current_addr = None

        for i, byte in enumerate(self.firmware.data):
            # Check if printable ASCII
            if 32 <= byte < 127:
                if current_string == "":
                    current_addr = i
                current_string += chr(byte)
            else:
                # End of string
                if len(current_string) >= min_len:
                    strings[current_string] = current_addr
                current_string = ""
                current_addr = None

        return strings

    def _addr_to_offset(self, addr: int) -> Optional[int]:
        """Convert address to data offset.

        Args:
            addr: Virtual address

        Returns:
            Offset in self.firmware.data or None
        """
        for section in self.firmware.sections:
            if section['addr'] <= addr < section['addr'] + section['size']:
                return addr - section['addr'] + (section['addr'] - self.firmware.sections[0]['addr'])
        return None
