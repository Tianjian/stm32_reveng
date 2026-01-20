"""
Peripheral register access detection.
"""

from typing import Dict, List, Set, Tuple
from collections import defaultdict

from ..core.firmware import Firmware


class PeripheralDetector:
    """Detect peripheral register access patterns."""

    # STM32 peripheral base addresses and register offsets
    PERIPHERALS = {
        'RCC': {
            'base': 0x40021000,
            'registers': {
                'CR': 0x00,
                'CFGR': 0x04,
                'CIR': 0x08,
                'APB2RSTR': 0x0C,
                'APB1RSTR': 0x10,
                'AHBENR': 0x14,
                'APB2ENR': 0x18,
                'APB1ENR': 0x1C,
            }
        },
        'GPIOA': {
            'base': 0x48000000,
            'registers': {
                'MODER': 0x00,
                'OTYPER': 0x04,
                'OSPEEDR': 0x08,
                'PUPDR': 0x0C,
                'IDR': 0x10,
                'ODR': 0x14,
                'BSRR': 0x18,
                'LCKR': 0x1C,
                'AFRL': 0x20,
                'AFRH': 0x24,
            }
        },
        'GPIOB': {
            'base': 0x48000400,
            'registers': {
                'MODER': 0x00,
                'OTYPER': 0x04,
                'OSPEEDR': 0x08,
                'PUPDR': 0x0C,
                'IDR': 0x10,
                'ODR': 0x14,
                'BSRR': 0x18,
                'LCKR': 0x1C,
                'AFRL': 0x20,
                'AFRH': 0x24,
            }
        },
        'UART1': {
            'base': 0x40013800,
            'registers': {
                'SR': 0x00,
                'DR': 0x04,
                'BRR': 0x08,
                'CR1': 0x0C,
                'CR2': 0x10,
                'CR3': 0x14,
                'GTPR': 0x18,
            }
        },
        'UART2': {
            'base': 0x40004400,
            'registers': {
                'SR': 0x00,
                'DR': 0x04,
                'BRR': 0x08,
                'CR1': 0x0C,
                'CR2': 0x10,
                'CR3': 0x14,
                'GTPR': 0x18,
            }
        },
        'SPI1': {
            'base': 0x40013000,
            'registers': {
                'CR1': 0x00,
                'CR2': 0x04,
                'SR': 0x08,
                'DR': 0x0C,
                'CRCPR': 0x10,
                'RXCRCR': 0x14,
                'TXCRCR': 0x18,
            }
        },
        'I2C1': {
            'base': 0x40005400,
            'registers': {
                'CR1': 0x00,
                'CR2': 0x04,
                'OAR1': 0x08,
                'OAR2': 0x0C,
                'DR': 0x10,
                'SR1': 0x14,
                'SR2': 0x18,
                'CCR': 0x1C,
                'TRISE': 0x20,
            }
        },
        'TIM2': {
            'base': 0x40000000,
            'registers': {
                'CR1': 0x00,
                'CR2': 0x04,
                'SMCR': 0x08,
                'DIER': 0x0C,
                'SR': 0x10,
                'EGR': 0x14,
                'CCMR1': 0x18,
                'CCMR2': 0x1C,
                'CCER': 0x20,
                'CNT': 0x24,
                'PSC': 0x28,
                'ARR': 0x2C,
                'CCR1': 0x34,
                'CCR2': 0x38,
                'CCR3': 0x3C,
                'CCR4': 0x40,
                'DCR': 0x48,
                'DMAR': 0x4C,
            }
        },
    }

    def __init__(self, firmware: Firmware):
        """Initialize peripheral detector.

        Args:
            firmware: Firmware object
        """
        self.firmware = firmware

    def detect_from_address(self, addr: int) -> Tuple[str, str]:
        """Identify peripheral and register from address.

        Args:
            addr: Memory address

        Returns:
            Tuple of (peripheral_name, register_name) or ('unknown', 'unknown')
        """
        for peripheral_name, peripheral_data in self.PERIPHERALS.items():
            base = peripheral_data['base']
            registers = peripheral_data['registers']

            for reg_name, reg_offset in registers.items():
                if addr == base + reg_offset:
                    return peripheral_name, reg_name

        return 'unknown', 'unknown'

    def analyze_instructions(self, instructions: List[Dict]) -> Dict[str, Dict]:
        """Analyze instructions for peripheral access.

        Args:
            instructions: List of disassembled instructions

        Returns:
            Dictionary mapping peripheral name to access statistics
        """
        access_info = defaultdict(lambda: {
            'read_count': 0,
            'write_count': 0,
            'registers': set(),
            'access_addrs': [],
        })

        for insn in instructions:
            # Check for memory access instructions
            if insn['mnemonic'] in ['ldr', 'ldr.w', 'str', 'str.w', 'ldrh', 'ldrh.w', 'strh', 'strh.w']:
                # Try to extract address from instruction
                addr = self._extract_address(insn)

                if addr:
                    peripheral, reg = self.detect_from_address(addr)

                    if peripheral != 'unknown':
                        is_write = insn['mnemonic'].startswith('str')

                        access_info[peripheral]['registers'].add(reg)
                        access_info[peripheral]['access_addrs'].append(addr)

                        if is_write:
                            access_info[peripheral]['write_count'] += 1
                        else:
                            access_info[peripheral]['read_count'] += 1

        # Convert sets to lists for JSON serialization
        result = {}
        for peripheral, info in access_info.items():
            result[peripheral] = {
                'read_count': info['read_count'],
                'write_count': info['write_count'],
                'registers': list(info['registers']),
                'unique_addresses': len(set(info['access_addrs'])),
            }

        return result

    def find_isr_handlers(self, symbols: Dict[str, int]) -> Dict[str, List[str]]:
        """Find interrupt service routines.

        Args:
            symbols: Dictionary mapping symbol name to address

        Returns:
            Dictionary mapping interrupt name to list of accessed peripherals
        """
        isr_handlers = {}

        for name, addr in symbols.items():
            if 'IRQHandler' in name or name.endswith('_Handler'):
                # This is an ISR - analyze what it accesses
                isr_handlers[name] = []

                # Note: This would require disassembling the function
                # For now, we just note the existence of the handler
                pass

        return isr_handlers

    def generate_report(self, access_info: Dict) -> str:
        """Generate a human-readable report.

        Args:
            access_info: Dictionary from analyze_instructions()

        Returns:
            Formatted report string
        """
        lines = ["Peripheral Access Analysis", "=" * 40, ""]

        for peripheral, info in access_info.items():
            lines.append(f"{peripheral}:")
            lines.append(f"  Read operations:  {info['read_count']}")
            lines.append(f"  Write operations: {info['write_count']}")
            lines.append(f"  Unique registers: {len(info['registers'])}")
            lines.append(f"  Registers: {', '.join(sorted(info['registers']))}")
            lines.append("")

        return "\n".join(lines)

    def _extract_address(self, insn: Dict) -> int:
        """Extract memory address from instruction.

        Args:
            insn: Instruction dictionary

        Returns:
            Memory address or 0 if not found
        """
        # This is a simplified version
        # Real implementation needs to handle:
        # - Immediate offsets: ldr r0, [r1, #0x10]
        # - Register indirect: ldr r0, [r1]
        # - PC-relative loads: ldr r0, [pc, #0x100]
        # - Multiple register accesses: ldmia r0!, {r1-r3}

        op_str = insn['op_str']

        # Try to match pattern: [rX, #imm]
        import re
        match = re.search(r'\[(r\d+),\s*#(0x[0-9a-fA-F]+|\d+)\]', op_str)
        if match:
            offset = int(match.group(2), 0) if match.group(2).startswith('0x') else int(match.group(2))
            # This would need register tracking to get actual address
            # For now, return 0 to indicate we can't determine it statically
            pass

        return 0
