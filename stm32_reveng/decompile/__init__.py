"""
Decompile module for STM32 firmware decompilation.
"""

from .assembly_reader import AssemblyReader, Instruction, Section
from .context_builder import (
    DecompilerContextBuilder,
    HardwareInfo,
    StringInfo,
    MemoryRegion,
    Peripheral,
    create_hardware_info_from_config,
)
from .decompiler import Decompiler
from .c_generator import CCodeGenerator

__all__ = [
    'AssemblyReader',
    'Instruction',
    'Section',
    'DecompilerContextBuilder',
    'HardwareInfo',
    'StringInfo',
    'MemoryRegion',
    'Peripheral',
    'create_hardware_info_from_config',
    'Decompiler',
    'CCodeGenerator',
]
