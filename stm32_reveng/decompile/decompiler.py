"""
Main decompiler for STM32 firmware.
"""

from typing import List, Dict, Any, Optional
from pathlib import Path

from .assembly_reader import AssemblyReader, Instruction
from .context_builder import (
    DecompilerContextBuilder,
    HardwareInfo,
    StringInfo,
    create_hardware_info_from_config,
)
from .c_generator import CCodeGenerator


class Decompiler:
    """Firmware decompiler."""

    def __init__(
        self,
        hardware_info: HardwareInfo,
        llm_analyzer,
        verbose: bool = False
    ):
        """Initialize decompiler.

        Args:
            hardware_info: Hardware configuration
            llm_analyzer: LLMAnalyzer instance
            verbose: Enable verbose output
        """
        self.hardware_info = hardware_info
        self.llm_analyzer = llm_analyzer
        self.verbose = verbose

        self.context_builder = DecompilerContextBuilder(hardware_info)
        self.c_generator = CCodeGenerator()

    def decompile_from_files(
        self,
        asm_file: str,
        strings_file: Optional[str] = None,
        output_file: Optional[str] = None
    ) -> str:
        """Decompile from DASM output file.

        Args:
            asm_file: Path to assembly file
            strings_file: Optional path to strings file
            output_file: Optional output C file path

        Returns:
            Generated C code
        """
        # Read assembly file
        if self.verbose:
            print(f"[*] Reading assembly file: {asm_file}")

        asm_reader = AssemblyReader(asm_file)
        asm_reader.parse()

        if self.verbose:
            total_ins = len(asm_reader.get_all_instructions())
            print(f"    Loaded {total_ins} instructions across {len(asm_reader.sections)} sections")

        # Read strings file if provided
        strings = []
        if strings_file:
            if self.verbose:
                print(f"[*] Reading strings file: {strings_file}")
            strings = self._parse_strings_file(strings_file)

        # Decompile each function
        if self.verbose:
            print(f"[*] Decompressing functions...")

        c_blocks = []
        function_names = []

        for section in asm_reader.sections:
            # Find function starts (heuristic: beginning of section)
            if section.instructions:
                func_addr = section.instructions[0].address

                # Get function instructions
                func_ins = asm_reader.get_instructions_at_address(func_addr)

                if func_ins:
                    if self.verbose:
                        print(f"    Function @ 0x{func_addr:08X}: {len(func_ins)} instructions")

                    # Build context and decompile
                    ins_dicts = [ins.to_dict() for ins in func_ins]

                    prompt = self.context_builder.build_for_function(
                        ins_dicts,
                        strings,
                        func_addr
                    )

                    # Call LLM
                    c_code = self.llm_analyzer.llm.generate(
                        prompt,
                        max_tokens=self.llm_analyzer.max_tokens
                    )

                    # Parse C code
                    cleaned_c = self.c_generator.parse_llm_output(c_code)
                    c_blocks.append(cleaned_c)

                    # Extract function name
                    func_name = self.c_generator.extract_function_name(cleaned_c)
                    function_names.append(func_name or f"func_{func_addr:08X}")

        # Merge C blocks
        if self.verbose:
            print(f"[*] Merging {len(c_blocks)} functions...")

        merged_c = self.c_generator.merge_c_blocks(c_blocks, function_names)

        # Post-process
        final_c = self.c_generator.post_process_c_code(merged_c)

        # Save to file
        if output_file:
            if self.verbose:
                print(f"[*] Saving to: {output_file}")

            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(final_c)

        return final_c

    def decompile_function(
        self,
        asm_file: str,
        function_addr: int,
        strings_file: Optional[str] = None,
        output_file: Optional[str] = None
    ) -> str:
        """Decompile a single function.

        Args:
            asm_file: Path to assembly file
            function_addr: Function start address
            strings_file: Optional path to strings file
            output_file: Optional output C file path

        Returns:
            Generated C code
        """
        # Read assembly file
        asm_reader = AssemblyReader(asm_file)
        asm_reader.parse()

        # Get function instructions
        if self.verbose:
            print(f"[*] Extracting function @ 0x{function_addr:08X}")

        func_ins = asm_reader.get_instructions_at_address(function_addr)

        if not func_ins:
            raise ValueError(f"No instructions found at address 0x{function_addr:08X}")

        if self.verbose:
            print(f"    Found {len(func_ins)} instructions")

        # Read strings if provided
        strings = []
        if strings_file:
            strings = self._parse_strings_file(strings_file)

        # Build context
        ins_dicts = [ins.to_dict() for ins in func_ins]
        prompt = self.context_builder.build_for_function(
            ins_dicts,
            strings,
            function_addr
        )

        # Call LLM
        if self.verbose:
            print(f"[*] Calling LLM...")

        c_code = self.llm_analyzer.llm.generate(
            prompt,
            max_tokens=self.llm_analyzer.max_tokens
        )

        # Parse and clean
        cleaned_c = self.c_generator.parse_llm_output(c_code)
        final_c = self.c_generator.post_process_c_code(cleaned_c)

        # Save if requested
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(final_c)

        return final_c

    def decompile_batch(
        self,
        asm_file: str,
        function_addresses: List[int],
        strings_file: Optional[str] = None,
        output_file: Optional[str] = None
    ) -> Dict[int, str]:
        """Decompile multiple functions.

        Args:
            asm_file: Path to assembly file
            function_addresses: List of function addresses
            strings_file: Optional path to strings file
            output_file: Optional output C file path

        Returns:
            Dictionary mapping address to C code
        """
        results = {}
        c_blocks = []
        addrs = []

        # Read assembly once
        asm_reader = AssemblyReader(asm_file)
        asm_reader.parse()

        # Read strings once
        strings = []
        if strings_file:
            strings = self._parse_strings_file(strings_file)

        # Process each function
        for addr in function_addresses:
            if self.verbose:
                print(f"[*] Decompressing function @ 0x{addr:08X}")

            try:
                func_ins = asm_reader.get_instructions_at_address(addr)

                if func_ins:
                    ins_dicts = [ins.to_dict() for ins in func_ins]
                    prompt = self.context_builder.build_for_function(
                        ins_dicts,
                        strings,
                        addr
                    )

                    c_code = self.llm_analyzer.llm.generate(
                        prompt,
                        max_tokens=self.llm_analyzer.max_tokens
                    )

                    cleaned_c = self.c_generator.parse_llm_output(c_code)
                    results[addr] = cleaned_c
                    c_blocks.append(cleaned_c)
                    addrs.append(addr)
                else:
                    if self.verbose:
                        print(f"    [!] No instructions found at 0x{addr:08X}")

            except Exception as e:
                if self.verbose:
                    print(f"    [!] Error: {e}")

        # Save merged output if requested
        if output_file and c_blocks:
            func_names = [f"func_{addr:08X}" for addr in addrs]
            merged_c = self.c_generator.merge_c_blocks(c_blocks, func_names)
            final_c = self.c_generator.post_process_c_code(merged_c)

            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(final_c)

        return results

    def _parse_strings_file(self, strings_file: str) -> List[StringInfo]:
        """Parse strings file.

        Args:
            strings_file: Path to strings file

        Returns:
            List of StringInfo objects
        """
        strings = []

        with open(strings_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()

                # Parse format: 0x08001234: string value
                if ':' in line:
                    addr_part, value = line.split(':', 1)
                    addr_part = addr_part.strip()
                    value = value.strip()

                    try:
                        addr = int(addr_part, 16)
                        # Try to extract encoding from line if present
                        encoding = 'ascii'  # Default
                        if '[' in line and ']' in line:
                            enc_start = line.rindex('[') + 1
                            enc_end = line.rindex(']')
                            encoding = line[enc_start:enc_end]

                        strings.append(StringInfo(addr, value, encoding))
                    except ValueError:
                        continue

        return strings

    @classmethod
    def from_config(
        cls,
        config: Dict[str, Any],
        llm_analyzer,
        verbose: bool = False
    ) -> 'Decompiler':
        """Create Decompiler from configuration.

        Args:
            config: Configuration dictionary
            llm_analyzer: LLMAnalyzer instance
            verbose: Enable verbose output

        Returns:
            Decompiler instance
        """
        hardware_info = create_hardware_info_from_config(config)
        return cls(hardware_info, llm_analyzer, verbose)
