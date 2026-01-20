"""
C code generator for STM32 firmware.
"""

from typing import List, Dict, Optional
from pathlib import Path
import re

from .hardware_mapper import HardwareMapper
from .template_builder import TemplateBuilder, StringInfo


class CodeGenerator:
    """Generate C code matching decompile output style."""

    def __init__(self, hardware_config: Dict):
        """Initialize code generator.

        Args:
            hardware_config: Hardware configuration dictionary
        """
        self.hardware_config = hardware_config
        self.hw_mapper = HardwareMapper(hardware_config)
        self.template_builder = TemplateBuilder(hardware_config)

    def generate_firmware(
        self,
        strings_file: Optional[str] = None,
        output_file: Optional[str] = None,
        verbose: bool = False
    ) -> str:
        """Generate complete firmware C code.

        Args:
            strings_file: Path to strings file
            output_file: Path to output file
            verbose: Enable verbose output

        Returns:
            Generated C code
        """
        if verbose:
            print("[*] Generating firmware C code...")

        parts = []

        # 1. Header
        parts.append(self.template_builder.build_header())

        # 2. Hardware definitions
        parts.append(self.hw_mapper.generate_all())

        # 3. Parse strings if provided
        strings = []
        if strings_file and Path(strings_file).exists():
            if verbose:
                print(f"    Reading strings from: {strings_file}")
            strings = self._parse_strings_file(strings_file)
            if verbose:
                print(f"    Loaded {len(strings)} strings")

        # 4. Functions
        parts.append(self.template_builder.build_string_functions(strings))

        # 5. Common functions
        parts.append(self._generate_common_functions())

        # 6. Main function
        parts.append(self.template_builder.build_main_function())

        # Combine all parts
        c_code = '\n'.join(parts)

        # Save to file
        if output_file:
            if verbose:
                print(f"    Saving to: {output_file}")
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(c_code)

        return c_code

    def generate_stubs_only(
        self,
        strings_file: Optional[str] = None,
        output_file: Optional[str] = None
    ) -> str:
        """Generate function stubs based on strings.

        Args:
            strings_file: Path to strings file
            output_file: Path to output file

        Returns:
            Generated C code
        """
        parts = []

        # Header
        parts.append(self.template_builder.build_header())

        # Parse strings
        strings = []
        if strings_file and Path(strings_file).exists():
            strings = self._parse_strings_file(strings_file)

        # Generate stubs for each string
        for s in strings[:50]:  # Limit to 50 strings
            func_name = self._infer_function_name(s.value)
            parts.append(self.template_builder.build_function_stub(
                function_name=func_name,
                description=f"Function for string: {s.value}"
            ))

        # Combine
        c_code = '\n'.join(parts)

        # Save
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(c_code)

        return c_code

    def generate_peripheral_functions(
        self,
        peripherals: Optional[List[str]] = None,
        output_file: Optional[str] = None
    ) -> str:
        """Generate peripheral functions.

        Args:
            peripherals: List of peripheral names (default: all)
            output_file: Path to output file

        Returns:
            Generated C code
        """
        parts = [
            self.template_builder.build_header(),
            self.hw_mapper.generate_all(),
            "",
            "/* Peripheral functions */",
            "",
        ]

        # Generate functions for each peripheral
        if peripherals is None:
            # Generate for default peripherals
            peripherals = ['GPIOA', 'USART1', 'TIM2']

        for periph in peripherals:
            if 'GPIO' in periph:
                port = periph[-1]  # 'A', 'B', 'C'
                parts.append(self.template_builder.build_gpio_function('5', port, 'set'))
                parts.append(self.template_builder.build_gpio_function('5', port, 'reset'))
                parts.append(self.template_builder.build_gpio_function('5', port, 'read'))
            elif 'USART' in periph:
                num = periph[-1]  # '1', '2', '3'
                parts.append(self.template_builder.build_usart_function(num, 'init'))
                parts.append(self.template_builder.build_usart_function(num, 'send'))
                parts.append(self.template_builder.build_usart_function(num, 'receive'))
            elif 'TIM' in periph:
                num = periph[-1] if periph[-1].isdigit() else periph[-2:]
                parts.append(self.template_builder.build_timer_function(num, 'init'))
                parts.append(self.template_builder.build_timer_function(num, 'start'))
                parts.append(self.template_builder.build_timer_function(num, 'delay'))

        c_code = '\n'.join(parts)

        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(c_code)

        return c_code

    def generate_complete_template(
        self,
        strings_file: Optional[str] = None,
        output_file: Optional[str] = None
    ) -> str:
        """Generate complete firmware template.

        Args:
            strings_file: Path to strings file
            output_file: Path to output file

        Returns:
            Generated C code
        """
        # Parse strings
        strings = []
        if strings_file and Path(strings_file).exists():
            strings = self._parse_strings_file(strings_file)

        # Build template
        c_code = self.template_builder.build_complete_template(strings)

        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(c_code)

        return c_code

    def _parse_strings_file(self, strings_file: str) -> List[StringInfo]:
        """Parse strings file.

        Args:
            strings_file: Path to strings file

        Returns:
            List of string information
        """
        strings = []

        with open(strings_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()

                if ':' in line:
                    addr_part, value = line.split(':', 1)
                    addr_part = addr_part.strip()
                    value = value.strip()

                    try:
                        addr = int(addr_part, 16)
                        encoding = 'ascii'  # Default

                        # Try to extract encoding
                        if '[' in value and ']' in value:
                            # Format: "value" [encoding]
                            idx = value.rindex('[')
                            enc_end = value.rindex(']')
                            encoding = value[idx+1:enc_end]
                            # Remove encoding from value
                            value = value[:idx].strip()

                        strings.append(StringInfo(addr, value, encoding))
                    except ValueError:
                        continue

        return strings

    def _infer_function_name(self, string_value: str) -> str:
        """Infer function name from string.

        Args:
            string_value: String value

        Returns:
            Inferred function name
        """
        s_lower = string_value.lower()

        # Common patterns
        if 'error' in s_lower:
            return f"handle_error"
        elif 'init' in s_lower:
            return f"init_{string_value.replace(' ', '_').lower()}"
        elif 'start' in s_lower:
            return f"start_{string_value.replace(' ', '_').lower()}"
        elif 'stop' in s_lower:
            return f"stop_{string_value.replace(' ', '_').lower()}"
        elif 'read' in s_lower:
            return f"read_{string_value.replace(' ', '_').lower()}"
        elif 'write' in s_lower:
            return f"write_{string_value.replace(' ', '_').lower()}"
        elif 'send' in s_lower:
            return f"send_{string_value.replace(' ', '_').lower()}"
        elif 'receive' in s_lower:
            return f"receive_{string_value.replace(' ', '_').lower()}"
        elif 'config' in s_lower:
            return f"config_{string_value.replace(' ', '_').lower()}"
        else:
            # Generic name based on string
            safe_name = string_value.replace(' ', '_').replace('-', '_')
            safe_name = ''.join(c if c.isalnum() or c == '_' else '_' for c in safe_name)
            return f"process_{safe_name[:20]}".lower()

    def _generate_common_functions(self) -> str:
        """Generate common utility functions.

        Returns:
            C code with common functions
        """
        return """
/* Common utility functions */
void delay_ms(uint32_t ms) {
    // TODO: Implement delay function
    for (uint32_t i = 0; i < ms; i++) {
        for (volatile uint32_t j = 0; j < 7200; j++);
    }
}

void memcpy_safe(void *dst, const void *src, uint32_t len) {
    uint8_t *d = (uint8_t *)dst;
    const uint8_t *s = (const uint8_t *)src;

    while (len--) {
        *d++ = *s++;
    }
}

int strcmp_safe(const char *s1, const char *s2) {
    while (*s1 && (*s1 == *s2)) {
        s1++;
        s2++;
    }
    return *(unsigned char *)s1 - *(unsigned char *)s2;
}
"""

    @classmethod
    def from_config(cls, config: Dict) -> 'CodeGenerator':
        """Create CodeGenerator from configuration.

        Args:
            config: Configuration dictionary

        Returns:
            CodeGenerator instance
        """
        hardware_config = {
            'processor_model': config.get('processor_model', 'Unknown'),
            'hardware_description': config.get('hardware_description', ''),
            'architecture': config.get('architecture', 'ARM Cortex-M'),
            'instruction_set': config.get('instruction_set', 'Thumb-2'),
            'memory_map': config.get('memory_map', []),
            'peripherals': config.get('peripherals', []),
        }

        return cls(hardware_config)

    def generate_with_llm(
        self,
        llm_analyzer,
        strings_file: Optional[str] = None,
        asm_file: Optional[str] = None,
        output_file: Optional[str] = None,
        verbose: bool = False
    ) -> str:
        """Generate complete firmware C code using LLM.

        Args:
            llm_analyzer: LLMAnalyzer instance
            strings_file: Path to strings file
            asm_file: Path to assembly file
            output_file: Path to output file
            verbose: Enable verbose output

        Returns:
            Generated C code
        """
        if verbose:
            print("[*] Generating firmware C code with LLM...")

        # 1. Parse strings
        strings = []
        if strings_file and Path(strings_file).exists():
            if verbose:
                print(f"    Reading strings from: {strings_file}")
            strings = self._parse_strings_file(strings_file)
            if verbose:
                print(f"    Loaded {len(strings)} strings")

        # 2. Convert strings to dict format for LLM
        strings_dict = [{'address': s.address, 'value': s.value} for s in strings]

        # 3. Read assembly file
        asm_code = ""
        if asm_file and Path(asm_file).exists():
            if verbose:
                print(f"    Reading assembly from: {asm_file}")
            with open(asm_file, 'r', encoding='utf-8') as f:
                asm_code = f.read()
            if verbose:
                lines = asm_code.count('\n')
                print(f"    Loaded {lines} lines of assembly code")

        # 4. Generate hardware definitions
        if verbose:
            print("    Generating hardware definitions...")
        hardware_definitions = self.hw_mapper.generate_all()

        # 5. Build LLM prompt
        if verbose:
            print("    Building LLM prompt...")
        from stm32_reveng.llm.prompts import PromptTemplates
        prompt = PromptTemplates.firmware_generation(
            self.hardware_config,
            strings_dict,
            hardware_definitions,
            asm_code=asm_code if asm_code else None
        )

        # 6. Call LLM
        if verbose:
            print("    Calling LLM to generate firmware code...")
        try:
            llm_response = llm_analyzer.llm.generate(prompt, max_tokens=llm_analyzer.max_tokens)
        except Exception as e:
            raise RuntimeError(f"LLM generation failed: {e}")

        # 7. Extract C code from LLM response
        if verbose:
            print("    Extracting C code from LLM response...")
        c_code = self._extract_c_code(llm_response)

        if not c_code:
            raise RuntimeError("Failed to extract C code from LLM response")

        # 8. Save to file
        if output_file:
            if verbose:
                print(f"    Saving to: {output_file}")
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(c_code)

        if verbose:
            print("[*] Firmware code generation complete!")

        return c_code

    def _extract_c_code(self, llm_response: str) -> Optional[str]:
        """Extract C code from LLM response.

        Args:
            llm_response: Raw LLM response text

        Returns:
            Extracted C code or None if not found
        """
        # Try to find code block with ```c or ```cpp
        c_block_pattern = r'```(?:c|cpp)\s*\n(.*?)```'
        matches = re.findall(c_block_pattern, llm_response, re.DOTALL)

        if matches:
            # Return the first code block found
            return matches[0].strip()

        # If no code block markers found, try to find C code by other patterns
        # Look for #include as start of C code
        include_pattern = r'(?:/\*\*.*?\*/\s*)?(#include\s+<stdint\.h>.*?)(?:\n\s*\n|$)'
        matches = re.findall(include_pattern, llm_response, re.DOTALL)

        if matches:
            return matches[0].strip()

        # If still no match, return the whole response (might be plain C code)
        return llm_response.strip()
