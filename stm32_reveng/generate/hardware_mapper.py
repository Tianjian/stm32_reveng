"""
Hardware mapper for converting hardware config to C code definitions.
"""

from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class PeripheralInfo:
    """Peripheral information."""
    name: str
    base_addr: int
    registers: List[str]
    description: str


@dataclass
class ClockConfig:
    """Clock configuration."""
    max_freq: int
    typical_prescalers: List[int]


# STM32F1 series common peripherals
STM32F1_PERIPHERALS = {
    'GPIOA': {
        'base': 0x40010800,
        'registers': ['CRL', 'CRH', 'IDR', 'ODR', 'BSRR', 'BRR', 'LCKR'],
        'description': 'GPIO Port A',
    },
    'GPIOB': {
        'base': 0x40010C00,
        'registers': ['CRL', 'CRH', 'IDR', 'ODR', 'BSRR', 'BRR', 'LCKR'],
        'description': 'GPIO Port B',
    },
    'GPIOC': {
        'base': 0x40011000,
        'registers': ['CRL', 'CRH', 'IDR', 'ODR', 'BSRR', 'BRR', 'LCKR'],
        'description': 'GPIO Port C',
    },
    'USART1': {
        'base': 0x40013800,
        'registers': ['SR', 'DR', 'BRR', 'CR1', 'CR2', 'CR3', 'GTPR'],
        'description': 'Universal Synchronous Asynchronous Receiver Transmitter 1',
    },
    'USART2': {
        'base': 0x40004400,
        'registers': ['SR', 'DR', 'BRR', 'CR1', 'CR2', 'CR3', 'GTPR'],
        'description': 'Universal Synchronous Asynchronous Receiver Transmitter 2',
    },
    'USART3': {
        'base': 0x40004800,
        'registers': ['SR', 'DR', 'BRR', 'CR1', 'CR2', 'CR3', 'GTPR'],
        'description': 'Universal Synchronous Asynchronous Receiver Transmitter 3',
    },
    'TIM1': {
        'base': 0x40012C00,
        'registers': ['CR1', 'CR2', 'SMCR', 'DIER', 'SR', 'EGR', 'CCMR1', 'CCMR2', 'CCER', 'CNT', 'PSC', 'ARR', 'RCR', 'CCR1', 'CCR2', 'CCR3', 'CCR4', 'BDTR', 'DTR', 'DMAR'],
        'description': 'Advanced-control timer 1',
    },
    'TIM2': {
        'base': 0x40000000,
        'registers': ['CR1', 'CR2', 'SMCR', 'DIER', 'SR', 'EGR', 'CCMR1', 'CCMR2', 'CCER', 'CNT', 'PSC', 'ARR', 'CCR1', 'CCR2', 'CCR3', 'CCR4', 'DCR', 'DMAR'],
        'description': 'General-purpose timer 2',
    },
    'TIM3': {
        'base': 0x40000400,
        'registers': ['CR1', 'CR2', 'SMCR', 'DIER', 'SR', 'EGR', 'CCMR1', 'CCMR2', 'CCER', 'CNT', 'PSC', 'ARR', 'CCR1', 'CCR2', 'CCR3', 'CCR4', 'DCR', 'DMAR'],
        'description': 'General-purpose timer 3',
    },
    'ADC1': {
        'base': 0x40012400,
        'registers': ['SR', 'CR1', 'CR2', 'SMPR1', 'SMPR2', 'JOFR1', 'JOFR2', 'JOFR3', 'JOFR4', 'HTR', 'LTR', 'SQR1', 'SQR2', 'SQR3', 'JSQR', 'JDR1', 'JDR2', 'JDR3', 'JDR4', 'DR'],
        'description': 'Analog-to-digital converter 1',
    },
    'SPI1': {
        'base': 0x40013000,
        'registers': ['CR1', 'CR2', 'SR', 'DR', 'CRCPR', 'RXCRCR', 'TXCRCR', 'I2SCFGR', 'I2SPR'],
        'description': 'Serial Peripheral Interface 1',
    },
    'I2C1': {
        'base': 0x40005400,
        'registers': ['CR1', 'CR2', 'OAR1', 'OAR2', 'DR', 'SR1', 'SR2', 'CCR', 'TRISE', 'FLTR'],
        'description': 'Inter-integrated circuit 1',
    },
}

# Common register bit definitions
COMMON_DEFINES = {
    # GPIO
    'GPIO_MODE_INPUT': 0x00,
    'GPIO_MODE_OUTPUT_10MHZ': 0x01,
    'GPIO_MODE_OUTPUT_2MHZ': 0x02,
    'GPIO_MODE_OUTPUT_50MHZ': 0x03,
    'GPIO_CNF_ANALOG': 0x00,
    'GPIO_CNF_OUTPUT_PP': 0x00,
    'GPIO_CNF_OUTPUT_OD': 0x01,
    'GPIO_CNF_ALT_PP': 0x02,
    'GPIO_CNF_ALT_OD': 0x03,
    'GPIO_CNF_INPUT_ANALOG': 0x00,
    'GPIO_CNF_INPUT_FLOATING': 0x01,
    'GPIO_CNF_INPUT_PU_PD': 0x02,

    # USART
    'USART_FLAG_TXE': 0x0080,
    'USART_FLAG_TC': 0x0040,
    'USART_FLAG_RXNE': 0x0020,
    'USART_CR1_UE': 0x2000,
    'USART_CR1_TE': 0x0008,
    'USART_CR1_RE': 0x0004,

    # TIM
    'TIM_CR1_CEN': 0x0001,
    'TIM_SR_UIF': 0x0001,
}


class HardwareMapper:
    """Map hardware configuration to C code definitions."""

    def __init__(self, hardware_config: Dict):
        """Initialize hardware mapper.

        Args:
            hardware_config: Hardware configuration dictionary
        """
        self.hardware_config = hardware_config
        self.processor_model = hardware_config.get('processor_model', '')
        self.hardware_description = hardware_config.get('hardware_description', '')

        # Detect series
        self.series = self._detect_series()
        self.peripherals = self._map_peripherals()

    def _detect_series(self) -> str:
        """Detect STM32 series from processor model.

        Returns:
            Series identifier (e.g., 'F1', 'F4', 'H7')
        """
        model = self.processor_model.upper()

        if 'F1' in model:
            return 'F1'
        elif 'F4' in model:
            return 'F4'
        elif 'F7' in model:
            return 'F7'
        elif 'H7' in model:
            return 'H7'
        elif 'G0' in model:
            return 'G0'
        elif 'G4' in model:
            return 'G4'
        else:
            return 'F1'  # Default to F1

    def _map_peripherals(self) -> List[PeripheralInfo]:
        """Map peripherals from config.

        Returns:
            List of peripheral information
        """
        peripherals = []

        for periph in self.hardware_config.get('peripherals', []):
            name = periph.get('name', '')

            # Use predefined info if available
            if name in STM32F1_PERIPHERALS:
                info = STM32F1_PERIPHERALS[name]
                peripherals.append(PeripheralInfo(
                    name=name,
                    base_addr=info['base'],
                    registers=info['registers'],
                    description=info['description']
                ))
            else:
                # Custom peripheral
                base_addr = int(periph.get('base_addr', 0), 16) \
                    if isinstance(periph.get('base_addr'), str) \
                    else periph.get('base_addr', 0)
                registers = periph.get('registers', [])
                peripherals.append(PeripheralInfo(
                    name=name,
                    base_addr=base_addr,
                    registers=registers,
                    description=f"Peripheral {name}"
                ))

        # Add default peripherals if none specified
        if not peripherals:
            peripherals = [
                PeripheralInfo(
                    name='GPIOA',
                    base_addr=0x40010800,
                    registers=['CRL', 'CRH', 'IDR', 'ODR'],
                    description='GPIO Port A'
                ),
                PeripheralInfo(
                    name='USART1',
                    base_addr=0x40013800,
                    registers=['SR', 'DR', 'CR1'],
                    description='USART1'
                ),
            ]

        return peripherals

    def generate_typedefs(self) -> str:
        """Generate type definitions.

        Returns:
            C code with typedefs
        """
        lines = [
            "/* Type definitions */",
            "typedef volatile uint32_t __IO uint32_t;",
            "typedef volatile uint16_t __IO uint16_t;",
            "typedef volatile uint8_t  __IO uint8_t;",
            "",
        ]

        return '\n'.join(lines)

    def generate_peripheral_defines(self) -> str:
        """Generate peripheral address defines.

        Returns:
            C code with peripheral base address defines
        """
        lines = ["/* Peripheral base addresses */"]

        for periph in self.peripherals:
            lines.append(f"#define {periph.name}_BASE    (0x{periph.base_addr:08X}UL)")

        lines.append("")
        return '\n'.join(lines)

    def generate_register_structs(self) -> str:
        """Generate register structure definitions.

        Returns:
            C code with register structs
        """
        lines = []

        for periph in self.peripherals:
            lines.append(f"/* {periph.description} */")
            lines.append(f"typedef struct {{")

            for reg in periph.registers:
                lines.append(f"    __IO uint32_t {reg};")

            lines.append(f"}} {periph.name}_TypeDef;")
            lines.append(f"#define {periph.name}   (({periph.name}_TypeDef *) {periph.name}_BASE)")
            lines.append("")

        return '\n'.join(lines)

    def generate_common_defines(self) -> str:
        """Generate common bit defines.

        Returns:
            C code with common defines
        """
        lines = ["/* Common bit definitions */"]

        for name, value in COMMON_DEFINES.items():
            lines.append(f"#define {name:30s} (0x{value:04X}UL)")

        lines.append("")
        return '\n'.join(lines)

    def generate_memory_map(self) -> str:
        """Generate memory map comments.

        Returns:
            C code with memory map
        """
        lines = [
            "/*",
            " * Memory Map",
            " */",
        ]

        # Add memory regions from config
        for region in self.hardware_config.get('memory_map', []):
            name = region.get('name', '')
            start = int(region['start_addr'], 16) \
                if isinstance(region['start_addr'], str) \
                else region['start_addr']
            size = region['size']
            end = start + size
            perms = region.get('permissions', 'rwx')

            lines.append(f" * {name:20s} 0x{start:08X} - 0x{end:08X} ({perms})")

        lines.append(" */")
        lines.append("")

        return '\n'.join(lines)

    def generate_hardware_config(self) -> str:
        """Generate hardware configuration struct.

        Returns:
            C code with hardware config
        """
        lines = [
            "/* Hardware configuration */",
            "typedef struct {",
            f"    uint32_t    flash_size;  /* Flash size in bytes */",
            f"    uint32_t    ram_size;    /* RAM size in bytes */",
            f"    uint32_t    sysclk;      /* System clock in Hz */",
            "} HardwareConfig_t;",
            "",
        ]

        return '\n'.join(lines)

    def generate_all(self) -> str:
        """Generate all hardware-related C code.

        Returns:
            Complete hardware C code
        """
        parts = [
            self.generate_memory_map(),
            self.generate_typedefs(),
            self.generate_common_defines(),
            self.generate_peripheral_defines(),
            self.generate_register_structs(),
            self.generate_hardware_config(),
        ]

        return '\n'.join(parts)
