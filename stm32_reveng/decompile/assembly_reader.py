"""
Assembly code reader for DASM output parsing.
"""

import re
from typing import List, Dict, Any, Optional
from pathlib import Path


class Instruction:
    """Represents a single assembly instruction."""

    def __init__(self, address: int, bytes: bytes, mnemonic: str, op_str: str):
        """Initialize instruction.

        Args:
            address: Instruction address
            bytes: Machine code bytes
            mnemonic: Instruction mnemonic
            op_str: Instruction operands
        """
        self.address = address
        self.bytes = bytes
        self.mnemonic = mnemonic
        self.op_str = op_str

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary.

        Returns:
            Dictionary representation
        """
        return {
            'address': self.address,
            'bytes': self.bytes,
            'mnemonic': self.mnemonic,
            'op_str': self.op_str,
        }


class Section:
    """Represents a code section."""

    def __init__(self, name: str, address: int, size: int):
        """Initialize section.

        Args:
            name: Section name
            address: Section start address
            size: Section size
        """
        self.name = name
        self.address = address
        self.size = size
        self.instructions: List[Instruction] = []

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary.

        Returns:
            Dictionary representation
        """
        return {
            'name': self.name,
            'address': self.address,
            'size': self.size,
            'instructions': [ins.to_dict() for ins in self.instructions],
        }


class AssemblyReader:
    """Reader for parsing DASM output files."""

    # Pattern to match instruction lines
    INSTRUCTION_PATTERN = re.compile(
        r'^([0-9A-Fa-f]{8}):\s+([0-9A-Fa-f\s]{12})\s+(\w+)\s+(.*)$'
    )

    # Pattern to match section headers
    SECTION_PATTERN = re.compile(
        r'^;\s*段:\s*(\w+)\s+\(0x([0-9A-Fa-f]{8})\s*-\s*0x([0-9A-Fa-f]{8})\)$'
    )

    def __init__(self, asm_file: str):
        """Initialize assembly reader.

        Args:
            asm_file: Path to .asm file
        """
        self.asm_file = Path(asm_file)
        self.sections: List[Section] = []
        self.current_section: Optional[Section] = None

    def parse(self) -> List[Section]:
        """Parse the assembly file.

        Returns:
            List of parsed sections
        """
        if not self.asm_file.exists():
            raise FileNotFoundError(f"Assembly file not found: {self.asm_file}")

        with open(self.asm_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()

                # Skip empty lines and comments
                if not line or line.startswith(';') and '段:' not in line:
                    continue

                # Check for section header
                section_match = self.SECTION_PATTERN.match(line)
                if section_match:
                    self._handle_section_header(section_match)
                    continue

                # Check for instruction
                instruction_match = self.INSTRUCTION_PATTERN.match(line)
                if instruction_match:
                    self._handle_instruction(instruction_match)

        return self.sections

    def get_all_instructions(self) -> List[Instruction]:
        """Get all instructions from all sections.

        Returns:
            List of all instructions
        """
        all_ins = []
        for section in self.sections:
            all_ins.extend(section.instructions)
        return all_ins

    def get_instructions_in_range(self, start_addr: int, end_addr: int) -> List[Instruction]:
        """Get instructions in address range.

        Args:
            start_addr: Start address (inclusive)
            end_addr: End address (exclusive)

        Returns:
            List of instructions in range
        """
        instructions = []
        for ins in self.get_all_instructions():
            if start_addr <= ins.address < end_addr:
                instructions.append(ins)
        return instructions

    def get_instructions_at_address(self, address: int) -> List[Instruction]:
        """Get instructions starting from address (function).

        Args:
            address: Function start address

        Returns:
            List of instructions for the function
        """
        instructions = self.get_all_instructions()
        func_ins = []

        for i, ins in enumerate(instructions):
            if ins.address == address:
                # Start collecting from this instruction
                func_ins.append(ins)

                # Continue until we hit a return or unconditional branch
                for j in range(i + 1, len(instructions)):
                    next_ins = instructions[j]
                    func_ins.append(next_ins)

                    # Stop on function return or unconditional jump
                    if next_ins.mnemonic in ['bx', 'b', 'pop']:
                        if 'lr' in next_ins.op_str or next_ins.mnemonic == 'b':
                            break

                break

        return func_ins

    def find_string_references(self, string_addresses: List[int]) -> Dict[int, List[Instruction]]:
        """Find instructions that reference string addresses.

        Args:
            string_addresses: List of string addresses

        Returns:
            Dictionary mapping string address to list of instructions referencing it
        """
        references = {addr: [] for addr in string_addresses}

        for section in self.sections:
            for ins in section.instructions:
                # Check if any string address is in operands
                for str_addr in string_addresses:
                    addr_hex = f"0x{str_addr:X}"
                    if addr_hex in ins.op_str or hex(str_addr) in ins.op_str:
                        references[str_addr].append(ins)

        return references

    def _handle_section_header(self, match):
        """Handle section header line.

        Args:
            match: Regex match object
        """
        name = match.group(1)
        start_addr = int(match.group(2), 16)
        end_addr = int(match.group(3), 16)
        size = end_addr - start_addr

        self.current_section = Section(name, start_addr, size)
        self.sections.append(self.current_section)

    def _handle_instruction(self, match):
        """Handle instruction line.

        Args:
            match: Regex match object
        """
        if self.current_section is None:
            # Create default section if no section header found
            self.current_section = Section('default', 0x08000000, 0xFFFFFFFF)
            self.sections.append(self.current_section)

        address = int(match.group(1), 16)
        bytes_hex = match.group(2).strip()
        mnemonic = match.group(3)
        op_str = match.group(4).strip()

        # Parse bytes
        bytes_data = bytes.fromhex(bytes_hex.replace(' ', ''))

        instruction = Instruction(address, bytes_data, mnemonic, op_str)
        self.current_section.instructions.append(instruction)

    def to_dict(self) -> Dict[str, Any]:
        """Convert parsed assembly to dictionary.

        Returns:
            Dictionary representation
        """
        return {
            'sections': [section.to_dict() for section in self.sections],
            'total_instructions': len(self.get_all_instructions()),
        }
