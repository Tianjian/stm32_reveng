"""
Symbol recovery using heuristics.
"""

from typing import Dict, List, Optional, Set
from collections import defaultdict

from ..core.firmware import Firmware


class SymbolRecovery:
    """Recover symbols using heuristics."""

    # Common STM32 HAL functions
    HAL_FUNCTIONS = {
        0x0800abcd: 'HAL_Init',
        0x0800abce: 'HAL_Delay',
        0x0800abdf: 'HAL_GPIO_WritePin',
        0x0800abf0: 'HAL_GPIO_ReadPin',
        0x0800ac01: 'HAL_UART_Transmit',
        0x0800ac12: 'HAL_UART_Receive',
        0x0800ac23: 'HAL_SPI_Transmit',
        0x0800ac34: 'HAL_SPI_Receive',
        0x0800ac45: 'HAL_I2C_Master_Transmit',
        0x0800ac56: 'HAL_I2C_Master_Receive',
    }

    # Common library functions patterns
    LIBRARY_PATTERNS = {
        'memcpy': 'memcpy',
        'memset': 'memset',
        'strlen': 'strlen',
        'strcmp': 'strcmp',
        'printf': 'printf',
        'sprintf': 'sprintf',
        'malloc': 'malloc',
        'free': 'free',
    }

    # STM32 peripheral base addresses
    PERIPHERAL_ADDRESSES = {
        'GPIOA': 0x48000000,
        'GPIOB': 0x48000400,
        'GPIOC': 0x48000800,
        'GPIOD': 0x48000c00,
        'GPIOE': 0x48001000,
        'UART1': 0x40013800,
        'UART2': 0x40004400,
        'USART3': 0x40004800,
        'SPI1': 0x40013000,
        'SPI2': 0x40003800,
        'I2C1': 0x40005400,
        'I2C2': 0x40005800,
        'TIM1': 0x40012c00,
        'TIM2': 0x40000000,
        'TIM3': 0x40000400,
        'ADC1': 0x50040000,
        'RCC': 0x40021000,
    }

    def __init__(self, firmware: Firmware):
        """Initialize symbol recovery.

        Args:
            firmware: Firmware object
        """
        self.firmware = firmware

    def recover_from_strings(self, strings: List[Dict[str, any]]) -> Dict[str, int]:
        """Recover symbols from string references.

        Args:
            strings: List of string entries

        Returns:
            Dictionary mapping symbol name to address
        """
        symbols = {}

        for entry in strings:
            value = entry['value']

            # Check for function name patterns
            if '_' in value or (value[0].isalpha() and value.isidentifier()):
                # Common naming patterns
                if any(prefix in value for prefix in ['HAL_', 'LL_', 'ADC_', 'GPIO_', 'UART_', 'SPI_', 'I2C_']):
                    symbols[value] = entry['address']

        return symbols

    def recover_from_vectors(self) -> Dict[str, int]:
        """Recover symbols from vector table.

        Returns:
            Dictionary mapping interrupt names to handler addresses
        """
        symbols = {}

        # STM32 standard interrupt vector offsets
        irq_names = [
            'Reset_Handler',
            'NMI_Handler',
            'HardFault_Handler',
            'MemManage_Handler',
            'BusFault_Handler',
            'UsageFault_Handler',
            'SVC_Handler',
            'DebugMon_Handler',
            'PendSV_Handler',
            'SysTick_Handler',
            'WWDG_IRQHandler',
            'PVD_IRQHandler',
            'TAMPER_IRQHandler',
            'RTC_IRQHandler',
            'FLASH_IRQHandler',
            'RCC_IRQHandler',
            'EXTI0_IRQHandler',
            'EXTI1_IRQHandler',
            'EXTI2_IRQHandler',
            'EXTI3_IRQHandler',
            'EXTI4_IRQHandler',
            'DMA1_Channel1_IRQHandler',
            'DMA1_Channel2_IRQHandler',
            'DMA1_Channel3_IRQHandler',
            'DMA1_Channel4_IRQHandler',
            'DMA1_Channel5_IRQHandler',
            'DMA1_Channel6_IRQHandler',
            'DMA1_Channel7_IRQHandler',
            'ADC1_2_IRQHandler',
            'USB_HP_CAN1_TX_IRQHandler',
            'USB_LP_CAN1_RX0_IRQHandler',
            'CAN1_RX1_IRQHandler',
            'CAN1_SCE_IRQHandler',
            'EXTI9_5_IRQHandler',
            'TIM1_BRK_IRQHandler',
            'TIM1_UP_IRQHandler',
            'TIM1_TRG_COM_IRQHandler',
            'TIM1_CC_IRQHandler',
            'TIM2_IRQHandler',
            'TIM3_IRQHandler',
            'TIM4_IRQHandler',
            'I2C1_EV_IRQHandler',
            'I2C1_ER_IRQHandler',
            'I2C2_EV_IRQHandler',
            'I2C2_ER_IRQHandler',
            'SPI1_IRQHandler',
            'SPI2_IRQHandler',
            'USART1_IRQHandler',
            'USART2_IRQHandler',
            'USART3_IRQHandler',
            'EXTI15_10_IRQHandler',
            'RTCAlarm_IRQHandler',
            'USBWakeUp_IRQHandler',
        ]

        # Find vector table (usually at 0x08000000)
        vector_table_addr = 0x08000000
        if self.firmware.sections:
            vector_table_addr = self.firmware.sections[0]['addr']

        offset = vector_table_addr - self.firmware.sections[0]['addr']

        # Read vector table
        if len(self.firmware.data) < offset + 4:
            return symbols

        # Vector table structure:
        # Word 0: Initial Stack Pointer
        # Word 1: Reset Handler
        # Word 2-N: Exception handlers

        for i, name in enumerate(irq_names, start=1):
            vector_offset = offset + i * 4
            if vector_offset + 4 <= len(self.firmware.data):
                handler_addr = int.from_bytes(
                    self.firmware.data[vector_offset:vector_offset + 4],
                    byteorder='little'
                )
                symbols[name] = handler_addr

        return symbols

    def detect_peripheral_access(self, instructions: List[Dict]) -> Dict[str, List[int]]:
        """Detect peripheral register access patterns.

        Args:
            instructions: List of disassembled instructions

        Returns:
            Dictionary mapping peripheral name to list of accessed addresses
        """
        peripheral_access = defaultdict(list)

        for insn in instructions:
            # Check for LDR/STR instructions
            if insn['mnemonic'] in ['ldr', 'str', 'ldr.w', 'str.w']:
                op_str = insn['op_str']

                # Extract address operand (format: r0, [r1, #offset] or r0, [pc, #offset])
                if '[' in op_str and ']' in op_str:
                    # Try to parse address from instruction
                    # This is simplified - real implementation needs more complex analysis
                    pass

        return dict(peripheral_access)

    def recover_function_signatures(self, functions: List[Dict]) -> Dict[str, List[str]]:
        """Recover function signatures using heuristics.

        Args:
            functions: List of function entries

        Returns:
            Dictionary mapping function address to signature components
        """
        signatures = {}

        for func in functions:
            addr = func['address']
            instructions = func.get('instructions', [])

            # Analyze function prologue
            prologue_patterns = {
                'push {r4, r5, r6, r7, lr}': 'standard_stack_frame',
                'push {r4, r5, lr}': 'small_stack_frame',
                'stmdb sp!, {r4-r11, lr}': 'large_stack_frame',
            }

            # Detect calling convention
            reg_usage = set()
            for insn in instructions[:10]:  # Check first 10 instructions
                if insn['mnemonic'] in ['mov', 'add', 'sub']:
                    op_str = insn['op_str']
                    for reg in ['r0', 'r1', 'r2', 'r3']:
                        if reg in op_str:
                            reg_usage.add(reg)

            signatures[addr] = {
                'parameters': len(reg_usage & {'r0', 'r1', 'r2', 'r3'}),
                'stack_frame': 'unknown',
            }

        return signatures
