"""
Emulation wrapper for QEMU/Unicorn (Experimental).

Note: Dynamic simulation is generally not needed in LLM-assisted static analysis.
Use only for specific time-sensitive scenarios or hardware-dependent analysis.
"""

from typing import Dict, List, Optional, Callable
import warnings

from ..core.firmware import Firmware


class EmulationEngine:
    """Emulation engine wrapper (experimental)."""

    def __init__(self, firmware: Firmware, use_unicorn: bool = True):
        """Initialize emulation engine.

        Args:
            firmware: Firmware object
            use_unicorn: If True, use Unicorn Engine (lighter), else QEMU
        """
        warnings.warn(
            "Emulation is experimental and generally unnecessary for firmware analysis. "
            "Prefer static analysis + LLM for better performance.",
            UserWarning
        )

        self.firmware = firmware
        self.use_unicorn = use_unicorn
        self.uc = None
        self.initialized = False

        # Try to import Unicorn
        if use_unicorn:
            try:
                from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB
                from unicorn.arm_const import *
                self.Uc = Uc
                self.UC_ARCH_ARM = UC_ARCH_ARM
                self.UC_MODE_THUMB = UC_MODE_THUMB
                self.UC_REG = type('obj', (object,), {
                    'ARM_REG_SP': UC_ARM_REG_SP,
                    'ARM_REG_PC': UC_ARM_REG_PC,
                    'ARM_REG_LR': UC_ARM_REG_LR,
                    'ARM_REG_R0': UC_ARM_REG_R0,
                    'ARM_REG_R1': UC_ARM_REG_R1,
                    'ARM_REG_R2': UC_ARM_REG_R2,
                    'ARM_REG_R3': UC_ARM_REG_R3,
                })
            except ImportError:
                raise ImportError(
                    "Unicorn Engine not installed. Install with: pip install unicorn\n"
                    "Note: Emulation is optional for this tool."
                )

    def initialize(self, start_addr: int = 0x08000000, stack_addr: int = 0x20000000,
                   stack_size: int = 0x1000) -> None:
        """Initialize emulation engine.

        Args:
            start_addr: Start address (default: 0x08000000 for STM32)
            stack_addr: Stack address (default: 0x20000000)
            stack_size: Stack size
        """
        if not self.use_unicorn:
            raise NotImplementedError("QEMU emulation not yet implemented")

        # Create Unicorn instance
        self.uc = self.Uc(self.UC_ARCH_ARM, self.UC_MODE_THUMB)

        # Map memory regions
        # Flash (typically 0x08000000 - 0x0807FFFF for 512KB)
        flash_size = min(len(self.firmware.data), 0x80000)
        self.uc.mem_map(start_addr, 0x80000)  # 512KB flash
        self.uc.mem_write(start_addr, self.firmware.data[:flash_size])

        # RAM (typically 0x20000000 - 0x2001FFFF for 128KB)
        self.uc.mem_map(stack_addr, 0x20000)  # 128KB RAM

        # Setup stack
        self.uc.reg_write(self.UC_REG.ARM_REG_SP, stack_addr + stack_size)

        # Setup PC
        self.uc.reg_write(self.UC_REG.ARM_REG_PC, start_addr)

        self.initialized = True

    def emulate(self, start_addr: int, end_addr: Optional[int] = None,
                max_instructions: int = 10000) -> Dict[str, any]:
        """Emulate code.

        Args:
            start_addr: Start address
            end_addr: End address (None = emulate max_instructions)
            max_instructions: Maximum number of instructions

        Returns:
            Dictionary with emulation results
        """
        if not self.initialized:
            self.initialize()

        # Setup hooks
        trace_log = []

        def hook_code(uc, address, size, user_data):
            trace_log.append({
                'address': address,
                'size': size,
            })

        self.uc.hook_add(self.Uc.UC_HOOK_CODE, hook_code)

        # Set PC
        self.uc.reg_write(self.UC_REG.ARM_REG_PC, start_addr)

        # Emulate
        try:
            if end_addr:
                self.uc.emu_start(start_addr, end_addr, timeout=0, count=max_instructions)
            else:
                # Emulate for max_instructions or until error
                self.uc.emu_start(start_addr, start_addr + 0x10000, timeout=0, count=max_instructions)
        except Exception as e:
            # Handle emulation errors (e.g., invalid memory access)
            pass

        # Read registers
        r0 = self.uc.reg_read(self.UC_REG.ARM_REG_R0)
        r1 = self.uc.reg_read(self.UC_REG.ARM_REG_R1)
        r2 = self.uc.reg_read(self.UC_REG.ARM_REG_R2)
        r3 = self.uc.reg_read(self.UC_REG.ARM_REG_R3)
        sp = self.uc.reg_read(self.UC_REG.ARM_REG_SP)
        pc = self.uc.reg_read(self.Uc.UC_REG_PC)
        lr = self.uc.reg_read(self.UC_REG.ARM_REG_LR)

        return {
            'success': True,
            'registers': {
                'r0': r0,
                'r1': r1,
                'r2': r2,
                'r3': r3,
                'sp': sp,
                'pc': pc,
                'lr': lr,
            },
            'instructions_executed': len(trace_log),
            'trace': trace_log,
        }

    def step(self) -> Dict[str, any]:
        """Step one instruction.

        Returns:
            Dictionary with register state
        """
        if not self.initialized:
            self.initialize()

        pc = self.uc.reg_read(self.UC_REG.ARM_REG_PC)
        return self.emulate(pc, max_instructions=1)

    def read_memory(self, addr: int, size: int) -> bytes:
        """Read memory from emulated space.

        Args:
            addr: Address to read
            size: Number of bytes

        Returns:
            Memory contents
        """
        if not self.initialized:
            raise RuntimeError("Emulation not initialized")

        return self.uc.mem_read(addr, size)

    def write_memory(self, addr: int, data: bytes) -> None:
        """Write memory to emulated space.

        Args:
            addr: Address to write
            data: Data to write
        """
        if not self.initialized:
            raise RuntimeError("Emulation not initialized")

        self.uc.mem_write(addr, data)

    def get_register(self, reg_name: str) -> int:
        """Get register value.

        Args:
            reg_name: Register name (e.g., 'r0', 'sp', 'pc')

        Returns:
            Register value
        """
        if not self.initialized:
            raise RuntimeError("Emulation not initialized")

        reg_map = {
            'r0': self.UC_REG.ARM_REG_R0,
            'r1': self.UC_REG.ARM_REG_R1,
            'r2': self.UC_REG.ARM_REG_R2,
            'r3': self.UC_REG.ARM_REG_R3,
            'sp': self.UC_REG.ARM_REG_SP,
            'pc': self.Uc.UC_REG_PC,
            'lr': self.UC_REG.ARM_REG_LR,
        }

        if reg_name.lower() not in reg_map:
            raise ValueError(f"Unknown register: {reg_name}")

        return self.uc.reg_read(reg_map[reg_name.lower()])

    def set_register(self, reg_name: str, value: int) -> None:
        """Set register value.

        Args:
            reg_name: Register name
            value: Value to set
        """
        if not self.initialized:
            raise RuntimeError("Emulation not initialized")

        reg_map = {
            'r0': self.UC_REG.ARM_REG_R0,
            'r1': self.UC_REG.ARM_REG_R1,
            'r2': self.UC_REG.ARM_REG_R2,
            'r3': self.UC_REG.ARM_REG_R3,
            'sp': self.UC_REG.ARM_REG_SP,
            'pc': self.Uc.UC_REG_PC,
            'lr': self.UC_REG.ARM_REG_LR,
        }

        if reg_name.lower() not in reg_map:
            raise ValueError(f"Unknown register: {reg_name}")

        self.uc.reg_write(reg_map[reg_name.lower()], value)
