"""
Prompt templates for LLM analysis.
"""

import json
from typing import Dict, List, Optional


class PromptTemplates:
    """Prompt templates for various analysis tasks."""

    @staticmethod
    def function_summary(asm_code: str, context: Dict) -> str:
        """Generate prompt for function summarization.

        Args:
            asm_code: Assembly code
            context: Context information (strings, symbols, etc.)

        Returns:
            Formatted prompt
        """
        calls = context.get('calls', 'N/A')
        registers = context.get('registers', 'N/A')
        strings = context.get('strings', 'N/A')
        peripherals = context.get('peripherals', 'N/A')
        processor_model = context.get('processor_model', 'Unknown')
        hardware_description = context.get('hardware_description', '')

        hardware_info = f"""
- Processor Model: {processor_model}
{f"- Hardware Description: {hardware_description}" if hardware_description else ""}
"""
        return f"""Analyze the following ARM assembly code and provide a detailed summary.

## Hardware Information:
{hardware_info}

## Assembly Code:
```
{asm_code}
```

## Context Information:
- Called Functions: {calls}
- Used Registers: {registers}
- String References: {strings}
- Peripheral Access: {peripherals}

Please provide:
1. Function Purpose: What does this function do?
2. Parameters: What are the likely input parameters (based on register usage)?
3. Return Value: What does it return?
4. Key Operations: What are the main operations performed?
5. Peripherals: Which peripherals does it access (if any)?
6. Security Notes: Any potential security issues or vulnerabilities?

Provide your analysis in a structured format."""

    @staticmethod
    def protocol_detection(strings: List[str], code_patterns: List[str]) -> str:
        """Generate prompt for protocol detection.

        Args:
            strings: Extracted strings
            code_patterns: Code patterns found

        Returns:
            Formatted prompt
        """
        strings_list = strings[:50]
        strings_formatted = chr(10).join(f'- {s}' for s in strings_list)
        patterns_list = code_patterns[:20]
        patterns_formatted = chr(10).join(f'- {p}' for p in patterns_list)

        return f"""Analyze the following strings and code patterns to identify communication protocols.

## Strings Found:
{strings_formatted}

## Code Patterns:
{patterns_formatted}

Based on this information, identify:
1. Primary Protocol: What is the main communication protocol (UART, SPI, I2C, USB, etc.)?
2. Protocol Details: Baud rate, data format, framing structure?
3. Custom Protocol: Is this a custom or standard protocol?
4. Security: Are there any authentication/encryption mechanisms?
5. Data Flow: What type of data is being transmitted?

Provide specific evidence for your conclusions."""

    @staticmethod
    def vulnerability_scan(asm_code: str, context: Dict) -> str:
        """Generate prompt for vulnerability analysis.

        Args:
            asm_code: Assembly code
            context: Context information

        Returns:
            Formatted prompt
        """
        function_name = context.get('function_name', 'Unknown')
        memory_access = context.get('memory_access', 'N/A')
        string_ops = context.get('string_ops', 'N/A')
        input_handling = context.get('input_handling', 'N/A')

        return f"""Perform a security vulnerability analysis of the following ARM assembly code.

## Assembly Code:
```
{asm_code}
```

## Context:
- Function: {function_name}
- Memory Access: {memory_access}
- String Operations: {string_ops}
- Input Handling: {input_handling}

Check for:
1. Buffer Overflows: Is there potential for stack/heap overflow?
2. Integer Overflows: Are there unchecked arithmetic operations?
3. Use-After-Free: Is there potential for dangling pointers?
4. Format String Vulnerabilities: Unsafe string formatting?
5. Missing Input Validation: Are user inputs properly sanitized?
6. Race Conditions: Are there shared resource access issues?
7. Crypto Weaknesses: Weak or broken cryptographic implementations?

For each finding, provide:
- Severity level (Critical/High/Medium/Low)
- Location (instruction address)
- Explanation of the vulnerability
- Potential exploit scenario
- Recommended fix"""

    @staticmethod
    def generate_report(analysis_results: Dict) -> str:
        """Generate prompt for comprehensive report generation.

        Args:
            analysis_results: All analysis results

        Returns:
            Formatted prompt
        """
        firmware_info = json.dumps(analysis_results.get('firmware_info', {}), indent=2)
        static_analysis = json.dumps(analysis_results.get('static_analysis', {}), indent=2)
        peripherals = json.dumps(analysis_results.get('peripherals', {}), indent=2)

        functions_list = analysis_results.get('functions', [])[:10]
        key_functions = chr(10).join(f"- {func['name']}: {func['summary']}" for func in functions_list)

        strings_list = analysis_results.get('strings', [])[:20]
        strings_found = chr(10).join(f"- {s}" for s in strings_list)

        return f"""Generate a comprehensive firmware analysis report based on the following data.

## Firmware Information:
```json
{firmware_info}
```

## Static Analysis:
```json
{static_analysis}
```

## Key Functions:
{key_functions}

## Strings Found:
{strings_found}

## Peripheral Access:
```json
{peripherals}
```

Generate a professional report with the following sections:

1. Executive Summary
   - Firmware overview
   - Key findings
   - Risk assessment

2. Firmware Details
   - Architecture and MCU type
   - Memory layout
   - Entry points

3. Functional Analysis
   - Key components identified
   - Main functionality
   - Communication protocols

4. Security Assessment
   - Vulnerabilities found
   - Risk levels
   - Recommendations

5. Technical Details
   - Memory map
   - Function call graph summary
   - Peripheral usage

6. Conclusion
   - Overall assessment
   - Next steps for further analysis

Format the report in Markdown with proper headings, bullet points, and tables."""

    @staticmethod
    def code_explanation(asm_code: str, question: str) -> str:
        """Generate prompt for code Q&A.

        Args:
            asm_code: Assembly code
            question: User question

        Returns:
            Formatted prompt
        """
        return f"""I have the following ARM assembly code:

```
{asm_code}
```

Question: {question}

Please provide a detailed answer with specific references to the code instructions where relevant."""

    @staticmethod
    def binary_patching(target_addr: int, original_bytes: bytes, description: str) -> str:
        """Generate prompt for binary patching suggestions.

        Args:
            target_addr: Target address
            original_bytes: Original bytes
            description: What needs to be changed

        Returns:
            Formatted prompt
        """
        addr_hex = f"0x{target_addr:08X}"
        bytes_hex = original_bytes.hex()

        return f"""I need to patch the following location in an STM32 firmware:

Target Address: {addr_hex}
Original Bytes: {bytes_hex}
Description: {description}

Please provide:
1. Suggested ARM/Thumb assembly code for the patch
2. The byte representation of your suggested code
3. Any potential side effects or considerations
4. Whether the patch preserves the function's behavior

The firmware runs on an STM32 Cortex-M processor."""

    @staticmethod
    def function_reconstruction(asm_code: str, strings: List[str], hardware_info: Dict = None) -> str:
        """Generate prompt for pseudo-C reconstruction.

        Args:
            asm_code: Assembly code
            strings: String references
            hardware_info: Hardware information (optional)

        Returns:
            Formatted prompt
        """
        strings_list = strings[:10]
        strings_formatted = chr(10).join(f'- "{s}" at 0x{a:X}' for s, a in strings_list)

        hardware_section = ""
        if hardware_info:
            processor_model = hardware_info.get('processor_model', 'Unknown')
            hardware_description = hardware_info.get('hardware_description', '')
            hardware_section = f"""
## Hardware Information:
- Processor Model: {processor_model}
{f"- Hardware Description: {hardware_description}" if hardware_description else ""}
"""

        return f"""Reconstruct the following ARM assembly into C-like pseudocode.
{hardware_section}
## Assembly Code:
```
{asm_code}
```

## String References:
{strings_formatted}

Requirements:
1. Use meaningful variable names based on register usage patterns
2. Preserve control flow structure (if/else, loops, etc.)
3. Include comments explaining key operations
4. Mark any uncertain reconstructions with comments
5. Include function signature with estimated parameters

Format:
```c
// Reconstructed from ARM assembly
[return_type] function_name(parameters) {{
    // ... implementation
}}
```"""

    @staticmethod
    def firmware_generation(
        hardware_config: Dict,
        strings: List[Dict[str, any]],
        hardware_definitions: str,
        asm_code: Optional[str] = None
    ) -> str:
        """Generate prompt for firmware code generation.

        Args:
            hardware_config: Hardware configuration dictionary
            strings: List of string dictionaries with 'address' and 'value'
            hardware_definitions: Pre-generated hardware register definitions
            asm_code: Optional assembly code from decompilation

        Returns:
            Formatted prompt
        """
        processor_model = hardware_config.get('processor_model', 'Unknown')
        hardware_description = hardware_config.get('hardware_description', '')
        architecture = hardware_config.get('architecture', 'ARM Cortex-M')
        instruction_set = hardware_config.get('instruction_set', 'Thumb-2')

        # Format strings
        strings_formatted = ""
        if strings:
            strings_list = strings[:50]  # Limit to top 50 strings
            strings_formatted = "\n".join(
                f"0x{s['address']:08X}: \"{s['value']}\""
                for s in strings_list
            )

        # Format assembly code (limit to prevent token overflow)
        asm_section = ""
        if asm_code:
            asm_lines = asm_code.split('\n')
            if len(asm_lines) > 500:
                asm_section = "```\n" + "\n".join(asm_lines[:500]) + "\n... (truncated for brevity)\n```"
            else:
                asm_section = f"```\n{asm_code}\n```"

        asm_context = ""
        if asm_code:
            asm_context = f"""
## Assembly Code Reference:
The following assembly code was extracted from the original firmware. Analyze it to understand:
- Function structure and calling conventions
- Register usage patterns
- Peripheral access patterns
- Control flow and logic
- Memory access patterns

{asm_section}

**Instructions**: Study the assembly code above and use its patterns to generate more accurate C code that matches the original firmware's implementation style.
"""

        return f"""You are an embedded systems expert specializing in STM32 firmware development and reverse engineering.
Generate a complete, compilable C firmware that matches the decompiler output style (similar to IDA/Ghidra output).

## Hardware Information:
- Processor Model: {processor_model}
- Hardware Description: {hardware_description}
- Architecture: {architecture}
- Instruction Set: {instruction_set}

## Extracted Strings:
The following strings were extracted from the original firmware. Use them to infer functionality:
{strings_formatted if strings_formatted else "(No strings available)"}
{asm_context}

## Hardware Definitions:
Use the following register and peripheral definitions in your code:
```c
{hardware_definitions}
```

## Code Requirements:
1. **Output Format**: Generate C code that looks like decompiled firmware output
2. **Structure**: Include all necessary sections in this order:
   - File header comment
   - Include statements
   - Hardware register definitions (use the provided ones above)
   - Global variables and string constants (from extracted strings)
   - System initialization function
   - Peripheral initialization functions
   - Application-specific functions (inferred from strings and assembly)
   - Interrupt handlers
   - Main function

3. **Analysis from Assembly** (if provided):
   - Match the function structure and calling conventions observed in assembly
   - Use similar register-to-variable mapping patterns
   - Replicate the same peripheral access patterns (addresses, bit operations)
   - Follow the same control flow logic (if/else, loops, switch cases)
   - Match the memory layout and variable organization

4. **Functions to Implement** (based on extracted strings and assembly analysis):
   - If strings contain "error", "fail", "warning" → error handling functions
   - If strings contain "init", "start", "begin" → initialization functions
   - If strings contain "send", "transmit", "write" → data transmission functions
   - If strings contain "receive", "read", "get" → data reception functions
   - If strings contain "config", "setup", "param" → configuration functions
   - If strings contain GPIO references → GPIO control functions
   - If strings contain USART/UART references → serial communication functions
   - If strings contain Timer references → timer/delay functions

5. **Code Style**:
   - Use direct register access (RCC->, GPIO->, USART->, etc.)
   - Include descriptive comments for each function
   - Use appropriate data types (uint8_t, uint16_t, uint32_t, etc.)
   - Follow STM32 naming conventions
   - Make code realistic and plausible for the described hardware
   - Match assembly code patterns for register operations

6. **Main Function**:
   - System clock initialization
   - Peripheral initialization based on hardware description
   - Main application loop with relevant functionality

## Output Format:
Provide ONLY the complete C code inside a ```c code block. Do not include explanations or additional text outside the code block.

Example output structure:
```c
/**
 * STM32 Firmware C Code
 * Generated based on hardware configuration
 *
 * Processor: {processor_model}
 * Description: {hardware_description}
 */

#include <stdint.h>
#include <stdbool.h>
#include <string.h>

// Hardware definitions (use provided ones)

// String constants
const char *str_example = "example";

// System initialization
void SystemInit(void) { ... }

// Peripheral functions
void gpio_init(void) { ... }

// Application functions
void process_data(void) { ... }

// Interrupt handlers
void SysTick_Handler(void) { ... }

// Main function
int main(void) { ... }
```

Generate complete, functional firmware code now."""
