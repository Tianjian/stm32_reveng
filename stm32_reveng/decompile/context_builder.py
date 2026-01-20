"""
Context builder for decompiler LLM prompts.
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class StringInfo:
    """String information for decompilation context."""
    address: int
    value: str
    encoding: str


@dataclass
class MemoryRegion:
    """Memory region information."""
    name: str
    start_addr: int
    size: int
    permissions: str


@dataclass
class Peripheral:
    """Peripheral information."""
    name: str
    base_addr: int
    registers: List[str]


@dataclass
class HardwareInfo:
    """Hardware configuration information."""
    processor_model: str
    hardware_description: str
    architecture: str
    instruction_set: str
    memory_map: List[MemoryRegion]
    peripherals: List[Peripheral]


class DecompilerContextBuilder:
    """Build LLM prompts for decompilation."""

    def __init__(self, hardware_info: HardwareInfo):
        """Initialize context builder.

        Args:
            hardware_info: Hardware configuration
        """
        self.hardware_info = hardware_info

    def build_for_function(
        self,
        instructions: List[Dict[str, Any]],
        strings: List[StringInfo],
        function_addr: Optional[int] = None
    ) -> str:
        """Build prompt for single function decompilation.

        Args:
            instructions: List of instruction dictionaries
            strings: List of string references
            function_addr: Function address (for header comment)

        Returns:
            Formatted prompt string
        """
        # Format assembly code
        asm_code = self._format_instructions(instructions)

        # Filter relevant strings (those near the function)
        relevant_strings = self._filter_relevant_strings(
            strings,
            instructions
        )
        string_section = self._format_strings(relevant_strings)

        # Build hardware section
        hardware_section = self._format_hardware_info()

        # Build prompt
        prompt = f"""Reconstruct the following ARM assembly into C code.
{hardware_section}

## Assembly Code:
```
{asm_code}
```

## String References:
{string_section}

Requirements:
1. Use meaningful variable names based on register usage patterns
2. Map ARM registers appropriately:
   - r0-r3: Function parameters
   - r0: Return value
   - r4-r11: Saved registers (local variables)
   - sp: Stack pointer
   - lr: Link register (return address)
3. Preserve control flow structure (if/else, loops, switch statements)
4. Recognize common patterns:
   - Function calls: bl instruction
   - Memory access: ldr/str instructions
   - Stack operations: push/pop, add/sub sp
   - Conditional branches: beq, bne, bgt, etc.
5. Mark memory-mapped register access with appropriate macros (e.g., GPIOA->ODR)
6. Use string references to infer variable and function names
7. Include comments explaining key operations
8. Mark any uncertain reconstructions with comments
9. Include function signature with estimated parameters

Output format:
```c
// Decompiled from firmware
// Function address: {f'0x{function_addr:08X}' if function_addr else 'unknown'}
[return_type] function_name([parameters]) {{
    // Implementation
}}
```"""

        return prompt

    def build_for_batch(
        self,
        functions: List[Dict[str, Any]],
        strings: List[StringInfo]
    ) -> List[str]:
        """Build prompts for batch decompilation.

        Args:
            functions: List of function dicts with 'name', 'address', 'instructions'
            strings: List of all string references

        Returns:
            List of prompt strings
        """
        prompts = []

        for func in functions:
            func_name = func.get('name', f'func_{func["address"]:08X}')
            func_addr = func['address']
            instructions = func['instructions']

            # Add function name as a special string
            func_strings = list(strings)
            func_strings.append(
                StringInfo(0, f"Function: {func_name}", 'meta')
            )

            prompt = self.build_for_function(
                instructions,
                func_strings,
                func_addr
            )
            prompts.append(prompt)

        return prompts

    def _format_instructions(self, instructions: List[Dict[str, Any]]) -> str:
        """Format instructions for display.

        Args:
            instructions: List of instruction dictionaries

        Returns:
            Formatted instruction string
        """
        lines = []
        for ins in instructions:
            addr = ins.get('address', 0)
            mnemonic = ins.get('mnemonic', '')
            op_str = ins.get('op_str', '')

            # Format bytes
            bytes_data = ins.get('bytes', b'')
            bytes_hex = ' '.join(f'{b:02X}' for b in bytes_data[:4])

            lines.append(f"{addr:08X}:  {bytes_hex:12s}  {mnemonic:8s} {op_str}")

        return '\n'.join(lines)

    def _filter_relevant_strings(
        self,
        strings: List[StringInfo],
        instructions: List[Dict[str, Any]]
    ) -> List[StringInfo]:
        """Filter strings that are relevant to the code.

        Args:
            strings: All available strings
            instructions: Function instructions

        Returns:
            Filtered relevant strings
        """
        if not instructions:
            return []

        # Get address range of function
        addrs = [ins.get('address', 0) for ins in instructions]
        if not addrs:
            return []

        min_addr = min(addrs)
        max_addr = max(addrs)

        # Include strings within reasonable range (e.g., ±64KB)
        relevant = []
        for s in strings:
            if min_addr - 0x10000 <= s.address <= max_addr + 0x10000:
                relevant.append(s)

        # Limit to top 20 most relevant strings
        relevant.sort(key=lambda x: abs(x.address - (min_addr + max_addr) // 2))
        return relevant[:20]

    def _format_strings(self, strings: List[StringInfo]) -> str:
        """Format strings for display.

        Args:
            strings: List of string information

        Returns:
            Formatted string section
        """
        if not strings:
            return "  (none)"

        lines = []
        for s in strings:
            if s.address == 0:
                lines.append(f'  - {s.value}')
            else:
                lines.append(f'  - "{s.value}" @ 0x{s.address:08X} [{s.encoding}]')

        return '\n'.join(lines)

    def _format_hardware_info(self) -> str:
        """Format hardware information.

        Returns:
            Formatted hardware section
        """
        lines = [
            "## Hardware Information:",
            f"- Processor Model: {self.hardware_info.processor_model}",
        ]

        if self.hardware_info.hardware_description:
            lines.append(f"- Hardware: {self.hardware_info.hardware_description}")

        if self.hardware_info.architecture:
            lines.append(f"- Architecture: {self.hardware_info.architecture}")

        if self.hardware_info.instruction_set:
            lines.append(f"- Instruction Set: {self.hardware_info.instruction_set}")

        # Memory map
        if self.hardware_info.memory_map:
            lines.append("\n## Memory Map:")
            for region in self.hardware_info.memory_map:
                end_addr = region.start_addr + region.size
                lines.append(
                    f"  - {region.name}: 0x{region.start_addr:08X}-0x{end_addr:08X} "
                    f"({region.permissions})"
                )

        # Peripherals
        if self.hardware_info.peripherals:
            lines.append("\n## Known Peripherals:")
            for periph in self.hardware_info.peripherals:
                lines.append(f"  - {periph.name} @ 0x{periph.base_addr:08X}")
                if periph.registers:
                    lines.append(f"    Registers: {', '.join(periph.registers[:5])}")

        return '\n'.join(lines)


def create_hardware_info_from_config(config: Dict[str, Any]) -> HardwareInfo:
    """Create HardwareInfo from configuration dictionary.

    Args:
        config: Configuration dictionary

    Returns:
        HardwareInfo instance
    """
    # Parse memory map
    memory_map = []
    for region_data in config.get('memory_map', []):
        region = MemoryRegion(
            name=region_data['name'],
            start_addr=int(region_data['start_addr'], 16)
                if isinstance(region_data['start_addr'], str)
                else region_data['start_addr'],
            size=region_data['size'],
            permissions=region_data.get('permissions', 'rwx')
        )
        memory_map.append(region)

    # Parse peripherals
    peripherals = []
    for periph_data in config.get('peripherals', []):
        periph = Peripheral(
            name=periph_data['name'],
            base_addr=int(periph_data['base_addr'], 16)
                if isinstance(periph_data['base_addr'], str)
                else periph_data['base_addr'],
            registers=periph_data.get('registers', [])
        )
        peripherals.append(periph)

    return HardwareInfo(
        processor_model=config.get('processor_model', 'Unknown'),
        hardware_description=config.get('hardware_description', ''),
        architecture=config.get('architecture', 'ARM Cortex-M'),
        instruction_set=config.get('instruction_set', 'Thumb-2'),
        memory_map=memory_map,
        peripherals=peripherals
    )
