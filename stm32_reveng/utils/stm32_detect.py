"""
STM32 series detection from firmware content.
"""

from typing import Dict, Optional


class STM32Detector:
    """Detect STM32 MCU series from firmware."""

    # Known device ID register patterns
    DEVICE_ID_PATTERNS = {
        'STM32F1': {
            'flash_start': 0x08000000,
            'ram_start': 0x20000000,
            'signature': b'\x04\x10\x14',  # Typical STM32F1 ID
        },
        'STM32F4': {
            'flash_start': 0x08000000,
            'ram_start': 0x20000000,
            'signature': b'\x00\x13\x14',  # Typical STM32F4 ID
        },
        'STM32L4': {
            'flash_start': 0x08000000,
            'ram_start': 0x20000000,
            'signature': b'\x01\x27\x47',  # Typical STM32L4 ID
        },
        'STM32H7': {
            'flash_start': 0x08000000,
            'ram_start': 0x20000000,
            'signature': b'\x00\x44\x01',  # Typical STM32H7 ID
        },
        'STM32G4': {
            'flash_start': 0x08000000,
            'ram_start': 0x20000000,
            'signature': b'\x00\x46\x04',  # Typical STM32G4 ID
        },
    }

    # Vector table patterns for different series
    VECTOR_TABLE_SIGNATURES = {
        'STM32F1': {
            'stack_ptr_range': (0x20000000, 0x20010000),
            'reset_handler_range': (0x08000000, 0x08008000),
        },
        'STM32F4': {
            'stack_ptr_range': (0x20000000, 0x20020000),
            'reset_handler_range': (0x08000000, 0x08010000),
        },
        'STM32H7': {
            'stack_ptr_range': (0x20000000, 0x20040000),
            'reset_handler_range': (0x08000000, 0x08020000),
        },
    }

    def __init__(self):
        """Initialize STM32 detector."""
        pass

    def detect(self, data: bytes) -> Dict[str, any]:
        """Detect STM32 series from firmware data.

        Args:
            data: Firmware binary data

        Returns:
            Dictionary with detection results
        """
        result = {
            'detected_series': None,
            'confidence': 0,
            'evidence': [],
            'vector_table': self._parse_vector_table(data),
        }

        # Check vector table structure
        vector_table = result['vector_table']
        if vector_table['valid']:
            stack_ptr = vector_table['stack_ptr']
            reset_handler = vector_table['reset_handler']

            result['evidence'].append(f"Valid vector table found")
            result['evidence'].append(f"Initial SP: 0x{stack_ptr:08X}")
            result['evidence'].append(f"Reset handler: 0x{reset_handler:08X}")

            # Match against known series
            for series, ranges in self.VECTOR_TABLE_SIGNATURES.items():
                sp_min, sp_max = ranges['stack_ptr_range']
                rh_min, rh_max = ranges['reset_handler_range']

                if sp_min <= stack_ptr <= sp_max and rh_min <= reset_handler <= rh_max:
                    result['detected_series'] = series
                    result['confidence'] = 80
                    result['evidence'].append(f"Vector table matches {series} pattern")
                    break

        # Check for known signatures
        signature = self._find_device_id_signature(data)
        if signature:
            result['device_id'] = signature.hex()
            result['evidence'].append(f"Device ID: {signature.hex()}")

            # Match signature to series
            for series, info in self.DEVICE_ID_PATTERNS.items():
                if signature == info['signature']:
                    result['detected_series'] = series
                    result['confidence'] = 95
                    result['evidence'].append(f"Signature matches {series}")
                    break

        # Check for STM32 HAL strings
        hal_strings = self._find_hal_strings(data)
        if hal_strings:
            result['uses_hal'] = True
            result['hal_version'] = self._extract_hal_version(hal_strings)
            result['evidence'].append(f"STM32 HAL detected: {', '.join(hal_strings[:3])}")

        # Default to unknown if no match
        if not result['detected_series']:
            result['detected_series'] = 'Unknown (Cortex-M likely)'
            result['confidence'] = 20
            result['evidence'].append("Could not determine specific series")

        return result

    def _parse_vector_table(self, data: bytes) -> Dict[str, any]:
        """Parse STM32 vector table.

        Args:
            data: Firmware binary data

        Returns:
            Dictionary with vector table info
        """
        if len(data) < 8:
            return {'valid': False}

        # Word 0: Initial Stack Pointer
        # Word 1: Reset Handler
        stack_ptr = int.from_bytes(data[0:4], byteorder='little')
        reset_handler = int.from_bytes(data[4:8], byteorder='little')

        # Check if stack pointer looks valid (in RAM region)
        valid_sp = (0x20000000 <= stack_ptr <= 0x30000000)

        # Check if reset handler points to flash
        valid_rh = (0x08000000 <= reset_handler <= 0x08FFFFFF)

        return {
            'valid': valid_sp and valid_rh,
            'stack_ptr': stack_ptr,
            'reset_handler': reset_handler,
        }

    def _find_device_id_signature(self, data: bytes) -> Optional[bytes]:
        """Find device ID signature in data.

        Args:
            data: Firmware binary data

        Returns:
            Signature bytes or None
        """
        # This is simplified - real implementation would look at
        # the DBGMCU_IDCODE register or read the device signature
        # from a known memory location

        # For now, check first 256 bytes for known patterns
        for series, info in self.DEVICE_ID_PATTERNS.items():
            if info['signature'] in data[:256]:
                return info['signature']

        return None

    def _find_hal_strings(self, data: bytes) -> list:
        """Find STM32 HAL function strings.

        Args:
            data: Firmware binary data

        Returns:
            List of found HAL function names
        """
        import re

        hal_functions = [
            b'HAL_Init',
            b'HAL_DeInit',
            b'HAL_IncTick',
            b'HAL_GetTick',
            b'HAL_Delay',
            b'SystemClock_Config',
        ]

        found = []

        for func in hal_functions:
            if func in data:
                found.append(func.decode('ascii'))

        return found

    def _extract_hal_version(self, hal_strings: list) -> Optional[str]:
        """Extract HAL version from strings.

        Args:
            hal_strings: List of HAL function names

        Returns:
            Version string or None
        """
        # Check for version info in strings
        for s in hal_strings:
            if 'v' in s.lower():
                return s

        return None
