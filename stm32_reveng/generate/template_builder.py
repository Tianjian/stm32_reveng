"""
Template builder for generating C code that matches decompile output style.
"""

from typing import List, Dict, Optional
from dataclasses import dataclass


@dataclass
class StringInfo:
    """String information."""
    address: int
    value: str
    encoding: str


class TemplateBuilder:
    """Build C code templates matching decompile output style."""

    def __init__(self, hardware_config: Dict):
        """Initialize template builder.

        Args:
            hardware_config: Hardware configuration
        """
        self.hardware_config = hardware_config
        self.processor_model = hardware_config.get('processor_model', 'Unknown')
        self.hardware_description = hardware_config.get('hardware_description', '')

    def build_header(self) -> str:
        """Build file header.

        Returns:
            C code header
        """
        lines = [
            "/**",
            " * STM32 Firmware C Code",
            " * Generated based on hardware configuration",
            " *",
            f" * Processor: {self.processor_model}",
            f" * Description: {self.hardware_description}",
            " */",
            "",
            "#include <stdint.h>",
            "#include <stdbool.h>",
            "#include <string.h>",
            "",
        ]

        return '\n'.join(lines)

    def build_function_stub(
        self,
        function_name: str,
        return_type: str = 'void',
        params: Optional[List[str]] = None,
        description: str = ''
    ) -> str:
        """Build function stub.

        Args:
            function_name: Function name
            return_type: Return type
            params: Parameter list
            description: Function description

        Returns:
            C code function stub
        """
        if params is None:
            params = []

        param_str = ', '.join(params) if params else 'void'

        lines = [
            f"/* {description} */",
            f"{return_type} {function_name}({param_str}) {{",
            "    // TODO: Implement function",
            "",
        ]

        return '\n'.join(lines)

    def build_gpio_function(self, pin: str, port: str = 'A', action: str = 'set') -> str:
        """Build GPIO control function.

        Args:
            pin: Pin number (e.g., '5', '13')
            port: GPIO port (e.g., 'A', 'B', 'C')
            action: Action ('set', 'reset', 'toggle', 'read')

        Returns:
            C code GPIO function
        """
        port_upper = port.upper()
        port_lower = port.lower()

        if action == 'set':
            func_name = f"gpio_{port_lower}_pin_{pin}_set"
            return f"""
/* Set GPIO{port_upper} Pin {pin} high */
void {func_name}(void) {{
    GPIO{port_upper}->BSRR = (1 << {pin});
}}"""
        elif action == 'reset':
            func_name = f"gpio_{port_lower}_pin_{pin}_reset"
            return f"""
/* Reset GPIO{port_upper} Pin {pin} */
void {func_name}(void) {{
    GPIO{port_upper}->BRR = (1 << {pin});
}}"""
        elif action == 'toggle':
            func_name = f"gpio_{port_lower}_pin_{pin}_toggle"
            return f"""
/* Toggle GPIO{port_upper} Pin {pin} */
void {func_name}(void) {{
    GPIO{port_upper}->ODR ^= (1 << {pin});
}}"""
        elif action == 'read':
            func_name = f"gpio_{port_lower}_pin_{pin}_read"
            return f"""
/* Read GPIO{port_upper} Pin {pin} */
uint8_t {func_name}(void) {{
    return (GPIO{port_upper}->IDR & (1 << {pin})) ? 1 : 0;
}}"""
        else:
            return f"/* Unknown action: {action} */"

    def build_usart_function(
        self,
        usart_num: int,
        action: str = 'send'
    ) -> str:
        """Build USART function.

        Args:
            usart_num: USART number (1, 2, 3)
            action: Action ('init', 'send', 'receive')

        Returns:
            C code USART function
        """
        if action == 'init':
            return f"""
/* Initialize USART{usart_num} */
void usart{usart_num}_init(uint32_t baudrate) {{
    // Enable USART{usart_num} clock
    RCC->APB2ENR |= RCC_APB2ENR_USART{usart_num}EN;

    // Configure USART{usart_num}
    USART{usart_num}->CR1 = 0;  // Reset
    USART{usart_num}->CR1 |= USART_CR1_UE;  // Enable USART

    // Set baud rate (example: 115200 at 72MHz)
    USART{usart_num}->BRR = 0x0271;  // Baud rate register

    // Enable transmitter and receiver
    USART{usart_num}->CR1 |= USART_CR1_TE | USART_CR1_RE;
}}"""
        elif action == 'send':
            return f"""
/* Send byte via USART{usart_num} */
void usart{usart_num}_send_byte(uint8_t data) {{
    // Wait for transmit buffer empty
    while (!(USART{usart_num}->SR & USART_FLAG_TXE));

    // Send data
    USART{usart_num}->DR = data;
}}"""
        elif action == 'receive':
            return f"""
/* Receive byte via USART{usart_num} */
uint8_t usart{usart_num}_receive_byte(void) {{
    // Wait for data received
    while (!(USART{usart_num}->SR & USART_FLAG_RXNE));

    // Return received data
    return USART{usart_num}->DR;
}}"""
        else:
            return f"/* Unknown USART action: {action} */"

    def build_timer_function(
        self,
        tim_num: int,
        action: str = 'start'
    ) -> str:
        """Build timer function.

        Args:
            tim_num: Timer number (1, 2, 3)
            action: Action ('init', 'start', 'stop', 'delay')

        Returns:
            C code timer function
        """
        if action == 'init':
            return f"""
/* Initialize TIM{tim_num} */
void tim{tim_num}_init(uint32_t period, uint16_t prescaler) {{
    // Enable TIM{tim_num} clock
    RCC->APB1ENR |= RCC_APB1ENR_TIM{tim_num}EN;

    // Configure TIM{tim_num}
    TIM{tim_num}->PSC = prescaler;
    TIM{tim_num}->ARR = period;

    // Reset counter
    TIM{tim_num}->CNT = 0;
}}"""
        elif action == 'start':
            return f"""
/* Start TIM{tim_num} */
void tim{tim_num}_start(void) {{
    TIM{tim_num}->CR1 |= TIM_CR1_CEN;
}}"""
        elif action == 'stop':
            return f"""
/* Stop TIM{tim_num} */
void tim{tim_num}_stop(void) {{
    TIM{tim_num}->CR1 &= ~TIM_CR1_CEN;
}}"""
        elif action == 'delay':
            return f"""
/* Delay using TIM{tim_num} */
void tim{tim_num}_delay_ms(uint32_t ms) {{
    for (uint32_t i = 0; i < ms; i++) {{
        TIM{tim_num}->CNT = 0;
        TIM{tim_num}->SR &= ~TIM_SR_UIF;

        while (!(TIM{tim_num}->SR & TIM_SR_UIF));
    }}
}}"""
        else:
            return f"/* Unknown timer action: {action} */"

    def build_string_functions(self, strings: List[StringInfo]) -> str:
        """Build functions using extracted strings.

        Args:
            strings: List of string information

        Returns:
            C code using strings
        """
        if not strings:
            return "/* No strings found */"

        lines = [
            "/*",
            " * String constants and functions",
            " * Extracted from firmware",
            " */",
            "",
        ]

        # Add string constants
        for s in strings[:20]:  # Limit to top 20
            safe_name = s.value.replace(' ', '_').replace('-', '_')
            safe_name = ''.join(c if c.isalnum() or c == '_' else '_' for c in safe_name)
            safe_name = f"str_{safe_name[:30]}"  # Limit length

            lines.append(f"const char *{safe_name} = \"{s.value}\";")

        lines.append("")
        lines.append("/* Functions using strings */")

        # Generate functions based on string content
        for s in strings[:10]:
            if 'error' in s.value.lower() or 'fail' in s.value.lower():
                lines.append(f"")
                lines.append(f"/* Handle error: {s.value} */")
                lines.append(f"void handle_error_{s.address:08X}(void) {{")
                lines.append(f"    // TODO: Implement error handling for \"{s.value}\"")
                lines.append(f"}}")
            elif 'init' in s.value.lower() or 'start' in s.value.lower():
                lines.append(f"")
                lines.append(f"/* {s.value} */")
                lines.append(f"void init_{s.address:08X}(void) {{")
                lines.append(f"    // TODO: Implement initialization for \"{s.value}\"")
                lines.append(f"}}")
            elif 'config' in s.value.lower():
                lines.append(f"")
                lines.append(f"/* {s.value} */")
                lines.append(f"void config_{s.address:08X}(void) {{")
                lines.append(f"    // TODO: Implement configuration for \"{s.value}\"")
                lines.append(f"}}")

        lines.append("")
        return '\n'.join(lines)

    def build_main_function(self) -> str:
        """Build main function.

        Returns:
            C code main function
        """
        lines = [
            "/*",
            " * Main function",
            " */",
            "int main(void) {{",
            "    /* System initialization */",
            "    // TODO: Add initialization code",
            "",
            "    while (1) {{",
            "        /* Main loop */",
            "        // TODO: Add main application logic",
            "    }}",
            "",
            "    return 0;",
            "}}",
            "",
        ]

        return '\n'.join(lines)

    def build_startup_code(self) -> str:
        """Build startup code.

        Returns:
            C code startup code
        """
        lines = [
            "/*",
            " * System initialization",
            " */",
            "void SystemInit(void) {{",
            "    /* Reset RCC clock configuration */",
            "    RCC->CR |= RCC_CR_HSEON;  // Enable HSE",
            "    while (!(RCC->CR & RCC_CR_HSERDY));  // Wait for HSE ready",
            "",
            "    /* Configure PLL */",
            "    RCC->CFGR &= ~RCC_CFGR_PLLSRC;",
            "    RCC->CFGR |= RCC_CFGR_PLLSRC_HSE;  // Use HSE as PLL source",
            "    RCC->CFGR |= RCC_CFGR_PLLMULL9;  // PLL x9",
            "",
            "    /* Enable PLL */",
            "    RCC->CR |= RCC_CR_PLLON;",
            "    while (!(RCC->CR & RCC_CR_PLLRDY));  // Wait for PLL ready",
            "",
            "    /* Switch to PLL as system clock */",
            "    RCC->CFGR |= RCC_CFGR_SW_PLL;",
            "    while ((RCC->CFGR & RCC_CFGR_SWS) != RCC_CFGR_SWS_PLL);",
            "}}",
            "",
        ]

        return '\n'.join(lines)

    def build_interrupt_handlers(self) -> str:
        """Build interrupt handler stubs.

        Returns:
            C code interrupt handlers
        """
        lines = [
            "/*",
            " * Interrupt handlers",
            " */",
            "void NMI_Handler(void) {{",
            "    while (1);",
            "}}",
            "",
            "void HardFault_Handler(void) {{",
            "    while (1);",
            "}}",
            "",
            "void SysTick_Handler(void) {{",
            "    /* System tick handler */",
            "}}",
            "",
            "void USART1_IRQHandler(void) {{",
            "    /* USART1 interrupt handler */",
            "    if (USART1->SR & USART_FLAG_RXNE) {{",
            "        uint8_t data = USART1->DR;",
            "        // TODO: Process received data",
            "    }}",
            "}}",
            "",
        ]

        return '\n'.join(lines)

    def build_complete_template(self, strings: Optional[List[StringInfo]] = None) -> str:
        """Build complete firmware C code template.

        Args:
            strings: Optional list of strings to include

        Returns:
            Complete C code
        """
        if strings is None:
            strings = []

        parts = [
            self.build_header(),
            self.build_startup_code(),
            self.build_interrupt_handlers(),
            self.build_string_functions(strings),
            self.build_gpio_function('5', 'A', 'set'),
            self.build_gpio_function('5', 'A', 'reset'),
            self.build_usart_function(1, 'init'),
            self.build_usart_function(1, 'send'),
            self.build_timer_function(2, 'init'),
            self.build_timer_function(2, 'delay'),
            self.build_main_function(),
        ]

        return '\n'.join(parts)
